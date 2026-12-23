<div align="center">

<img src="assets/banner.png" alt="chunkr" width="100%" />

**Rust-fast chunking for RAG, LLMs, and agents.**

Text, PDFs, tables, code, Markdown, audio, and archives. 20+ strategies, one engine with native Python, Rust, and WASM bindings.

[![CI](https://img.shields.io/github/actions/workflow/status/d1pankarmedhi/chunkr/ci.yml?branch=main&style=flat-square&logo=github&label=CI)](https://github.com/d1pankarmedhi/chunkr/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/chunkr-rs?style=flat-square&logo=pypi&logoColor=white)](https://pypi.org/project/chunkr-rs/)
[![langchain-chunkr-rs](https://img.shields.io/pypi/v/langchain-chunkr-rs?style=flat-square&logo=pypi&logoColor=white&label=langchain-chunkr-rs)](https://pypi.org/project/langchain-chunkr-rs/)
[![llama-index-chunkr-rs](https://img.shields.io/pypi/v/llama-index-node-parser-chunkr-rs?style=flat-square&logo=pypi&logoColor=white&label=llama-index-chunkr-rs)](https://pypi.org/project/llama-index-node-parser-chunkr-rs/)
[![Downloads](https://img.shields.io/pepy/dt/chunkr-rs?style=flat-square&logo=pypi&logoColor=white&label=downloads)](https://pypi.org/project/chunkr-rs/)
[![Python versions](https://img.shields.io/pypi/pyversions/chunkr-rs?style=flat-square&logo=python&logoColor=white)](https://pypi.org/project/chunkr-rs/)
[![crates.io](https://img.shields.io/crates/v/chunkr?style=flat-square&logo=rust&logoColor=white)](https://crates.io/crates/chunkr)
[![docs.rs](https://img.shields.io/docsrs/chunkr?style=flat-square&logo=rust&logoColor=white)](https://docs.rs/chunkr)
[![npm](https://img.shields.io/npm/v/chunkr-wasm?style=flat-square&logo=npm&logoColor=white)](https://www.npmjs.com/package/chunkr-wasm)
[![License](https://img.shields.io/badge/license-MIT-10b981?style=flat-square&logo=opensourceinitiative&logoColor=white)](LICENSE)

[Install](#install) · [Quickstart](#quickstart) · [Which chunker?](#which-chunker) · [Benchmarks](#benchmarks) · [Docs](https://d1pankarmedhi.github.io/chunkr/) · [Examples](examples/)

</div>

**2.2 GB/s** on prose · **3.3 GB/s** on code · **3,083 MB/s** on parallel batches. Benchmarked against LangChain, Chonkie, LlamaIndex, `semchunk` and `text-splitter` on identical corpora. [See the numbers](#benchmarks).

## Install

| Platform | Command |
| :--- | :--- |
| **Python** | `pip install chunkr-rs` |
| **Rust** | `cargo add chunkr` |
| **JavaScript / WASM** | `npm install chunkr-wasm` |

Optional Python extras and integrations:

```bash
pip install "chunkr-rs[pdf]"        # layout-aware PDF parsing + OCR backends
pip install "chunkr-rs[tabular]"    # Parquet / Arrow / Feather
pip install "chunkr-rs[audio]"      # Whisper transcripts (installs chunkr-audio)

# Framework adapters are live on PyPI today:
pip install langchain-chunkr-rs                 # ChunkrTextSplitter (LangChain)
pip install llama-index-node-parser-chunkr-rs   # ChunkrNodeParser (LlamaIndex)

# These extras are not in chunkr-rs 1.7.0 yet; they activate with the next chunkr-rs release:
pip install "chunkr-rs[langchain]"  # LangChain TextSplitter adapter
pip install "chunkr-rs[llamaindex]" # LlamaIndex NodeParser adapter
```

Python wheels cover Linux, macOS (Intel + Apple Silicon), and Windows · Python 3.8–3.13 · no Rust toolchain needed.

```bash
# Rust feature flags
cargo add chunkr --features pdf    # liteparse PDF backend (pdf, pdf-ocr, pdf-ocr-ppocr)
cargo add chunkr --features audio  # pure-Rust audio decoding + speech timing
```

## Quickstart

```python
import chunkr

# Prose, logs, docs: the default choice
chunks = chunkr.RecursiveChunker(chunk_size=1000, overlap=120).chunk(text)

# Structure-aware
md    = chunkr.MarkdownChunker(chunk_size=1000, overlap=100).chunk(markdown)  # keeps # breadcrumbs
code  = chunkr.AstCodeChunker(language="python").chunk(source)               # tree-sitter boundaries
table = chunkr.TableChunker(rows_per_chunk=10).chunk(csv_text)                # repeats headers

# Exact token budgets (OpenAI BPE or any Hugging Face tokenizer.json)
tokens = chunkr.TokenChunker(chunk_size=512, overlap=50, encoding="cl100k_base").chunk(text)
hf     = chunkr.HFTokenChunker.from_file("tokenizer.json", chunk_size=512, overlap=50)

# Retrieval patterns
pairs  = chunkr.HierarchicalChunker(parent_size=1000, child_size=200).chunk_hierarchical(text)
late   = chunkr.LateChunker(chunk_size=300, overlap=30).chunk(text)          # full-doc context
stream = chunkr.StreamChunker(chunk_size=1000, overlap=150).chunk_text(huge_text)  # constant memory

# Files in, chunks out
pages  = chunkr.PDFLoader().load_pages("report.pdf")
chunks = chunkr.RecursiveChunker(1000, 120).chunk_documents(pages)
docs   = chunkr.load_documents("sales.xlsx")                  # xlsx, docx, epub, html, audio, archives…
corpus = chunkr.DirectoryLoader(extensions=["pdf", "md", "py"]).load_and_chunk("docs/")
many   = chunkr.RecursiveChunker(1000, 120).par_chunk_documents(docs)  # Rayon, GIL released

# Framework bridges
chain = chunkr.to_langchain(docs)   # also to_llamaindex, to_dict_list
# Drop-in adapters: langchain-chunkr-rs, llama-index-node-parser-chunkr-rs; MCP: chunkr-mcp

# Cleanup and pack
clean = (chunkr.ChunkPipeline()
         .filter_min_chars(30).deduplicate(exact=True)
         .pack(max_characters=1200).enrich(id_prefix="kb_")
         .process(docs))
```

Every chunk is a `Document` with `.content` and `.metadata`.

## Framework integrations

Use chunkr from your framework:

- LangChain: `pip install langchain-chunkr-rs` (0.1.0, live on PyPI) gives a drop-in `ChunkrTextSplitter` that keeps source metadata and adds chunkr chunk metadata. The `chunkr-rs[langchain]` extra is not in `chunkr-rs` 1.7.0 yet; it resolves this adapter starting with the next `chunkr-rs` release. [Guide](docs/integrations/langchain.md)
- LlamaIndex: `pip install llama-index-node-parser-chunkr-rs` (0.1.0, live on PyPI) gives a `ChunkrNodeParser` for `IngestionPipeline` / `Settings.node_parser`. The `chunkr-rs[llamaindex]` extra is not in `chunkr-rs` 1.7.0 yet; it resolves this adapter starting with the next `chunkr-rs` release. [Guide](docs/integrations/llamaindex.md)
- MCP / AI agents: `chunkr-mcp` 0.1.0 runs a local stdio MCP server exposing `chunk_text`, `chunk_file` (including PDFs) and `list_strategies` to Claude, Cursor, VS Code, n8n, and any MCP client. It requires Node.js 20+ and is not yet published to npm; run it from a checkout with `cd packages/chunkr-mcp && npm install`, then `node bin/chunkr-mcp.js`. Once published, use `npx -y chunkr-mcp`. [Guide](docs/integrations/mcp.md)
- Direct converters: `chunkr.to_langchain(docs)` / `chunkr.to_llamaindex(docs)` / `chunkr.to_dict_list(docs)` for zero-extra-dependency conversion from the core wheel.

## Why chunkr?

| What matters | **chunkr** | Typical Python-only splitter |
| :--- | :--- | :--- |
| **Speed** | **2,245 MB/s** recursive prose | 10–747 MB/s |
| **Parallelism** | Rayon + GIL released | Process/thread wrappers |
| **Boundaries** | Recursive, sentence, heading, AST, table, timestamp | Mostly character/token windows |
| **Formats** | PDF, Office, EPUB, CSV/XLSX, Parquet, audio, archives built in | Plain text; loaders live elsewhere |
| **Deployment** | Python, Rust, WASM | Python only |
| **Metadata** | Page, sheet, slide, heading path, row range, timestamp, archive entry | Usually start/end offsets |

On the same corpora and matched chunk sizes, `RecursiveChunker` is **3.0×** faster than LangChain, **10.1×** faster than Chonkie, **13.1×** faster than `text-splitter`, and **54.8×** faster than `semchunk`. The only benchmarked workload where chunkr loses is BPE token chunking, where `tiktoken` encoding dominates the run; use `RecursiveChunker` unless you need exact token bounds.

## Which chunker?

| Document / goal | Chunker |
| :--- | :--- |
| Prose, articles, general text | `RecursiveChunker` (defaults tuned for retrieval recall + purity) |
| Exact token budgets (GPT, embeddings) | `TokenChunker`, `HFTokenChunker` |
| Small-to-big retrieval | `HierarchicalChunker` |
| Embeddings with document context | `LateChunker` (`pool_embeddings`) |
| Markdown, docs, specs | `MarkdownChunker` (header breadcrumbs, inherits sub-chunking) |
| CSV / TSV / Markdown tables | `TableChunker` (repeats headers on every chunk) |
| Code | `CodeChunker` (fast) or `AstCodeChunker` (AST-correct) |
| Claims, contracts | `PropositionChunker` |
| Query-time dynamic sizing | `QueryAwareChunker` |
| Multi-GB files, stdin | `StreamChunker` |
| Captions, meetings | `SubtitleChunker` (never splits a cue; adds `start_time_s` / `end_time_s`) |
| Production cleanup and token packing | `ChunkPipeline`, `ChunkPacker` |

Also available: `SentenceChunker`, `ParagraphChunker`, `SemanticChunker`, `ContextualChunker`, `AgenticChunker`, `JsonChunker`, `HtmlChunker`, `CharacterChunker`, `WordChunker`. Full API: [docs](https://d1pankarmedhi.github.io/chunkr/api/python/) · [examples](examples/).

## Supported formats

`load_documents()` dispatches on the file extension and returns the natural unit of each format:

| Family | Extensions | One `Document` per |
| :--- | :--- | :--- |
| Documents | `pdf` | page |
| Spreadsheets | `xlsx` `xlsm` `xlsb` `xls` `ods` `csv` `tsv` | worksheet (as a Markdown table) |
| Office | `docx` `docm` `pptx` `odt` | document / slide |
| Books & mail | `epub` `eml` `mbox` `msg` | chapter / message |
| Markup & notebooks | `html` `xml` `rtf` `ipynb` | document |
| Captions | `srt` `vtt` `webvtt` | cue |
| Text | `txt` `md` `log` `json` `jsonl` `ndjson`, any other extension | document |
| Archives | `zip` `7z` `tar` `gz` `tgz` `bz2` `tbz2` `xz` `txz` `zst` `tzst` (rar refused) | member, dispatched by its own format |
| Columnar (`chunkr-tabular`) | `parquet` `feather` `arrow` `ipc` | batch of rows (as a Markdown table) |
| Audio (`chunkr-rs[audio]`) | `wav` `mp3` `flac` `ogg` `oga` `m4a` `m4b` `aac` | transcript segment with timestamps |
| Audio/video via `CHUNKR_FFMPEG` | `opus` `webm` `mkv` `mp4` `m4v` `mov` `avi` `aiff` `wma` `amr` `caf` | transcript segment of the audio track |

```python
subs    = chunkr.load_documents("talk.vtt")       # one Document per cue, with time spans
windows = chunkr.SubtitleChunker(max_seconds=30).chunk_documents(subs)  # start_time_s / end_time_s

records = chunkr.JsonChunker().chunk(open("corpus.jsonl").read())  # whole records, start_record / end_record

docs = chunkr.load_documents("sales.xlsx")            # one Document per sheet
pages = chunkr.load_documents_from_bytes(data, "docx", source="report.docx")
chunkr.supported_extensions()                          # every extension this build handles
```

Metadata rides along into every chunk (`page_number`, `sheet_name`, `slide_number`, `chapter_href`, `source`, `format`, …), so retrieval can filter and cite where a chunk came from. `DirectoryLoader` routes each file to the right chunker: spreadsheets and CSV → `TableChunker`, Markdown → `MarkdownChunker`, code → `CodeChunker`, everything else → `RecursiveChunker`.

**Archives** are expanded, not treated as one blob. Members are dispatched by their own extension, and each document carries `archive_entry` (its path inside the archive) plus `archive_entries` / `archive_skipped` counts. The default limits are 1,000 entries, 512 MiB uncompressed, and depth 2; decompression bombs are cut off mid-stream. A `.csv.gz` becomes one document named by its inner name.

**Columnar files** are the table unit. Install [`chunkr-tabular`](packages/chunkr-tabular), and Parquet/Arrow files dispatch like any other format, with `row_offset` / `row_count` metadata. Extensions register extractors, not chunkers; `chunkr.register_table_loader(name, extensions, loader)` adds a custom tabular format in plain Python.

## PDF parsing and OCR (`chunkr-rs[pdf]`)

The base package ships a lean `lopdf` extractor: the fastest text-only path (~2,900 pages/s), no layout. On PDFs with Identity-H fonts (common in modern exports) it cannot map the text and emits `?Identity-H Unimplemented?`. The optional extension adds layout-aware parsing via liteparse and maps everything into normal `Document`s:

```bash
pip install "chunkr-rs[pdf]"                    # or: pip install chunkr-pdf
pip install "chunkr-pdf[ocr-rapid]"             # + an OCR engine (also: ocr-paddle, ocr-easyocr, ocr-surya)
```

```python
from chunkr_pdf import PDFParser

parser = PDFParser(preset="structure")           # presets: retrieval (default), faithful, structure
pages  = parser.load_pages("report.pdf")         # one Document per page; blocks, headings, tables
raw    = PDFParser(preset="faithful", sanitize={"enabled": False}).load("report.pdf")
```

`output`, `granularity`, `extract`, `sanitize`, `scope`, and `on_error` are configurable; unknown keys raise instead of being ignored. `chunkr.PDFLoader()` picks the backend up automatically (`backend="auto"`).

OCR is pluggable and off by default. `ocr.mode="auto"` OCRs only pages whose text layer is broken:

| `ocr.backend` | Engine | Install |
| :--- | :--- | :--- |
| `tesseract` | liteparse's bundled engine | nothing |
| `server` | any service speaking the liteparse OCR API (`POST /ocr`) | run the service |
| `rapidocr` | RapidOCR / PP-OCRv6 ONNX, CPU-friendly | `chunkr-pdf[ocr-rapid]` |
| `paddleocr` | PaddleOCR 3.x, best CJK | `chunkr-pdf[ocr-paddle]` |
| `easyocr` | EasyOCR, 80+ languages | `chunkr-pdf[ocr-easyocr]` |
| `surya` | Surya OCR 2 (VLM) | `chunkr-pdf[ocr-surya]` + llama.cpp/vLLM |
| your callable | `chunkr.register_ocr_backend("name", engine)` | n/a |

Rust users get the same engines through `pdf-ocr`, `pdf-ocr-ppocr` (in-process ONNX, accelerated with coreml/cuda/directml/openvino/tensorrt/webgpu), or any HTTP OCR server via `ocr.server_url`. Whole-document services that return page Markdown plug in as parser backends: `docling`, `mistral`, and any OpenAI-compatible VLM ship in `chunkr_pdf.parsers`.

## Audio and video

Audio decodes in pure Rust and is transcribed through a registered transcriber, so a recording chunks into the time windows a person actually spoke, and every chunk cites its timestamp:

```python
docs    = chunkr.load_documents("episode.mp3")     # one Document per transcript segment
chunks  = chunkr.SubtitleChunker(max_seconds=60).chunk_documents(docs)  # start_time_s / end_time_s
```

- `chunkr-audio` registers Whisper on install. Anything returning `{"start", "end", "text", "speaker"?, "words"?}` can be registered with `chunkr.register_transcriber(name, fn)`.
- When speakers are available, windows never mix them; cue windows never split a cue and carry `speaker`, `word_count`, `first_word_s`, `last_word_s`.
- `CHUNKR_AUDIO_WINDOW_S=30` cuts long recordings at the quietest point near each seam (no audio dropped, no overlapping windows). Measured on real speech: 0.094 → 0.101 WER, zero seams cutting loud speech.
- Opus and video containers (`.mp4`, `.mov`, `.mkv`, …) decode through `CHUNKR_FFMPEG` when the built-in path cannot handle them. Models are fetched on demand with `chunkr models pull base.en` and SHA-256 verified.

## CLI

```bash
cargo install chunkr                        # installs the `chunkr` binary
chunkr notes.md --strategy recursive --chunk-size 1000 --overlap 120 --format jsonl
chunkr docs/ --strategy dir --out-file chunks.jsonl
chunkr report.pdf --format text             # PDFs, spreadsheets, office docs, EPUBs
```

Every chunk keeps the unit it came from, and text output names it:

```
=== report.xlsx · sheet Budget 1/2 ===
--- [CHUNK 0] ---
| Item | Rate | Revenue |
| --- | --- | --- |
| Widget | 15% | $1,234.50 |
```

## JavaScript / WASM

```js
import { RecursiveChunker } from "chunkr-wasm";

const chunks = new RecursiveChunker(1000, 120).chunk(text);
```

Works in browsers, Cloudflare Workers, and Node; PDFs can be chunked in memory at the edge. See [wasm/](wasm/).

## Benchmarks

**Method:** Apple M4 (10 threads), Python 3.12, byte-identical corpora, matched chunk sizes, chunker construction excluded. Chunking figures are medians of 15 runs; PDF figures are medians of 5. Raw data and scripts: [`benchmarks/`](benchmarks/README.md).

### Scoreboard

| Question | chunkr | Best rival | Result |
| :--- | ---: | ---: | :--- |
| Fastest recursive prose? | **2,245 MB/s** | LangChain 747 MB/s | ✅ **3.0× faster** |
| Best retrieval recall? | **R@5 0.792** | LangChain 0.762 | ✅ **best at every k** |
| Fewest cut answers? | **1.000 integrity** | 0.970 | ✅ **no answers cut** |
| PDF text recovery? | **99.6%** | PyMuPDF 99.9% | ✅ **near-tie, 1.09× faster** |
| Fastest BPE tokens? | 37 MB/s | **Chonkie 153 MB/s** | ❌ **0.25×, we lose** |

The BPE loss is shown deliberately: exact-token chunking is dominated by `tiktoken` encoding, and `RecursiveChunker` is the faster choice for normal prose.

### Chunking speed

Higher is better. Best competitor in each row; **bold** = chunkr wins.

| Workload | chunkr | Best alternative | Speedup |
| :--- | ---: | :--- | ---: |
| Recursive prose, 1 MB | **2,245 MB/s** | LangChain 747 MB/s | **3.0×** |
| Recursive prose, 5 MB | **2,027 MB/s** | LangChain 673 MB/s | **3.0×** |
| Fixed-width chars, 1 MB | **760 MB/s** | Chonkie 23 MB/s | **33×** |
| Markdown, 500 KB | **861 MB/s** | LangChain 67 MB/s | **13×** |
| Python code, 200 KB | **3,265 MB/s** | LangChain 624 MB/s | **5.2×** |
| Parallel batch, 100 × 50 KB | **3,083 MB/s** | LangChain loop 674 MB/s | **4.6×** |
| BPE tokens, 200 KB | 37 MB/s | **Chonkie 153 MB/s** | **0.25×** |

**Read this:** chunkr is ~3× faster than LangChain on default recursive chunking, and 4.6–33× faster on fixed-width, Markdown, code, and batch workloads. The 33× fixed-width win is measured against Chonkie; LangChain's character-by-character scanner is ~500× slower and not a realistic baseline for prose.

**Why it wins:** zero-copy slices avoid per-chunk string copies, Rayon parallelizes documents without the GIL, and sentence-aware separators keep answers whole instead of cutting them at a fixed character count.

<details>
<summary><strong>Full throughput matrix</strong> (MB/s, medians)</summary>

| Library | Recursive 1 MB | Fixed width 1 MB | Markdown 500 KB | Python 200 KB | BPE tokens 200 KB |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **chunkr** | **2,245** | **760** | **861** | **3,265** | 37 |
| LangChain | 747 | 1.5 | 67 | 624 | 43 |
| Chonkie | 222 | 23 | n/a | n/a | **153** |
| text-splitter | 172 | n/a | 40 | 5.7 | 7.3 |
| semchunk | 41 | n/a | n/a | n/a | n/a |
| LlamaIndex | 9.8 | n/a | 19 | n/a | 2.0 |

</details>

### Retrieval quality

Chroma's token-level benchmark: 472 questions, 5 corpora, `all-MiniLM-L6-v2` embeddings, global retrieval. `R@k` = share of gold answer characters covered by the top-k chunks. Higher is better.

| Splitter | R@5 | R@10 | R@15 | Avg chunk chars |
| :--- | ---: | ---: | ---: | ---: |
| **chunkr `RecursiveChunker` (defaults)** | **0.792** | **0.878** | **0.913** | 854 |
| LangChain | 0.762 | 0.862 | 0.893 | 745 |
| text-splitter | 0.762 | 0.846 | 0.892 | 790 |
| Chonkie | 0.752 | 0.842 | 0.892 | 701 |
| semchunk | 0.736 | 0.851 | 0.883 | 644 |
| LlamaIndex | 0.654 | 0.752 | 0.805 | 4,136 |

chunkr leads recall at every k: **+0.030 / +0.016 / +0.020** over the next best. `P@k` favors shorter chunks, so chunkr's larger average chunk size costs it there; at matched chunk length (500–900 chars), chunkr **matches or beats every library on both recall and purity** at every budget. Full sweep: [`benchmarks/README.md`](benchmarks/README.md#accuracy-tuning-tune_accuracypy).

### Real files, not just text

Hugging Face corpora loaded as actual `.txt` / `.csv` files, BM25 retrieval, gold evidence from the dataset. `hit@5` = answer inside a top-5 chunk; `integrity` = no chunk boundary cuts through the answer.

| Corpus | Splitter | hit@5 | Integrity |
| :--- | :--- | ---: | ---: |
| SQuAD articles | **chunkr** | **0.854** | **1.000** |
| SQuAD articles | naive 1,000-char window | 0.846 | 0.970 |
| WikiTableQuestions | **chunkr** | **0.440** | **0.944** |
| WikiTableQuestions | naive 1,000-char window | 0.376 | 0.878 |

Sentence-aware boundaries never cut an answer in two, and a CSV loads as a Markdown table with its header on every row. On short abstracts (~1.5 KB), any chunker costs ~2 nDCG points; at a 2,000-character target chunkr returns to parity with not chunking at all. Container runs (`.gz`, `.tar.gz`, `.7z`) reproduce the plain-file numbers exactly, 16/16 parity-EXACT.

### PDF extraction

2,066-page textbook (19.9 MB), median of 5 runs.

| Reader | Time | Pages/s | Words recovered | Layout |
| :--- | ---: | ---: | ---: | :--- |
| **chunkr fast (`lopdf`)** | **703 ms** | **2,940** | 0.8% | n/a |
| **chunkr `[pdf]` (liteparse)** | 2,280 ms | 906 | **99.6%** | headings, tables |
| PyMuPDF (`fitz`) | 2,489 ms | 830 | 99.9% | n/a |
| pypdf (pure Python) | 11,827 ms | 175 | 99.5% | n/a |

The fast path is the right default for clean PDFs and the wrong one for Identity-H fonts: it reads 0.8% of the textbook's words. `chunkr-rs[pdf]` recovers **99.6%**, matching PyMuPDF and pypdf, while staying faster than both, and adds 9,915 headings and 580 tables as chunk metadata. End to end (extract + recursive chunk), the textbook takes **764 ms** on the fast path (15.3× pypdf + LangChain) and **2,293 ms** with the extension (5.1× pypdf + LangChain). The fast-path time is speed only; on an Identity-H document its output is not usable for retrieval.

## FAQ

- **Python 3.13 / 3.14?** Wheels cover 3.8–3.13; the `[pdf]` extra needs 3.10+.
- **Threads or processes?** `par_chunk_documents` / `par_chunk_texts` use Rayon and release the GIL; chunkers are cheap to construct and reusable.
- **Custom separators or tokenizer?** `RecursiveChunker(separators=[...])`, `HFTokenChunker.from_file(...)`; `chunkr.SENTENCE_SEPARATORS` is the retrieval-tuned default hierarchy.
- **Why is BPE chunking slower?** `tiktoken` encoding dominates; use `RecursiveChunker` unless exact token bounds are required.
- **Metadata?** `Document(content, metadata)`; chunkers preserve input metadata and add chunker-specific keys.

## Contributing

Issues and PRs welcome. See [`PUBLISHING.md`](PUBLISHING.md) for the release process and run `cargo test`, `pytest tests`, `pytest packages/chunkr-pdf/tests`, and `pytest packages/chunkr-tabular/tests` before opening one.

## License

MIT.
