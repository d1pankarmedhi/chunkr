# Code & Structural Chunking

Fixed-width splitting cuts through functions, headings, and table rows. These chunkers
split at the structure of the format instead.

---

## AstCodeChunker (Tree-sitter Syntax)

`AstCodeChunker` parses source code with [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) grammars compiled into the binary and splits at syntactic boundaries:
- Functions and methods
- Class definitions and structs
- Top-level modules and blocks

### Supported AST Languages
- `python`
- `rust`

```python
import chunkr

# Chunk Python code along AST boundaries
ast_chunker = chunkr.AstCodeChunker(
    language="python",
    max_chunk_size=1500
)

code = """
import math

def calculate_hypotenuse(a: float, b: float) -> float:
    \"\"\"Calculates hypotenuse length.\"\"\"
    return math.sqrt(a**2 + b**2)

class VectorEngine:
    def __init__(self, dimension: int):
        self.dim = dimension
        
    def index(self, vector: list):
        pass
"""

chunks = ast_chunker.chunk(code)
for c in chunks:
    print("--- AST Chunk ---")
    print(c.content)
    print("Metadata:", c.metadata)
```

---

## CodeChunker (Multi-Language)

For codebases in several languages, `CodeChunker` splits on per-language regex boundary patterns:
- Python (`def`, `class`, decorators)
- Rust (`fn`, `struct`, `enum`, `impl`)
- JavaScript & TypeScript (`function`, `class`, arrow functions, `export`)
- Go (`func`, `type`, `struct`)
- C / C++ (`class`, `struct`, functions, namespaces)
- SQL (`SELECT`, `CREATE TABLE`, `INSERT`, `WITH`)

```python
import chunkr

chunker = chunkr.CodeChunker(
    language="typescript",
    chunk_size=1000,
    overlap=100
)

docs = chunker.chunk(typescript_source_code)
```

---

## MarkdownChunker (with Header Breadcrumbs)

The `MarkdownChunker` splits on Markdown headings (`#` through `######`) and writes a
hierarchical `header_path` breadcrumb to each chunk's metadata:

```python
import chunkr

md = """
# API Documentation

## Authentication
To authenticate requests, include a Bearer token in the header.

### API Keys
Generate API keys from your developer dashboard.
Do not commit keys to public repositories.

## Rate Limits
Requests are limited to 100 requests per minute.
"""

chunker = chunkr.MarkdownChunker(chunk_size=120, overlap=20)
chunks = chunker.chunk(md)

for c in chunks:
    print(f"[{c.metadata.get('header_path')}] -> {c.content.strip()[:40]}...")
```

Output:
```
[API Documentation > Authentication > API Keys] -> Generate API keys from your developer...
[API Documentation > Rate Limits] -> Requests are limited to 100 requests per minute...
```

---

## TableChunker (Table Header Preservation)

A table split by rows loses its column headers after the first chunk, leaving values
with no column names. `TableChunker` splits rows and **repeats the header rows** on every
chunk:

```python
import chunkr

table_text = """| Timestamp | User | Action | Status |
|---|---|---|---|
| 2026-09-10 10:00 | Alice | Login | Success |
| 2026-09-10 10:02 | Bob | Export | Success |
| 2026-09-10 10:05 | Charlie | Upload | Failure |
| 2026-09-10 10:08 | Dave | Query | Success |
| 2026-09-10 10:12 | Eve | Logout | Success |"""

chunker = chunkr.TableChunker(
    rows_per_chunk=2,
    overlap_rows=0
)

table_chunks = chunker.chunk(table_text)
for i, chunk in enumerate(table_chunks):
    print(f"=== Chunk {i+1} ===")
    print(chunk.content)
```

Both chunks retain the table header (`| Timestamp | User | Action | Status |`) and markdown separator line (`|---|---|...`).

---

## JsonChunker

`JsonChunker` splits JSON payloads into fragments that still parse:

```python
import chunkr

json_str = '{"users": [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}], "metadata": {"version": 1}}'
chunker = chunkr.JsonChunker(max_characters=100)
json_chunks = chunker.chunk(json_str)
```

---

## HtmlChunker

`HtmlChunker` splits HTML at block-level tags (`<article>`, `<section>`, `<div>`, `<p>`,
`<table>`):

```python
import chunkr

html_chunker = chunkr.HtmlChunker(chunk_size=500, overlap=50)
html_docs = html_chunker.chunk(html_page_source)
```
