"""Tests for the langchain-chunkr-rs TextSplitter adapter."""

from __future__ import annotations

import asyncio

import chunkr
import pytest
from langchain_core.documents import Document
from langchain_text_splitters import TextSplitter

from langchain_chunkr_rs import STRATEGIES, ChunkrTextSplitter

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


def test_is_a_langchain_text_splitter():
    splitter = ChunkrTextSplitter(chunk_size=200, chunk_overlap=20)
    assert isinstance(splitter, TextSplitter)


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


def test_virtual_yields_chunks_with_metadata():
    splitter = ChunkrTextSplitter(chunk_size=120, chunk_overlap=20)
    chunks = splitter.create_documents([PROSE], [{"source": "guide.md"}])
    assert len(chunks) > 1
    assert all(isinstance(c, Document) for c in chunks)
    assert all(isinstance(c.page_content, str) and c.page_content for c in chunks)
    for index, chunk in enumerate(chunks):
        assert chunk.metadata["source"] == "guide.md"
        assert chunk.metadata["chunk_index"] == index
        assert chunk.metadata["doc_index"] == 0
        assert chunk.metadata["length"] == len(chunk.page_content.encode("utf-8"))


def test_split_text_respects_chunk_size_and_overlap():
    text = " ".join(f"word{i}" for i in range(80))
    splitter = ChunkrTextSplitter(
        chunk_size=60, chunk_overlap=15, strategy="character"
    )
    chunks = splitter.split_text(text)
    assert len(chunks) > 1
    assert all(len(chunk) <= 60 for chunk in chunks)
    # Trailing overlap means the end of one chunk reappears near the start of the next.
    assert chunks[0][-10:] in chunks[1][:30]


def test_markdown_strategy_records_header_path():
    splitter = ChunkrTextSplitter(
        chunk_size=90, chunk_overlap=10, strategy="markdown"
    )
    chunks = splitter.create_documents([MARKDOWN], [{"source": "runbook.md"}])
    assert chunks
    paths = {chunk.metadata.get("header_path") for chunk in chunks}
    assert any(path and path.startswith("Runbook") for path in paths)
    assert any(path == "Runbook > Incidents" for path in paths)
    assert all(chunk.metadata["source"] == "runbook.md" for chunk in chunks)


def test_token_strategy_chunks_by_tokens():
    text = " ".join(f"token{i}" for i in range(60))
    splitter = ChunkrTextSplitter(
        chunk_size=10, chunk_overlap=0, strategy="token", encoding="cl100k_base"
    )
    chunks = splitter.split_text(text)
    counter = chunkr.TokenChunker(chunk_size=10, overlap=0, encoding="cl100k_base")
    assert len(chunks) > 1
    assert all(counter.count_tokens(chunk) <= 10 for chunk in chunks)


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
def test_every_strategy_produces_chunks(strategy, text, kwargs):
    splitter = ChunkrTextSplitter(
        chunk_size=80, chunk_overlap=10, strategy=strategy, **kwargs
    )
    chunks = splitter.split_text(text)
    assert chunks, f"{strategy} returned no chunks"
    assert all(isinstance(chunk, str) and chunk.strip() for chunk in chunks)

    docs = splitter.create_documents([text], [{"source": "sample"}])
    assert docs
    assert all(d.metadata["source"] == "sample" for d in docs)
    assert [d.metadata["chunk_index"] for d in docs] == list(range(len(docs)))


def test_recursive_separators_are_forwarded():
    text = "alpha|beta|gamma|delta|epsilon|zeta|eta|theta"
    splitter = ChunkrTextSplitter(
        chunk_size=12, chunk_overlap=0, separators=["|", " ", ""]
    )
    chunks = splitter.split_text(text)
    assert len(chunks) > 1
    assert any("|" in chunk for chunk in chunks)


def test_unknown_strategy_raises():
    with pytest.raises(ValueError, match="Unknown chunkr strategy"):
        ChunkrTextSplitter(strategy="does-not-exist")


def test_separators_only_allowed_for_recursive():
    with pytest.raises(ValueError, match="separators only applies"):
        ChunkrTextSplitter(strategy="markdown", separators=["\n"])


def test_overlap_larger_than_chunk_size_is_rejected_by_base():
    with pytest.raises(ValueError):
        ChunkrTextSplitter(chunk_size=50, chunk_overlap=100)


def test_split_documents_preserves_each_sources_metadata_and_doc_index():
    splitter = ChunkrTextSplitter(chunk_size=120, chunk_overlap=20)
    docs = [
        Document(page_content=PROSE, metadata={"source": "a.txt", "page": 1}),
        Document(
            page_content="Short second document with only a few words.",
            metadata={"source": "b.txt", "page": 2},
        ),
    ]
    chunks = splitter.split_documents(docs)
    assert len(chunks) > 2
    by_source = {"a.txt": [], "b.txt": []}
    for chunk in chunks:
        by_source[chunk.metadata["source"]].append(chunk)

    assert by_source["a.txt"] and by_source["b.txt"]
    assert {c.metadata["page"] for c in by_source["a.txt"]} == {1}
    assert {c.metadata["page"] for c in by_source["b.txt"]} == {2}
    assert {c.metadata["doc_index"] for c in by_source["a.txt"]} == {0}
    assert {c.metadata["doc_index"] for c in by_source["b.txt"]} == {1}
    # chunk_index restarts per source document.
    assert [c.metadata["chunk_index"] for c in by_source["b.txt"]] == [0]


def test_create_documents_validates_metadata_length():
    splitter = ChunkrTextSplitter(chunk_size=80, chunk_overlap=10)
    with pytest.raises(ValueError, match="same length"):
        splitter.create_documents(["one text", "two text"], [{"only": "one"}])


def test_create_documents_without_metadatas():
    splitter = ChunkrTextSplitter(chunk_size=80, chunk_overlap=10)
    docs = splitter.create_documents([PROSE, "A short tail document."])
    assert docs
    assert all("doc_index" in d.metadata for d in docs)


def test_empty_inputs_return_empty_lists():
    splitter = ChunkrTextSplitter(chunk_size=80, chunk_overlap=10)
    assert splitter.split_text("") == []
    assert splitter.split_text("   \n\t ") == []
    assert splitter.create_documents([]) == []
    assert splitter.split_documents([]) == []


def test_add_start_index_points_at_each_chunk():
    text = " ".join(f"unique{i}" for i in range(60))
    splitter = ChunkrTextSplitter(
        chunk_size=50, chunk_overlap=10, add_start_index=True
    )
    docs = splitter.create_documents([text], [{"source": "t"}])
    assert len(docs) > 1
    starts = [d.metadata["start_index"] for d in docs]
    assert starts == sorted(starts)
    assert all(start >= 0 for start in starts)
    for doc in docs:
        start = doc.metadata["start_index"]
        assert text[start : start + len(doc.page_content)] == doc.page_content


def test_transform_documents_accepts_any_sequence():
    splitter = ChunkrTextSplitter(chunk_size=120, chunk_overlap=10)
    docs = splitter.transform_documents(
        (Document(page_content=PROSE, metadata={"source": "x"}),)
    )
    assert len(docs) > 1
    assert all(doc.metadata["source"] == "x" for doc in docs)


def test_atransform_documents_works_asynchronously():
    splitter = ChunkrTextSplitter(chunk_size=150, chunk_overlap=20)
    docs = asyncio.run(
        splitter.atransform_documents(
            [Document(page_content=PROSE, metadata={"source": "async"})]
        )
    )
    assert len(docs) > 1
    assert all(doc.metadata["source"] == "async" for doc in docs)


def test_no_documents_are_merged_across_sources():
    splitter = ChunkrTextSplitter(chunk_size=50, chunk_overlap=0)
    first = "alpha beta gamma delta epsilon zeta eta theta iota kappa"
    second = "lambda mu nu xi omicron pi rho sigma tau upsilon"
    docs = splitter.split_documents(
        [
            Document(page_content=first, metadata={"source": "first"}),
            Document(page_content=second, metadata={"source": "second"}),
        ]
    )
    first_chunks = [d.page_content for d in docs if d.metadata["source"] == "first"]
    second_chunks = [d.page_content for d in docs if d.metadata["source"] == "second"]
    assert all("lambda" not in chunk for chunk in first_chunks)
    assert all("alpha" not in chunk for chunk in second_chunks)
