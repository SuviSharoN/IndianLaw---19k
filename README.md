# RAG Evaluation Script

A Python script to evaluate RAG (Retrieval-Augmented Generation) vs non-RAG answers for Indian legal questions.

## Setup

### 1. Install Dependencies
```bash
pip install pandas numpy faiss-cpu sentence-transformers torch nltk google-generativeai groq
```

### 2. Configure API Keys

Set your Groq API key as an environment variable:
```bash
# Windows
set GROQ_API_KEY=your_groq_api_key_here

# Linux/Mac
export GROQ_API_KEY=your_groq_api_key_here
```

Get a free Groq API key from: https://console.groq.com

The Gemini API key is already configured in the script.

### 3. Prepare Data

Ensure you have:
- `legal_data_warehoused_deduplicated.json` - Your legal documents
- `questions.json` - Your questions to evaluate (included)

## Usage

### First Time: Build Index
```bash
python rag_evaluation.py --setup
```

This creates:
- `faiss_index.index` - Vector search index
- `metadata.pkl` - Cached chunks

### Run Evaluation
```bash
python rag_evaluation.py --evaluate
```

This will:
1. Loop through all questions
2. Get RAG answer (with database context)
3. Get non-RAG answer (LLM only)
4. Judge which is better
5. Save results to `rag_evaluation_results.csv` (incrementally)

You can interrupt and resume anytime - it picks up where it left off.

### View Final Score
```bash
python rag_evaluation.py --score
```

Shows:
- Total questions processed
- RAG wins
- Non-RAG wins
- **RAG Win Rate %**

## What It Does

| Step | RAG | Non-RAG |
|------|-----|---------|
| Search | Searches database for relevant legal docs | N/A |
| Answer | Answers using only doc excerpts | Answers from LLM knowledge |
| Judge | Gemini evaluates which is better | - |

**Result:** If RAG win rate > 70%, your legal database is valuable.

## Output

`rag_evaluation_results.csv` contains:
- `question` - The question asked
- `rag_answer` - Answer with database
- `non_rag_answer` - Answer without database
- `rag_better` - 1 if RAG won, 0 if non-RAG won

## Example Run

```
[1/300] Processing question...
Question: Identify the specific date of cause of action...
  Getting RAG answer...
  Getting non-RAG answer...
  Judging answers...
  ✓ Saved result 1

[2/300] Processing question...
...

============================================================
RAG EVALUATION RESULTS
============================================================
Total questions: 300
RAG wins: 240
Non-RAG wins: 60
RAG Win Rate: 80.0%
============================================================
```

## Tips

1. **Faster Processing:** You can reduce questions in `questions.json` to test first
2. **Save Progress:** Results are saved after each question, so interruptions are safe
3. **Costs:** Groq is free, but Gemini has limits (~200 calls/day). Consider using Groq for judging too if needed
4. **Debugging:** Check `rag_evaluation_results.csv` to see actual answers and scores

## Troubleshooting

**Error: GROQ_API_KEY not found**
- Set environment variable with your API key

**Error: "questions.json not found"**
- Create `questions.json` with your questions

**Error: "faiss_index.index not found"**
- Run with `--setup` first to build the index

**Rate limited:**
- Wait a bit and resume with `--evaluate`
- Consider adding delays between API calls

## Files Created

- `rag_evaluation.py` - Main script
- `questions.json` - Questions to evaluate
- `faiss_index.index` - Vector index (created by --setup)
- `metadata.pkl` - Cached chunks (created by --setup)
- `rag_evaluation_results.csv` - Results (created during --evaluate)
