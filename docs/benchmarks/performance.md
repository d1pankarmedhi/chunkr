# Performance & Accuracy Benchmarks

All numbers below are produced by the reproducible harness in [`eval/`](https://github.com/d1pankarmedhi/chunkr/tree/main/eval)
and are **warmed medians of repeated runs** (never a single cold measurement).
Regenerate them yourself:

```bash
maturin develop --release --features python   # release build matters: debug is ~6-10x slower
python eval/run_eval.py            # accuracy/retrieval/reliability report
python eval/perf_bench.py          # throughput + regression gate
python eval/pdf_bench.py           # PDF ingestion
```

Hardware: local x86_64, 8 logical cores, Python 3.13. Competitors: `langchain-text-splitters`,
`chonkie`, `llama-index-core`, `semchunk`, `PyMuPDF`, `pypdf`.

---

## 🏎️ Text chunking throughput (warmed median, 256 KB corpora)

| Strategy | Chunkr | LangChain | Chonkie | Chunkr throughput | Speedup vs LangChain |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Recursive (prose) | **0.44 ms** | 2.29 ms | 2.74 ms | ~580 MB/s | **5.2x** |
| Recursive (markdown) | **0.29 ms** | 1.24 ms | 3.28 ms | ~891 MB/s | **4.3x** |
| Recursive (code) | **0.21 ms** | 1.12 ms | — | ~1,219 MB/s | **5.3x** |
| Character (prose) | **1.13 ms** | 5.51 ms | — | ~225 MB/s | **4.9x** |
| Markdown-aware split | **1.17 ms** | 17.55 ms | — | ~219 MB/s | **15.0x** |
| Token BPE (512 tok) | 55.9 ms | **30.2 ms** | — | ~4.6 MB/s | 0.54x (slower) |
| AST code (tree-sitter) | 65.6 ms | **1.15 ms** | — | ~3.9 MB/s | 0.018x (slower) |
| AST code (tree-sitter, 8 threads) | **170 ms** | — | — | **~12.1 MB/s** | **2.96x vs single-thread AST** |

Notes:
- `TokenChunker` is bounded by the `tiktoken-rs` BPE encoder, the same bottleneck
  LangChain's `TokenTextSplitter` has — hence a near-tie that slightly favours LangChain.
- `AstCodeChunker` is **parse-bound**: ~95% of its runtime is tree-sitter parsing
  (60 ms of the 63 ms chunker walk on the 256 KB code corpus), so chunker overhead is ~4%.
  It is the price of real AST boundaries, not an implementation defect. Its Python binding
  releases the GIL, so batches scale across cores (measured **2.96x on 8 threads**,
  byte-identical output); `par_chunk_documents` / `par_chunk_texts` do the same from Rust.
- A single cold call is much slower than the steady state; early evaluations that timed
  one cold run reported Recursive at ~316 ms (warmed: ~3.6 ms).

---

## 📄 PDF ingestion (541-page / 48 MB technical book)

Chunkr's native Rust extractor ingests the entire 541-page book at **~700 pages/s** (712 pgs/s),
and the complete PDF→chunks pipeline runs at **~600 pages/s** (613 pgs/s) — **1.5x faster than
PyMuPDF**, **13.2x faster than pypdf**, and **1.9x / 14.8x faster end-to-end** than
PyMuPDF / pypdf + LangChain pipelines. Extraction is measured **open + parse + extract**
end-to-end (opening is inside the timed region for every engine), so the comparison is
like-for-like.

| Comparison | Chunkr | Alternative | Chunkr speedup |
| :--- | ---: | ---: | ---: |
| **PDF extraction** | **760 ms** · 712 pgs/s | PyMuPDF `open + get_text` — 1,117 ms · 485 pgs/s | **1.47x faster** |
| **PDF extraction** | **760 ms** · 712 pgs/s | pypdf `open + extract_text` — 10,052 ms · 54 pgs/s | **13.2x faster** |
| **PDF → chunks (end-to-end)** | **882 ms** · 613 pgs/s | PyMuPDF + LangChain Recursive — 1,707 ms · 317 pgs/s | **1.93x faster** |
| **PDF → chunks (end-to-end)** | **882 ms** · 613 pgs/s | pypdf + LangChain Recursive — 13,074 ms · 41 pgs/s | **14.8x faster** |

Extraction fidelity: 541/541 pages, **0 corrupted characters**, vocabulary Jaccard 0.92 vs
PyMuPDF and 0.92 vs pypdf. Throughput varies slightly run-to-run; `eval/PDF_BENCHMARK.md`
holds the latest measured run.

---

## 🎯 Accuracy parity vs incumbents

Non-repetitive, multi-modal corpora (150 KB per modality), `chunk_size=800`, `overlap=120`.

| Family | Chunkr | LangChain | LlamaIndex | Hard gate |
| :--- | :--- | :--- | :--- | :--- |
| Recursive (prose) | clean 1.000, 0 loss | clean 1.000, 0 loss | clean 1.000 | ✅ |
| Markdown | clean 1.000, 0 loss | clean 0.925, **221 header words lost** | clean 1.000 | ✅ |
| Code | parse rate 1.000 | parse rate 1.000 | — | ✅ |
| Token (256 tok) | 35 mid-word splits | 35 mid-word splits | **0 (word-aligned)** | parity with LC |
| Multilingual (CJK/AR/HE/FR) | 0 loss, 0 mid-word | — | — | ✅ |

**Size contract:** `chunk_size` is a hard ceiling *including* overlap. (A bug that emitted
`chunk_size + overlap` was found by this suite and fixed; see
[`eval/PARITY_REPORT.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/eval/PARITY_REPORT.md).)

Two documented tradeoffs, not defects:
- `TokenChunker` snaps to exact BPE token boundaries (no token waste), so it can cut
  sub-word tokens like LangChain does. Word-aligned splitters avoid this by under-filling.
- Boundary agreement with LangChain is **corpus-dependent**: ~1.0 on structured
  markdown/code and repeated text, but ~0.45 on varied prose where the two algorithms make
  different separator/overlap choices. "97–100% parity" only holds on structured corpora.

---

## 🔬 Downstream RAG retrieval (`BAAI/bge-small-en-v1.5`)

42 queries over 14 documents, exact verbatim needle ground truth, 2,500-resample bootstrap CIs.

| Splitter | MRR [95% CI] | nDCG@10 | Hit@1 | Hit@5 |
| :--- | :--- | ---: | ---: | ---: |
| Chunkr RecursiveChunker | 0.735 [0.62–0.83] | 0.783 | 0.595 | 0.929 |
| LangChain Recursive | 0.761 [0.64–0.86] | 0.803 | 0.643 | 0.929 |
| Chonkie Recursive | **0.770 [0.67–0.86]** | **0.827** | 0.643 | 0.976 |

Differences are inside overlapping confidence intervals: Chunkr is **statistically on par**
with LangChain and Chonkie at both chunk and document level (document-level MRR is 1.000 for
all three). Chunk count and mean chunk size are reported alongside each engine in
`eval/RAG_EVALUATION_V2.md` so granularity confounds are visible.

---

## ⚙️ Parallelism & memory

| Environment | Median | Speedup |
| :--- | ---: | ---: |
| 8 × 128 KB texts, sequential `chunk()` loop | 1.47 ms | 1.0x |
| 8 × 128 KB texts, `par_chunk_texts` (Rayon) | 1.07 ms | **1.38x** |
| 8 × 256 KB Python sources, `AstCodeChunker` sequential | 525 ms | 1.0x |
| 8 × 256 KB Python sources, `AstCodeChunker` 8 threads / `par_chunk_documents` | 170 ms | **2.96x** |
| 5,000 iterations, RSS delta | 0.0 MB | no leak |

Rayon gives a modest speedup on many-small-documents workloads once the Python call
overhead is removed; the earlier "7.83x" figure was an artifact of timing a cold sequential
call followed by a warm parallel call. Output is verified byte-identical (content + metadata
hash) between sequential and parallel paths, and deterministic across repeated runs.

AST chunking scales best of all: tree-sitter parsing is the bottleneck and documents are
independent, so the work parallelises almost perfectly. The Python `AstCodeChunker.chunk()`
binding releases the GIL for the same reason, which means plain `threading` — not only
`par_chunk_*` — also parallelises AST chunking.
