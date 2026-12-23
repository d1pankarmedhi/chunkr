# Loaders & Streaming

Native document loaders and a constant-memory stream reader for large files.

---

## PDFLoader (native PDF parsing)

`pypdf` is pure Python and parses byte arrays in a loop; PyMuPDF and Poppler need
compiled C libraries. Chunkr's `PDFLoader` uses the Rust `lopdf` crate and needs no
external binary.

On the committed benchmark (2,066-page, 19.92 MB book, Apple M4) the fast backend
extracts at 2,940 pages/s, against 830 pages/s for PyMuPDF and 175 pages/s for pypdf. The
same book finishes end to end with `RecursiveChunker` in 764 ms, against 2,546 ms for
PyMuPDF plus LangChain and 11,713 ms for pypdf plus LangChain. See
[Benchmarks](../benchmarks/performance.md) and the raw run in
`benchmarks/results/pdf-20261011-010843.json`.

The fast backend reads only part of the text in PDFs that address glyphs instead of
characters (Identity-H encoding). Install `chunkr-rs[pdf]` to get the liteparse backend,
which recovers 99.6% of the words on the same book. [Parser & OCR Backends](../backends.md)
explains the backends and the OCR gate.

### Methods

- `load(path: str) -> str`: full document text as one string.
- `load_pages(path: str) -> List[Document]`: one `Document` per page, with `page_number` in `metadata`.
- `load_document(path: str) -> Document`: all pages in one `Document`.
- `available_backends()`: names this build can use (`fast`, `auto`, `liteparse`, plus registered plugins).
- `load_pages_from_bytes(bytes_data: bytes) -> List[Document]`: pages from an in-memory buffer (API uploads, WebAssembly).

### Python usage

```python
import chunkr

loader = chunkr.PDFLoader()

# 1. Full document text
full_text = loader.load("annual_report.pdf")

# 2. One Document per page
pages = loader.load_pages("annual_report.pdf")
print(f"Loaded {len(pages)} pages.")
print(f"Page 1 metadata: {pages[0].metadata}")
# {'page_number': 1, 'source': 'annual_report.pdf'}

# 3. In-memory buffer (for example a FastAPI upload)
# pages = loader.load_pages_from_bytes(uploaded_file_bytes)

# 4. Chunk all pages across threads
chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
chunks = chunker.par_chunk_documents(pages)
```

---

## DirectoryLoader (routing by extension)

`DirectoryLoader` walks a directory, filters by extension, and sends each file to the
chunker for that type:
- `.pdf` -> `PDFLoader` + `RecursiveChunker`
- `.md` -> `MarkdownChunker`
- `.csv`, `.tsv` -> `TableChunker`
- `.py`, `.rs` -> `AstCodeChunker`
- `.json` -> `JsonChunker`
- `.html` -> `HtmlChunker`
- `.txt` and anything else -> `RecursiveChunker`

```python
import chunkr

dir_loader = chunkr.DirectoryLoader(
    extensions=["pdf", "md", "csv", "py", "rs", "txt"],
    recursive=True
)

chunks = dir_loader.load_and_chunk("./knowledge_base")
print(f"Ingested {len(chunks)} total chunks from directory.")
```

---

## StreamChunker (constant-memory streaming)

Reading a multi-gigabyte log file into a Python string allocates the whole file in RAM
before chunking starts. `StreamChunker` keeps a sliding window instead, so memory use
does not grow with file size.

### Python usage

```python
import chunkr

streamer = chunkr.StreamChunker(
    chunk_size=1000,
    overlap=150
)

for chunk in streamer.chunk_text(massive_text_string):
    process_chunk(chunk)
```

### Rust usage

```rust
use chunkr::prelude::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let streamer = StreamChunker::new(1000, 150)?;

    // Yields chunks from a file without loading the whole file into RAM
    let stream_iter = streamer.chunk_file("multi_gigabyte_dump.log")?;

    for chunk_result in stream_iter {
        let chunk = chunk_result?;
        println!("Streamed chunk ID: {}", chunk.metadata.chunk_id);
    }

    Ok(())
}
```
