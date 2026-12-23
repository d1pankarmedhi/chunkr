# Choosing a Chunking Strategy

The chunker decides where boundaries fall, which in turn sets what a retriever can match
and how much of the source an LLM sees in one prompt.

---

## Decision guide

| If your input is... | Chunker | How it splits |
| :--- | :--- | :--- |
| General prose, articles, books, reports | `RecursiveChunker` | Tries separators in order (`\n\n`, `\n`, space, characters) until chunks fit `chunk_size`. |
| Text bound for OpenAI token budgets | `TokenChunker` | Counts `cl100k_base`, `o200k_base`, `p50k_base`, or `r50k_base` BPE tokens exactly. |
| Text bound for an open-source model | `HFTokenChunker` | Counts tokens with the model's own `tokenizer.json`. |
| Small-to-big retrieval | `HierarchicalChunker` | Emits linked parent and child chunks in one pass. |
| Embeddings that need document context | `LateChunker` | Snaps token spans and pools full-document hidden states. |
| Markdown docs, specs, blogs | `MarkdownChunker` | Splits on headings and records the breadcrumb path in `header_path`. |
| Python or Rust source files | `AstCodeChunker` | Parses with tree-sitter and splits at function and class boundaries. |
| Source in JS, TS, Go, C++, SQL, Python, or Rust | `CodeChunker` | Splits on regex boundary patterns for the language. |
| Markdown tables, CSV, TSV | `TableChunker` | Splits rows and repeats the header row in every chunk. |
| Sentences carrying several facts | `PropositionChunker` | Splits clauses into one proposition per chunk. |
| Chunks read out of order | `ContextualChunker` | Prefixes each chunk with a supplied document title and context. |
| Query-focused search | `QueryAwareChunker` | Sizes chunks tightly near query keywords and wider elsewhere. |
| Transcript segments | `SubtitleChunker` | Splits by time window and keeps start and end times. |
| Multi-gigabyte logs, dumps, stdin | `StreamChunker` | Slides a fixed window over the input without loading it all. |
| Cleanup before embedding | `ChunkPipeline` | Filters, deduplicates, packs, and hashes chunks. |

---

## Chunkers by category

### Text and natural language

- **`RecursiveChunker`**: recursive split on an ordered separator list.
- **`SentenceChunker`**: sentence boundaries with abbreviation guards (`Dr.`, `U.S.`, `e.g.`) and decimal handling.
- **`ParagraphChunker`**: groups paragraphs separated by `\n\n`.
- **`CharacterChunker`**: fixed-width character slices (760 MB/s on the 1 MB benchmark).
- **`WordChunker`**: fixed word counts.

### Token-accurate splitters

- **`TokenChunker`**: BPE tokenization through `tiktoken-rs`.
- **`HFTokenChunker`**: any Hugging Face fast tokenizer.

### Code and structured formats

- **`AstCodeChunker`**: tree-sitter parser for Python and Rust.
- **`CodeChunker`**: regex separator splitter for JS, TS, Go, C++, SQL, Rust, and Python.
- **`MarkdownChunker`**: splits on headings and writes `header_path` metadata.
- **`TableChunker`**: row splits with the header repeated.
- **`JsonChunker`**: splits JSON payloads into parseable fragments.
- **`HtmlChunker`**: splits at block-level tags.

### RAG and retrieval

- **`HierarchicalChunker`**: parent-child chunk trees.
- **`LateChunker`**: full-document embeddings with span snapping.
- **`ContextualChunker`**: injects a supplied document context into each chunk.
- **`QueryAwareChunker`**: smaller chunks around query terms, larger ones elsewhere.
- **`AgenticChunker`**: splits on discourse markers and topic shifts.
- **`PropositionChunker`**: one factual claim per chunk.

### Ingestion and post-processing

- **`PDFLoader`**: built-in PDF extraction (2,940 pages/s on the 2,066-page benchmark).
- **`DirectoryLoader`**: recursive directory scan with routing by file extension.
- **`StreamChunker`**: fixed-window streaming.
- **`SubtitleChunker`**: time-window splits for transcripts.
- **`ChunkPacker`**: merges small adjacent chunks up to a character budget.
- **`ChunkPipeline`**: filters, deduplication, packing, and SHA-256 IDs.

---

## Where to read more

- [Text & Tokens](text-and-tokens.md) for `RecursiveChunker`, `TokenChunker`, `HFTokenChunker`, `SentenceChunker`, `ParagraphChunker`, `CharacterChunker`, and `WordChunker`.
- [Code & Structure](code-and-structure.md) for AST, regex, Markdown, table, JSON, and HTML chunkers.
- [RAG & Advanced](rag-and-advanced.md) for hierarchical, late, semantic, contextual, query-aware, proposition, and agentic chunkers.
- [Loaders & Streaming](loaders-and-streaming.md) for `PDFLoader`, `DirectoryLoader`, and `StreamChunker`.
- [Pipelines & Packing](pipelines-and-packing.md) for `ChunkPacker` and `ChunkPipeline`.
