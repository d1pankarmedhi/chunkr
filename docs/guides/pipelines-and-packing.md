# Pipelines & Packing

Raw text chunking often creates noise: ultra-short residual chunks, duplicate headers, or boilerplate. Chunkr provides composable post-processing optimizers to clean, deduplicate, and bin-pack chunks before embedding.

---

## ChunkPacker (Greedy Bin-Packing)

When documents are split along semantic headers or paragraphs, many chunks end up tiny (e.g. single-line headers or brief notes). Embedding each small chunk individually wastes vector database storage and increases embedding model costs.

`ChunkPacker` greedily merges small adjacent chunks together until a maximum budget threshold is reached:

```python
import chunkr

chunker = chunkr.RecursiveChunker(chunk_size=300, overlap=30)
raw_chunks = chunker.chunk(text)
print(f"Raw chunks: {len(raw_chunks)}")

# Pack small chunks into larger ~1,000-character blocks
packer = chunkr.ChunkPacker(max_characters=1000)
packed_chunks = packer.pack(raw_chunks)
print(f"Packed chunks: {len(packed_chunks)}")
```

---

## ChunkPipeline (Composable Processing)

The `ChunkPipeline` allows you to chain multiple post-processing steps into a single fluent pipeline:

1. **Length Filtering**: Discard fragments that are too short to hold meaningful semantic context.
2. **Quality Filtering**: Remove chunks dominated by punctuation, numbers, or low alphabetic character density.
3. **Deduplication**: Eliminate duplicate chunks (e.g. repeated page footers, copyright disclaimers).
4. **Packing**: Combine small chunks up to a target size.
5. **Enrichment**: Generate deterministic SHA-256 chunk IDs and metadata timestamps.

### Python Usage

```python
import chunkr

# Build the transformation pipeline
pipeline = (
    chunkr.ChunkPipeline()
    .filter_min_chars(30)               # Drop chunks with fewer than 30 characters
    .filter_min_alpha_ratio(0.5)        # Drop noise with <50% alphabetical characters
    .deduplicate(exact=True)            # Drop exact duplicate chunks
    .pack(max_characters=1200)          # Bin-pack adjacent small chunks
    .enrich(id_prefix="kb_doc_")        # Generate SHA-256 ID hashes with prefix
)

raw_chunks = chunkr.RecursiveChunker(chunk_size=400, overlap=40).chunk(document_text)

# Execute pipeline
clean_chunks = pipeline.process(raw_chunks)

for doc in clean_chunks:
    print(doc.metadata["chunk_id"], len(doc.content))
```

### Rust Usage

```rust
use chunkr::prelude::*;

let pipeline = ChunkPipeline::new()
    .filter_min_characters(30)
    .filter_min_alpha_ratio(0.5)
    .deduplicate_exact(true)
    .pack(1200)
    .enrich_metadata()
    .with_id_prefix("rust_doc_");

let processed = pipeline.process(raw_chunks);
```
