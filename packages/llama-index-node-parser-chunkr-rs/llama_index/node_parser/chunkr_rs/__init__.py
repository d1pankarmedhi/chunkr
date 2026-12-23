"""LlamaIndex ``NodeParser`` backed by chunkr's Rust chunkers.

Install only the integration package — it pulls in ``chunkr-rs`` and
``llama-index-core``:

    pip install llama-index-node-parser-chunkr-rs

    from llama_index.core import Document
    from llama_index.node_parser.chunkr_rs import ChunkrNodeParser

    parser = ChunkrNodeParser(chunk_size=1000, chunk_overlap=120)
    nodes = parser.get_nodes_from_documents(
        [Document(text=markdown, metadata={"source": "runbook.md"})]
    )

It is a drop-in replacement for ``SentenceSplitter``/``MarkdownNodeParser`` in
an ``IngestionPipeline`` or ``Settings.node_parser``. Every node keeps its
source document's metadata plus the chunkr metadata for that chunk (for example
``chunk_index``, ``length`` and, with ``strategy="markdown"``,
``header_path``). Source relationships and id generation follow the standard
LlamaIndex ``TextSplitter`` behaviour.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import chunkr
from llama_index.core.node_parser import TextSplitter
from llama_index.core.node_parser.node_utils import build_nodes_from_splits
from llama_index.core.schema import BaseNode, MetadataMode
from pydantic import Field, field_validator, model_validator

__all__ = ["STRATEGIES", "ChunkrNodeParser"]

#: Strategies accepted by :class:`ChunkrNodeParser`.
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


class ChunkrNodeParser(TextSplitter):
    """Parse LlamaIndex documents into nodes with a chunkr chunker.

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
    """

    chunk_size: int = Field(
        default=1000,
        gt=0,
        description="Target chunk size (characters, or tokens for strategy='token').",
    )
    chunk_overlap: int = Field(
        default=120,
        ge=0,
        description="Trailing overlap between chunks.",
    )
    strategy: str = Field(
        default="recursive",
        description="chunkr strategy: recursive, markdown, token, code, html, json, table, character or word.",
    )
    encoding: str = Field(
        default="cl100k_base",
        description="BPE encoding used by strategy='token'.",
    )
    language: Optional[str] = Field(
        default=None,
        description="Language used by strategy='code' (for example 'python', 'rust').",
    )
    separators: Optional[List[str]] = Field(
        default=None,
        description="Separator hierarchy used by strategy='recursive'.",
    )
    chunker_options: Dict[str, Any] = Field(
        default_factory=dict,
        description="Extra keyword arguments forwarded to the chunkr chunker constructor.",
    )

    @field_validator("strategy")
    @classmethod
    def _validate_strategy(cls, value: str) -> str:
        if value not in STRATEGIES:
            raise ValueError(
                f"Unknown chunkr strategy {value!r}; expected one of "
                f"{', '.join(STRATEGIES)}"
            )
        return value

    @model_validator(mode="after")
    def _validate_separators(self) -> "ChunkrNodeParser":
        if self.separators is not None and self.strategy != "recursive":
            raise ValueError("separators only applies to strategy='recursive'")
        return self

    def _build_chunker(self) -> Any:
        """Construct the chunkr chunker described by this parser."""
        size = self.chunk_size
        overlap = self.chunk_overlap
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
        # strategy == "word" (validated by the field validator)
        params = {"chunk_size": size, "overlap": overlap}
        params.update(options)
        return chunkr.WordChunker(**params)

    def split_text(self, text: str) -> List[str]:
        """Split one string into chunk contents using chunkr."""
        if not text or not text.strip():
            return []
        return [chunk.content for chunk in self._build_chunker().chunk(text)]

    def _parse_nodes(
        self,
        nodes: Sequence[BaseNode],
        show_progress: bool = False,
        **kwargs: Any,
    ) -> List[BaseNode]:
        """Chunk every input node in one batched chunkr call.

        The base ``NodeParser.get_nodes_from_documents`` merges each source
        document's metadata into its nodes afterwards; the per-chunk metadata
        attached here takes precedence, matching LlamaIndex semantics.
        """
        source_nodes = list(nodes)
        if not source_nodes:
            return []

        chunker = self._build_chunker()
        payload = [
            chunkr.Document(
                node.get_content(metadata_mode=MetadataMode.NONE), {}
            )
            for node in source_nodes
        ]
        chunks = chunker.chunk_documents(payload)

        grouped: Dict[int, List[Any]] = {}
        for chunk in chunks:
            doc_index = chunk.metadata.get("doc_index", 0)
            if isinstance(doc_index, int):
                grouped.setdefault(doc_index, []).append(chunk)

        all_nodes: List[BaseNode] = []
        for index, source in enumerate(source_nodes):
            node_chunks = grouped.get(index)
            if not node_chunks:
                continue
            parsed = build_nodes_from_splits(
                [chunk.content for chunk in node_chunks],
                source,
                id_func=self.id_func,
            )
            for parsed_node, chunk in zip(parsed, node_chunks):
                metadata = dict(parsed_node.metadata or {})
                metadata.update(dict(chunk.metadata))
                parsed_node.metadata = metadata
            all_nodes.extend(parsed)

        return all_nodes
