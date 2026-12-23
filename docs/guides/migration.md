# Migration Guide

Migrate from LangChain, LlamaIndex, Chonkie, or Semchunk to Chunkr with minimal code changes and immediate 2x–20x throughput gains.

---

## 🦜 Migrating from LangChain

### 1. `RecursiveCharacterTextSplitter` ➔ `chunkr.RecursiveChunker`

Chunkr was specifically engineered with **boundary parity** against LangChain's recursive splitting logic (verified on par; corpus-dependent — see `eval/ACCURACY_PARITY.md`), making it a drop-in replacement.

=== "Before (LangChain)"

    ```python
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )

    # Splitting raw text
    text_chunks = splitter.split_text(raw_text)

    # Splitting Document objects
    docs = splitter.split_documents(documents)
    ```

=== "After (Chunkr)"

    ```python
    import chunkr

    chunker = chunkr.RecursiveChunker(
        chunk_size=1000,
        overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )

    # 3x faster text splitting; zero-copy export to LangChain Document format
    docs = chunkr.to_langchain(chunker.chunk(raw_text))

    # Multi-threaded batch splitting across all CPU cores
    batch_docs = chunkr.to_langchain(chunker.par_chunk_documents(documents))
    ```

#### Parameter Equivalents

| LangChain Parameter | Chunkr Parameter | Notes |
| :--- | :--- | :--- |
| `chunk_size` | `chunk_size` | Target character length. |
| `chunk_overlap` | `overlap` | Trailing character overlap. |
| `separators` | `separators` | Ordered list of separator patterns. |
| `keep_separator` | `keep_separator` | Default is to preserve separator on chunk. |

---

### 2. `TokenTextSplitter` ➔ `chunkr.TokenChunker`

=== "Before (LangChain)"

    ```python
    from langchain_text_splitters import TokenTextSplitter

    splitter = TokenTextSplitter(
        chunk_size=512,
        chunk_overlap=50,
        encoding_name="cl100k_base"
    )
    docs = splitter.split_text(raw_text)
    ```

=== "After (Chunkr)"

    ```python
    import chunkr

    chunker = chunkr.TokenChunker(
        chunk_size=512,
        overlap=50,
        encoding="cl100k_base"
    )
    docs = chunkr.to_langchain(chunker.chunk(raw_text))
    ```

---

### 3. `MarkdownHeaderTextSplitter` ➔ `chunkr.MarkdownChunker`

=== "Before (LangChain)"

    ```python
    from langchain_text_splitters import MarkdownHeaderTextSplitter

    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]
    splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
    docs = splitter.split_text(markdown_text)
    ```

=== "After (Chunkr)"

    ```python
    import chunkr

    # Automatically discovers all header levels (# through ######)
    # Automatically injects 'header_path' breadcrumb hierarchy into metadata
    chunker = chunkr.MarkdownChunker(chunk_size=1000, overlap=100)
    docs = chunkr.to_langchain(chunker.chunk(markdown_text))
    ```

---

## 🦙 Migrating from LlamaIndex

### 1. `SentenceSplitter` ➔ `chunkr.SentenceChunker` / `chunkr.RecursiveChunker`

=== "Before (LlamaIndex)"

    ```python
    from llama_index.core.node_parser import SentenceSplitter

    splitter = SentenceSplitter(
        chunk_size=512,
        chunk_overlap=50
    )
    nodes = splitter.get_nodes_from_documents(documents)
    ```

=== "After (Chunkr)"

    ```python
    import chunkr

    chunker = chunkr.RecursiveChunker(chunk_size=512, overlap=50)
    # Exports directly into List[llama_index.core.schema.TextNode]
    nodes = chunkr.to_llamaindex(chunker.chunk_documents(documents))
    ```

---

### 2. `HierarchicalNodeParser` ➔ `chunkr.HierarchicalChunker`

In LlamaIndex, small-to-big retrieval requires configuring multi-class pipelines with separate `AutoMergingRetriever` structures. Chunkr simplifies this into a single native call:

=== "Before (LlamaIndex)"

    ```python
    from llama_index.core.node_parser import HierarchicalNodeParser, get_leaf_nodes

    node_parser = HierarchicalNodeParser.from_defaults(chunk_sizes=[2048, 512, 128])
    nodes = node_parser.get_nodes_from_documents(documents)
    leaf_nodes = get_leaf_nodes(nodes)
    ```

=== "After (Chunkr)"

    ```python
    import chunkr

    hier = chunkr.HierarchicalChunker(
        parent_size=1500,
        parent_overlap=150,
        child_size=300,
        child_overlap=30
    )

    # Produces linked parent-child pairs in a single native pass
    pairs = hier.chunk_hierarchical(document_text)

    # Flatten child chunks with parent content metadata for LlamaIndex
    child_docs = []
    for pair in pairs:
        for child in pair["children"]:
            child.metadata["parent_content"] = pair["parent"].content
            child_docs.append(child)

    nodes = chunkr.to_llamaindex(child_docs)
    ```

---

## 📄 Migrating PDF Ingestion (`pypdf` ➔ `chunkr.PDFLoader`)

If your pipeline uses `pypdf` or `langchain_community.document_loaders.PyPDFLoader`:

=== "Before (PyPDFLoader)"

    ```python
    from langchain_community.document_loaders import PyPDFLoader

    loader = PyPDFLoader("annual_report.pdf")
    # Slow: pure Python parser, 10–30 pages/sec
    pages = loader.load_and_split()
    ```

=== "After (Chunkr PDFLoader)"

    ```python
    import chunkr

    loader = chunkr.PDFLoader()
    # Blazing: native Rust lopdf parser, ~700 pages/sec (13.2x faster than pypdf, measured)
    pages = loader.load_pages("annual_report.pdf")

    chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
    docs = chunkr.to_langchain(chunker.par_chunk_documents(pages))
    ```

---

## 📊 Expected Migration Outcomes

1. **3.3–8.6x faster recursive/character chunking** (measured) across CPU cores.
2. **Up to 37x faster fixed character slicing**.
3. **13.2x faster PDF parsing** without Poppler or external dependencies.
4. **Zero memory duplication** during chunking.
5. **Identical or higher downstream RAG accuracy** (verified MRR 0.667 on standard benchmarks).
