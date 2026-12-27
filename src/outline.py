import pymupdf

doc = pymupdf.open("data/raw/os_concepts_10th.pdf")
for lvl, title, page in doc.get_toc():
    if lvl <= 2:
        print(lvl, "|", title, "| PDF page", page)