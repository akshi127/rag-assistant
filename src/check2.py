import pymupdf
import hashlib
import re

doc = pymupdf.open("data/raw/os_concepts_10th.pdf")
toc = doc.get_toc()

# 1. Does each section heading actually appear on the page the TOC says?
sections = [(lvl, title, page) for lvl, title, page in toc if lvl == 3]
ok, bad = 0, []
for lvl, title, page in sections:
    text = doc[page - 1].get_text()
    # compare on the section number, e.g. "5.6" from "5.6 Real-Time CPU Scheduling"
    number = title.split()[0]
    if re.search(r"(^|\n)" + re.escape(number) + r"(\s|\n)", text):
        ok += 1
    else:
        bad.append((title, page))
print(f"Section headings found on their TOC page: {ok} of {len(sections)}")
print("First few mismatches:", bad[:8])

# 2. Are any pages duplicated?
seen, dups = {}, []
for i, page in enumerate(doc, start=1):
    t = page.get_text().strip()
    if len(t) < 200:
        continue
    h = hashlib.md5(t.encode()).hexdigest()
    if h in seen:
        dups.append((seen[h], i))
    else:
        seen[h] = i
print("\nDuplicate page pairs:", len(dups), dups[:10])

# 3. Do the empty pages contain images (full-page figures)?
empty = [1, 2, 4, 8, 22, 30, 142, 215, 331, 454, 500, 570, 572, 658,
         752, 754, 837, 912, 914, 1041, 1124, 1194]
print("\nEmpty pages that contain images:",
      [p for p in empty if doc[p - 1].get_images()])