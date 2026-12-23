# Frequently Asked Questions

Answers about package naming, chunking strategy choices, performance, file formats, and
deployment. Numbers come from the runs in
[`benchmarks/results/`](https://github.com/d1pankarmedhi/chunkr/tree/main/benchmarks/results);
see [Benchmarks](benchmarks/performance.md) for the full tables.

---

## Installation & package identity

### Why is the package registered as `chunkr-rs` on PyPI but imported as `chunkr`?
The name `chunkr` on PyPI belongs to an older, unmaintained OCR utility. To avoid a
collision, the Python package is published as **`chunkr-rs`**:

```bash
pip install chunkr-rs
```

The module you import is `chunkr`:

```python
import chunkr
```

The Rust crate on crates.io is named `chunkr`:

```toml
[dependencies]
chunkr = "1.7"
```

### Do I need a Rust compiler installed to use Chunkr in Python?
No. Pre-compiled wheels are published on PyPI for:
- Linux (`x86_64` glibc and musl, `aarch64`)
- macOS (`x86_64`, `arm64`)
- Windows (`x86_64`)
- Python 3.8 through 3.13

`pip install chunkr-rs` downloads the wheel for your platform. A Rust toolchain is only
needed when building from source or targeting an architecture without a wheel.

### Can I install Chunkr in an air-gapped or offline production environment?
Yes. Download the `.whl` for your target platform from PyPI, or build one on a connected
machine:

```bash
maturin build --release
```

Copy the wheel from `target/wheels/` to the target machine and run
`pip install chunkr_rs-*.whl`.

---

## Chunking concepts and strategy selection

### How should I choose between character-based and token-based chunking?
- **Character chunking (`RecursiveChunker`)** when throughput matters and an approximate
  token count is acceptable, for example with models that take 128k tokens of context,
  or when natural paragraph and sentence boundaries matter more than exact counts.
- **Token chunking (`TokenChunker`, `HFTokenChunker`)** when an embedding model or API
  enforces a token limit (512 or 8,192, for example) and the count must be exact.
- Rough rule for English prose: one token is about four characters or 0.75 words.

### How does chunk overlap work? Does it duplicate text?
Overlap repeats the tail of one chunk at the start of the next so a fact that spans a
boundary appears whole in the following chunk. Without overlap, a split mid-sentence can
leave the subject in one chunk and the verb in another, and neither chunk may retrieve
well.

With `overlap=50`, the last 50 characters of a chunk are repeated at the start of the
next. A useful starting point is 10% to 20% of `chunk_size`: more overlap costs storage
and embedding calls, less risks cutting a fact at the boundary.

### How does Late Chunking differ from standard chunking?
Standard chunking splits before embedding:

```
Document -> split into chunks -> embed each chunk separately
```

Each chunk is encoded without its neighbours, so a chunk that says "it" or "the
aforementioned agreement" has no access to the referent.

Late Chunking embeds the whole document first:

```
Document -> transformer over full document -> token hidden states
LateChunker snaps token spans -> mean-pools chunk vectors from full-context states
```

Because self-attention ran over the entire document, each chunk vector reflects tokens
on both sides of its span.

### What is Small-to-Big (hierarchical) chunking?
It separates the retrieval unit from the generation unit:
- **Small chunks** (200 to 300 characters, for example) match queries closely in vector
  search.
- **Large chunks** (1,000 to 1,500 characters, for example) carry enough surrounding
  text for the LLM prompt.

`HierarchicalChunker` links small child chunks to large parent chunks in one pass. At
search time the vector store returns child matches and your application sends the parent
chunk to the model.

---

## Performance and concurrency

### Why is Chunkr faster than LangChain and LlamaIndex on plain text?
1. **Zero-copy slicing**: the Rust core splits text into `&str` slices and only builds
   Python strings at the boundary. Pure-Python splitters allocate new strings for every
   slice and intermediate list.
2. **`memchr` separator scanning**: the recursive splitter uses `memchr::memmem` to find
   separators instead of scanning character by character.
3. **Rayon parallelism**: `par_chunk_documents` and `par_chunk_texts` release the GIL
   with `py.allow_threads` and chunk documents across threads.

The measured ratio on 1 MB of prose is 3.0x against LangChain's
`RecursiveCharacterTextSplitter` (2,245 against 747 MB/s). Chunkr is slower than Chonkie
and LangChain on token chunking; see [Benchmarks](benchmarks/performance.md).

### Is Chunkr thread-safe? Can I use it in FastAPI or Celery?
Chunker instances hold their configuration and expect no mutable per-call state, so a
chunker can be created once and called from several threads or request handlers. Batch
methods (`par_chunk_documents`, `par_chunk_texts`) also release the GIL, which is what
lets `asyncio.to_thread` worker threads run concurrently.

### Can I run Chunkr inside `asyncio` code?
Yes. Call chunking through `asyncio.to_thread` so the event loop keeps serving requests
while the native code runs:

```python
import asyncio
import chunkr

chunker = chunkr.RecursiveChunker(chunk_size=500, overlap=50)

async def handle_request(text: str):
    chunks = await asyncio.to_thread(chunker.chunk, text)
    return {"chunk_count": len(chunks)}
```

---

## File formats and extractors

### Does `PDFLoader` require system dependencies like Poppler, Tesseract, or Ghostscript?
No. `PDFLoader` uses the Rust `lopdf` crate and needs no external binaries. The default
backend extracts digital text layers; the `chunkr-rs[pdf]` extension adds the liteparse
backend, and `pdf-ocr*` cargo features add OCR engines. See
[Parser & OCR Backends](backends.md).

### Does `PDFLoader` support OCR for scanned PDFs?
Not by default. The built-in `lopdf` backend reads the text layer of a digital PDF. A
scanned, image-only PDF needs an OCR engine: either the `chunkr-rs[pdf]` extension (which
ships Tesseract and accepts Python OCR engines) or an external OCR step whose text you
pass to a chunker. See [Parser & OCR Backends](backends.md) for the available engines.

### How does `TableChunker` handle large CSV, TSV, or Markdown tables?
Splitting a table by rows without repeating the header leaves later chunks with values
and no column names. `TableChunker`:
1. Finds the header row and the separator line (`|---|---|`).
2. Splits the remaining rows into groups.
3. Repeats the header and separator at the top of every chunk.

### How does `MarkdownChunker` handle nested headers?
`MarkdownChunker` keeps a header stack (`#` through `######`). When text under a
subsection is emitted, the breadcrumb path (for example
`Overview > Installation > Prerequisites`) is written to `doc.metadata["header_path"]`.

---

## Ecosystem and integrations

### How do I migrate from LangChain?
Replace `RecursiveCharacterTextSplitter` with `RecursiveChunker` and convert the result:

```python
# Before (LangChain)
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
# docs = splitter.split_text(text)

# After (Chunkr)
import chunkr
chunker = chunkr.RecursiveChunker(chunk_size=500, overlap=50)
docs = chunkr.to_langchain(chunker.chunk(text))
# docs is a List[langchain_core.documents.Document] ready for your vector store
```

See the [Migration Guide](guides/migration.md) for token splitters, Markdown splitters,
LlamaIndex, and PDF loaders.

### Can I load private or custom models with `HFTokenChunker`?
Yes. `HFTokenChunker` accepts:
1. A path to a `tokenizer.json` file.
2. A raw `tokenizer.json` string.
3. A `transformers.PreTrainedTokenizerFast` object through
   `chunkr.HFTokenChunker.from_tokenizer(tok, ...)`.

This covers any model that ships a fast tokenizer file, including Llama, Mistral, Qwen,
DeepSeek, and Gemma.

---

## Production and deployment

### Can I run Chunkr in AWS Lambda or Docker scratch containers?
The wheels link their native code statically, so they run in Lambda Python runtimes and
in Alpine, Debian, Ubuntu, or distroless images:

```dockerfile
FROM python:3.12-slim
RUN pip install chunkr-rs
COPY app.py .
CMD ["python", "app.py"]
```

### What if I have multi-gigabyte log files that exceed available RAM?
Use `StreamChunker`. It keeps a fixed-size window instead of holding the whole input:

```python
import chunkr

streamer = chunkr.StreamChunker(chunk_size=1000, overlap=100)
for chunk in streamer.chunk_text(massive_text):
    index_chunk(chunk)
```

Only the window buffer, the current chunk, and the emitted output are held in memory.
