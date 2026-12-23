# LlamaIndex Integration

Chunkr ships a native LlamaIndex node parser, plus direct converters for
`TextNode` output from the core wheel.

---

## Native adapter: `llama-index-node-parser-chunkr-rs`

`llama-index-node-parser-chunkr-rs` is live at 0.1.0 on PyPI. It pulls in
`chunkr-rs` and `llama-index-core`:

```bash
pip install llama-index-node-parser-chunkr-rs
```

The `chunkr-rs[llamaindex]` extra is not in `chunkr-rs` 1.7.0 yet; it resolves
the adapter from the next `chunkr-rs` release onward:

```bash
pip install "chunkr-rs[llamaindex]"  # available after the next chunkr-rs release
```

`ChunkrNodeParser` subclasses `llama_index.core.node_parser.TextSplitter`, so it
replaces `SentenceSplitter`/`MarkdownNodeParser` in `IngestionPipeline`,
`Settings.node_parser`, or direct `get_nodes_from_documents` calls:

```python
from llama_index.core import Document
from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

parser = ChunkrNodeParser(chunk_size=1000, chunk_overlap=120)

nodes = parser.get_nodes_from_documents(
    [Document(text=markdown, metadata={"source": "runbook.md"})]
)
print(nodes[0].text)
print(nodes[0].metadata)
# {'source': 'runbook.md', 'doc_index': 0, 'chunk_index': 0, 'length': ...}
```

Every node keeps its source document metadata plus chunkr's per-chunk metadata.
Chunk metadata takes precedence on key collisions, matching LlamaIndex's normal
`TextSplitter` behaviour. Source relationships, node IDs, previous/next links,
and async `aget_nodes_from_documents` are inherited from the base class.
Set `include_metadata=False` to keep only chunkr's chunk metadata.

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
from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

parser = ChunkrNodeParser(
    chunk_size=800, chunk_overlap=80, strategy="markdown",
    chunker_options={"include_header_in_content": False},
)
```

### Ingestion pipeline

```python
from llama_index.core import Document
from llama_index.core.ingestion import IngestionPipeline
from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

pipeline = IngestionPipeline(
    transformations=[ChunkrNodeParser(chunk_size=1000, chunk_overlap=120)]
)
nodes = pipeline.run(
    documents=[Document(text=text, metadata={"source": "policy.md"})]
)
```

---

## End-to-end recipe: small-to-big retrieval with LlamaIndex

`HierarchicalChunker` produces parent-child pairs in one pass. Build new chunkr
`Document`s with the merged metadata (the Python `Document.metadata` mapping is a
copy, so mutating it in place does not persist), then convert to `TextNode`s:

```python
import chunkr
from llama_index.core import Settings, VectorStoreIndex

hier = chunkr.HierarchicalChunker(
    parent_size=1500,
    parent_overlap=150,
    child_size=300,
    child_overlap=30,
)
pairs = hier.chunk_hierarchical(document_text)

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

nodes = chunkr.to_llamaindex(children)

# Configure Settings.embed_model / Settings.llm for your provider before this.
index = VectorStoreIndex(nodes)
query_engine = index.as_query_engine()
print(query_engine.query("Summarize the risk factors."))
```

---

## Direct converters (no adapter package)

The core wheel converts individual `chunkr.Document` objects without extra
dependencies. LlamaIndex must already be installed.

### Batch conversion with `chunkr.to_llamaindex`

```python
import chunkr

chunks = chunkr.RecursiveChunker(chunk_size=500, overlap=50).chunk("Document content...")
llamaindex_nodes = chunkr.to_llamaindex(chunks)
```

### Instance methods on `Document`

```python
import chunkr
from llama_index.core.schema import TextNode

chunk = chunkr.Document("Text snippet", {"page": 1})
node = chunk.to_llamaindex()
back_to_chunkr = chunkr.Document.from_llamaindex(node)

# List-level reverse conversion (accepts a Python list)
docs = chunkr.from_llamaindex([TextNode(text="example")])
```

Converters preserve `text` plus JSON-compatible metadata. Use the adapter
package when you want a LlamaIndex-native `NodeParser` with batched chunking and
per-chunk metadata.
