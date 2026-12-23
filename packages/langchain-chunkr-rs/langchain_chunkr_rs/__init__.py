"""LangChain ``TextSplitter`` backed by chunkr's Rust chunkers.

Install the adapter, not the framework:

    pip install langchain-chunkr-rs

Then replace any text splitter in a LangChain pipeline. The splitter keeps the
LangChain API (``split_text``, ``split_documents``, ``create_documents``,
``transform_documents`` and the async variants inherited from
``BaseDocumentTransformer``) while boundaries, token budgets and metadata come
from chunkr:

    from langchain_chunkr_rs import ChunkrTextSplitter
    from langchain_core.documents import Document

    splitter = ChunkrTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents([Document(page_content=text, metadata={"source": "q3.pdf"})])

Every output document carries the input document's metadata plus the chunkr
metadata for that chunk (for example ``chunk_index``, ``length`` and, with
``strategy="markdown"``, ``header_path``). For indexed RAG structures,
``doc_index`` identifies which input document a chunk came from.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

import chunkr
from langchain_core.documents import Document
from langchain_text_splitters import TextSplitter

__all__ = ["STRATEGIES", "ChunkrTextSplitter"]

#: Strategies accepted by :class:`ChunkrTextSplitter`.
STRATEGIES = (
    "recursive",
    "markdown",
    "token",
    "code",
    "html",
    "json",
    "table",
    "character",
    "word",
)


class ChunkrTextSplitter(TextSplitter):
    """Split text and LangChain documents with a chunkr chunker.

    Args:
        chunk_size: Target chunk size. Characters for most strategies, tokens
            for ``strategy="token"``, and max JSON size for ``strategy="json"``.
        chunk_overlap: Trailing overlap. Ignored by strategies that do not take
            a trailing overlap (``json``); for ``table`` pass ``chunker_options``.
        strategy: One of :data:`STRATEGIES`. Defaults to ``"recursive"``, which
            uses chunkr's sentence-aware separator hierarchy.
        encoding: BPE encoding for ``strategy="token"`` (``cl100k_base``,
            ``o200k_base``, ``p50k_base`` or ``r50k_base``).
        language: Language for ``strategy="code"`` (for example ``"python"`` or
            ``"rust"``).
        separators: Ordered separator list for ``strategy="recursive"``.
        chunker_options: Extra keyword arguments forwarded to the chunkr
            chunker constructor. They override the defaults built from the
            arguments above, e.g. ``{"rows_per_chunk": 10, "format": "csv"}``
            for tables or ``{"include_header_in_content": False}`` for
            Markdown.
        **kwargs: LangChain ``TextSplitter`` keyword arguments (``keep_separator``,
            ``add_start_index``, ``strip_whitespace``, ``length_function``).
            ``length_function`` and ``strip_whitespace`` do not change boundaries
            because chunkr measures and splits natively; ``add_start_index`` is
            honoured and adds ``start_index`` to each output document metadata.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 120,
        *,
        strategy: str = "recursive",
        encoding: str = "cl100k_base",
        language: Optional[str] = None,
        separators: Optional[Sequence[str]] = None,
        chunker_options: Optional[Mapping[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        if strategy not in STRATEGIES:
            raise ValueError(
                f"Unknown chunkr strategy {strategy!r}; expected one of "
                f"{', '.join(STRATEGIES)}"
            )
        if separators is not None and strategy != "recursive":
            raise ValueError("separators only applies to strategy='recursive'")
        super().__init__(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap, **kwargs
        )
        self.strategy = strategy
        self.encoding = encoding
        self.language = language
        self.separators: Optional[List[str]] = (
            list(separators) if separators is not None else None
        )
        self.chunker_options: Dict[str, Any] = dict(chunker_options or {})

    def _build_chunker(self) -> Any:
        """Construct the chunkr chunker described by this splitter's fields."""
        size = self._chunk_size
        overlap = self._chunk_overlap
        options = dict(self.chunker_options)
        strategy = self.strategy

        if strategy == "recursive":
            params: Dict[str, Any] = {"chunk_size": size, "overlap": overlap}
            if self.separators is not None:
                params["separators"] = list(self.separators)
            params.update(options)
            return chunkr.RecursiveChunker(**params)
        if strategy == "markdown":
            params = {"chunk_size": size, "overlap": overlap}
            params.update(options)
            return chunkr.MarkdownChunker(**params)
        if strategy == "token":
            params = {
                "chunk_size": size,
                "overlap": overlap,
                "encoding": self.encoding,
            }
            params.update(options)
            return chunkr.TokenChunker(**params)
        if strategy == "code":
            params = {
                "language": self.language or "generic",
                "chunk_size": size,
                "overlap": overlap,
            }
            params.update(options)
            return chunkr.CodeChunker(**params)
        if strategy == "html":
            params = {"chunk_size": size, "overlap": overlap}
            params.update(options)
            return chunkr.HtmlChunker(**params)
        if strategy == "json":
            params = {"max_size": size}
            params.update(options)
            return chunkr.JsonChunker(**params)
        if strategy == "table":
            params = {"chunk_size": size}
            params.update(options)
            return chunkr.TableChunker(**params)
        if strategy == "character":
            params = {"chunk_size": size, "overlap": overlap}
            params.update(options)
            return chunkr.CharacterChunker(**params)
        # strategy == "word" (validated in __init__, kept for type checkers)
        params = {"chunk_size": size, "overlap": overlap}
        params.update(options)
        return chunkr.WordChunker(**params)

    def split_text(self, text: str) -> List[str]:
        """Split one string into chunk contents using chunkr."""
        if not text or not text.strip():
            return []
        return [chunk.content for chunk in self._build_chunker().chunk(text)]

    def create_documents(
        self,
        texts: List[str],
        metadatas: Optional[List[dict]] = None,
    ) -> List[Document]:
        """Split ``texts`` and return LangChain Documents with chunkr metadata."""
        if metadatas is not None and len(metadatas) != len(texts):
            raise ValueError("metadatas and texts must have the same length")
        if not texts:
            return []

        inputs = []
        for index, text in enumerate(texts):
            meta = dict(metadatas[index]) if metadatas is not None else {}
            inputs.append(chunkr.Document(text, meta))

        chunks = self._build_chunker().chunk_documents(inputs)
        documents = [
            Document(page_content=chunk.content, metadata=dict(chunk.metadata))
            for chunk in chunks
        ]

        if self._add_start_index and documents:
            # The base class stamps start_index from a linear scan of each
            # chunk; mirror that per source text using chunkr's doc_index.
            state: Dict[int, tuple] = {}
            for document in documents:
                doc_index = document.metadata.get("doc_index")
                if not isinstance(doc_index, int) or not 0 <= doc_index < len(texts):
                    continue
                index, previous = state.get(doc_index, (0, 0))
                offset = index + previous - self._chunk_overlap
                found = texts[doc_index].find(document.page_content, max(0, offset))
                document.metadata["start_index"] = found
                state[doc_index] = (found, len(document.page_content))

        return documents

    def split_documents(self, documents: Iterable[Document]) -> List[Document]:
        """Split LangChain Documents, preserving their metadata per chunk."""
        documents = list(documents)
        if not documents:
            return []
        return self.create_documents(
            [document.page_content for document in documents],
            metadatas=[dict(document.metadata) for document in documents],
        )

    def transform_documents(
        self, documents: Sequence[Document], **kwargs: Any
    ) -> Sequence[Document]:
        """LangChain ``BaseDocumentTransformer`` entry point."""
        return self.split_documents(documents)
