import argparse
import bisect
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

PAGES_FILE = Path("data/processed/pages_clean.jsonl")
SENT_BREAK = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9"“(])')


def sentence_spans(text):
    """Character spans (start, end) of each sentence."""
    spans, start = [], 0
    for m in SENT_BREAK.finditer(text):
        spans.append((start, m.start()))
        start = m.end()
    spans.append((start, len(text)))
    return spans


def pack_sentences(word_counts, size, overlap):
    """Group sentence indexes into overlapping chunks of about `size` words."""
    n, i, groups = len(word_counts), 0, []
    while i < n:
        j, total = i, 0
        while j < n and (j == i or total + word_counts[j] <= size):
            total += word_counts[j]
            j += 1
        groups.append((i, j))
        if j >= n:
            break
        k, back = j, 0                  # step back to create the overlap
        while k - 1 > i and back < overlap:
            k -= 1
            back += word_counts[k]
        i = k
    return groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=350, help="target words per chunk")
    ap.add_argument("--overlap", type=int, default=60, help="overlap in words")
    args = ap.parse_args()
    out_file = Path(f"data/processed/chunks_{args.size}_{args.overlap}.jsonl")

    pages = [json.loads(line) for line in open(PAGES_FILE, encoding="utf-8")]
    by_chapter = defaultdict(list)
    for p in pages:
        by_chapter[p["chapter"]].append(p)

    chunks = []
    for chapter, chapter_pages in by_chapter.items():
        chapter_pages.sort(key=lambda p: p["page"])

        # join the chapter's pages into one string, remembering where each page starts
        text, page_starts = "", []
        for p in chapter_pages:
            page_starts.append(len(text))
            text += p["text"] + " "

        spans = sentence_spans(text)
        counts = [len(text[a:b].split()) for a, b in spans]
        m = re.match(r"Chapter (\d+)", chapter)
        chapter_no = m.group(1).zfill(2) if m else "xx"

        for idx, (i, j) in enumerate(pack_sentences(counts, args.size, args.overlap)):
            start, end = spans[i][0], spans[j - 1][1]
            first = bisect.bisect_right(page_starts, start) - 1
            last = bisect.bisect_right(page_starts, max(start, end - 1)) - 1
            covered = chapter_pages[first:last + 1]
            sections = list(dict.fromkeys(
                s for p in covered for s in p["sections_on_page"]
                if chapter_no == "xx" or s.startswith(str(int(chapter_no)) + ".")))
            chunk_text = text[start:end].strip()
            chunks.append({
                "chunk_id": f"os-{chapter_no}-{idx:03d}",
                "chapter": chapter,
                "page_start": chapter_pages[first]["page"],
                "page_end": chapter_pages[last]["page"],
                "sections": sections,
                "n_words": len(chunk_text.split()),
                "text": chunk_text,
            })

    with open(out_file, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    words = [c["n_words"] for c in chunks]
    print(f"Chunks: {len(chunks)} -> {out_file}")
    print(f"Words per chunk: min {min(words)}, avg {sum(words) // len(words)}, max {max(words)}")
    print(f"Very short chunks (< {args.size // 4} words): "
          f"{sum(w < args.size // 4 for w in words)}")
    print("\nChunks per chapter:")
    for ch, n in Counter(c["chapter"] for c in chunks).items():
        print(f"  {n:4d}  {ch}")
    for c in (chunks[10], chunks[len(chunks) // 2]):
        print(f"\n--- {c['chunk_id']} | pages {c['page_start']}-{c['page_end']} ---")
        print("sections:", c["sections"])
        print(c["text"][:500])


if __name__ == "__main__":
    main()