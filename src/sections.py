import json
import re
from collections import OrderedDict

pages = [json.loads(l) for l in open("data/processed/pages_clean.jsonl", encoding="utf-8")]
by_chapter = OrderedDict()
for p in pages:
    m = re.match(r"Chapter (\d+)", p["chapter"])
    if not m:
        continue
    for s in p["sections_on_page"]:
        if s.startswith(m.group(1) + "."):
            titles = by_chapter.setdefault(p["chapter"], [])
            if s not in titles:
                titles.append(s)

with open("data/eval/sections.txt", "w", encoding="utf-8") as f:
    for chapter, titles in by_chapter.items():
        f.write(f"\n{chapter}\n")
        for t in titles:
            f.write(f"  {t}\n")
print("Wrote data/eval/sections.txt:", sum(len(t) for t in by_chapter.values()), "sections")