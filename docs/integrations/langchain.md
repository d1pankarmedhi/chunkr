# LangChain Integration

Chunkr ships a native LangChain `TextSplitter`, plus direct converters for moving
Chunkr `Document`s into existing LangChain pipelines.

---

## Native adapter: `langchain-chunkr-rs`

`langchain-chunkr-rs` is live at 0.1.0 on PyPI. It pulls in `chunkr-rs`,
`langchain-core`, and `langchain-text-splitters`:

```bash
pip install langchain-chunkr-rs
```

The `chunkr-rs[langchain]` extra is not in `chunkr-rs` 1.7.0 yet; it resolves the
adapter from the next `chunkr-rs` release onward:

```bash
pip install "chunkr-rs[langchain]"  # available after the next chunkr-rs release
```

`ChunkrTextSplitter` subclasses `langchain_text_splitters.TextSplitter`, so it
drops into any place that accepts a LangChain splitter (`split_documents`,
`create_documents`, `transform_documents`, and the async path inherited from the
base class):

```python
from langchain_core.documents import Document
from langchain_chunkr_rs import ChunkrTextSplitter

splitter = ChunkrTextSplitter(chunk_size=800, chunk_overlap=100)

chunks = splitter.split_documents(
    [Document(page_content=text, metadata={"source": "handbook.md"})]
)
print(chunks[0].page_content)
print(chunks[0].metadata)
# {'source': 'handbook.md', 'doc_index': 0, 'chunk_index': 0, 'length': ...}
```

Every output document carries its input document's metadata plus the chunkr
chunk metadata (`chunk_index`, `length`, `doc_index`, and strategy-specific
fields such as `header_path` for Markdown or table spans for tables).
`add_start_index=True` is supported and adds `start_index` (the character offset
of the chunk in its source text).

### Strategies

| `strategy` | chunkr chunker | `chunk_size` / `chunk_overlap` meaning |
| :--- | :--- | :--- |
| `recursive` (default) | `RecursiveChunker` | characters / chars. Optional `separators=[...]`. |
| `markdown` | `MarkdownChunker` | characters / chars. Adds `header_path`, `headers`. |
| `token` | `TokenChunker` | BPE tokens / tokens. Set `encoding="o200k_base"` etc. |
| `code` | `CodeChunker` | characters / chars. Set `language="python"`. |
| `html` | `HtmlChunker` | characters / chars. |
| `json` | `JsonChunker` | max characters / unused. |
| `table` | `TableChunker` | characters / pass `rows_per_chunk` and `format` via `chunker_options`. |
| `character` | `CharacterChunker` | characters / chars. |
| `word` | `WordChunker` | words / words. |

```python
from langchain_chunkr_rs import ChunkrTextSplitter

markdown = ChunkrTextSplitter(
    chunk_size=800, chunk_overlap=80, strategy="markdown",
    chunker_options={"include_header_in_content": False},
)
tokens = ChunkrTextSplitter(
    chunk_size=512, chunk_overlap=50, strategy="token", encoding="cl100k_base"
)
python_code = ChunkrTextSplitter(
    chunk_size=1500, chunk_overlap=200, strategy="code", language="python"
)
```

`chunker_options` forwards extra keyword arguments to the chunkr chunker
constructor. `length_function` and `strip_whitespace` are accepted for LangChain
compatibility but do not change boundaries, because chunkr measures and splits
natively.

---

## End-to-end recipe: PDF to Chroma vector store

```bash
pip install "chunkr-rs[pdf]" langchain-chunkr-rs langchain-community langchain-openai chromadb
```

```python
import chunkr
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_chunkr_rs import ChunkrTextSplitter

# 1. Native PDF loading, page-level Documents
pages = chunkr.PDFLoader().load_pages("quarterly_report.pdf")

# 2. Convert Chunkr pages to LangChain Documents
inputs = [
    Document(page_content=page.content, metadata=page.metadata)
    for page in pages
]
# (or use chunkr.to_langchain(pages))

# 3. Split in one batched Rust call with per-chunk metadata preserved
splitter = ChunkrTextSplitter(chunk_size=800, chunk_overlap=100)
chunks = splitter.split_documents(inputs)

# 4. Ingest into Chroma
vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=OpenAIEmbeddings(model="text-embedding-3-small"),
    persist_directory="./chroma_db",
)

retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
for doc in retriever.invoke("What was the annual recurring revenue?"):
    print(doc.page_content, doc.metadata)
```

---

## Direct converters (no adapter package)

The core wheel also converts individual `chunkr.Document` objects without extra
dependencies. The framework packages must already be installed.

### Batch conversion with `chunkr.to_langchain`

```python
import chunkr

chunks = chunkr.RecursiveChunker(chunk_size=500, overlap=50).chunk("Document content...")
langchain_docs = chunkr.to_langchain(chunks)
```

### Instance methods on `Document`

```python
import chunkr

chunk = chunkr.Document("Text snippet", {"page": 1})
lc_doc = chunk.to_langchain()
back_to_chunkr = chunkr.Document.from_langchain(lc_doc)

# List-level reverse conversion (accepts a Python list)
docs = chunkr.from_langchain([lc_doc])
```

Converters are eager and preserve `page_content` plus JSON-compatible metadata.
Use the adapter package when you want a LangChain-native splitter with chunk
metadata, `doc_index`, and `add_start_index` support.
