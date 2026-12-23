# RAG & Advanced Chunking

Modern Retrieval-Augmented Generation (RAG) pipelines require advanced strategies beyond basic character splitting to maximize context retrieval accuracy and answer quality.

---

## HierarchicalChunker (Small-to-Big Retrieval)

Small-to-big retrieval resolves the fundamental tradeoff in RAG:
- **Small chunks** (e.g. 200–300 chars) achieve high semantic matching precision in vector search.
- **Large chunks** (e.g. 1,000–1,500 chars) provide sufficient context for LLMs to generate accurate answers without hallucinations.

`HierarchicalChunker` produces linked parent-child relationships in a single native pass.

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

Traditional chunking splits text **before** embedding generation, meaning each chunk is embedded in isolation and loses global document context.

**Late Chunking** encodes the entire document through the transformer embedding model first. Then, `LateChunker` snaps exact token span boundaries for each chunk and computes mean-pooled chunk embeddings directly from full-document representations:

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

The `SemanticChunker` groups consecutive sentences based on embedding cosine similarity distances. When the semantic distance between adjacent sentences crosses a threshold percentile, a new chunk boundary is formed:

```python
import chunkr

# Threshold strategies: percentile, standard_deviation, interquartile
semantic_chunker = chunkr.SemanticChunker(
    threshold_percentile=90.0,
    buffer_size=1
)

docs = semantic_chunker.chunk(text)
```

---

## ContextualChunker

Inspired by Anthropic's Contextual Retrieval technique, `ContextualChunker` enriches isolated chunks by prefixing them with a concise situational summary of the overall document. This guarantees that retrieved chunks remain intelligible when reviewed out of order:

```python
import chunkr

contextual_chunker = chunkr.ContextualChunker(
    chunk_size=500,
    overlap=50,
    document_title="Q3 2026 Financial Highlights",
    context_preface="This chunk is from the quarterly earnings report discussing European operating margins."
)

docs = contextual_chunker.chunk(text)
print(docs[0].content)  # Prefaced with contextual summary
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
    hotspot_sentences=1,   # Fine-grained sizing around matches
    context_sentences=3    # Coarser sizing for background context
)

docs = query_chunker.chunk(document_text)
```

---

## PropositionChunker

Complex sentences often contain multiple independent factual claims. `PropositionChunker` splits multi-clause sentences into atomic propositions while propagating the grammatical subject, ideal for automated fact-checking and precision Q&A systems:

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

The `AgenticChunker` analyzes discourse markers, topic shifts, and transition phrases to segment multi-topic documents along cohesive thematic boundaries:

```python
import chunkr

agentic = chunkr.AgenticChunker(
    min_chars=150,
    max_chars=1200
)

docs = agentic.chunk(meeting_notes_or_dialogue)
```
