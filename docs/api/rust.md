# Rust API Reference

Complete reference for the `chunkr` Rust crate and its prelude exports.

---

## Crate Prelude

The most ergonomic way to use Chunkr in Rust is importing the prelude:

```rust
use chunkr::prelude::*;
```

This brings all core traits, chunkers, loaders, pipeline stages, and data structures into scope.

---

## Core Traits & Structures

### `Document`
The fundamental document struct containing text content and metadata:

```rust
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Document {
    pub content: String,
    pub metadata: HashMap<String, serde_json::Value>,
}

impl Document {
    pub fn new(content: impl Into<String>) -> Self;
    pub fn with_metadata(content: impl Into<String>, metadata: HashMap<String, Value>) -> Self;
}
```

### `Chunker` Trait
The common trait implemented by all chunking algorithms:

```rust
pub trait Chunker {
    fn chunk(&self, text: &str) -> Result<Vec<Document>, ChunkrError>;
    fn chunk_documents(&self, docs: &[Document]) -> Result<Vec<Document>, ChunkrError>;
}
```

---

## Chunking Implementations

### `RecursiveChunker`
```rust
let chunker = RecursiveChunker::new()
    .with_chunk_size(1000)
    .with_overlap(150)
    .with_separators(vec!["\n\n".into(), "\n".into(), " ".into()]);

let chunks = chunker.chunk(text)?;
```

### `TokenChunker`
```rust
let chunker = TokenChunker::new("cl100k_base")?
    .with_chunk_size(512)
    .with_overlap(50);

let chunks = chunker.chunk(text)?;
let token_count = chunker.count_tokens("Sample string")?;
```

### `HFTokenChunker`
```rust
let chunker = HFTokenChunker::from_file("tokenizer.json", 512, 50)?;
let chunks = chunker.chunk(text)?;
```

### `AstCodeChunker`
```rust
let chunker = AstCodeChunker::new(AstLanguage::Rust)
    .with_max_chunk_size(1500);

let chunks = chunker.chunk(code)?;
```

### `MarkdownChunker`
```rust
let chunker = MarkdownChunker::new()
    .with_chunk_size(800)
    .with_overlap(100);

let chunks = chunker.chunk(markdown)?;
```

### `TableChunker`
```rust
let chunker = TableChunker::new()
    .with_rows_per_chunk(Some(10))
    .with_overlap_rows(1);

let chunks = chunker.chunk(table_text)?;
```

### `LateChunker`
```rust
let chunker = LateChunker::new()
    .with_chunk_size(400)
    .with_overlap(40);

let chunks = chunker.chunk(text)?;
```

### `HierarchicalChunker`
```rust
let hier = HierarchicalChunker::with_sizes(
    1200, // parent_size
    120,  // parent_overlap
    300,  // child_size
    30    // child_overlap
)?;

let pairs = hier.chunk_hierarchical(text)?;
let tree = hier.chunk_tree(text)?;
```

---

## Loaders & Streaming

### `PDFLoader`
```rust
let loader = PDFLoader::new();

// Load entire document text
let text = loader.load_text_from_file("document.pdf")?;

// Load pages as Document objects
let pages = loader.load_pages_from_file("document.pdf")?;

// Load from in-memory byte slice
let in_memory_pages = loader.load_pages_from_bytes(&pdf_bytes)?;
```

### `StreamChunker`
```rust
let streamer = StreamChunker::new(1000, 150)?;

let iter = streamer.chunk_file("large_file.txt")?;
for chunk_result in iter {
    let chunk = chunk_result?;
    println!("Chunk: {}", chunk.content.len());
}
```

---

## Post-Processing Pipeline

### `ChunkPipeline`
```rust
let pipeline = ChunkPipeline::new()
    .filter_min_characters(30)
    .filter_min_alpha_ratio(0.5)
    .deduplicate_exact(true)
    .pack(1200)
    .enrich_metadata()
    .with_id_prefix("doc_");

let processed_chunks = pipeline.process(raw_chunks);
```

---

## Error Handling

### `ChunkrError`
```rust
#[derive(Debug, thiserror::Error)]
pub enum ChunkrError {
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),
    #[error("Tokenization error: {0}")]
    Tokenization(String),
    #[error("PDF parsing error: {0}")]
    Pdf(String),
    #[error("Invalid configuration: {0}")]
    InvalidConfig(String),
    #[error("AST parsing error: {0}")]
    Ast(String),
}
```
