FROM python:3.12-slim
WORKDIR /app

# 1. Libraries. CPU-only torch keeps the image far smaller than the default GPU build.
COPY requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt

# 2. Download the embedding model once, at build time, so startup is fast.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-en-v1.5')"

# 3. Your code and the prebuilt chunks + vectors.
COPY src/ src/
COPY data/processed/chunks_350_60.jsonl data/processed/chunks_350_60.jsonl
COPY data/index/chunks_350_60__bge-small-en-v1.5.npy data/index/chunks_350_60__bge-small-en-v1.5.npy

EXPOSE 8000
CMD ["uvicorn", "api:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]