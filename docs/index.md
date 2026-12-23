# Chunkr

<div align="center">
  <p><strong>Document and text chunking for LLMs, agents, and RAG pipelines</strong></p>
  <p>
    <a href="https://pypi.org/project/chunkr-rs/"><img src="https://img.shields.io/pypi/v/chunkr-rs.svg" alt="PyPI"></a>
    <a href="https://pypi.org/project/chunkr-rs/"><img src="https://img.shields.io/pypi/pyversions/chunkr-rs.svg" alt="Python Versions"></a>
    <a href="https://crates.io/crates/chunkr"><img src="https://img.shields.io/crates/v/chunkr.svg" alt="Crates.io"></a>
    <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT"></a>
  </p>
</div>

---

**Chunkr** (`chunkr-rs` on PyPI, `import chunkr`) splits documents and text into chunks.
The engine is written in Rust, with Python bindings through PyO3, a CLI, and a
WebAssembly build. It reads plain text, Markdown, source code, tables, JSON, HTML, and
PDFs, and ships 22 chunkers, including Late Chunking, tree-sitter AST code splitting,
and parent-child (small-to-big) trees.

Measured on an Apple M4 (median of 15 runs): the recursive splitter processes prose at
2,245 MB/s, against 747 MB/s for LangChain's `RecursiveCharacterTextSplitter`. See
[benchmarks](benchmarks/performance.md) for the full results and the raw run files.

/// tip | Package Names
- **Python (pip)**: `pip install chunkr-rs` then `import chunkr`
- **Rust (cargo)**: `cargo add chunkr` then `use chunkr::prelude::*;`
- **WebAssembly (npm)**: `npm install chunkr-wasm` then `import { RecursiveChunker } from "chunkr-wasm"`
///

---

## What it does

<div class="grid cards" markdown>

-   :material-speedometer: **Rust core, Python bindings**

    ---

    SIMD separator scanning and zero-copy `&str` slicing in Rust. Python calls go
    through PyO3, with the GIL released for batch work.

-   :material-brain: **22 chunkers**

    ---

    Recursive, Token BPE, Hugging Face tokenizers, Markdown breadcrumbs, tree-sitter
    AST, table header preservation, Late Chunking, and parent-child trees.

-   :material-file-pdf-box: **Native PDF extraction**

    ---

    The built-in `lopdf` backend reads a 2,066-page book at 2,940 pages/s on the Apple
    M4 benchmark, against 830 pages/s for PyMuPDF and 175 pages/s for pypdf.

-   :material-bridge: **LangChain and LlamaIndex exports**

    ---

    `chunkr.to_langchain(chunks)` returns `langchain_core.documents.Document` objects
    and `chunkr.to_llamaindex(chunks)` returns `llama_index.core.schema.TextNode`
    objects, with no re-chunking step in between.

</div>

---

## Comparison

| Capability | Chunkr | LangChain splitters | LlamaIndex parsers | Chonkie | Semchunk |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Core implementation | Rust with PyO3 bindings | Python | Python | Python with Rust core | Python |
| Recursive prose throughput | 2,245 MB/s | 747 MB/s | 10 MB/s (sentence splitter) | 222 MB/s | 41 MB/s |
| Fixed-width splitting | 760 MB/s | 1.5 MB/s | not measured | 23 MB/s | not measured |
| Parallel batch API | `par_chunk_documents`, `par_chunk_texts` (Rayon, GIL released) | none | none | none | none |
| Late Chunking | built in | no | experimental | no | no |
| Tree-sitter AST chunking | Python and Rust | no | no | no | no |
| Native PDF extraction | built in | via `pypdf` or PyMuPDF | via `pypdf` | no | no |
| LangChain / LlamaIndex export | built in | n/a | n/a | no | no |

Numbers are from the same machine and run as the throughput table in
[benchmarks](benchmarks/performance.md). Chunkr's `TokenChunker` is slower than
Chonkie's (37 MB/s against 153 MB/s); the results file lists every case.

---

## Code examples

=== "Python"

    ```python
    import chunkr

    chunker = chunkr.RecursiveChunker(chunk_size=500, overlap=50)
    docs = chunker.chunk("Large document content goes here...")

    for doc in docs:
        print(doc.content, doc.metadata)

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
    chunkr input.txt -s recursive -c 500 -o 50 -f jsonl > chunks.jsonl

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

## Architecture

```mermaid
graph TD
    A["Input: text, PDF, code, Markdown, tables"] --> B["Ingestion layer"]
    B --> C["SIMD scanner and token windowing (Rust core)"]

    subgraph "Chunkers"
        C --> D1["Recursive / Sentence / Paragraph"]
        C --> D2["OpenAI BPE / HF tokenizer"]
        C --> D3["Late Chunking (span snapper)"]
        C --> D4["Tree-sitter AST (Rust/Python)"]
        C --> D5["Tables and Markdown breadcrumbs"]
    end

    D1 & D2 & D3 & D4 & D5 --> E["Rayon thread pool"]
    E --> F["ChunkPipeline (dedup, pack, SHA-256)"]

    subgraph "Bindings"
        F --> G1["Python (PyO3, chunkr-rs)"]
        F --> G2["Rust crate (chunkr)"]
        F --> G3["WebAssembly (chunkr-wasm)"]
        F --> G4["CLI binary"]
    end

    G1 --> H1["LangChain Documents / ChunkrTextSplitter"]
    G1 --> H2["LlamaIndex TextNodes / ChunkrNodeParser"]
    G1 --> H3["Plain dicts / JSON"]
    G3 --> H4["MCP server (chunkr-mcp)"]
```

---

## Where to go next

- [Installation Guide](getting-started/installation.md): pre-built wheels, crates, npm package, or build from source.
- [Quickstart](getting-started/quickstart.md): runnable examples for Python, Rust, and WebAssembly.
- [Choosing a Strategy](guides/strategies-overview.md): which chunker fits which input.
- [Benchmarks & Evaluation](benchmarks/performance.md): throughput, PDF, retrieval, and audio results with the commands to reproduce them.
