# langchain-chunkr-rs

A drop-in LangChain `TextSplitter` whose boundaries, token budgets, and metadata
come from [chunkr](https://github.com/d1pankarmedhi/chunkr)'s Rust chunkers.
Installing this package also installs `chunkr-rs` and the LangChain core/text
splitters packages:

```bash
pip install langchain-chunkr-rs
```

## Quickstart

```python
from langchain_core.documents import Document
from langchain_chunkr_rs import ChunkrTextSplitter

splitter = ChunkrTextSplitter(chunk_size=1000, chunk_overlap=120)

# Plain text
pieces = splitter.split_text("...")

# Documents: each output chunk keeps the source metadata + chunkr metadata
chunks = splitter.split_documents(
    [Document(page_content=markdown, metadata={"source": "runbook.md"})]
)
print(chunks[0].metadata)  # {'source': 'runbook.md', 'doc_index': 0, 'chunk_index': 0, ...}
```

It subclasses `langchain_text_splitters.TextSplitter` (a
`BaseDocumentTransformer`), so it works anywhere a splitter is accepted,
including `split_documents`, `create_documents`, `transform_documents`, and the
async `atransform_documents` path inherited from the base class.

## Strategies

Pass `strategy=` to use a structure-aware chunker instead of the default
recursive splitter.

| `strategy` | chunkr chunker | `chunk_size` / `chunk_overlap` meaning |
| :--- | :--- | :--- |
| `recursive` (default) | `RecursiveChunker` | characters / chars. Optional `separators=[...]`. |
| `markdown` | `MarkdownChunker` | characters / chars. Adds heading metadata (`header_path`, `headers`). |
| `token` | `TokenChunker` | BPE tokens / tokens. Set `encoding="o200k_base"` etc. |
| `code` | `CodeChunker` | characters / chars. Set `language="python"`. |
| `html` | `HtmlChunker` | characters / chars. |
| `json` | `JsonChunker` | max characters / unused. |
| `table` | `TableChunker` | characters / pass `rows_per_chunk` and `format` in `chunker_options`. |
| `character` | `CharacterChunker` | characters / chars. |
| `word` | `WordChunker` | words / words. |

`chunker_options` forwards extra keyword arguments to the chunkr constructor:

```python
markdown = ChunkrTextSplitter(
    chunk_size=800, chunk_overlap=80, strategy="markdown",
    chunker_options={"include_header_in_content": False},
)
token = ChunkrTextSplitter(
    chunk_size=512, chunk_overlap=50, strategy="token", encoding="cl100k_base"
)
python_code = ChunkrTextSplitter(
    chunk_size=1500, chunk_overlap=200, strategy="code", language="python"
)
table = ChunkrTextSplitter(
    chunk_size=1200, strategy="table",
    chunker_options={"rows_per_chunk": 10, "format": "csv"},
)
```

`add_start_index=True` is supported and stamps `start_index` (the character
offset of each chunk in its source text) onto each chunk's metadata.
`length_function` and `strip_whitespace` are accepted for LangChain
compatibility but do not change boundaries: chunkr measures and splits natively.

## Migrating from LangChain splitters

```python
# Before
from langchain_text_splitters import RecursiveCharacterTextSplitter
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

# After
from langchain_chunkr_rs import ChunkrTextSplitter
splitter = ChunkrTextSplitter(chunk_size=1000, chunk_overlap=200)
```

`RecursiveCharacterTextSplitter` splits by length heuristics; `ChunkrTextSplitter`
uses chunkr's sentence-aware separator hierarchy and emits chunk metadata
(`chunk_index`, `length`, `doc_index`) alongside your own metadata.

## Notes

- Fully local; no API keys or network calls.
- Runs the same Rust chunkers as `chunkr-rs`; for PDF/Office/archives/audio
  loading, install the matching chunkr loaders and pass their documents through
  `split_documents`.
- For very large batches of documents, chunkr's direct API offers
  `par_chunk_documents` (Rayon parallel, GIL released); this splitter batches
  all input documents in one `chunk_documents` call.
- Not affiliated with the hosted `chunkr.ai` product.

## License

MIT
