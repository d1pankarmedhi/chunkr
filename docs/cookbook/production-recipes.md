# Production Recipes & Cookbook

Patterns for running Chunkr in microservices, vector stores, workers, and containers.

---

## 1. High-Throughput FastAPI Ingestion Endpoint

An HTTP endpoint that moves chunking off the event loop. `asyncio.to_thread` runs the
native call on a worker thread, so concurrent requests keep interleaving while chunks
are produced:

```python
import asyncio
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
import chunkr

app = FastAPI(title="Chunkr Ingestion Microservice")

# Reusable singletons; each call takes only its own inputs
recursive_chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
pdf_loader = chunkr.PDFLoader()

@app.post("/chunk/text")
async def chunk_text_endpoint(
    text: str = Form(...),
    chunk_size: int = Form(800),
    overlap: int = Form(100)
):
    chunker = chunkr.RecursiveChunker(chunk_size=chunk_size, overlap=overlap)
    # Offload native CPU chunking to worker thread pool
    chunks = await asyncio.to_thread(chunker.chunk, text)
    return {
        "count": len(chunks),
        "chunks": [{"content": c.content, "metadata": c.metadata} for c in chunks]
    }

@app.post("/chunk/pdf")
async def chunk_pdf_endpoint(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    file_bytes = await file.read()
    
    def process_pdf(data: bytes):
        pages = pdf_loader.load_pages_from_bytes(data)
        return recursive_chunker.par_chunk_documents(pages)

    chunks = await asyncio.to_thread(process_pdf, file_bytes)
    return {
        "filename": file.filename,
        "total_chunks": len(chunks),
        "chunks": [{"content": c.content, "metadata": c.metadata} for c in chunks]
    }
```

---

## 2. Batch Indexing into Qdrant Vector Database

Chunk documents and push embeddings into Qdrant with payload metadata:

```python
import chunkr
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
import openai

# 1. Initialize clients
qdrant = QdrantClient(host="localhost", port=6333)
openai_client = openai.OpenAI()

COLLECTION_NAME = "knowledge_base"
if not qdrant.collection_exists(COLLECTION_NAME):
    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
    )

# 2. Ingest and chunk all files in directory
loader = chunkr.DirectoryLoader(extensions=["pdf", "md", "txt"])
chunks = loader.load_and_chunk("./documents")

# 3. Optimize chunks with pipeline (dedup, pack, and enrich)
pipeline = (
    chunkr.ChunkPipeline()
    .filter_min_chars(30)
    .deduplicate(exact=True)
    .enrich(id_prefix="kb_")
)
clean_chunks = pipeline.process(chunks)

# 4. Generate embeddings in batches and upload points
BATCH_SIZE = 100
for i in range(0, len(clean_chunks), BATCH_SIZE):
    batch = clean_chunks[i:i + BATCH_SIZE]
    texts = [c.content for c in batch]
    
    response = openai_client.embeddings.create(
        input=texts,
        model="text-embedding-3-small"
    )
    embeddings = [e.embedding for e in response.data]
    
    points = [
        PointStruct(
            id=c.metadata.get("chunk_id", str(idx)),
            vector=emb,
            payload={"content": c.content, **c.metadata}
        )
        for idx, (c, emb) in enumerate(zip(batch, embeddings), start=i)
    ]
    
    qdrant.upsert(collection_name=COLLECTION_NAME, points=points)
    print(f"Indexed batch {i // BATCH_SIZE + 1} ({len(points)} vectors)")
```

---

## 3. Asynchronous Worker Pipeline with Celery

For background pipelines over many documents:

```python
from celery import Celery
import chunkr

celery_app = Celery("ingestion_tasks", broker="redis://localhost:6379/0")

@celery_app.task
def process_document_task(file_path: str):
    # Load PDF with native loader
    loader = chunkr.PDFLoader()
    pages = loader.load_pages(file_path)
    
    # Rayon-parallel chunking across CPU cores
    chunker = chunkr.RecursiveChunker(chunk_size=1000, overlap=150)
    chunks = chunker.par_chunk_documents(pages)
    
    # Post-process with SHA-256 hash enrichment
    pipeline = chunkr.ChunkPipeline().deduplicate().enrich()
    optimized = pipeline.process(chunks)
    
    return {
        "file": file_path,
        "chunk_count": len(optimized),
        "chunk_ids": [c.metadata.get("chunk_id") for c in optimized]
    }
```

---

## 4. Production Docker Container

Slim Docker image with the pre-built wheel, two uvicorn workers, and Rayon limited to
four threads:

```dockerfile
# Multi-stage build or slim runtime
FROM python:3.12-slim

# Prevent Python from writing .pyc and buffer stdout
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RAYON_NUM_THREADS=4

WORKDIR /app

# Install pre-compiled wheel directly without C compiler
RUN pip install --no-cache-dir chunkr-rs fastapi uvicorn

COPY . .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```
