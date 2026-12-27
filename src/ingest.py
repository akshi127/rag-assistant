import json
from pathlib import Path
import pymupdf as fitz

PDF_PATH = Path("data/raw/os_concepts_10th.pdf")
OUT_FILE = Path("data/processed/pages.jsonl")

def main():
    doc = fitz.open(PDF_PATH)
    print(f"Total pages: {len(doc)}")

    empty = 0
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text().strip()
            if not text:
                empty += 1
            record = {"page": page_num, "text": text}
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Empty pages: {empty}")

if __name__ == "__main__":
    main()