import pandas as pd
import numpy as np
import faiss
import pickle
import csv
import os
import json
from pathlib import Path
from dotenv import load_dotenv
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
import torch
import nltk
from google import genai
from groq import Groq
import time

# Load environment variables from .env file
load_dotenv()

# ============================================================================
# CONFIGURATION
# ============================================================================

# Load all Gemini API keys (up to 10)
gemini_api_keys = []
for i in range(1, 11):
    key = os.getenv(f"GEMINI_API_KEY_{i}")
    if key:
        gemini_api_keys.append(key)

CONFIG = {
    "data_file": "legal_data_warehoused_deduplicated.json",
    "text_column": "content",
    "chunk_size": 1200,
    "chunk_overlap": 200,
    "faiss_index_file": "faiss_index.index",
    "metadata_file": "metadata.pkl",
    "results_file": "rag_evaluation_results_oss.csv",
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "rag_model": "  ",  # For RAG answers (Groq)
    "gemini_model": "gemini-2.5-flash",  # For judging
    "groq_api_key": os.getenv("GROQ_API_KEY"),
    "gemini_api_keys": gemini_api_keys,  # List of all keys
}

# ============================================================================
# API KEY ROTATION
# ============================================================================

class KeyRotator:
    """Manages rotation through multiple API keys with rate limit handling"""
    def __init__(self, keys):
        self.keys = keys
        self.current_idx = 0
        self.key_failures = {i: 0 for i in range(len(keys))}
    
    def get_current_key(self):
        """Get current active key"""
        return self.keys[self.current_idx]
    
    def rotate(self):
        """Move to next key"""
        self.current_idx = (self.current_idx + 1) % len(self.keys)
        print(f"  ↻ Rotated to API key {self.current_idx + 1}/{len(self.keys)}")
    
    def mark_failure(self):
        """Track key failures for debugging"""
        self.key_failures[self.current_idx] += 1
    
    def get_status(self):
        """Return status of all keys"""
        return self.key_failures

# ============================================================================
# SETUP
# ============================================================================

def setup_nltk():
    """Download required NLTK data"""
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        nltk.download('punkt')
    
    try:
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        nltk.download('punkt_tab')

def setup_apis():
    """Initialize API clients"""
    if not CONFIG["groq_api_key"]:
        raise RuntimeError("GROQ_API_KEY not set. Set it in .env file.")
    if not CONFIG["gemini_api_keys"]:
        raise RuntimeError("GEMINI_API_KEY_1 (or GEMINI_API_KEY_2, etc.) not set. Set at least one in .env file.")
    
    groq_client = Groq(api_key=CONFIG["groq_api_key"])
    return groq_client

# ============================================================================
# DATA PROCESSING
# ============================================================================

def load_data(filepath):
    """Load legal data from JSON"""
    print(f"Loading data from {filepath}...")
    df = pd.read_json(filepath)
    print(f"Loaded {len(df)} documents")
    return df

def build_chunks(df, text_column="content", chunk_size=1200, overlap=200):
    """Split documents into overlapping chunks (sentence-based overlap)"""
    print("Building chunks...")
    chunks = []
    
    for idx, text in enumerate(df[text_column].fillna("")):
        if idx % 100 == 0:
            print(f"  Processing document {idx+1}/{len(df)}")
        
        text = str(text).strip()
        if not text:
            continue
        
        sentences = nltk.sent_tokenize(text)
        current_chunk = ""
        chunk_sentences = []
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= chunk_size:
                current_chunk += " " + sentence if current_chunk else sentence
                chunk_sentences.append(sentence)
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                
                # Reuse complete sentences for overlap (not character slicing)
                if overlap > 0 and len(chunk_sentences) > 0:
                    overlap_sentences = []
                    overlap_size = 0
                    for sent in reversed(chunk_sentences):
                        sent_len = len(sent) + 1  # +1 for space
                        if overlap_size + sent_len <= overlap:
                            overlap_sentences.insert(0, sent)
                            overlap_size += sent_len
                        else:
                            break
                    current_chunk = " ".join(overlap_sentences) + " " + sentence
                    chunk_sentences = overlap_sentences + [sentence]
                else:
                    current_chunk = sentence
                    chunk_sentences = [sentence]
        
        if current_chunk:
            chunks.append(current_chunk.strip())
    
    print(f"Created {len(chunks)} chunks")
    return chunks

def build_embeddings_and_index(chunks, model_name="sentence-transformers/all-MiniLM-L6-v2"):
    """Create embeddings and FAISS index"""
    print("Loading embedding model...")
    model = SentenceTransformer(model_name)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    print(f"Using device: {device}")
    
    print("Creating embeddings...")
    embeddings = model.encode(chunks, batch_size=16, show_progress_bar=True, normalize_embeddings=True)
    embeddings = embeddings.astype("float32")
    
    print("Building FAISS index...")
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  #   Inner product for normalized embeddings
    index.add(embeddings)
    
    print(f"Index size: {index.ntotal}")
    return index, embeddings, model

def save_index_and_metadata(index, chunks, index_file="faiss_index.index", metadata_file="metadata.pkl"):
    """Save index and metadata to disk"""
    print(f"Saving index to {index_file}...")
    faiss.write_index(index, index_file)
    
    print(f"Saving metadata to {metadata_file}...")
    with open(metadata_file, "wb") as f:
        pickle.dump(chunks, f)

def load_index_and_metadata(index_file="faiss_index.index", metadata_file="metadata.pkl"):
    """Load index and metadata from disk"""
    print(f"Loading index from {index_file}...")
    index = faiss.read_index(index_file)
    
    print(f"Loading metadata from {metadata_file}...")
    with open(metadata_file, "rb") as f:
        metadata = pickle.load(f)
    
    print(f"Loaded index with {index.ntotal} vectors")
    return index, metadata

# ============================================================================
# QUESTION ANSWERING
# ============================================================================

def retrieve_chunks(query, embedder, index, metadata, k=5):
    """Retrieve relevant chunks for a query"""
    emb = embedder.encode([query], normalize_embeddings=True)  # Normalized for IP distance
    scores, ids = index.search(np.array(emb).astype("float32"), k)
    
    results = []
    for idx in ids[0]:
        results.append(metadata[idx])
    return results

def build_context(chunks):
    """Format chunks as context with explicit sourcing"""
    ctx = ""
    for i, c in enumerate(chunks):
        ctx += f"[SOURCE {i+1}]\n{c}\n\n"
    return ctx.strip()

def verify_grounding(answer, retrieved_chunks):
    """Verify if RAG answer is grounded in retrieved chunks (0-1 score)"""
    import re
    
    # Extract sentences from answer
    sentences = nltk.sent_tokenize(answer)
    if not sentences:
        return 0.0
    
    # Combine chunks into one searchable text
    context_text = " ".join(retrieved_chunks).lower()
    
    grounded_sentences = 0
    for sentence in sentences:
        # Check if key phrases from sentence appear in context
        # Extract words longer than 4 chars (filter stopwords)
        words = [w.lower() for w in re.findall(r'\b\w+\b', sentence) if len(w) > 4]
        if not words:
            grounded_sentences += 1  # Very short sentence, assume grounded
            continue
        
        # At least 50% of key words must appear in context
        matches = sum(1 for w in words if w in context_text)
        if matches / len(words) >= 0.5:
            grounded_sentences += 1
    
    grounding_score = grounded_sentences / len(sentences) if sentences else 0.0
    return round(grounding_score, 2)

def call_gemini(prompt, model=None, rotator=None):
    """Call Gemini API with key rotation and exponential backoff on 429"""
    if model is None:
        model = CONFIG["gemini_model"]
    
    if rotator is None:
        raise RuntimeError("KeyRotator must be passed to call_gemini()")
    
    max_retries = len(rotator.keys) + 2
    retry_count = 0
    wait_time = 1
    
    while retry_count < max_retries:
        try:
            key = rotator.get_current_key()
            client = genai.Client(api_key=key)
            response = client.models.generate_content(
                model=model,
                contents=prompt
            )
            return response.text
        
        except Exception as e:
            error_str = str(e)
            
            # Handle rate limit (429)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                print(f"  ⚠ Rate limit hit on key {rotator.current_idx + 1}")
                rotator.mark_failure()
                rotator.rotate()
                time.sleep(wait_time)
                wait_time = min(wait_time * 2, 30)  # Exponential backoff, cap at 30s
                retry_count += 1
                continue
            
            # Handle other errors
            elif "404" in error_str or "NOT_FOUND" in error_str:
                raise RuntimeError(f"Model not found or key invalid: {error_str}")
            else:
                raise RuntimeError(f"Gemini API error: {error_str}")
    
    raise RuntimeError(f"All {len(rotator.keys)} Gemini API keys exhausted. Rate limits exceeded.")

def get_rag_answer(question, groq_client, embedder, index, metadata):
    """Get answer using RAG (with database context)"""
    chunks = retrieve_chunks(question, embedder, index, metadata, k=5)
    context = build_context(chunks)
    
    prompt = f"""Answer the legal question using ONLY the provided text excerpts.
Do not hallucinate. Cite sources.

Question:
{question}

Excerpts:
{context}

Answer:
"""
    
    message = groq_client.chat.completions.create(
        model=CONFIG["rag_model"],
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.choices[0].message.content

def get_non_rag_answer(question, groq_client):
    """Get answer without RAG (LLM knowledge only)"""
    prompt = f"""You are a legal expert in Indian Law.

Answer this question strictly based on your knowledge.
Be precise. No storytelling.

Question:
{question}

Answer:
"""
    
    message = groq_client.chat.completions.create(
        model=CONFIG["rag_model"],
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.choices[0].message.content

def judge_answers(question, rag_answer, non_rag_answer, rotator=None):
    """Judge which answer is better using Gemini with strict output parsing"""
    if rotator is None:
        raise RuntimeError("KeyRotator must be passed to judge_answers()")
    
    judge_prompt = f"""You are an expert evaluator comparing the effectiveness of responses from two AI models for legal questions:
1. **RAG Model:** Uses external retrieval from legal documents to generate concise, accurate answers with verifiable sources.
2. **Non-RAG Model:** Relies solely on internal knowledge, often providing generic or outdated information without source verification.

### **Evaluation Criteria**
- **Conciseness & Clarity:** The response should be **short, direct, and user-friendly** while still being informative and legally accurate.
- **Accuracy:** The response must be **factually correct** and align with current Indian legal provisions and case law.
- **Absence of Hallucinations:** No fabricated, misleading, or unverifiable legal information. RAG model has access to retrieved documents for verification.
- **Relevance:** The response should directly address the legal query without excessive detail or unnecessary complexity.
- **Source Verification:** RAG model can cite and verify against retrieved documents, while non-RAG relies on potentially outdated or incomplete training data.
- Extra points for keeping it clear and concise, while maintaining legal accuracy and verifiability.

### **Decision Rules**
- Return **`1`** if the **RAG model response is more concise, accurate, and verifiable** than the non-RAG model response.
- Return **`0`** if the **non-RAG model provides unnecessary complexity, generic information, or lacks verifiable sources**, but the RAG model is still **correct and user-friendly**.
- Favor RAG model when it provides **source-backed, specific legal information** over generic responses.
- Ignore responses that are **overly long or overly technical** if a shorter, correct answer is sufficient.
- **Do NOT assume the RAG model is always correct.**
- **Return only `1` or `0`, no explanations.**

### **Input:**
Query: "{question}"
RAG Model Response: "{rag_answer}"
Non-RAG Model Response: "{non_rag_answer}"

### **Output:**
Return `1` if the RAG response is superior (more concise, accurate & verifiable), otherwise `0`.
"""
    result = call_gemini(judge_prompt, rotator=rotator).strip()
    
    # Strict parsing
    if result == "1":
        return "1"
    elif result == "0":
        return "0"
    else:
        # If Gemini returns anything other than 0 or 1, log and fail hard
        raise ValueError(f"Invalid Gemini verdict (expected '0' or '1'). Got: '{result}' from prompt: {judge_prompt[:100]}...")

# ============================================================================
# EVALUATION LOOP
# ============================================================================

def run_evaluation(questions_list, groq_client, embedder, index, metadata, results_file="rag_evaluation_results_mav.csv", reset=False):
    """Run RAG evaluation on all questions"""
    
    # Initialize Gemini key rotator
    if not CONFIG["gemini_api_keys"]:
        raise RuntimeError("No Gemini API keys found. Set GEMINI_API_KEY_1, GEMINI_API_KEY_2, etc. in .env")
    
    rotator = KeyRotator(CONFIG["gemini_api_keys"])
    print(f"Initialized {len(rotator.keys)} Gemini API keys for rotation")
    
    # Check if we can resume from previous run
    start_idx = 0
    if reset and os.path.exists(results_file):
        os.remove(results_file)
        print("Reset flag set - deleted existing results file, starting from question 1")
    elif os.path.exists(results_file):
        df_existing = pd.read_csv(results_file)
        start_idx = len(df_existing)
        print(f"Resuming from question {start_idx + 1}")
    
    print(f"\nProcessing {len(questions_list)} questions...")
    
    for idx, question in enumerate(questions_list[start_idx:], start=start_idx):
        try:
            print(f"\n[{idx+1}/{len(questions_list)}] Processing question...")
            print(f"Question: {question[:80]}...")
            
            # Get both answers
            print("  Getting RAG answer...")
            rag = get_rag_answer(question, groq_client, embedder, index, metadata)
            
            print("  Getting non-RAG answer...")
            non_rag = get_non_rag_answer(question, groq_client)
            
            # Judge answers
            print("  Judging answers...")
            verdict = judge_answers(question, rag, non_rag, rotator=rotator)
            
            # Save result
            result = {
                "question": question,
                "rag_answer": rag,
                "non_rag_answer": non_rag,
                "rag_better": int(verdict)
            }
            
            # Write to CSV
            mode = 'a' if os.path.exists(results_file) else 'w'
            with open(results_file, mode, newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=result.keys())
                if mode == 'w':
                    writer.writeheader()
                writer.writerow(result)
            
            print(f"  ✓ Saved result {idx+1}")
            
        except Exception as e:
            print(f"  ✗ Error processing question {idx+1}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"\n✓ Evaluation complete! Results saved to {results_file}")
    print(f"API key rotation stats: {rotator.get_status()}")

def calculate_score(results_file="rag_evaluation_results_mav.csv"):
    """Calculate RAG win rate and grounding metrics from results"""
    if not os.path.exists(results_file):
        print(f"Results file {results_file} not found. Run evaluation first.")
        return None
    
    df = pd.read_csv(results_file)
    score = df["rag_better"].mean()
    total = len(df)
    wins = df["rag_better"].sum()
    
    print(f"\n{'='*60}")
    print(f"RAG EVALUATION RESULTS")
    print(f"{'='*60}")
    print(f"Total questions: {total}")
    print(f"RAG wins: {wins}")
    print(f"Non-RAG wins: {total - wins}")
    print(f"RAG Win Rate: {score*100:.1f}%")
    print(f"{'='*60}\n")
    
    return score

# ============================================================================
# MAIN
# ============================================================================

def main():
    """Main execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description="RAG Evaluation for Legal Questions")
    parser.add_argument("--setup", action="store_true", help="Build index from scratch")
    parser.add_argument("--evaluate", action="store_true", help="Run evaluation")
    parser.add_argument("--score", action="store_true", help="Calculate and show score")
    parser.add_argument("--reset", action="store_true", help="Start evaluation from question 1 (overwrite existing results)")
    args = parser.parse_args()
    
    # Default to running evaluation if no args
    if not any([args.setup, args.evaluate, args.score]):
        args.evaluate = True
    
    setup_nltk()
    
    # ========== SETUP PHASE ==========
    if args.setup:
        print("\n" + "="*60)
        print("SETUP: Building FAISS Index")
        print("="*60)
        
        df = load_data(CONFIG["data_file"])
        chunks = build_chunks(df, CONFIG["text_column"], CONFIG["chunk_size"], CONFIG["chunk_overlap"])
        index, embeddings, model = build_embeddings_and_index(chunks, CONFIG["embedding_model"])
        save_index_and_metadata(index, chunks, CONFIG["faiss_index_file"], CONFIG["metadata_file"])
        print("✓ Setup complete!")
    
    # ========== EVALUATION PHASE ==========
    if args.evaluate:
        print("\n" + "="*60)
        print("EVALUATION: Running RAG vs Non-RAG Comparison")
        print("="*60)
        
        # Load index and metadata
        index, metadata = load_index_and_metadata(CONFIG["faiss_index_file"], CONFIG["metadata_file"])
        
        # Load embedding model
        print("Loading embedding model...")
        embedder = SentenceTransformer(CONFIG["embedding_model"])
        
        # Setup APIs
        groq_client = setup_apis()
        
        # Load questions
        print("Loading questions...")
        with open("questions.json", "r") as f:
            questions_data = json.load(f)
        questions_list = questions_data["queries"]
        
        # Run evaluation
        run_evaluation(questions_list, groq_client, embedder, index, metadata, CONFIG["results_file"], reset=args.reset)
    
    # ========== SCORE PHASE ==========
    if args.score or args.evaluate:
        calculate_score(CONFIG["results_file"])

if __name__ == "__main__":
    main()
