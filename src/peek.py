import json

pages = [json.loads(line) for line in open("data/processed/pages.jsonl", encoding="utf-8")]
for p in [50, 300, 700]:
    print("--- PAGE", p, "---")
    print(pages[p - 1]["text"][:800])