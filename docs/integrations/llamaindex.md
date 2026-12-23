# LlamaIndex Integration

Chunkr integrates seamlessly with [LlamaIndex](https://www.llamaindex.ai/), enabling direct conversion into LlamaIndex `TextNode` objects for ingestion into index pipelines, graph stores, and query engines.

---

## Zero-Copy Adapters

### 1. Batch Conversion via `chunkr.to_llamaindex`
Converts a list of Chunkr `Document` objects to a list of `llama_index.core.schema.TextNode` instances:

```python
import chunkr

chunks = chunkr.RecursiveChunker(chunk_size=500, overlap=50).chunk("Document content...")

# Convert entire list to LlamaIndex format
llamaindex_nodes = chunkr.to_llamaindex(chunks)
```

### 2. Instance Methods on `Document`

```python
import chunkr
from llama_index.core.schema import TextNode

# Chunkr -> LlamaIndex
chunk = chunkr.Document("Text snippet", {"page": 1})
node = chunk.to_llamaindex()

# LlamaIndex -> Chunkr
back_to_chunkr = chunkr.Document.from_llamaindex(node)
```

---

## End-to-End Recipe: Small-to-Big Retrieval with LlamaIndex

Small-to-big retrieval searches over tight child chunks for high semantic precision, then serves full parent context to the LLM:

```python
import chunkr
from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.core.storage.docstore import SimpleDocumentStore

# 1. Generate parent-child pairs in a single native pass
hier = chunkr.HierarchicalChunker(
    parent_size=1500,
    parent_overlap=150,
    child_size=300,
    child_overlap=30
)
pairs = hier.chunk_hierarchical(document_text)

# 2. Extract child chunks enriched with parent context metadata
child_docs = []
for pair in pairs:
    parent_doc = pair["parent"]
    for child in pair["children"]:
        child.metadata["parent_id"] = parent_doc.metadata.get("chunk_id")
        child.metadata["parent_content"] = parent_doc.content
        child_docs.append(child)

# 3. Export directly to LlamaIndex TextNodes
nodes = chunkr.to_llamaindex(child_docs)

# 4. Build VectorStoreIndex over child nodes
index = VectorStoreIndex(nodes)
query_engine = index.as_query_engine()

response = query_engine.query("Summarize the risk factors.")
print(response)
```
