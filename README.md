# OS Textbook RAG Assistant

A retrieval-augmented question-answering service over *Operating System Concepts* (Silberschatz, Galvin, Gagne, 10th ed.). Ask a question in plain language and get a short answer grounded in the book, with citations to the sections and pages it came from.

Built end to end: PDF extraction, cleaning, chunking, local embeddings, retrieval, grounded answer generation, a hand-written evaluation set, a FastAPI service, and a Docker image.

## Example

Request:

```json
POST /ask
{"question": "why does thrashing happen", "k": 5}
```

Response (shortened):

```json
{
  "answer": "Thrashing happens when a process does not have enough frames to hold the pages it is actively using ... [5]. ... the scheduler keeps raising the degree of multiprogramming ... [1][2].",
  "sources": [
    {"rank": 1, "sections": ["10.5 Allocation of Frames", "10.6 Thrashing"], "pages": "531-532", "score": 0.758},
    {"rank": 2, "sections": ["10.6 Thrashing"], "pages": "532-534", "score": 0.712}
  ],
  "latency_ms": 7909
}
```

If the retrieved excerpts do not contain the answer, the assistant is instructed to say so instead of answering from general knowledge.

## How it works

```
PDF -> extract text per page -> remove headers, fix line breaks, drop exercises/appendices/index
    -> label every page with chapter + section (from the PDF outline)
    -> split into ~350-word chunks at sentence boundaries (60-word overlap)
    -> embed each chunk once (BAAI/bge-small-en-v1.5, 384 numbers per chunk)

question -> embed -> cosine similarity against all chunks -> top-k chunks
         -> prompt: "answer only from these numbered excerpts, cite them"
         -> LLM (Gemini) -> answer + sources
```

| Stage | Decision |
|---|---|
| Corpus | Chapters 1-21 (PDF pages 31-1042). Excluded: front matter, part dividers, end-of-chapter exercises and reading lists, appendices, index, glossary |
| Metadata | Chapter and section for every page, read from the PDF's built-in outline; page numbers always refer to the PDF page index |
| Chunking | 350 words, 60-word overlap, sentence boundaries, never crossing a chapter |
| Embeddings | `BAAI/bge-small-en-v1.5` (runs on CPU, 512-token limit fits the chunks); vectors normalized so cosine similarity is a dot product |
| Search | Exact search over 1,370 vectors (a single matrix multiplication, no vector database needed at this size) |
| Generation | Gemini API; prompt restricts the model to the retrieved excerpts and requires citations |
| Serving | FastAPI (`/ask`, `/health`), model and index loaded once at startup, input validation with Pydantic |
| Packaging | Docker image with CPU-only PyTorch; the API key is passed at runtime, never baked into the image |

## Evaluation

I wrote 50 questions covering all 21 chapters, each with a reference answer and the section of the book that contains the answer. Questions are paraphrased the way a student would ask them, not copied from section titles.

| Type | Count |
|---|---|
| factual | 34 |
| worked example | 5 |
| cross-section (`multi`) | 3 |
| cross-chapter (`cross`) | 3 |
| figure | 2 |
| unanswerable (not in the book) | 3 |

**Retrieval metrics** measure whether the correct section appears among the top-k chunks (47 answerable questions; for `multi` and `cross` questions all required sections must appear):

| Setup | Hit@1 | Hit@5 | Hit@10 | MRR |
|---|---|---|---|---|
| Dense search, 350-word chunks | 0.57 | 0.85 | 0.94 | 0.69 |

- **Hit@k**: fraction of questions where the correct section is in the top k results.
- **MRR**: average of 1/rank of the first correct result (1.0 if it is always first).

By question type (Hit@5): worked example 1.00 (5 questions), multi-section 1.00 (3), factual 0.85 (34), cross-chapter 0.67 (3), figure 0.50 (2). The cross-chapter and figure groups are too small to draw conclusions.

### What the results show

- **Finding is good, ranking is the weak spot.** The right section is in the top 10 for 94% of questions but ranked first for only 57%.
- **A failure case (thread-local storage).** The passage that answers the question ranked 13th. It sits in the second half of a chunk whose first half is split off, and the question's wording ("share the global variables... private copy") resembles many other passages about shared global data.
- **Similarity scores cannot detect out-of-book questions.** Average top-1 score was 0.79 for answerable and 0.76 for unanswerable questions (only 3 of the latter), so a score threshold would not work. The "not found" behaviour comes from the generator's instructions instead.

### Limitations

- 47 scored questions is a small sample: one question is about 2 percentage points, so differences of a few points are not meaningful.
- Section-level scoring is slightly lenient. A chunk counts as a hit if the correct section appears anywhere on the pages it spans, even when the answer sits in a neighbouring chunk.
- Latency is dominated by the hosted LLM. Typical end-to-end time is about 5-10 s; on the Gemini free tier I saw spikes of 30 s to over 3 minutes and occasional 503 errors during high demand.

## Future work

- **Add a cross-encoder reranker.** The gap between Hit@10 (0.94) and Hit@1 (0.57) suggests the answer is usually retrieved but not ranked first.
- **Try smaller or heading-based chunks** for passages that get buried or split across chunk boundaries.
- **Hybrid keyword + dense search**, and a stricter evaluation that checks for the answer text itself rather than the section label.
- Retry with backoff for temporary API errors, and answer-quality scoring (faithfulness to the retrieved text).

## Run it

The book is copyrighted and is **not** included in this repository. You need your own PDF copy.

```bash
pip install -r requirements.txt

# 1. put the PDF at data/raw/os_concepts_10th.pdf, then build the index
python src/ingest.py
python src/clean.py
python src/chunk.py                 # defaults: 350 words, 60 overlap
python src/embed.py

# 2. configure the generator (create a .env file)
#    GEMINI_API_KEY=...
#    GEMINI_MODEL=...

# 3. run the service
uvicorn api:app --app-dir src --port 8000      # then open http://127.0.0.1:8000/docs
```

With Docker (after building the index, so the `data/processed` and `data/index` files exist):

```bash
docker build -t os-rag .
docker run --rm -p 8000:8000 --env-file .env os-rag
```

The image contains chunks of the book, so keep it private; do not publish it to a public registry.

Project layout:

```
src/
  ingest.py      PDF -> text per page
  clean.py       headers, hyphenation, exclusions, chapter/section labels
  chunk.py       sentence-aware overlapping chunks
  embed.py       chunk embeddings
  retrieve.py    dense retriever
  api.py         FastAPI service
  eval_*.py      retrieval scoring on the question set
data/eval/       questions.csv (50 questions with reference answers and gold sections)
```

## Tech

Python, PyMuPDF, sentence-transformers, NumPy, FastAPI, Pydantic, Uvicorn, Gemini API, Docker.
