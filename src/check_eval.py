import csv
import difflib
import json
import re
from collections import Counter
from pathlib import Path

PAGES = Path("data/processed/pages_clean.jsonl")
QFILE = Path("data/eval/questions.csv")
TYPES = {"factual", "example", "figure", "multi", "cross", "unanswerable"}


def valid_sections():
    valid = set()
    for line in open(PAGES, encoding="utf-8"):
        p = json.loads(line)
        m = re.match(r"Chapter (\d+)", p["chapter"])
        if m:
            valid.update(s for s in p["sections_on_page"]
                         if s.startswith(m.group(1) + "."))
    return valid


valid = valid_sections()
rows = list(csv.DictReader(open(QFILE, encoding="utf-8-sig")))
problems, types, chapters, ids = [], Counter(), Counter(), set()

for r in rows:
    qid = r["id"].strip()
    answerable = r["answerable"].strip().lower() in ("yes", "y", "true", "1")
    golds = [g.strip() for g in r["gold_sections"].split("|") if g.strip()]
    qtype = r["type"].strip().lower()

    if qid in ids:
        problems.append(f"{qid}: duplicate id")
    ids.add(qid)
    if not r["question"].strip():
        problems.append(f"{qid}: empty question")
    if qtype not in TYPES:
        problems.append(f"{qid}: type '{qtype}' not in {sorted(TYPES)}")
    if answerable and not golds:
        problems.append(f"{qid}: answerable but no gold section")
    if answerable and not r["reference_answer"].strip():
        problems.append(f"{qid}: answerable but no reference answer")
    if not answerable and golds:
        problems.append(f"{qid}: marked unanswerable but has a gold section")
    for g in golds:
        if g in valid:
            chapters[int(g.split(".")[0])] += 1
        else:
            hint = difflib.get_close_matches(g, valid, n=1)
            problems.append(f"{qid}: unknown section '{g}'"
                            + (f" (did you mean '{hint[0]}'?)" if hint else ""))
    types[qtype] += 1

print(f"Questions: {len(rows)}")
print("By type:", dict(types))
print("Chapters with no question yet:",
      [c for c in range(1, 22) if chapters[c] == 0])
print("Questions per chapter:", dict(sorted(chapters.items())))
print(f"\nProblems: {len(problems)}")
for p in problems:
    print("  -", p)