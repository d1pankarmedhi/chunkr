# Quickstart

Runnable examples for the common tasks in Python, Rust, and WebAssembly. Every snippet
assumes `pip install chunkr-rs` (or `cargo add chunkr`, or `npm install chunkr-wasm`).

---

## Python

### 1. Recursive chunking

`RecursiveChunker` is the default choice for prose. It tries separators in order
(`\n\n`, `\n`, space, then characters) and keeps each chunk within `chunk_size` with
`overlap` characters repeated between neighbours.

```python
import chunkr

text = """
Artificial intelligence is transforming software engineering. Modern LLMs can generate code,
write documentation, and assist with debugging.

Retrieval-Augmented Generation (RAG) grounds language models on private knowledge bases.
To achieve high retrieval precision, documents must be split into coherent, context-rich chunks.
"""

chunker = chunkr.RecursiveChunker(chunk_size=150, overlap=30)
docs = chunker.chunk(text)

for i, doc in enumerate(docs):
    print(f"--- Chunk {i+1} ({len(doc.content)} chars) ---")
    print(doc.content)
    print("Metadata:", doc.metadata)
```

### 2. Token-accurate chunking (OpenAI BPE)

Use `TokenChunker` when a token budget must be exact, for example before calling an
embedding model with a hard token limit:

```python
import chunkr

token_chunker = chunkr.TokenChunker(
    chunk_size=128,          # maximum tokens per chunk
    overlap=20,              # token overlap between chunks
    encoding="cl100k_base"   # cl100k_base, o200k_base, p50k_base, r50k_base
)

docs = token_chunker.chunk(text)
print(f"Total chunks: {len(docs)}")
print(f"Tokens in chunk 0: {token_chunker.count_tokens(docs[0].content)}")
```

### 3. Markdown with header breadcrumbs

`MarkdownChunker` tracks headers from `#` to `######` and writes the path into
`header_path`:

```python
import chunkr

markdown_content = """
# System Architecture
Overview of the backend system.

## Ingestion Pipeline
Documents are loaded into memory.

### PDF Parsing
Native Rust parser handles multi-page files.
"""

md_chunker = chunkr.MarkdownChunker(chunk_size=100, overlap=20)
chunks = md_chunker.chunk(markdown_content)

for c in chunks:
    print(f"Path: {c.metadata.get('header_path')} | Content: {c.content.strip()}")
```

### 4. PDF loading

`PDFLoader` extracts text with the built-in Rust parser. On the committed benchmark
(2,066-page book, Apple M4) the fast backend runs at 2,940 pages/s against 830 pages/s
for PyMuPDF and 175 pages/s for pypdf; see [Benchmarks](../benchmarks/performance.md).

```python
import chunkr

loader = chunkr.PDFLoader()
pages = loader.load_pages("document.pdf")

print(f"Loaded {len(pages)} pages.")
print(f"Page 1 metadata: {pages[0].metadata}")

# Chunk all pages across threads
chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
chunks = chunker.par_chunk_documents(pages)
print(f"Generated {len(chunks)} total chunks.")
```

### 5. Export to LangChain, LlamaIndex, or plain dicts

```python
import chunkr

chunker = chunkr.RecursiveChunker(chunk_size=500, overlap=50)
chunks = chunker.chunk(text)

langchain_docs = chunkr.to_langchain(chunks)
llamaindex_nodes = chunkr.to_llamaindex(chunks)
records = chunkr.to_dict_list(chunks)
```

---

## Rust

```rust
use chunkr::prelude::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let sample = "Chunkr splits text into chunks for Rust and Python applications.";

    // 1. Recursive chunking
    let chunker = RecursiveChunker::new()
        .with_chunk_size(40)
        .with_overlap(10);
    let chunks = chunker.chunk(sample)?;

    for chunk in &chunks {
        println!("Chunk [{}..{}]: {}", chunk.metadata.start_char, chunk.metadata.end_char, chunk.content);
    }

    // 2. Token counting
    let token_chunker = TokenChunker::new("cl100k_base")?
        .with_chunk_size(64)
        .with_overlap(16);
    let token_chunks = token_chunker.chunk(sample)?;
    println!("Total token chunks: {}", token_chunks.len());

    // 3. Post-processing pipeline
    let pipeline = ChunkPipeline::new()
        .filter_min_characters(10)
        .deduplicate_exact(true)
        .enrich_metadata()
        .with_id_prefix("doc_");

    let processed = pipeline.process(chunks);
    println!("Cleaned chunks: {}", processed.len());

    Ok(())
}
```

---

## WebAssembly

```typescript
import { RecursiveChunker, TokenChunker } from "chunkr-wasm";

// In a browser or edge runtime
const chunker = new RecursiveChunker(500, 50);
const chunks = chunker.chunk("Text content to process in browser memory...");

console.log(`Generated ${chunks.length} chunks`);
```
