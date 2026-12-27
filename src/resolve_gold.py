import csv
import json
import re
from pathlib import Path

PAGES = Path("data/processed/pages_clean.jsonl")
SRC = Path("data/eval/questions_draft.csv")
DST = Path("data/eval/questions.csv")

titles = {}
for line in open(PAGES, encoding="utf-8"):
    p = json.loads(line)
    m = re.match(r"Chapter (\d+)", p["chapter"])
    if not m:
        continue
    for s in p["sections_on_page"]:
        if s.startswith(m.group(1) + "."):
            titles.setdefault(s.split()[0], s)      # "5.3" -> "5.3 Scheduling Algorithms"

rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
unknown = []
for r in rows:
    nums = [n.strip() for n in r.pop("gold_numbers").split("|") if n.strip()]
    for n in nums:
        if n not in titles:
            unknown.append((r["id"], n))
    r["gold_sections"] = "|".join(titles[n] for n in nums if n in titles)

fields = ["id", "question", "reference_answer", "gold_sections", "type", "answerable"]
with open(DST, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows({k: r[k] for k in fields} for r in rows)

print(f"Wrote {len(rows)} questions -> {DST}")
print("Section numbers not found in your book (fix these):", unknown)