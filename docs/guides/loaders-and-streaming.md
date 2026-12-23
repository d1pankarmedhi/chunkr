# Loaders & Streaming

Chunkr provides high-speed native document loaders and constant-memory streaming utilities designed to handle large-scale document collections and multi-gigabyte files.

---

## PDFLoader (Native High-Speed Parsing)

Traditional PDF ingestion in Python relies on `pypdf` (which is pure Python and slow) or PyMuPDF/Poppler (which introduce external binary dependencies).

Chunkr provides a built-in Rust PDF parser based on `lopdf`. It delivers **~700 pages per second (measured)** — **13.2x faster than `pypdf`** (measured) and **1.5x faster than PyMuPDF** (measured).

### Methods

- `load_text(path: str) -> str`: Extracts the full text of the entire document as a single string.
- `load_pages(path: str) -> List[Document]`: Extracts each page as an independent `Document` object with `page_number` in `metadata`.
- `load_pages_from_bytes(bytes_data: bytes) -> List[Document]`: Extracts pages from an in-memory byte buffer (ideal for API uploads or WebAssembly).

### Python Usage

```python
import chunkr

loader = chunkr.PDFLoader()

# 1. Extract full document text in one fast call
full_text = loader.load_text("annual_report.pdf")

# 2. Extract page-by-page Document objects
pages = loader.load_pages("annual_report.pdf")
print(f"Loaded {len(pages)} pages.")
print(f"Page 1 metadata: {pages[0].metadata}")
# {'page_number': 1, 'source': 'annual_report.pdf'}

# 3. In-memory buffer extraction (e.g. from FastAPI file upload)
# pages = loader.load_pages_from_bytes(uploaded_file_bytes)

# 4. Multi-threaded batch chunking across all pages
chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
chunks = chunker.par_chunk_documents(pages)
```

---

## DirectoryLoader (Auto-Routing Ingestion)

The `DirectoryLoader` scans directories recursively, filters files by extension, and automatically routes each file to its optimal chunker:
- `.pdf` ➔ `PDFLoader` + `RecursiveChunker`
- `.md` ➔ `MarkdownChunker`
- `.csv`, `.tsv` ➔ `TableChunker`
- `.py`, `.rs` ➔ `AstCodeChunker`
- `.json` ➔ `JsonChunker`
- `.html` ➔ `HtmlChunker`
- `.txt`, other ➔ `RecursiveChunker`

```python
import chunkr

dir_loader = chunkr.DirectoryLoader(
    extensions=["pdf", "md", "csv", "py", "rs", "txt"],
    recursive=True
)

# Load and chunk all files in the target folder
chunks = dir_loader.load_and_chunk("./knowledge_base")
print(f"Ingested {len(chunks)} total chunks from directory.")
```

---

## StreamChunker (Constant-Memory Streaming)

When processing multi-gigabyte log files, database dumps, or real-time streaming sockets, loading entire documents into RAM can cause Out-Of-Memory (OOM) fatal crashes.

`StreamChunker` operates with a sliding window buffer, maintaining a **constant memory footprint** regardless of file size.

### Python Usage

```python
import chunkr

streamer = chunkr.StreamChunker(
    chunk_size=1000,
    overlap=150
)

# Stream from text or generator
for chunk in streamer.chunk_text(massive_text_string):
    process_chunk(chunk)
```

### Rust Usage

```rust
use chunkr::prelude::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let streamer = StreamChunker::new(1000, 150)?;

    // Streams chunks one-by-one from a file without loading the whole file into RAM
    let stream_iter = streamer.chunk_file("multi_gigabyte_dump.log")?;

    for chunk_result in stream_iter {
        let chunk = chunk_result?;
        println!("Streamed chunk ID: {}", chunk.metadata.chunk_id);
    }

    Ok(())
}
```
