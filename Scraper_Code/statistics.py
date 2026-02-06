import json
import pandas as pd
from tqdm import tqdm
from pathlib import Path

# ---------------------------
# CONFIG
# ---------------------------
DATASET_PATH = r"legal_data_warehoused_deduplicated.json"   # <-- CHANGE THIS
SAVE_CSV = "tokenizer_stats.csv"

# ---------------------------
# TOKENIZER LOADER
# ---------------------------
def load_tokenizer(name: str):
    if name == "gpt":
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return lambda txt: len(enc.encode(txt))

    elif name == "llama":
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained("meta-llama/Llama-3.1-8B", use_fast=True)
        return lambda txt: len(tok.encode(txt))

    elif name == "qwen":
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-7B", use_fast=True)
        return lambda txt: len(tok.encode(txt))

    elif name == "mistral":
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained("mistralai/Mistral-7B-Instruct-v0.3", use_fast=True)
        return lambda txt: len(tok.encode(txt))

    elif name == "smalllm":
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained("TinyLlama/TinyLlama-1.1B-Chat-v1.0", use_fast=True)
        return lambda txt: len(tok.encode(txt))

    else:
        raise ValueError(f"Unknown tokenizer '{name}'")


# ---------------------------
# STREAM JSON SAFELY
# ---------------------------
def stream_json_array(path: str):
    """Loads a huge JSON array without blowing RAM."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        for item in data:
            yield item


# ---------------------------
# MAIN SCRIPT
# ---------------------------
def compute_stats(values):
    s = pd.Series(values)
    return {
        "total_tokens": int(s.sum()),
        "mean": float(s.mean()),
        "median": float(s.median()),
        "min": int(s.min()),
        "max": int(s.max()),
        "p25": float(s.quantile(0.25)),
        "p75": float(s.quantile(0.75)),
        "p90": float(s.quantile(0.90)),
        "p95": float(s.quantile(0.95)),
        "p99": float(s.quantile(0.99)),
    }


def main():
    if not Path(DATASET_PATH).exists():
        print("❌ ERROR: Dataset path not found:", DATASET_PATH)
        return

    tokenizers = ["gpt", "llama", "qwen", "mistral", "smalllm"]
    results = {}

    print(f"📁 Loading dataset: {DATASET_PATH}")
    total_docs = sum(1 for _ in stream_json_array(DATASET_PATH))
    print(f"➡ Total documents: {total_docs}\n")

    for name in tokenizers:
        print(f"\n🔍 Running tokenizer: {name}")
        tokenize = load_tokenizer(name)

        counts = []
        for doc in tqdm(stream_json_array(DATASET_PATH), total=total_docs):
            txt = doc.get("content", "") or ""
            counts.append(tokenize(txt))

        stats = compute_stats(counts)
        results[name] = stats

        print(f"\n✔ {name} stats:")
        for k, v in stats.items():
            print(f"  {k}: {v}")

    # Save results
    df = pd.DataFrame(results).T
    df.to_csv(SAVE_CSV)
    print(f"\n💾 Saved tokenizer stats to: {SAVE_CSV}")
    print("\n🎉 DONE — Multi-tokenizer EDA complete!")


if __name__ == "__main__":
    main()
