"""Tests for the llama-index-node-parser-chunkr-rs node parser adapter."""

from __future__ import annotations

import asyncio

import chunkr
import pytest
from llama_index.core import Document
from llama_index.core.ingestion import IngestionPipeline
from llama_index.core.node_parser import TextSplitter
from llama_index.core.schema import NodeRelationship, TextNode
from pydantic import ValidationError

from llama_index.node_parser.chunkr_rs import STRATEGIES, ChunkrNodeParser

PROSE = (
    "Retrieval augmented generation grounds answers in source documents. "
    "Chunk boundaries decide what a retriever can return. "
    "A fast chunker makes ingestion cheap enough to re-index often.\n\n"
    "Second paragraphs should stay together when they fit. "
    "Sentences that span lines are still one sentence for the splitter. "
    "Token budgets matter when the model context is small.\n\n"
    "Tables, code, and Markdown carry structure worth preserving. "
    "Structure-aware splits keep headers and rows attached to their payload. "
    "Overlap protects facts that straddle a boundary."
)

MARKDOWN = (
    "# Runbook\n\n"
    "This opening paragraph explains how to operate the service safely and who to call.\n\n"
    "## Incidents\n\n"
    "Check dashboards first, then page the on-call engineer with the incident link.\n\n"
    "### Escalation\n\n"
    "If there is no acknowledgement in five minutes, escalate to the platform lead.\n"
)

CODE = (
    "def add(a, b):\n"
    "    return a + b\n\n"
    "def multiply(a, b):\n"
    "    return a * b\n\n"
    "class Calculator:\n"
    "    def run(self, x, y):\n"
    "        return add(x, y) + multiply(x, y)\n"
)

HTML = (
    "<html><body><article><h1>Title</h1>"
    "<p>First paragraph with enough words to need splitting across the boundary.</p>"
    "<section><p>Second paragraph lives in its own section and also has words.</p></section>"
    "</article></body></html>"
)

JSON_TEXT = (
    '{"name": "chunkr", "features": ["fast", "rust", "loaders"], '
    '"meta": {"language": "en", "note": "a longer string value to split"}, '
    '"items": [{"id": 1}, {"id": 2}, {"id": 3}]}'
)

CSV_TEXT = "name,score\nalice,10\nbob,20\ncarol,30\ndave,40\n"


def test_is_a_llamaindex_text_splitter_with_defaults():
    parser = ChunkrNodeParser()
    assert isinstance(parser, TextSplitter)
    assert parser.chunk_size == 1000
    assert parser.chunk_overlap == 120
    assert parser.strategy == "recursive"
    assert parser.encoding == "cl100k_base"
    assert parser.language is None
    assert parser.separators is None
    assert parser.chunker_options == {}


def test_strategies_tuple_matches_documented_names():
    assert STRATEGIES == (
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


def test_unknown_strategy_is_rejected_at_construction():
    with pytest.raises(ValidationError, match="Unknown chunkr strategy"):
        ChunkrNodeParser(strategy="does-not-exist")


def test_separators_only_allowed_for_recursive():
    with pytest.raises(ValidationError, match="separators only applies"):
        ChunkrNodeParser(strategy="markdown", separators=["\n"])


def test_non_positive_chunk_size_is_rejected():
    with pytest.raises(ValidationError):
        ChunkrNodeParser(chunk_size=0)


def test_get_nodes_from_documents_keeps_source_metadata_and_adds_chunk_metadata():
    parser = ChunkrNodeParser(chunk_size=120, chunk_overlap=20)
    nodes = parser.get_nodes_from_documents(
        [Document(text=PROSE, metadata={"source": "guide.md", "page": 4})]
    )
    assert len(nodes) > 1
    assert all(isinstance(node, TextNode) for node in nodes)
    for index, node in enumerate(nodes):
        assert node.metadata["source"] == "guide.md"
        assert node.metadata["page"] == 4
        assert node.metadata["doc_index"] == 0
        assert node.metadata["chunk_index"] == index
        assert node.metadata["length"] == len(node.text.encode("utf-8"))
        assert node.ref_doc_id == nodes[0].ref_doc_id
    # Adjacent chunks of one document are linked.
    assert NodeRelationship.PREVIOUS in nodes[1].relationships
    assert NodeRelationship.NEXT in nodes[0].relationships
    assert len({node.node_id for node in nodes}) == len(nodes)


def test_markdown_strategy_records_header_path_and_wins_over_source_value():
    parser = ChunkrNodeParser(chunk_size=110, chunk_overlap=10, strategy="markdown")
    nodes = parser.get_nodes_from_documents(
        [
            Document(
                text=MARKDOWN,
                metadata={"source": "runbook.md", "header_path": "stale"},
            )
        ]
    )
    assert nodes
    paths = {node.metadata.get("header_path") for node in nodes}
    assert "Runbook > Incidents" in paths
    assert "stale" not in paths
    assert all(node.metadata["source"] == "runbook.md" for node in nodes)
    assert any(node.metadata.get("headers") == ["Runbook", "Incidents"] for node in nodes)


def test_multiple_documents_are_batched_with_distinct_doc_index():
    parser = ChunkrNodeParser(chunk_size=100, chunk_overlap=10)
    docs = [
        Document(text=PROSE, metadata={"source": "a"}),
        Document(text="Short second document with only a few words.", metadata={"source": "b"}),
    ]
    nodes = parser.get_nodes_from_documents(docs)
    first = [node for node in nodes if node.metadata["source"] == "a"]
    second = [node for node in nodes if node.metadata["source"] == "b"]
    assert first and second
    assert {node.metadata["doc_index"] for node in first} == {0}
    assert {node.metadata["doc_index"] for node in second} == {1}
    assert [node.metadata["chunk_index"] for node in second] == [0]
    assert all(node.metadata["source"] == "a" for node in first)


def test_include_metadata_false_leaves_only_chunk_metadata():
    parser = ChunkrNodeParser(chunk_size=120, chunk_overlap=10, include_metadata=False)
    nodes = parser.get_nodes_from_documents(
        [Document(text=PROSE, metadata={"source": "hidden"})]
    )
    assert nodes
    assert all("source" not in node.metadata for node in nodes)
    assert all("chunk_index" in node.metadata for node in nodes)


@pytest.mark.parametrize(
    "strategy, text, kwargs",
    [
        ("recursive", PROSE, {}),
        ("markdown", MARKDOWN, {}),
        ("token", PROSE, {"encoding": "cl100k_base"}),
        ("code", CODE, {"language": "python"}),
        ("html", HTML, {}),
        ("json", JSON_TEXT, {}),
        (
            "table",
            CSV_TEXT,
            {"chunker_options": {"rows_per_chunk": 2, "overlap_rows": 0, "format": "csv"}},
        ),
        ("character", PROSE, {}),
        ("word", PROSE, {}),
    ],
)
def test_every_strategy_produces_nodes(strategy, text, kwargs):
    parser = ChunkrNodeParser(
        chunk_size=80, chunk_overlap=10, strategy=strategy, **kwargs
    )
    pieces = parser.split_text(text)
    assert pieces and all(isinstance(piece, str) and piece.strip() for piece in pieces)

    nodes = parser.get_nodes_from_documents([Document(text=text, metadata={"source": "s"})])
    assert nodes
    assert all(node.metadata["source"] == "s" for node in nodes)
    assert [node.metadata["chunk_index"] for node in nodes] == list(range(len(nodes)))


def test_token_strategy_counts_tokens_within_budget():
    text = " ".join(f"token{i}" for i in range(60))
    parser = ChunkrNodeParser(chunk_size=10, chunk_overlap=0, strategy="token")
    pieces = parser.split_text(text)
    counter = chunkr.TokenChunker(chunk_size=10, overlap=0, encoding="cl100k_base")
    assert len(pieces) > 1
    assert all(counter.count_tokens(piece) <= 10 for piece in pieces)


def test_ingestion_pipeline_runs_parser():
    parser = ChunkrNodeParser(chunk_size=150, chunk_overlap=20)
    pipeline = IngestionPipeline(transformations=[parser])
    nodes = pipeline.run(
        documents=[Document(text=PROSE, metadata={"source": "pipeline.md"})]
    )
    assert len(nodes) > 1
    assert all(node.metadata["source"] == "pipeline.md" for node in nodes)


def test_aget_nodes_from_documents_works_asynchronously():
    parser = ChunkrNodeParser(chunk_size=150, chunk_overlap=20)
    nodes = asyncio.run(
        parser.aget_nodes_from_documents(
            [Document(text=PROSE, metadata={"source": "async"})]
        )
    )
    assert len(nodes) > 1
    assert all(node.metadata["source"] == "async" for node in nodes)


def test_empty_inputs_return_empty_lists():
    parser = ChunkrNodeParser(chunk_size=100, chunk_overlap=10)
    assert parser.split_text("") == []
    assert parser.split_text("   \n\t ") == []
    assert parser.get_nodes_from_documents([]) == []
    assert parser.get_nodes_from_documents([Document(text="")]) == []


def test_show_progress_argument_is_accepted():
    parser = ChunkrNodeParser(chunk_size=150, chunk_overlap=20)
    nodes = parser.get_nodes_from_documents(
        [Document(text=PROSE, metadata={"source": "progress"})], show_progress=False
    )
    assert nodes


def test_accepts_text_node_inputs_and_keeps_ids_unique():
    parser = ChunkrNodeParser(chunk_size=120, chunk_overlap=10)
    source = TextNode(text=PROSE, metadata={"source": "node"})
    nodes = parser.get_nodes_from_documents([source])
    assert nodes
    assert all(node.metadata["source"] == "node" for node in nodes)
    assert len({node.node_id for node in nodes}) == len(nodes)
    assert all(node.source_node is not None for node in nodes)
