import argparse
from google import genai
from google.genai import types

from retrieve import DenseRetriever
from dotenv import load_dotenv
load_dotenv()
MODEL = "gemini-helium"

SYSTEM = """You answer questions about the textbook "Operating System Concepts" \
using ONLY the numbered excerpts provided.
- Write a clear, self-contained answer in your own words, as a short explanation.
- Cite the excerpts you used like [1] or [2][3] after the relevant sentences.
- If the excerpts do not contain the answer, reply exactly: \
"I couldn't find this in the textbook excerpts." Do not use outside knowledge.
- Ignore excerpts that are not relevant."""


def build_context(results):
    parts = []
    for r in results:
        pages = (f"p. {r['page_start']}" if r["page_start"] == r["page_end"]
                 else f"pp. {r['page_start']}-{r['page_end']}")
        parts.append(f"[{r['rank']}] ({', '.join(r['sections'])}; {pages})\n{r['text']}")
    return "\n\n".join(parts)


def answer(question, retriever, client, k=5):
    results = retriever.search(question, k)
    user_msg = f"Excerpts:\n\n{build_context(results)}\n\nQuestion: {question}"
    resp = client.models.generate_content(
        model=MODEL,
        contents=user_msg,
        config=types.GenerateContentConfig(system_instruction=SYSTEM),
    )
    return resp.text, results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="*")
    ap.add_argument("-k", type=int, default=5)
    args = ap.parse_args()

    retriever = DenseRetriever()
    client = genai.Client()

    def run(q):
        text, results = answer(q, retriever, client, args.k)
        print("\n" + text + "\n\nSources:")
        for r in results:
            print(f"  [{r['rank']}] {', '.join(r['sections'])} "
                  f"(pp. {r['page_start']}-{r['page_end']}, score {r['score']:.2f})")

    if args.query:
        run(" ".join(args.query))
    else:
        while True:
            q = input("\nQuestion (blank to quit): ").strip()
            if not q:
                break
            run(q)