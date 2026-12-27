import json
import sys

num = sys.argv[1]
pages = [json.loads(l) for l in open("data/processed/pages_clean.jsonl", encoding="utf-8")]
hits = [p for p in pages if any(s.startswith(num + " ") for s in p["sections_on_page"])]
if not hits:
    print("Section not found")
for p in hits:
    print(f"\n=== PDF page {p['page']} ===\n{p['text']}")