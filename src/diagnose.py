import csv
import sys

from retrieve import DenseRetriever

qid = sys.argv[1]
rows = {r["id"]: r for r in csv.DictReader(
    open("data/eval/questions.csv", encoding="utf-8-sig"))}
row = rows[qid]
golds = {g.strip() for g in row["gold_sections"].split("|") if g.strip()}

retriever = DenseRetriever()
results = retriever.search(row["question"], k=len(retriever.chunks))  # rank every chunk

print("Q:", row["question"])
print("Gold:", sorted(golds), "| type:", row["type"])
print("\nTop 5 results:")
for r in results[:5]:
    print(f"  #{r['rank']:<4} {r['score']:.3f}  {r['chunk_id']}  {r['sections']}")
    print("        ", r["text"][:160])

print("\nBest-ranked chunks that carry a gold section:")
for r in [r for r in results if set(r["sections"]) & golds][:3]:
    print(f"  #{r['rank']:<4} {r['score']:.3f}  {r['chunk_id']}  {r['sections']}")
    print("        ", r["text"][:300])