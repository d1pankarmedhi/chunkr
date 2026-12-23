# llama-index-node-parser-chunkr-rs

A drop-in LlamaIndex `NodeParser` backed by
[chunkr](https://github.com/d1pankarmedhi/chunkr)'s Rust chunkers. Installing
this package also installs `chunkr-rs` and `llama-index-core`:

```bash
pip install llama-index-node-parser-chunkr-rs
```

## Quickstart

```python
from llama_index.core import Document
from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

parser = ChunkrNodeParser(chunk_size=1000, chunk_overlap=120)

nodes = parser.get_nodes_from_documents(
    [Document(text=markdown, metadata={"source": "runbook.md"})],
    show_progress=False,
)
print(nodes[0].text)
print(nodes[0].metadata)  # {'source': 'runbook.md', 'doc_index': 0, 'chunk_index': 0, ...}
```

It subclasses `llama_index.core.node_parser.TextSplitter`, so it can replace
`SentenceSplitter` or `MarkdownNodeParser` in an `IngestionPipeline`,
`Settings.node_parser`, or a `VectorStoreIndex` ingestion path. Async parsing
(`aget_nodes_from_documents`) and node relationships/IDs are inherited from the
base class.

## Strategies

Pass `strategy=` to use a structure-aware chunker.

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
parser = ChunkrNodeParser(
    chunk_size=800, chunk_overlap=80, strategy="markdown",
    chunker_options={"include_header_in_content": False},
)
```

Node metadata follows LlamaIndex semantics: the per-chunk metadata from chunkr
takes precedence, and `get_nodes_from_documents` merges each source document's
metadata under it. Set `include_metadata=False` on the parser if you want only
chunkr's chunk metadata.

## Ingestion pipeline

```python
from llama_index.core import Document, Settings
from llama_index.core.ingestion import IngestionPipeline
from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

parser = ChunkrNodeParser(chunk_size=1000, chunk_overlap=120)
pipeline = IngestionPipeline(transformations=[parser])
nodes = pipeline.run(documents=[Document(text=text, metadata={"source": "doc.md"})])
```

## Small-to-big

Chunkr's `HierarchicalChunker` is available directly from `chunkr`; to attach a
parent id/content to child nodes without the Python binding's read-only metadata
dict, build new chunkr documents with merged metadata:

```python
import chunkr

pairs = chunkr.HierarchicalChunker(
    parent_size=1500, parent_overlap=150, child_size=300, child_overlap=30
).chunk_hierarchical(text)
children = []
for pair in pairs:
    parent = pair["parent"]
    for child in pair["children"]:
        meta = {
            **child.metadata,
            "parent_id": parent.metadata.get("chunk_id"),
            "parent_content": parent.content,
        }
        children.append(chunkr.Document(child.content, meta))

from llama_index.core.schema import TextNode
from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

# Or convert with chunkr.to_llamaindex(children) / chunkr.to_langchain(children).
nodes = [TextNode(text=c.content, metadata=c.metadata) for c in children]
```

## Notes

- Fully local; no API keys or network calls.
- The parser passes all input nodes through one batched `chunk_documents` call.
- For PDF/Office/archives/audio loading, install the matching chunkr loaders and
  feed the resulting `Document`s to `chunkr.to_llamaindex(...)` or use chunkr's
  `Document` objects directly.
- Not affiliated with the hosted `chunkr.ai` product.

## License

MIT
