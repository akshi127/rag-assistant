import os
import time
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from retrieve import DenseRetriever

load_dotenv()

SYSTEM = """You answer questions about the textbook "Operating System Concepts" \
using ONLY the numbered excerpts provided.
- Write a clear, self-contained answer in your own words, as a short explanation.
- Cite the excerpts you used like [1] or [2][3] after the relevant sentences.
- If the excerpts do not contain the answer, reply exactly: \
"I couldn't find this in the textbook excerpts." Do not use outside knowledge.
- Ignore excerpts that are not relevant."""

state = {}   # holds the retriever and the Gemini client, loaded once at startup


@asynccontextmanager
async def lifespan(app: FastAPI):
    model = os.getenv("GEMINI_MODEL")
    if not model:
        raise RuntimeError("Set GEMINI_MODEL in your .env file")
    state["model"] = model
    state["retriever"] = DenseRetriever()   # loads chunks, vectors, embedding model
    state["client"] = genai.Client()        # reads GEMINI_API_KEY
    yield
    state.clear()


app = FastAPI(title="OS Textbook RAG Assistant", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=10)


class Source(BaseModel):
    rank: int
    chunk_id: str
    sections: list[str]
    pages: str
    score: float


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
    latency_ms: int


def build_context(results):
    parts = []
    for r in results:
        pages = (f"p. {r['page_start']}" if r["page_start"] == r["page_end"]
                 else f"pp. {r['page_start']}-{r['page_end']}")
        parts.append(f"[{r['rank']}] ({', '.join(r['sections'])}; {pages})\n{r['text']}")
    return "\n\n".join(parts)


@app.get("/health")
def health():
    return {"status": "ok", "chunks": len(state["retriever"].chunks)}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    start = time.perf_counter()
    results = state["retriever"].search(req.question, req.k)

    user_msg = f"Excerpts:\n\n{build_context(results)}\n\nQuestion: {req.question}"
    try:
        resp = state["client"].models.generate_content(
            model=state["model"],
            contents=user_msg,
            config=types.GenerateContentConfig(system_instruction=SYSTEM),
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Generation failed: {e}")

    sources = [
        Source(rank=r["rank"], chunk_id=r["chunk_id"], sections=r["sections"],
               pages=f"{r['page_start']}-{r['page_end']}", score=round(r["score"], 3))
        for r in results
    ]
    return AskResponse(
        answer=resp.text or "The model returned no text.",
        sources=sources,
        latency_ms=int((time.perf_counter() - start) * 1000),
    )