import json
import re
from pathlib import Path
import pymupdf

PDF_PATH = Path("data/raw/os_concepts_10th.pdf")
OUT_FILE = Path("data/processed/pages_clean.jsonl")
DOC_ID = "os_concepts_10th"
DEBUG_PAGES = {50, 300, 700}

# end-of-chapter sections with questions or reading lists, not explanations
EXCLUDED_PREFIXES = ("practice exercises", "exercises", "further reading",
                     "bibliography", "programming problems", "programming projects")


def is_excluded(title):
    return title.lower().startswith(EXCLUDED_PREFIXES)


def find_cut(lines):  # NEW
    """Index of the first line that is an excluded heading, or None."""
    for i, l in enumerate(lines):
        if len(l) < 40 and l.lower().startswith(EXCLUDED_PREFIXES):
            return i
    return None


def split_title(title):
    """'5.6 Real-Time CPU Scheduling' -> ('5.6', 'Real-Time CPU Scheduling')"""
    m = re.match(r"^(\d+(?:\.\d+)*)\s+(.*)$", title)
    return (m.group(1), m.group(2)) if m else (None, title)


def strip_header(lines, chapter, section):
    """Remove running-header lines from the first few lines of a page."""
    header_texts = set()
    header_texts.add(re.sub(r"^Chapter \d+\s*", "", chapter))
    num, name = split_title(section)
    header_texts.add(name)
    if num:
        header_texts.add(num)

    kept, removed = [], []
    for i, line in enumerate(lines):
        is_header = i < 4 and (
            re.fullmatch(r"\d{1,4}", line)         # printed page number
            or re.fullmatch(r"Chapter \d+", line)  # "Chapter 1"
            or line in header_texts                # chapter/section title
        )
        (removed if is_header else kept).append(line)
    return kept, removed


def clean_body(lines):
    # drop stray figure fragments: lone small numbers and labels like P1, P2
    lines = [l for l in lines if not re.fullmatch(r"(P\d+|\d{1,3})", l)]
    text = " ".join(lines)
    text = re.sub(r"(?<=[a-z])- (?=[a-z])", "", text)  # fix "communica- tion"
    return re.sub(r"\s+", " ", text).strip()


def main():
    doc = pymupdf.open(PDF_PATH)
    toc = [(lvl, title, page) for lvl, title, page in doc.get_toc() if lvl <= 3]

    # page range of the real chapters, taken from the outline
    first_page = min(p for l, t, p in toc if l == 2 and t.startswith("Chapter "))
    last_page = min(p for l, t, p in toc if l == 2 and t.startswith("Appendix")) - 1
    part_pages = {p for l, t, p in toc if l == 1 and t.startswith("PART")}
    print(f"Keeping PDF pages {first_page} to {last_page}\n")

    entries_by_page = {}
    for lvl, title, page in toc:
        entries_by_page.setdefault(page, []).append((lvl, title))

    chapter = section = "Front matter"
    kept = skipped_range = skipped_excluded = skipped_short = 0
    total_chars = 0
    trimmed, cut_not_found = 0, []  # NEW
    kept_unnumbered = set()

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for page_num in range(1, len(doc) + 1):
            chapter_before, section_before = chapter, section
            started = []
            for lvl, title in entries_by_page.get(page_num, []):
                if lvl <= 2:
                    chapter = section = title
                else:
                    section = title
                started.append(title)
            all_sections = list(dict.fromkeys([section_before] + started))
            sections_on_page = [s for s in all_sections if not is_excluded(s)]  # NEW

            # filter 1: outside the chapters, or a part-divider page
            if page_num < first_page or page_num > last_page or page_num in part_pages:
                skipped_range += 1
                continue

            # filter 2: page contains only exercises / reading lists
            if not sections_on_page:  # NEW
                skipped_excluded += 1
                continue

            raw = doc[page_num - 1].get_text()
            lines = [l.strip() for l in raw.splitlines() if l.strip()]
            lines, removed = strip_header(lines, chapter_before, section_before)

            # NEW: if an excluded section starts on this page, cut the text there
            if any(is_excluded(t) for t in started):
                cut = find_cut(lines)
                if cut is None:
                    cut_not_found.append(page_num)
                else:
                    lines = lines[:cut]
                    trimmed += 1

            text = clean_body(lines)

            if len(text) < 30:
                skipped_short += 1
                continue

            label = sections_on_page[-1]  # NEW: last real section on the page
            record = {
                "doc_id": DOC_ID,
                "page": page_num,
                "chapter": chapter_before if chapter_before == chapter else chapter,
                "section": label,
                "sections_on_page": sections_on_page,
                "text": text,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            kept += 1
            total_chars += len(text)

            if not re.match(r"\d", label) and not label.startswith("Chapter"):
                kept_unnumbered.add(label)

            if page_num in DEBUG_PAGES:
                print(f"--- PAGE {page_num} ---")
                print("chapter:", record["chapter"])
                print("section:", label)
                print("removed header lines:", removed)
                print("text:", text[:300], "\n")

    print(f"Pages written: {kept}")
    print(f"Skipped, outside chapters or part dividers: {skipped_range}")
    print(f"Skipped, exercises/reading sections: {skipped_excluded}")
    print(f"Skipped, blank/too short: {skipped_short}")
    print(f"Average characters per page: {total_chars // kept}")
    print(f"\nPages trimmed at an exercises heading: {trimmed}")
    print("Heading not found on these pages (inspect them):", cut_not_found)
    print("Kept sections without a number (check these):", sorted(kept_unnumbered))


if __name__ == "__main__":
    main()