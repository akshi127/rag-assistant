# Retrieval results (baseline)

Setup
- Corpus: Operating System Concepts (Silberschatz, 10th ed.), chapters 1-21
- 1,370 chunks (350 words, 60-word overlap), split at sentence boundaries
- Embeddings: BAAI/bge-small-en-v1.5, dense search (cosine similarity)
- Evaluation: 50 hand-written questions (47 answerable, 3 unanswerable)

Results (47 answerable questions)
| Hit@1 | Hit@5 | Hit@10 | MRR  |
|-------|-------|--------|------|
| 0.57  | 0.85  | 0.94   | 0.69 |

By question type
- example (5): Hit@5 1.00 | multi (3): 1.00 | factual (34): 0.85
- cross (3): 0.67 | figure (2): 0.50  (too few questions to draw conclusions)

Observations
- The right section is in the top 10 for 94% of questions but ranked first
  for only 57%, so the main weakness is ranking, not finding.
- Failure example (q008, thread-local storage): the answer passage ranked 13th
  because it was split across two chunks and the question's wording pulled the
  search toward other passages about shared global data.
- Similarity scores for unanswerable questions (avg 0.76) were almost the same
  as for answerable ones (avg 0.79), so a score threshold cannot detect
  out-of-book questions. The generator's prompt handles that instead.

Future work
- Add a cross-encoder reranker to fix ranking
- Try smaller chunks or heading-based chunking for buried passages