import argparse
import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

# bge models work best when the *question* gets this prefix (passages get none)
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class DenseRetriever:
    def __init__(self, chunks_path="data/processed/chunks_350_60.jsonl",
                 model_name="BAAI/bge-small-en-v1.5"):
        self.chunks = [json.loads(l) for l in open(chunks_path, encoding="utf-8")]
        emb_file = (Path("data/index")
                    / f"{Path(chunks_path).stem}__{model_name.split('/')[-1]}.npy")
        self.emb = np.load(emb_file)
        self.model = SentenceTransformer(model_name)
        self.model.max_seq_length = 512

    def search(self, query, k=5):
        q = self.model.encode(QUERY_PREFIX + query, normalize_embeddings=True)
        scores = self.emb @ q                      # cosine similarity with every chunk
        top = np.argsort(-scores)[:k]
        return [{"rank": r + 1, "score": float(scores[i]), **self.chunks[i]}
                for r, i in enumerate(top)]


def show(results):
    for r in results:
        print(f"\n#{r['rank']}  score {r['score']:.3f}  {r['chunk_id']}  "
              f"pages {r['page_start']}-{r['page_end']}")
        print("   sections:", r["sections"])
        print("   ", r["text"][:220].replace("\n", " "), "...")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="*", help="question (leave empty for interactive mode)")
    ap.add_argument("-k", type=int, default=5)
    args = ap.parse_args()

    retriever = DenseRetriever()
    if args.query:
        show(retriever.search(" ".join(args.query), args.k))
    else:
        while True:
            q = input("\nQuestion (blank to quit): ").strip()
            if not q:
                break
            show(retriever.search(q, args.k))