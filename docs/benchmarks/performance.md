# Performance & Accuracy Benchmarks

Every number on this page comes from a timestamped run stored in
[`benchmarks/results/`](https://github.com/d1pankarmedhi/chunkr/tree/main/benchmarks/results).
The harness and its methodology are described in
[`benchmarks/README.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/README.md).

Headline run: Apple M4 (10 cores), 17.2 GB RAM, macOS 15.7.9 (Darwin 24.6.0),
Python 3.12.11, `chunkr-rs` 1.6.0, run 2026-10-10. Throughput is file bytes divided
by wall time (MB = 10^6 bytes), median of 15 reps with chunker construction excluded.

Raw files behind this page:

| File | Contents |
| :--- | :--- |
| [`chunking-20261011-005545.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/results/chunking-20261011-005545.md) | Throughput per strategy and competitor |
| [`accuracy-20261015-184412.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/results/accuracy-20261015-184412.md) | Chroma token-level retrieval accuracy |
| [`retrieval_hf_20261027T073734Z.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/results/retrieval_hf_20261027T073734Z.md) | Retrieval on Hugging Face datasets |
| [`pdf-20261011-010843.json`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/results/pdf-20261011-010843.json) | PDF extraction and end-to-end pipelines |
| [`audio_fleurs_20261027T083603Z.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/results/audio_fleurs_20261027T083603Z.md) | Audio windows and transcription |

Reproduce them:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python maturin langchain-text-splitters llama-index-core \
    "chonkie[all]" semchunk semantic-text-splitter tree-sitter-python tiktoken pypdf pymupdf \
    sentence-transformers
VIRTUAL_ENV=$PWD/.venv .venv/bin/maturin develop --release

.venv/bin/python benchmarks/bench_chunking.py --reps 15
.venv/bin/python benchmarks/bench_pdf.py --big
.venv/bin/python benchmarks/bench_accuracy.py --k 5 10 15
```

A debug build is several times slower than the release build, so build with
`--release` before comparing anything.

---

## Text chunking throughput

| Case | Corpus | Chunkr | Fastest alternative | Ratio |
| :--- | :--- | ---: | ---: | ---: |
| `recursive_1mb` | 1 MB prose | **2,245 MB/s** | LangChain 747 MB/s | 3.0x |
| `recursive_5mb` | 5 MB prose | **2,027 MB/s** | LangChain 673 MB/s | 3.0x |
| `fixed_char_1mb` | 1 MB prose | **760 MB/s** | Chonkie 23 MB/s | 32.8x |
| `markdown_500kb` | 500 KB Markdown | **861 MB/s** | LangChain 67 MB/s | 12.9x |
| `code_python_200kb` | 200 KB Python | **3,265 MB/s** | LangChain 623 MB/s | 5.2x |
| `code_python_200kb` (`AstCodeChunker`, tree-sitter) | 200 KB Python | **12.2 MB/s** | text-splitter CodeSplitter 5.7 MB/s | 2.1x |
| `sentence_500kb` | 500 KB prose | **631 MB/s** | Chonkie 20 MB/s | 31.6x |
| `batch_100x50kb` | 100 x 50 KB prose | **3,083 MB/s** (`par_chunk_texts`) | sequential `chunk` loop 1,817 MB/s | 1.7x |

Where Chunkr is slower, the results file says so:

| Case | Chunkr | Faster library |
| :--- | ---: | ---: |
| `token_cl100k_200kb` (512 tokens, cl100k_base) | 37.4 MB/s | Chonkie 152.5 MB/s, LangChain 42.7 MB/s |

Cold start (encoder build plus first chunk, fresh interpreter): Chunkr `TokenChunker`
21.8 ms, LangChain `TokenTextSplitter` 47.3 ms, Chonkie `TokenChunker` 341.9 ms,
text-splitter 22.8 ms.

### Caveats on these numbers

- `MarkdownChunker` enforces a size budget. LangChain's `MarkdownHeaderTextSplitter`
  and LlamaIndex's `MarkdownNodeParser` split on headers only and emit much larger
  chunks (4,457 and 3,842 average characters against 698 for Chunkr). The chunk counts
  and average sizes are in the results file.
- Chunkr's `SentenceChunker` counts sentences (3 per chunk); Chonkie and LlamaIndex use
  a character or token budget. The case compares pass speed over the same text, not
  identical output.
- `CodeChunker` uses regex separators like LangChain's Python-aware splitter;
  `AstCodeChunker` parses with tree-sitter. They are different output shapes, so compare
  like with like.
- The harness does not measure memory or allocations. Rust-side zero-copy behaviour is
  not covered by these runs.

---

## PDF extraction and end-to-end chunking

Measured on a 2,066-page, 19.92 MB technical book and a 10-page sample, both on the
same machine. Extraction time includes opening the file.

| Pipeline | 2,066-page book | Throughput |
| :--- | ---: | ---: |
| `chunkr.PDFLoader` fast backend (`lopdf`) | **703 ms** | **2,940 pages/s** |
| `chunkr.PDFLoader` default with `chunkr-rs[pdf]` (liteparse backend) | 2,280 ms | 906 pages/s |
| PyMuPDF `open + get_text` | 2,489 ms | 830 pages/s |
| pypdf `PdfReader + extract_text` | 11,827 ms | 175 pages/s |

End-to-end, including `RecursiveChunker` on the extracted pages:

| Pipeline | 2,066-page book |
| :--- | ---: |
| Chunkr fast backend + `RecursiveChunker` | **764 ms** |
| Chunkr liteparse backend + `RecursiveChunker` | 2,293 ms |
| PyMuPDF + LangChain `RecursiveCharacterTextSplitter` | 2,546 ms |
| pypdf + LangChain `RecursiveCharacterTextSplitter` | 11,713 ms |

On the 10-page sample the fast backend finishes in 1.04 ms (9,661 pages/s), the
liteparse backend in 10.6 ms, PyMuPDF in 11.3 ms and pypdf in 23.5 ms.

The fast backend reads 0.8% of the words in an Identity-H (glyph-indexed) PDF; the
`chunkr-rs[pdf]` extension recovers 99.6% on the same book. Choose the backend by
document, not only by speed. See [Parser & OCR Backends](../backends.md) for how the
backends and OCR gate work, and
[`benchmarks/README.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/README.md)
for the OCR accuracy tables (43 pages, seven engines, `char_sim` and `token_recall`).

---

## Retrieval accuracy (Chroma token-level benchmark)

472 questions over 5 corpora (`chroma/evaluating-chunking`), embedded with
`sentence-transformers/all-MiniLM-L6-v2`, recursive splitters at 1000 characters with
200 overlap where supported.

| Implementation | recall@5 | prec@5 | recall@10 | recall@15 |
| :--- | ---: | ---: | ---: | ---: |
| chunkr `RecursiveChunker` (1000 / 120, sentence separators) | **0.800** | 0.053 | **0.879** | **0.913** |
| chonkie `RecursiveChunker` | 0.771 | 0.057 | 0.859 | 0.904 |
| text-splitter `TextSplitter` | 0.771 | 0.056 | 0.860 | 0.901 |
| langchain `RecursiveCharacterTextSplitter` | 0.770 | 0.057 | 0.874 | 0.903 |
| semchunk `chunk(token_counter=len)` | 0.745 | **0.067** | 0.858 | 0.891 |
| llama-index `SentenceSplitter` (token-budgeted) | 0.688 | 0.010 | 0.805 | 0.855 |

Recall is the highest of the six at every k; precision@5 is mid-pack, below semchunk.
Chunk counts differ per implementation (Chunkr emits 1,745 chunks, llama-index 424), so
read the per-chunk tables in the results file before drawing conclusions from one row.

---

## Retrieval on Hugging Face datasets

Same splitters on four BEIR-style datasets with an exact-match retriever; full tables
in the results file.

| Dataset | chunkr MRR | fixed:1000 MRR | whole document MRR |
| :--- | ---: | ---: | ---: |
| squad | 0.736 | 0.736 | 0.846 |
| scifact | 0.579 | 0.601 | 0.616 |
| nfcorpus | 0.111 | 0.113 | 0.110 |
| wtq | **0.360** | 0.313 | 0.328 |

Chunking is level with fixed-width splitting on squad, slightly lower on scifact and
nfcorpus, and higher on wtq (0.360 against 0.313). A whole document wins when it fits
the retriever's context (squad, scifact) and loses on wtq. The archive cases (`gz`,
`tar-gz`, `7z`, `suite`) reproduce the plain `chunkr` row exactly.

---

## Audio

60 real utterances (576.3 s, `google/fleurs` @ 70bb2e84b9), windowed at 20 s and 30 s:

| Splitter | Temporal recall@k | Temporal precision@k | Integrity |
| :--- | ---: | ---: | ---: |
| `subtitle:15` | 1.000 | **0.844** | 1.000 |
| `subtitle:60` | 1.000 | 0.176 | 1.000 |
| `fixed:30` | 0.683 | 0.198 | 0.683 |
| `whole` | 1.000 | 0.016 | 1.000 |

Whisper transcription over the same corpus: WER 0.094 with no windowing, 0.101 at
20 s windows, 0.109 at 30 s windows.

---

## Parallelism

The `batch_100x50kb` case is the committed measurement of the multi-document path:
`par_chunk_texts` reaches 3,083 MB/s against 1,817 MB/s for a Python loop over
`chunk()`, a 1.7x difference on 10 cores. LangChain's loop-based `chunk` sits at
673 MB/s on the same input. Workloads with few large documents gain less, because the
single-document path stays on one thread.
