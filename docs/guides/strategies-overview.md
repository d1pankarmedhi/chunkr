# Choosing a Chunking Strategy

Selecting the right chunking strategy directly determines downstream retrieval accuracy, context fidelity, and embedding costs in RAG systems.

---

## 🧭 Decision Guide

| If your document or use-case is... | Recommended Chunker | Why? |
| :--- | :--- | :--- |
| **General prose, articles, books, reports** | `RecursiveChunker` | SIMD-accelerated splitting along natural separators (`\n\n`, `\n`, space). High throughput and natural boundaries. |
| **Strict token limits for OpenAI models** | `TokenChunker` | Exact BPE token bounds (`cl100k_base`, `o200k_base`) ensuring zero token budget overflows. |
| **Open-source LLMs (Llama 3, Mistral, Qwen, BGE)** | `HFTokenChunker` | Tokenizes directly against any Hugging Face `tokenizer.json` model file. |
| **Small-to-Big RAG Architectures** | `HierarchicalChunker` | Generates tight child chunks for high-relevance vector matching while preserving large parent context for LLM generation. |
| **Preserving full-document context in embeddings** | `LateChunker` | Embeds the full document first; calculates token boundaries and mean-pools vectors with bidirectional context. |
| **Markdown docs, specifications, blogs** | `MarkdownChunker` | Parses header hierarchies (`#` through `######`) and injects breadcrumb paths into metadata. |
| **Codebases (Python, Rust, JS, Go, SQL)** | `AstCodeChunker` or `CodeChunker` | Tree-sitter AST parses syntax boundaries (functions, classes) without splitting mid-statement. |
| **Financial tables, CSVs, TSVs, Markdown tables** | `TableChunker` | Keeps tabular structure intact and automatically duplicates header rows on split chunks. |
| **Legal contracts, claim verification, QA** | `PropositionChunker` | Breaks complex multi-fact sentences into atomic, self-contained factual propositions. |
| **Dense documents needing standalone context** | `ContextualChunker` | Injects Anthropic-style situational document prefaces into each chunk for independent semantic clarity. |
| **Search-time dynamic sizing** | `QueryAwareChunker` | Dynamically produces tight high-resolution chunks around query keywords and broader context elsewhere. |
| **Multi-gigabyte log files, dumps, stdin** | `StreamChunker` | Constant-memory sliding-window streaming for multi-GB inputs without out-of-memory errors. |
| **Production cleanup & token packing** | `ChunkPipeline` | Composable quality filtering, exact deduplication, chunk bin-packing, and SHA-256 ID generation. |

---

## 📊 Summary of Strategies by Category

### 1. Text & Natural Language
- **`RecursiveChunker`**: High-speed recursive splitter following semantic punctuation and whitespace.
- **`SentenceChunker`**: Multi-byte UTF-8 sentence boundary detector with abbreviation guards (`Dr.`, `U.S.`, `e.g.`, decimals).
- **`ParagraphChunker`**: Groups paragraphs separated by double linebreaks (`\n\n`).
- **`CharacterChunker`**: Blazingly fast fixed-size character splitter (300+ MB/s).
- **`WordChunker`**: Word-count based splitting.

### 2. Token-Accurate Splitters
- **`TokenChunker`**: Native Rust BPE tokenization using `tiktoken-rs`.
- **`HFTokenChunker`**: Universal Hugging Face tokenizer supporting Llama, Mistral, BERT, and custom models.

### 3. Code & Structural Formats
- **`AstCodeChunker`**: Tree-sitter AST parser for Python and Rust syntax.
- **`CodeChunker`**: Regex-based syntactic splitter for JS, TS, Go, C++, SQL, Rust, and Python.
- **`MarkdownChunker`**: Preserves headings and metadata breadcrumbs.
- **`TableChunker`**: Tabular splitting with header row duplication.
- **`JsonChunker`**: Structure-aware JSON tree chunker.
- **`HtmlChunker`**: DOM element boundary parser.

### 4. Advanced RAG & Retrieval
- **`HierarchicalChunker`**: Small-to-big parent-child chunk trees.
- **`LateChunker`**: Full-document context with token span snapping and embedding pooling.
- **`ContextualChunker`**: Document preface injection for isolated chunks.
- **`QueryAwareChunker`**: Adaptive hotspot vs context sizing.
- **`AgenticChunker`**: Discourse transition topic segmentation.
- **`PropositionChunker`**: Atomic factual claim extraction.

### 5. Ingestion & Optimization
- **`PDFLoader`**: High-speed native PDF parsing (~700 pgs/s).
- **`DirectoryLoader`**: Batch ingestion with file-extension auto-routing.
- **`StreamChunker`**: Constant-memory streaming.
- **`ChunkPacker`**: Bin-packs small adjacent chunks into token budget blocks.
- **`ChunkPipeline`**: Quality filters, deduplication, packing, and hashing.
