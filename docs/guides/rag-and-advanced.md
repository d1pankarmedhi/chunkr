# RAG & Advanced Chunking

These chunkers trade some speed for retrieval quality or structure.

---

## HierarchicalChunker (Small-to-Big Retrieval)

Small-to-big retrieval splits the retrieval unit from the generation unit:
- **Small chunks** (200 to 300 characters, for example) match queries closely in vector search.
- **Large chunks** (1,000 to 1,500 characters, for example) give the LLM enough surrounding text to answer.

`HierarchicalChunker` produces linked parent-child pairs in one native pass.

```python
import chunkr

hier_chunker = chunkr.HierarchicalChunker(
    parent_size=1200,
    parent_overlap=120,
    child_size=300,
    child_overlap=30
)

# 1. Flat list of parent-child pairs
# Returns: List[{"parent": Document, "children": List[Document]}]
pairs = hier_chunker.chunk_hierarchical(document_text)

for pair in pairs:
    parent = pair["parent"]
    children = pair["children"]
    print(f"Parent ({len(parent.content)} chars) has {len(children)} children.")

# 2. Nested multi-level tree structure
tree = hier_chunker.chunk_tree(document_text)
```

---

## LateChunker (Full-Document Contextual Embeddings)

Chunking before embedding encodes each chunk on its own, without the surrounding
document. **Late Chunking** runs the embedding model over the whole document first, then
`LateChunker` snaps token span boundaries for each chunk and mean-pools the chunk vector
from the full-document hidden states:

```mermaid
graph LR
    A["Full Document Text"] --> B["Transformer Embedding Model"]
    B --> C["Full Document Hidden States"]
    D["LateChunker Token Boundaries"] --> E["Mean-Pooling Span Slices"]
    C --> E
    E --> F["Full-Context Chunk Embeddings"]
```

### Python End-to-End Implementation

```python
import chunkr
import torch
from transformers import AutoTokenizer, AutoModel

# 1. Load your favorite embedding model (e.g., Jina, BAAI, or Nomic)
model_name = "jinaai/jina-embeddings-v2-base-en"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name)

# 2. Extract full document token hidden states
inputs = tokenizer(full_document_text, return_tensors="pt")
with torch.no_grad():
    outputs = model(**inputs)
    token_embeddings = outputs.last_hidden_state[0].tolist()

# 3. Compute late chunk boundaries and pool embeddings
late = chunkr.LateChunker(chunk_size=400, overlap=40)
chunks = late.chunk(full_document_text)

# Snaps token offsets and averages token vectors within each chunk boundary
chunk_embeddings = late.pool_embeddings(token_embeddings, chunks)

print(f"Generated {len(chunks)} chunks with shape {len(chunk_embeddings)}x{len(chunk_embeddings[0])}")
```

---

## SemanticChunker

`SemanticChunker` groups consecutive sentences by embedding similarity. A chunk boundary
is placed where the distance between adjacent sentences crosses a threshold percentile:

```python
import chunkr

# Place a boundary where cosine distance exceeds the 90th percentile
semantic_chunker = chunkr.SemanticChunker(
    percentile=90.0,
    min_size=100,
    max_size=2000,
    buffer_size=1
)

docs = semantic_chunker.chunk(text)
```

---

## ContextualChunker

Following Anthropic's Contextual Retrieval technique, `ContextualChunker` prefixes each
chunk with document-level context extracted from the source text itself (document title,
section breadcrumb when present, and chunk position), capped at `max_context_chars`, so a
chunk read on its own still says what document it came from:

```python
import chunkr

contextual_chunker = chunkr.ContextualChunker(
    chunk_size=1000,
    overlap=200,
    max_context_chars=200
)

docs = contextual_chunker.chunk(text)
print(docs[0].content)  # Prefaced with auto-extracted context
```

---

## QueryAwareChunker

`QueryAwareChunker` dynamically alters chunk granularity based on search query intent:
- Chunks containing query keywords ("hotspots") are split into tight, focused segments.
- Surrounding background content is grouped into broader, contextual segments.

```python
import chunkr

query_chunker = chunkr.QueryAwareChunker(
    query="vector database performance",
    hotspot_sentences=2,   # Fine-grained sizing around matches
    context_sentences=5    # Coarser sizing for background context
)

docs = query_chunker.chunk(document_text)
```

---

## PropositionChunker

A multi-clause sentence often carries several independent claims. `PropositionChunker`
splits clauses into one proposition per chunk and carries the grammatical subject across
the clauses, which suits fact-checking and precision Q&A:

```python
import chunkr

prop_chunker = chunkr.PropositionChunker()
docs = prop_chunker.chunk(
    "Marie Curie was a Polish-French physicist who discovered radium and won two Nobel Prizes."
)

for d in docs:
    print("Proposition:", d.content)
# Proposition: Marie Curie was a Polish-French physicist.
# Proposition: Marie Curie discovered radium.
# Proposition: Marie Curie won two Nobel Prizes.
```

---

## AgenticChunker

`AgenticChunker` splits multi-topic documents at discourse markers, transition phrases,
and topic shifts:

```python
import chunkr

agentic = chunkr.AgenticChunker(
    min_chars=150,
    max_chars=1200
)

docs = agentic.chunk(meeting_notes_or_dialogue)
```
