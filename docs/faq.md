# Frequently Asked Questions (FAQ)

Everything you need to know about Chunkr, chunking algorithms, RAG optimization, performance, and deployment.

---

## 📦 Installation & Package Identity

### Why is the package registered as `chunkr-rs` on PyPI but imported as `chunkr`?
On the Python Package Index (PyPI), the name `chunkr` was previously occupied by an older, unmaintained OCR utility. To avoid name collisions and protect users from unintended packages, the native Python package is registered under **`chunkr-rs`**:
```bash
pip install chunkr-rs
```
Inside your Python code, the top-level module is cleanly registered as `chunkr`:
```python
import chunkr
```
In the Rust ecosystem (`crates.io`), the crate is simply named `chunkr`:
```toml
[dependencies]
chunkr = "1.4"
```

### Do I need a Rust compiler installed to use Chunkr in Python?
**No.** Pre-compiled binary wheels built with Maturin and PyO3 C-ABI are distributed on PyPI for:
- Linux (`x86_64` glibc & musl, `aarch64` ARM64)
- macOS (`x86_64` Intel, `arm64` Apple Silicon M1/M2/M3/M4)
- Windows (`x86_64`)
- Python versions 3.8 through 3.13

When you run `pip install chunkr-rs`, pip downloads the pre-built native wheel for your OS and Python version instantly. A Rust compiler is only necessary if you are compiling from source or targeting custom embedded architectures.

### Can I install Chunkr in an air-gapped or offline production environment?
Yes. You can download the `.whl` wheel for your target operating system from PyPI or build a wheel on a connected machine:
```bash
maturin build --release
```
Transfer the generated `.whl` file from `target/wheels/` to your target machine and install with `pip install chunkr_rs-*.whl`.

---

## 🧠 Chunking Concepts & Strategy Selection

### How should I choose between character-based and token-based chunking?
- **Use Character Chunking (`RecursiveChunker`)** if:
  - Throughput is your primary bottleneck (~580 MB/s).
  - You are feeding models with large context windows (e.g. 128k+ tokens) where an approximate token count is sufficient.
  - You want the most natural, human-readable semantic splits (paragraphs and sentences).
- **Use Token Chunking (`TokenChunker` / `HFTokenChunker`)** if:
  - You have strict token budget constraints (e.g. embedding models with 512 or 8,192 token maximum limits).
  - You need deterministic token counts to avoid API errors from OpenAI, Anthropic, or Hugging Face.
  - As a rule of thumb: for English prose, 1 token is roughly 4 characters (or ~0.75 words).

### How does chunk overlap work? Does it create duplicate tokens?
Chunk overlap ensures that contextual continuity is preserved across chunk boundaries. When a key fact spans the boundary between Chunk A and Chunk B:
- Without overlap, the fact might be split mid-sentence (e.g. subject in Chunk A, predicate in Chunk B), causing both chunks to fail vector search.
- With overlap (e.g., `overlap=50` characters or `overlap=20` tokens), the trailing portion of Chunk A is repeated at the beginning of Chunk B.
- *Best practice*: Set overlap to 10%–20% of your `chunk_size`. Higher overlap increases storage and embedding cost; lower overlap risks boundary truncation.

### What is Late Chunking and why is it superior to standard chunking?
In traditional chunking, text is split **before** embedding:
1. `Document ➔ Split into Chunks ➔ Embed Chunks Individually ➔ Vector DB`
In this model, each chunk is encoded in total isolation. If Chunk 2 refers to `"it"` or `"the aforementioned agreement"`, the embedding model cannot know what `"it"` refers to because Chunk 1's context is absent.

In **Late Chunking**:
1. `Document ➔ Full Document Passed Through Transformer Model ➔ Token Hidden States`
2. `LateChunker snaps exact token spans ➔ Mean-pools chunk vectors directly from full-context states`

Because the full text was attended to by the transformer's self-attention layers, every chunk's embedding contains rich bidirectional awareness of the entire document, eliminating context loss.

### What is Small-to-Big (Hierarchical) chunking?
Small-to-Big retrieval solves the retriever-generator dilemma:
- **Small chunks** (e.g., 200 characters) have high semantic density and match user search queries with exceptional precision (high Cosine similarity / MRR).
- **Large chunks** (e.g., 1,500 characters) provide complete surrounding narrative context to the LLM during generation, preventing hallucinations.

With Chunkr's `HierarchicalChunker`, small child chunks are linked directly to large parent chunks. At search time, your vector DB queries match the child chunk, and your application sends the parent chunk to the LLM prompt.

---

## ⚡ Performance & Concurrency

### Why is Chunkr faster than LangChain and LlamaIndex?
1. **Zero-Copy Memory Architecture**: Chunkr processes text as zero-copy UTF-8 slices (`&str`) in Rust. It does not allocate intermediate Python string objects or duplicate buffers on the heap.
2. **SIMD Separator Scanning**: Separator matching uses vectorized CPU instructions (via `memchr` and AVX2/AVX-512/NEON), searching for line breaks and whitespace at tens of gigabytes per second.
3. **Rayon Multi-Core Parallelism**: When processing document batches (`par_chunk_documents`), Chunkr releases the Python Global Interpreter Lock (GIL) via `py.allow_threads` and schedules chunking across all available CPU hardware threads.

### Is Chunkr thread-safe? Can I use it in FastAPI or Celery?
**Yes, Chunkr is 100% thread-safe.**
All chunker classes in Chunkr are immutable or employ thread-safe internal caching. You can safely instantiate a chunker as a global or singleton instance and share it across multiple worker threads, async tasks, or FastAPI request handlers without locks.

### Can I run Chunkr inside `asyncio` code?
Yes! Because Chunkr's chunking functions release the GIL, running them inside `asyncio.to_thread` or an `asyncio` event loop executes on background worker threads without blocking async network requests:
```python
import asyncio
import chunkr

chunker = chunkr.RecursiveChunker(chunk_size=500, overlap=50)

async def handle_request(text: str):
    chunks = await asyncio.to_thread(chunker.chunk, text)
    return {"chunk_count": len(chunks)}
```

---

## 📄 File Formats & Extractors

### Does `PDFLoader` require system dependencies like Poppler, Tesseract, or Ghostscript?
**No.** Chunkr's `PDFLoader` is built on a pure Rust PDF parsing engine (`lopdf`). It contains zero C-library dependencies, requires no external binaries, and works out-of-the-box on Linux, Windows, macOS, and WebAssembly.

### Does `PDFLoader` support OCR for scanned PDFs?
`PDFLoader` extracts digital text streams directly from PDF files at over **~700 pages per second (measured)**. It does not perform optical character recognition (OCR) on scanned image-only PDFs. For scanned documents, run an OCR engine (such as Tesseract, Apple Vision, or an OCR cloud API) first, and pass the recognized text to Chunkr.

### How does `TableChunker` handle large CSV, TSV, or Markdown tables?
Arbitrarily splitting a large table cuts rows in half and separates data rows from column headers. `TableChunker`:
1. Identifies header rows and structural dividers (`|---|---|`).
2. Slices table data by row count.
3. Automatically duplicates the header row and separator on every chunk.
This ensures downstream LLMs know which column each numeric value corresponds to.

### How does `MarkdownChunker` handle nested headers?
`MarkdownChunker` maintains an active header stack (`#` through `######`). When text under a subsection is chunked, the full breadcrumb path (e.g., `Overview > Installation > Prerequisites`) is automatically injected into `doc.metadata["header_path"]`.

---

## 🌐 Ecosystem & Integrations

### How do I migrate from LangChain with zero changes to downstream code?
Simply replace `RecursiveCharacterTextSplitter` with `RecursiveChunker` and convert to LangChain format:
```python
# Before (LangChain)
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
# docs = splitter.split_text(text)

# After (Chunkr)
import chunkr
chunker = chunkr.RecursiveChunker(chunk_size=500, overlap=50)
docs = chunkr.to_langchain(chunker.chunk(text))
# docs is a List[langchain_core.documents.Document] ready for your vectorstore
```

### Can I load private or custom models with `HFTokenChunker`?
Yes! `HFTokenChunker` accepts:
1. A local file path to any `tokenizer.json` file.
2. A raw JSON string.
3. Any Hugging Face `transformers.PreTrainedTokenizerFast` object via `chunkr.HFTokenChunker.from_tokenizer(tok, ...)`.
This works with all open-source models, including Llama 3, Mistral, Qwen, DeepSeek, Gemma, and proprietary internal models.

---

## 🚀 Production & Deployment

### Can I run Chunkr in AWS Lambda or Docker scratch containers?
Yes. Because pre-built wheels include all native dependencies statically linked, Chunkr runs cleanly in AWS Lambda Python runtimes and Alpine / Debian / Ubuntu / Distroless Docker containers.

```dockerfile
FROM python:3.12-slim
RUN pip install chunkr-rs
COPY app.py .
CMD ["python", "app.py"]
```

### What if I have multi-gigabyte log files that exceed available RAM?
Use `StreamChunker`! Instead of reading the entire file into a giant string, `StreamChunker` slides a fixed-size window over an I/O stream or file handle:
```python
import chunkr

streamer = chunkr.StreamChunker(chunk_size=1000, overlap=100)
# Constant-memory execution: multi-gigabyte inputs consume only ~1 MB RAM
for chunk in streamer.chunk_text(massive_text):
    index_chunk(chunk)
```
