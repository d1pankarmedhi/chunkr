# Quickstart

Get up and running with Chunkr in 5 minutes.

---

## 🐍 Python Quickstart

### 1. Basic Text Chunking

The `RecursiveChunker` is the most popular strategy. It splits text along natural boundaries (`\n\n`, `\n`, ` `, and characters) while maintaining chunk size and overlap constraints.

```python
import chunkr

text = """
Artificial intelligence is transforming software engineering. Modern LLMs can generate code,
write documentation, and assist with debugging.

Retrieval-Augmented Generation (RAG) grounds language models on private knowledge bases.
To achieve high retrieval precision, documents must be split into coherent, context-rich chunks.
"""

# Initialize chunker
chunker = chunkr.RecursiveChunker(chunk_size=150, overlap=30)

# Chunk text into Document instances
docs = chunker.chunk(text)

for i, doc in enumerate(docs):
    print(f"--- Chunk {i+1} ({len(doc.content)} chars) ---")
    print(doc.content)
    print("Metadata:", doc.metadata)
```

### 2. Token-Accurate Chunking (OpenAI BPE)

Avoid token budget overflows and wasteful truncation when sending chunks to LLMs like GPT-4o or `text-embedding-3-small`:

```python
import chunkr

token_chunker = chunkr.TokenChunker(
    chunk_size=128,          # Maximum tokens per chunk
    overlap=20,              # Token overlap between chunks
    encoding="cl100k_base"   # cl100k_base, o200k_base, p50k_base, r50k_base
)

docs = token_chunker.chunk(text)
print(f"Total chunks: {len(docs)}")
print(f"Tokens in chunk 0: {token_chunker.count_tokens(docs[0].content)}")
```

### 3. Markdown with Breadcrumbs

The `MarkdownChunker` preserves headers (`#` to `######`) and enriches each chunk with a full `header_path` in its metadata:

```python
import chunkr

markdown_content = """
# System Architecture
Overview of our backend system.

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

### 4. Native High-Speed PDF Loading

Chunkr includes a built-in PDF loader that extracts text up to **13.2x faster than PyPDF** (measured) without any external dependencies like Poppler:

```python
import chunkr

# Load page documents directly
loader = chunkr.PDFLoader()
pages = loader.load_pages("document.pdf")

print(f"Loaded {len(pages)} pages.")
print(f"Page 1 metadata: {pages[0].metadata}")

# Chunk all pages with multi-threaded parallel execution across CPU cores
chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
chunks = chunker.par_chunk_documents(pages)
print(f"Generated {len(chunks)} total chunks.")
```

### 5. Zero-Copy Ecosystem Adapters

Easily bridge Chunkr into LangChain or LlamaIndex workflows:

```python
import chunkr

chunks = chunker.chunk(text)

# Convert to LangChain Documents
langchain_docs = chunkr.to_langchain(chunks)

# Convert to LlamaIndex TextNodes
llamaindex_nodes = chunkr.to_llamaindex(chunks)

# Convert to dictionary records for Pandas or Hugging Face datasets
records = chunkr.to_dict_list(chunks)
```

---

## 🦀 Rust Quickstart

```rust
use chunkr::prelude::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let sample = "Chunkr provides blazingly fast text chunking for Rust and Python applications.";

    // 1. Recursive Chunking
    let chunker = RecursiveChunker::new()
        .with_chunk_size(40)
        .with_overlap(10);
    let chunks = chunker.chunk(sample)?;

    for chunk in &chunks {
        println!("Chunk [{}..{}]: {}", chunk.metadata.start_char, chunk.metadata.end_char, chunk.content);
    }

    // 2. Token Counting
    let token_chunker = TokenChunker::new("cl100k_base")?
        .with_chunk_size(64)
        .with_overlap(16);
    let token_chunks = token_chunker.chunk(sample)?;
    println!("Total token chunks: {}", token_chunks.len());

    // 3. Post-Processing Pipeline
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

## 🌐 WebAssembly Quickstart

```typescript
import { RecursiveChunker, TokenChunker } from "chunkr-wasm";

// In-browser or edge runtime chunking
const chunker = new RecursiveChunker(500, 50);
const chunks = chunker.chunk("Text content to process in browser memory...");

console.log(`Generated ${chunks.length} chunks`);
```
