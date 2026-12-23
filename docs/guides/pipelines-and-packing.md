# Pipelines & Packing

Chunking leaves short fragments, duplicate headers, and boilerplate behind. `ChunkPacker`
and `ChunkPipeline` clean, deduplicate, and merge chunks before embedding.

---

## ChunkPacker (Greedy Bin-Packing)

When documents are split on headings or paragraphs, many chunks come out tiny (a
one-line header, a brief note). Embedding each one separately spends vector store rows
and embedding calls on fragments.

`ChunkPacker` merges adjacent small chunks until the next one would pass the character
budget:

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

`ChunkPipeline` chains post-processing steps:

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
