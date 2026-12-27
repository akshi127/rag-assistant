import argparse
import csv
from collections import defaultdict

from retrieve import DenseRetriever

ap = argparse.ArgumentParser()
ap.add_argument("--chunks", default="data/processed/chunks_350_60.jsonl")
ap.add_argument("--k", type=int, default=10)
args = ap.parse_args()

rows = list(csv.DictReader(open("data/eval/questions.csv", encoding="utf-8-sig")))
retriever = DenseRetriever(chunks_path=args.chunks)


def first_rank(results, golds, need_all):
    """Rank at which the gold section(s) are first covered, or None."""
    covered = set()
    for r in results:
        covered |= set(r["sections"]) & golds
        if (covered == golds) if need_all else bool(covered):
            return r["rank"]
    return None


per_type = defaultdict(list)
details, top_scores = [], {"answerable": [], "unanswerable": []}

for row in rows:
    results = retriever.search(row["question"], k=args.k)
    if row["answerable"].strip().lower() not in ("yes", "y", "true", "1"):
        top_scores["unanswerable"].append(results[0]["score"])
        continue
    golds = {g.strip() for g in row["gold_sections"].split("|") if g.strip()}
    need_all = row["type"] in ("multi", "cross")
    rank = first_rank(results, golds, need_all)
    top_scores["answerable"].append(results[0]["score"])
    per_type[row["type"]].append(rank)
    per_type["ALL"].append(rank)
    details.append((row["id"], row["type"], rank, row["question"][:70],
                                        (results[0]["sections"] or ["(chapter intro)"])[0]))


def summarize(ranks):
    n = len(ranks)
    hit = lambda k: sum(r is not None and r <= k for r in ranks) / n
    mrr = sum(1 / r for r in ranks if r) / n
    return n, hit(1), hit(5), hit(args.k), mrr


print(f"\n{'type':<10} {'n':>3} {'Hit@1':>7} {'Hit@5':>7} {'Hit@'+str(args.k):>7} {'MRR':>7}")
for t in ["ALL"] + sorted(k for k in per_type if k != "ALL"):
    n, h1, h5, hk, mrr = summarize(per_type[t])
    print(f"{t:<10} {n:>3} {h1:>7.2f} {h5:>7.2f} {hk:>7.2f} {mrr:>7.2f}")

for name, scores in top_scores.items():
    if scores:
        print(f"Average top-1 score, {name}: {sum(scores) / len(scores):.3f}")

print("\nMisses (gold not in top-5):")
for qid, qtype, rank, q, top in details:
    if rank is None or rank > 5:
        print(f"  {qid} [{qtype}] rank={rank}  {q}...  | top result: {top}")

with open("data/eval/results_dense.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "type", "gold_rank", "question"])
    for qid, qtype, rank, q, top in details:
        w.writerow([qid, qtype, rank, q])