# Python API Reference

Classes and methods in the `chunkr` module (`chunkr-rs` on PyPI).

---

## Data Structures

### `chunkr.Document`
A chunk: its text and metadata.

```python
class Document:
    content: str
    metadata: Dict[str, Any]

    def __init__(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> None: ...
    def to_dict(self) -> Dict[str, Any]: ...
    def to_langchain(self) -> Any: ...
    @staticmethod
    def from_langchain(doc: Any) -> Document: ...
    def to_llamaindex(self) -> Any: ...
    @staticmethod
    def from_llamaindex(node: Any) -> Document: ...
```

---

## Core Text Chunkers

### `chunkr.RecursiveChunker`
```python
class RecursiveChunker:
    def __init__(
        self,
        chunk_size: int = 1000,
        overlap: int = 120,
        separators: Optional[List[str]] = None,
    ) -> None: ...

    def chunk(self, text: str) -> List[Document]: ...
    def chunk_documents(self, docs: List[Document]) -> List[Document]: ...
    def par_chunk_documents(self, docs: List[Document]) -> List[Document]: ...
    def par_chunk_texts(self, texts: List[str]) -> List[List[Document]]: ...
```

### `chunkr.CharacterChunker`
```python
class CharacterChunker:
    def __init__(self, chunk_size: int = 1000, overlap: int = 200) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

### `chunkr.WordChunker`
```python
class WordChunker:
    def __init__(self, chunk_size: int = 200, overlap: int = 20) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

### `chunkr.SentenceChunker`
```python
class SentenceChunker:
    def __init__(
        self,
        sentences_per_chunk: int = 3,
        overlap: int = 1,
        max_characters: Optional[int] = None,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

### `chunkr.ParagraphChunker`
```python
class ParagraphChunker:
    def __init__(
        self,
        paragraphs_per_chunk: int = 2,
        overlap: int = 0,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

---

## Token-Based Chunkers

### `chunkr.TokenChunker`
```python
class TokenChunker:
    def __init__(
        self,
        chunk_size: int = 512,
        overlap: int = 50,
        encoding: str = "cl100k_base",  # cl100k_base, o200k_base, p50k_base, r50k_base
    ) -> None: ...

    def chunk(self, text: str) -> List[Document]: ...
    def count_tokens(self, text: str) -> int: ...
```

### `chunkr.HFTokenChunker`
```python
class HFTokenChunker:
    @staticmethod
    def from_file(path: str, chunk_size: int = 512, overlap: int = 50) -> HFTokenChunker: ...
    @staticmethod
    def from_json(json_str: str, chunk_size: int = 512, overlap: int = 50) -> HFTokenChunker: ...
    @staticmethod
    def from_tokenizer(tokenizer: Any, chunk_size: int = 512, overlap: int = 50) -> HFTokenChunker: ...

    def chunk(self, text: str) -> List[Document]: ...
    def count_tokens(self, text: str) -> int: ...
```

---

## Structural & Code Chunkers

### `chunkr.AstCodeChunker`
```python
class AstCodeChunker:
    def __init__(self, language: str = "rust", max_chunk_size: int = 1500) -> None: ...
    def chunk(self, code: str) -> List[Document]: ...
```

### `chunkr.CodeChunker`
```python
class CodeChunker:
    def __init__(
        self,
        language: str = "rust",  # rust, python, javascript, typescript, go, cpp, sql, markdown
        chunk_size: int = 1500,
        overlap: int = 200,
    ) -> None: ...
    def chunk(self, code: str) -> List[Document]: ...
```

### `chunkr.MarkdownChunker`
```python
class MarkdownChunker:
    def __init__(
        self,
        chunk_size: int = 1000,
        overlap: int = 150,
        include_header_in_content: bool = True,
    ) -> None: ...
    def chunk(self, markdown: str) -> List[Document]: ...
```

### `chunkr.TableChunker`
```python
class TableChunker:
    def __init__(
        self,
        chunk_size: int = 1000,
        rows_per_chunk: Optional[int] = None,
        overlap_rows: int = 1,
        format: str = "auto",  # auto, markdown, csv, tsv
    ) -> None: ...
    def chunk(self, table_text: str) -> List[Document]: ...
```

### `chunkr.JsonChunker`
```python
class JsonChunker:
    def __init__(self, max_size: int = 1500) -> None: ...
    def chunk(self, json_str: str) -> List[Document]: ...
```

### `chunkr.HtmlChunker`
```python
class HtmlChunker:
    def __init__(self, chunk_size: int = 1200, overlap: int = 150) -> None: ...
    def chunk(self, html: str) -> List[Document]: ...
```

---

## Audio

### `chunkr.SubtitleChunker`
```python
class SubtitleChunker:
    def __init__(
        self,
        max_seconds: float = 30.0,
        max_characters: int = 1000,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
    def chunk_documents(self, docs: List[Document]) -> List[Document]: ...
```

---

## RAG & Advanced Chunkers

### `chunkr.HierarchicalChunker`
```python
class HierarchicalChunker:
    def __init__(
        self,
        parent_size: int = 2000,
        parent_overlap: int = 200,
        child_size: int = 400,
        child_overlap: int = 50,
        include_parents: bool = True,
    ) -> None: ...

    def chunk_hierarchical(self, text: str) -> List[Dict[str, Any]]: ...
    def chunk_tree(self, text: str) -> Dict[str, Any]: ...
```

### `chunkr.LateChunker`
```python
class LateChunker:
    def __init__(
        self,
        encoding: str = "cl100k_base",
        chunk_size: int = 500,
        overlap: int = 50,
        normalize: bool = True,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
    def pool_embeddings(
        self,
        token_embeddings: List[List[float]],
        chunks: List[Document]
    ) -> List[List[float]]: ...
```

### `chunkr.SemanticChunker`
```python
class SemanticChunker:
    def __init__(
        self,
        percentile: float = 90.0,
        min_size: int = 100,
        max_size: int = 2000,
        buffer_size: int = 1,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

### `chunkr.ContextualChunker`
```python
class ContextualChunker:
    def __init__(
        self,
        chunk_size: int = 1000,
        overlap: int = 200,
        max_context_chars: int = 200,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

### `chunkr.QueryAwareChunker`
```python
class QueryAwareChunker:
    def __init__(
        self,
        query: str,
        hotspot_sentences: int = 2,
        hotspot_overlap: int = 1,
        context_sentences: int = 5,
        relevance_threshold: float = 0.1,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

### `chunkr.PropositionChunker`
```python
class PropositionChunker:
    def __init__(
        self,
        propositions_per_chunk: int = 1,
        overlap: int = 0,
    ) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

### `chunkr.AgenticChunker`
```python
class AgenticChunker:
    def __init__(self, min_chars: int = 150, max_chars: int = 1200) -> None: ...
    def chunk(self, text: str) -> List[Document]: ...
```

---

## Loaders & Pipelines

### `chunkr.PDFLoader`
```python
class PDFLoader:
    def __init__(self, backend: Optional[str] = None, config: Optional[Dict[str, Any]] = None) -> None: ...
    def load(self, path: str) -> str: ...
    def load_from_file(self, path: str) -> str: ...
    def load_from_bytes(self, data: bytes) -> str: ...
    def load_document(self, path: str) -> Document: ...
    def load_document_from_bytes(self, data: bytes) -> Document: ...
    def load_pages(self, path: str) -> List[Document]: ...
    def load_pages_from_file(self, path: str) -> List[Document]: ...
    def load_pages_from_bytes(self, bytes_data: bytes) -> List[Document]: ...
    @staticmethod
    def available_backends() -> List[str]: ...
```

### `chunkr.DirectoryLoader`
```python
class DirectoryLoader:
    def __init__(
        self,
        recursive: bool = True,
        extensions: Optional[List[str]] = None,
        excludes: Optional[List[str]] = None,
        chunk_size: int = 1000,
        overlap: int = 150,
    ) -> None: ...
    def load(self, directory_path: str) -> List[Document]: ...
    def load_and_chunk(self, directory_path: str) -> List[Document]: ...
    def load_files_lenient(self, directory_path: str) -> Tuple[List[Document], List[Tuple[str, str]]]: ...
    def load_and_chunk_lenient(self, directory_path: str) -> Tuple[List[Document], List[Tuple[str, str]]]: ...
```

### `chunkr.StreamChunker`
```python
class StreamChunker:
    def __init__(self, chunk_size: int = 1000, overlap: int = 150) -> None: ...
    def chunk_text(self, text: str) -> List[Document]: ...
```

### Module functions
```python
def load_documents(path: str) -> List[Document]: ...
def load_documents_from_bytes(
    data: bytes,
    extension: str,
    source: Optional[str] = None,
) -> List[Document]: ...
def supported_extensions() -> List[str]: ...
```

`load_documents` dispatches on the file extension (`pdf`, `xlsx`, `docx`, `pptx`, `epub`,
`html`, `csv`, `json`, `srt`, `vtt`, `zip`, `tar`, `gz`, and others). `supported_extensions()`
returns the list this build handles. One `Document` comes back per natural unit: page,
worksheet, slide, chapter, cue, archive member, or transcript segment.

### `chunkr.ChunkPacker`
```python
class ChunkPacker:
    def __init__(self, max_characters: int = 1000, separator: str = "\n\n") -> None: ...
    def pack(self, chunks: List[Document]) -> List[Document]: ...
```

### `chunkr.ChunkPipeline`
```python
class ChunkPipeline:
    def __init__(self) -> None: ...
    def filter_min_chars(self, min_chars: int) -> ChunkPipeline: ...
    def filter_min_words(self, min_words: int) -> ChunkPipeline: ...
    def filter_min_alpha_ratio(self, ratio: float) -> ChunkPipeline: ...
    def deduplicate(self, exact: bool = True) -> ChunkPipeline: ...
    def pack(self, max_characters: int) -> ChunkPipeline: ...
    def enrich(self, id_prefix: str = "doc_") -> ChunkPipeline: ...
    def process(self, chunks: List[Document]) -> List[Document]: ...
```

---

## Ecosystem Bridges

```python
def to_langchain(docs: List[Document]) -> List[Any]: ...
def from_langchain(docs: List[Any]) -> List[Document]: ...
def to_llamaindex(docs: List[Document]) -> List[Any]: ...
def from_llamaindex(nodes: List[Any]) -> List[Document]: ...
def to_dict_list(docs: List[Document]) -> List[Dict[str, Any]]: ...
```
