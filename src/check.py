import pymupdf

doc = pymupdf.open("data/raw/os_concepts_10th.pdf")

# 1. Which pages are empty?
empty = [i + 1 for i, p in enumerate(doc) if not p.get_text().strip()]
print("Empty pages:", empty)

# 2. PDF page vs printed page number, sampled every 50 pages
print("\nPDF page -> printed page (difference)")
for i in range(0, len(doc), 50):
    lines = [l.strip() for l in doc[i].get_text().splitlines()[:5]]
    nums = [int(l) for l in lines if l.isdigit() and int(l) < 1500]
    printed = nums[0] if nums else None
    diff = (i + 1 - printed) if printed else None
    print(i + 1, "->", printed, "| difference:", diff)

# 3. Table of contents (the book's built-in outline)
toc = doc.get_toc()
print("\nTOC entries:", len(toc))
for entry in toc[:15]:
    print(entry)