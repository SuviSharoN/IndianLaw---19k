import pandas as pd
import numpy as np
import faiss
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
import torch

# Example: CSV with 'text' column
df = pd.read_json("./legal_data_warehoused_deduplicated.json")

# If your text column has a different name, change here:
TEXT_COLUMN = "content"

documents = df[TEXT_COLUMN].dropna().tolist()
len(documents)

import nltk
nltk.download('punkt')

def build_chunks(df, text_column="content", chunk_size=1200, overlap=200):
    """
    Splits dataframe text into overlapping chunks.

    chunk_size: number of characters per chunk
    overlap: characters preserved from previous chunk
    """

    chunks = []

    for text in df[text_column].fillna(""):
        text = str(text).strip()
        if not text:
            continue

        # Split into sentences
        sentences = nltk.sent_tokenize(text)

        current_chunk = ""

        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= chunk_size:
                current_chunk += " " + sentence
            else:
                chunks.append(current_chunk.strip())

                # apply overlap
                if overlap > 0:
                    current_chunk = current_chunk[-overlap:] + " " + sentence
                else:
                    current_chunk = sentence

        if current_chunk:
            chunks.append(current_chunk.strip())

    return chunks

import nltk
nltk.download('punkt_tab')

chunks = build_chunks(df)
print("Chunks:", len(chunks))

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)

embeddings = model.encode(chunks, batch_size=16, show_progress_bar=True)
embeddings = embeddings.astype("float32")

dim = embeddings.shape[1]
index = faiss.IndexFlatL2(dim)
index.add(embeddings)

print("Index size:", index.ntotal)
faiss.write_index(index, "faiss_index.index")

import pickle
with open("metadata.pkl", "wb") as f:
    pickle.dump(chunks, f)

import faiss
from google.colab import files

# save index
faiss.write_index(index, "faiss_index.idx")
print("Saved index file")

# download to your local system
files.download("faiss_index.idx")

def rag_query(query, k=5):
    q_emb = model.encode([query], convert_to_numpy=True).astype("float32")
    distances, indices = index.search(q_emb, k)

    results = []
    for i in range(k):
        idx = indices[0][i]
        results.append((chunks[idx], float(distances[0][i])))

    return results

query = "What is the legal definition of theft under IPC"
results = rag_query(query, k=5)

for i, (text, score) in enumerate(results):
    print(f"\n----- Result {i+1} (Score: {score}) -----\n{text[:1200]}")

query = "What is the punishment for kidnapping"
results = rag_query(query, k=5)

for i, (text, score) in enumerate(results):
    print(f"\n----- Result {i+1} (Score: {score}) -----\n{text[:1200]}")

query = "What is the penalty for drunken driving"
results = rag_query(query, k=5)

for i, (text, score) in enumerate(results):
    print(f"\n----- Result {i+1} (Score: {score}) -----\n{text[:1200]}")

query = "When can a license be suspended"
results = rag_query(query, k=5)

for i, (text, score) in enumerate(results):
    print(f"\n----- Result {i+1} (Score: {score}) -----\n{text[:1200]}")
import uuid

MAX_CHARS = 1800

def chunk_text(text, max_chars=MAX_CHARS):
    if not text or not isinstance(text, str):
        return []
    paras = text.split("\n\n")
    chunks, current = [], ""

    for p in paras:
        if len(current) + len(p) < max_chars:
            current += "\n\n" + p
        else:
            chunks.append(current.strip())
            current = p
    if current.strip():
        chunks.append(current.strip())
    return chunks

import pickle
chunks = build_chunks(df)
print("Chunks:", len(chunks))

with open("metadata.pkl", "wb") as f:
    pickle.dump(chunks, f)

print("metadata.pkl recreated successfully!")

import google.generativeai as genai
genai.configure(api_key="AIzaSyCa9TCS9PAmEMtl7KLdmgmwaCWvlhrjwQk")

model = genai.GenerativeModel("gemini-2.5-flash")

response = model.generate_content(
    "Explain Supreme Court's stance on fundamental rights"
)

print(response.text)

for m in genai.list_models():
    print(m.name)

from sentence_transformers import SentenceTransformer
embedder = SentenceTransformer("all-MiniLM-L6-v2")

index = faiss.read_index("/content/faiss_index.index")

with open("/content/metadata.pkl","rb") as f:
    metadata = pickle.load(f)

def retrieve_chunks(query, k=5):
    emb = embedder.encode([query], normalize_embeddings=True)
    scores, ids = index.search(np.array(emb).astype("float32"), k)

    results = []
    for idx in ids[0]:
        results.append(metadata[idx])
    return results

def build_context(chunks):
    ctx = ""
    for i, c in enumerate(chunks):
        ctx += f"""
[CHUNK {i+1}]
{c}
"""
    return ctx.strip()

def call_gemini(prompt, model="models/gemini-2.5-flash"):
    m = genai.GenerativeModel(model)
    res = m.generate_content(prompt)
    return res.text

def get_rag_answer(question):
    chunks = retrieve_chunks(question, k=5)
    context = build_context(chunks)

    prompt = f"""
Answer the legal question using ONLY the provided text excerpts.
Do not hallucinate. Cite sources.

Question:
{question}

Excerpts:
{context}

Structured Response:

Answer:
<CLEAR ANSWER HERE>

Reasoning:
<WHY THIS ANSWER>

Citations:
<Source + Heading>
"""
    return call_gemini(prompt)

def get_non_rag_answer(question):
    prompt = f"""
You are a legal expert in Indian Law.

Answer this question strictly based on your knowledge.
Be precise. No storytelling.

Question:
{question}

Answer with:
Answer:
Reasoning:
"""
    return call_gemini(prompt)

def judge_llm(question, rag_answer, non_rag_answer):

    judge_prompt = f"""
You are an expert legal evaluator.

You are given:
Question
RAG Answer (retrieval based)
Non-RAG Answer (model only)

Judge which answer is better in terms of:
1️⃣ Legal accuracy
2️⃣ Relevance to question
3️⃣ Supporting reasoning
4️⃣ Absence of hallucinations

Return ONLY:
1 → if RAG answer is better
0 → if Non-RAG is better or equal

Question:
{question}

RAG Answer:
{rag_answer}

Non-RAG Answer:
{non_rag_answer}

Output STRICTLY:
0 or 1 only.
"""
    result = call_gemini(judge_prompt, model="models/gemini-2.5-flash")
    return "1" if "1" in result else "0"

index.d

results = []

for q in questions:
    print("Processing:", q)

    rag = get_rag_answer(q)
    pure = get_non_rag_answer(q)
    verdict = judge_llm(q, rag, pure)

    results.append({
        "question": q,
        "rag_answer": rag,
        "non_rag_answer": pure,
        "rag_better": int(verdict)
    })

result_df = pd.DataFrame(results)
result_df.to_csv("rag_evaluation_results.csv", index=False)
result_df.head()

score = result_df["rag_better"].mean()
print("RAG Win Rate:", score)

print("Index total:", index.ntotal)

print("Metadata size:", len(metadata))