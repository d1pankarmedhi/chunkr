# Chunkr ⚡

<div align="center">
  <p><strong>Blazingly Fast Document & Text Chunking for LLMs, Agents, and RAG Pipelines</strong></p>
  <p>
    <a href="https://pypi.org/project/chunkr-rs/"><img src="https://img.shields.io/pypi/v/chunkr-rs.svg" alt="PyPI"></a>
    <a href="https://pypi.org/project/chunkr-rs/"><img src="https://img.shields.io/pypi/pyversions/chunkr-rs.svg" alt="Python Versions"></a>
    <a href="https://crates.io/crates/chunkr"><img src="https://img.shields.io/crates/v/chunkr.svg" alt="Crates.io"></a>
    <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT"></a>
  </p>
</div>

---

**Chunkr** (`chunkr-rs` on PyPI, `import chunkr`) is an ultra-high-performance document chunking and text-splitting engine written in Rust with native Python C-ABI bindings. Engineered specifically for Large Language Models (LLMs), Vector Databases (Chroma, Qdrant, Pinecone, Weaviate, Milvus), and Retrieval-Augmented Generation (RAG) pipelines, Chunkr delivers **up to ~580 MB/s measured throughput** with zero superfluous heap allocations — typically **3-10x faster** than pure-Python splitters on character/recursive/markdown strategies like LangChain's `RecursiveCharacterTextSplitter` and LlamaIndex node parsers.

/// tip | Package Names
- **Python (pip)**: `pip install chunkr-rs` ➔ `import chunkr`
- **Rust (cargo)**: `cargo add chunkr` ➔ `use chunkr::prelude::*;`
- **WebAssembly (npm)**: `npm install chunkr-wasm` ➔ `import { RecursiveChunker } from "chunkr-wasm"`
///

---

## 🚀 Key Advantages

<div class="grid cards" markdown>

-   :material-speedometer: **~580 MB/s Measured Throughput**

    ---

    Built in memory-safe Rust with SIMD separator scanning and zero-copy string borrowing directly into Python.

-   :material-brain: **18+ Chunking Strategies**

    ---

    From Recursive and Token BPE to Late Chunking, Tree-sitter AST code chunking, Table preservation, and Parent-Child trees.

-   :material-file-pdf-box: **Native PDF Extraction**

    ---

    Built-in PDF parsing delivering ~700 pages/sec — **13.2x faster than pure-Python `pypdf`** and **1.5x faster than PyMuPDF** (measured) without external dependencies.

-   :material-bridge: **Zero-Copy Ecosystem Bridges**

    ---

    Export directly to `langchain.Document` or `llama_index.TextNode` with zero runtime conversion overhead.

</div>

---

## ⚡ Quick Comparison

| Feature / Capability | Chunkr (`chunkr-rs`) | LangChain Splitters | LlamaIndex Node Parsers | Chonkie | Semchunk |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Core Architecture** | **Rust + PyO3 (Native)** | Pure Python | Pure Python | Python / Rust partial | Pure Python |
| **Recursive Split Speed** | **~450 – 580 MB/s** | 200 – 350 MB/s | 150 – 300 MB/s | ~400 MB/s | ~100 MB/s |
| **Fixed Char Speed** | **300+ MB/s** | 7 – 10 MB/s | 8 – 12 MB/s | ~50 MB/s | ~10 MB/s |
| **Memory Strategy** | **Zero-Copy Slices** | String Duplication | Object Churn | String Duplication | String Duplication |
| **Multithreading** | **Rayon (True Multi-core)** | ThreadPool (GIL bound) | Async / GIL bound | None | ProcessPool |
| **Split Parity (LangChain)**| **On par (corpus-dependent)** | 100% (Baseline) | Variable | ~85% Match | Variable |
| **Downstream RAG Accuracy** | **On par (CIs overlap)** | Baseline | Baseline | Lower MRR | Baseline |
| **Late Chunking Support** | **Built-in (Span Snapping)** | ❌ None | Experimental | ❌ None | ❌ None |
| **Tree-sitter AST Code** | **Built-in (Python & Rust)** | Regex-based | ❌ None | ❌ None | ❌ None |
| **Native PDF Extraction** | **Built-in (~700 pgs/s)** | External (`pypdf`, `fitz`) | External (`pypdf`) | ❌ None | ❌ None |

---

## 🛠️ Code at a Glance

=== "Python"

    ```python
    import chunkr

    # High-performance recursive text splitting
    chunker = chunkr.RecursiveChunker(chunk_size=500, overlap=50)
    docs = chunker.chunk("Large document content goes here...")

    for doc in docs:
        print(doc.content, doc.metadata)

    # Zero-copy export to LangChain and LlamaIndex
    lc_docs = chunkr.to_langchain(docs)
    li_nodes = chunkr.to_llamaindex(docs)
    ```

=== "Rust"

    ```rust
    use chunkr::prelude::*;

    fn main() -> Result<(), Box<dyn std::error::Error>> {
        let chunker = RecursiveChunker::new()
            .with_chunk_size(500)
            .with_overlap(50);

        let chunks = chunker.chunk("Large document content goes here...")?;
        for chunk in chunks {
            println!("{}: {}", chunk.metadata.chunk_id, chunk.content);
        }
        Ok(())
    }
    ```

=== "CLI"

    ```bash
    # Process files to JSONL with high-speed recursive splitting
    chunkr input.txt -s recursive -c 500 -o 50 -f jsonl > chunks.jsonl

    # Ingest and auto-route an entire directory
    chunkr ./documents -s dir --format jsonl --out-file all_chunks.jsonl
    ```

=== "WebAssembly"

    ```typescript
    import { RecursiveChunker } from "chunkr-wasm";

    const chunker = new RecursiveChunker(500, 50);
    const chunks = chunker.chunk("Large document content goes here...");
    console.log(chunks);
    ```

---

## 🏛️ Architecture Overview

```mermaid
graph TD
    A["Raw Input: Text, PDF, Code, Markdown, Tables"] --> B["Chunkr Ingestion Layer"]
    B --> C["SIMD Scanner & Token Windowing (Rust Core)"]
    
    subgraph "Core Engine (Zero-Copy)"
        C --> D1["Recursive / Sentence / Paragraph"]
        C --> D2["OpenAI BPE / HF Tokenizer"]
        C --> D3["Late Chunking (Span Snapper)"]
        C --> D4["Tree-sitter AST (Rust/Python)"]
        C --> D5["Table & Markdown Breadcrumbs"]
    end
    
    D1 & D2 & D3 & D4 & D5 --> E["Rayon Multi-Core Thread Pool"]
    E --> F["ChunkPipeline (Dedup + Pack + SHA-256)"]
    
    subgraph "Language & Ecosystem Bridges"
        F --> G1["Python Bindings (chunkr-rs via PyO3)"]
        F --> G2["Rust Crate (chunkr)"]
        F --> G3["Wasm (chunkr-wasm)"]
        F --> G4["Standalone CLI Binary"]
    end

    G1 --> H1["LangChain Documents"]
    G1 --> H2["LlamaIndex TextNodes"]
    G1 --> H3["Pandas / Polars DataFrames"]
```

---

## 🧭 Next Steps

- **[Installation Guide](getting-started/installation.md)**: Install pre-built wheels or build from source.
- **[5-Minute Quickstart](getting-started/quickstart.md)**: Jump right into practical chunking code.
- **[Choosing a Strategy](guides/strategies-overview.md)**: Find the ideal chunking strategy for your specific use-case.
- **[Benchmarks & Evaluation](benchmarks/performance.md)**: Review detailed throughput, memory, and RAG retrieval evaluations.
