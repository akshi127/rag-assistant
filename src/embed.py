import argparse
import json
from pathlib import Path

import numpy as np
import sentence_transformers  # pyright: ignore[reportMissingImports]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", default="data/processed/chunks_350_60.jsonl")
    ap.add_argument("--model", default="BAAI/bge-small-en-v1.5")
    args = ap.parse_args()

    chunks_path = Path(args.chunks)
    chunks = [json.loads(line) for line in open(chunks_path, encoding="utf-8")]
    texts = [c["text"] for c in chunks]

    model = sentence_transformers.SentenceTransformer(args.model)
    model.max_seq_length = 512

    # how many chunks are longer than the model can read?
    ids = model.tokenizer(texts, add_special_tokens=True)["input_ids"]
    lengths = [len(x) for x in ids]
    print(f"Token length: avg {sum(lengths) // len(lengths)}, max {max(lengths)}, "
          f"chunks over 512: {sum(n > 512 for n in lengths)}")

    emb = model.encode(texts, batch_size=32, normalize_embeddings=True,
                       show_progress_bar=True)

    out_dir = Path("data/index")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{chunks_path.stem}__{args.model.split('/')[-1]}.npy"
    np.save(out_file, emb)
    print(f"Saved {emb.shape} -> {out_file}")


if __name__ == "__main__":
    main()