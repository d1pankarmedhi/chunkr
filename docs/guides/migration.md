# Migration Guide

How to swap LangChain, LlamaIndex, or pypdf splitters for Chunkr while keeping the
downstream code that consumes the chunks.

The fastest migration is the native adapter package: `pip install langchain-chunkr-rs`
for `ChunkrTextSplitter` (a LangChain `TextSplitter`) or
`pip install llama-index-node-parser-chunkr-rs` for `ChunkrNodeParser` (a LlamaIndex
`NodeParser`). Both are shown below; see the [LangChain](../integrations/langchain.md)
and [LlamaIndex](../integrations/llamaindex.md) integration guides for details.

Throughput changes depend on the workload and the machine. On the committed benchmark
(Apple M4, 1 MB prose) Chunkr's `RecursiveChunker` runs at 2,245 MB/s against 747 MB/s
for LangChain, and `TokenChunker` is slower than LangChain's `TokenTextSplitter`
(37 against 43 MB/s). Run `benchmarks/bench_chunking.py` on your own hardware before
quoting a number; see [Benchmarks](../benchmarks/performance.md).

---

## Migrating from LangChain

### `RecursiveCharacterTextSplitter` -> `chunkr.RecursiveChunker`

Boundary agreement with LangChain is corpus-dependent: close on structured Markdown,
code, and repeated text, farther apart on varied prose where the two implementations
choose different separators and overlap. The Chroma token-level benchmark puts recall@5
at 0.800 for Chunkr and 0.770 for LangChain's splitter; see
`benchmarks/results/accuracy-20261015-184412.md`.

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

=== "After (Chunkr adapter)"

    ```python
    from langchain_chunkr_rs import ChunkrTextSplitter

    splitter = ChunkrTextSplitter(chunk_size=1000, chunk_overlap=200)

    # Split raw text
    text_chunks = splitter.split_text(raw_text)

    # Split LangChain Document objects; source + chunk metadata are preserved
    docs = splitter.split_documents(documents)
    ```

    With the core wheel only (no adapter), convert at the boundary:

    ```python
    import chunkr

    chunker = chunkr.RecursiveChunker(
        chunk_size=1000, overlap=200, separators=["\n\n", "\n", " ", ""]
    )
    docs = chunkr.to_langchain(chunker.chunk(raw_text))
    batch_docs = chunkr.to_langchain(
        chunker.par_chunk_documents(chunkr.from_langchain(documents))
    )
    ```

#### Parameter equivalents

| LangChain parameter | Chunkr parameter | Notes |
| :--- | :--- | :--- |
| `chunk_size` | `chunk_size` | Target character length. |
| `chunk_overlap` | `overlap` | Trailing character overlap. |
| `separators` | `separators` | Ordered list of separator patterns. |
| `keep_separator` | `keep_separator` | Default keeps the separator on the chunk. |

---

### `TokenTextSplitter` -> `chunkr.TokenChunker`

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

### `MarkdownHeaderTextSplitter` -> `chunkr.MarkdownChunker`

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

    # Handles all header levels (# through ######) and writes
    # the breadcrumb hierarchy to metadata["header_path"]
    chunker = chunkr.MarkdownChunker(chunk_size=1000, overlap=100)
    docs = chunkr.to_langchain(chunker.chunk(markdown_text))
    ```

---

## Migrating from LlamaIndex

### `SentenceSplitter` -> `chunkr.SentenceChunker` / `chunkr.RecursiveChunker`

=== "Before (LlamaIndex)"

    ```python
    from llama_index.core.node_parser import SentenceSplitter

    splitter = SentenceSplitter(
        chunk_size=512,
        chunk_overlap=50
    )
    nodes = splitter.get_nodes_from_documents(documents)
    ```

=== "After (Chunkr adapter)"

    ```python
    from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

    parser = ChunkrNodeParser(chunk_size=512, chunk_overlap=50)
    nodes = parser.get_nodes_from_documents(documents)
    ```

    With the core wheel only:

    ```python
    import chunkr

    chunker = chunkr.RecursiveChunker(chunk_size=512, overlap=50)
    chunk_docs = chunker.par_chunk_documents(chunkr.from_llamaindex(documents))
    nodes = chunkr.to_llamaindex(chunk_docs)
    ```

---

### `HierarchicalNodeParser` -> `chunkr.HierarchicalChunker`

LlamaIndex builds small-to-big retrieval from a hierarchical node parser plus an
`AutoMergingRetriever`. `HierarchicalChunker` returns the parent-child pairs directly:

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

    # Returns parent-child pairs in one pass
    pairs = hier.chunk_hierarchical(document_text)

    # Attach parent text to each child, then export to LlamaIndex.
    # Document.metadata is a read-only copy, so build new Documents with merged metadata.
    child_docs = []
    for pair in pairs:
        parent = pair["parent"]
        for child in pair["children"]:
            meta = {
                **child.metadata,
                "parent_id": parent.metadata.get("chunk_id"),
                "parent_content": parent.content,
            }
            child_docs.append(chunkr.Document(child.content, meta))

    nodes = chunkr.to_llamaindex(child_docs)
    ```

---

## Migrating PDF ingestion (`pypdf` -> `chunkr.PDFLoader`)

=== "Before (PyPDFLoader)"

    ```python
    from langchain_community.document_loaders import PyPDFLoader

    loader = PyPDFLoader("annual_report.pdf")
    pages = loader.load_and_split()
    ```

=== "After (Chunkr PDFLoader)"

    ```python
    import chunkr

    loader = chunkr.PDFLoader()
    # Built-in Rust lopdf parser: 2,940 pages/s on the 2,066-page benchmark
    pages = loader.load_pages("annual_report.pdf")

    chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
    docs = chunkr.to_langchain(chunker.par_chunk_documents(pages))
    ```

---

## What changes after the switch

- Recursive prose throughput: 2,245 MB/s against 747 MB/s for LangChain (1 MB prose, Apple M4). Per-case numbers, including cases where Chunkr is slower, are in [Benchmarks](../benchmarks/performance.md).
- PDF extraction: 2,940 pages/s on the fast backend (703 ms on the 2,066-page book), against 830 pages/s for PyMuPDF and 175 pages/s for pypdf.
- Retrieval: recall@5 of 0.800 against 0.770 for LangChain on the Chroma benchmark. On the four Hugging Face datasets chunkr MRR is equal on squad (0.736), 0.022 lower on scifact, 0.002 lower on nfcorpus, and 0.047 higher on wtq. See the results files under `benchmarks/results/`.
- Output: `chunker.chunk()` returns Chunkr `Document` objects; convert with `to_langchain`, `to_llamaindex`, or `to_dict_list` at the boundary, or keep them and store `doc.content` and `doc.metadata` directly.
