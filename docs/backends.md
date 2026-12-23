# Parser & OCR Backends

Chunkr extracts PDF text in two layers: a **parser backend** turns the file into
pages, and an optional **OCR engine** fills in text on pages whose text layer is
missing or broken. Both are pluggable.

---

## Parser backends

| Backend | Install | What it gives |
| :--- | :--- | :--- |
| `fast` | base package | Text per page through `lopdf`. Fastest path; no layout, headings, tables, or OCR. |
| `liteparse` | `pip install "chunkr-rs[pdf]"` (or `chunkr-pdf`) | Layout, headings, tables, page labels, and OCR through liteparse. |
| `auto` | base package | Uses `liteparse` when it is installed, otherwise `fast`. |

```python
import chunkr

print(chunkr.PDFLoader.available_backends())
# ['liteparse', 'fast', 'auto']  (liteparse appears only when installed)
```

### Choosing a backend

```python
# Default: high-fidelity when installed, fast otherwise
pages = chunkr.PDFLoader(backend="auto").load_pages("report.pdf")

# Force the built-in extractor
pages = chunkr.PDFLoader(backend="fast").load_pages("report.pdf")

# Configure the high-fidelity parser
pages = chunkr.PDFLoader(
    backend="liteparse",
    config={"ocr": {"mode": "auto"}},
).load_pages("report.pdf")
```

### When `fast` is not enough

`fast` reads simple font encodings only. On PDFs whose fonts are `/Type0` with
`/Encoding /Identity-H`, it emits a placeholder string instead of the text. On the
2,066-page textbook in `benchmarks/results/pdf-20261011-010843.json` it recovers
0.8% of the words; the `liteparse` backend recovers 99.6% and adds 9,915 headings
and 580 tables as chunk metadata. If extracted text contains repeated
`?Identity-H Unimplemented?` strings, install `chunkr-rs[pdf]` or switch the
backend.

See [Benchmarks](benchmarks/performance.md) for timings on both backends.

---

## Configuring the parser

`config` accepts the same options in every language, as a dict or a
`chunkr.ParserConfig`. Unknown keys raise instead of being ignored.

```jsonc
{
  "output": "text",              // text | markdown
  "granularity": "page",         // page | block
  "keep_blocks": true,           // attach typed blocks as metadata["blocks"]
  "include_bboxes": true,
  "include_page_labels": true,
  "include_complexity": false,   // per-page needs_ocr + reasons
  "extract": {
    "tables": "markdown",        // markdown | none
    "headings": true
  },
  "sanitize": { "enabled": true },
  "scope": {
    "target_pages": "3,7-9"      // optional page selection
  },
  "on_error": "fail"             // fail | skip_page
}
```

### Presets

`chunkr_pdf.PDFParser` takes a preset (`retrieval`, the default; `faithful` for raw
backend output; `structure` to keep block structure) and lets you override any
group:

```python
from chunkr_pdf import PDFParser

parser = PDFParser(preset="structure")
pages = parser.load_pages("report.pdf")   # one Document per page
text = parser.text("report.pdf")          # plain text

raw = PDFParser(preset="faithful", sanitize={"enabled": False}).load("report.pdf")
```

The `PDFParser` object closes its OCR proxy on `close()` or when used as a context
manager (`with PDFParser() as parser:`).

---

## Whole-document services

Engines that return page Markdown or HTML for the whole document plug in as parser
backends. `chunkr_pdf.parsers` ships three:

```python
from chunkr_pdf import parsers
import chunkr

chunkr.register_pdf_backend("docling", parsers.docling("http://localhost:5001"))
chunkr.register_pdf_backend(
    "mistral", parsers.mistral("MISTRAL_API_KEY")
)
chunkr.register_pdf_backend(
    "vlm", parsers.vlm("http://localhost:8000/v1", "Qwen/Qwen2.5-VL-7B-Instruct")
)

pages = chunkr.PDFLoader(backend="docling").load_pages("report.pdf")
```

| Function | Talks to | Notes |
| :--- | :--- | :--- |
| `parsers.docling(url, options=None, timeout=600.0)` | docling-serve `POST /v1/convert/file` | Uses structured output grouped by page when available, else Markdown. |
| `parsers.mistral(api_key, model="mistral-ocr-latest", base_url=..., include_images=False)` | Mistral OCR `POST /v1/ocr` | One Markdown page per PDF page. |
| `parsers.vlm(base_url, model, api_key=None, prompt=None, dpi=200.0)` | Any OpenAI-compatible `/chat/completions` vision endpoint | Rasterises each page and sends it as an image; works with olmOCR, Qwen-VL, and self-hosted vLLM or LM Studio servers. |

These functions need network access to the service you point them at; nothing is
sent anywhere until you register and select one.

### Custom parser backend

A parser backend is any callable `(source, config_json) -> payload_json`, where
`source` is a path, `bytes`, or file object:

```python
import json, chunkr

def my_backend(source, config_json=""):
    return json.dumps({
        "version": "my-parser-1",
        "pages": [{"page_number": 1, "text": "..."}],
    })

chunkr.register_pdf_backend("house", my_backend)
print(chunkr.pdf_backends())            # ['house']
pages = chunkr.PDFLoader(backend="house").load_pages("report.pdf")
chunkr.unregister_pdf_backend("house")  # -> True
```

Pages in the payload can carry `text`, `markdown`, and `blocks`; convert a payload
outside a loader with `chunkr.pages_to_documents(payload, config=None, source=None)`.

---

## OCR engines

OCR is off by default. `ocr.mode` selects when it runs:

| `ocr.mode` | Behaviour |
| :--- | :--- |
| `off` | Never run OCR (default). |
| `auto` | OCR only pages flagged by the complexity gate. |
| `always` | OCR every page. |
| `server` | OCR every page through `ocr.server_url`. |

Under `auto`, a page is sent to OCR when its complexity reasons include `scanned`,
`no_text`, or `garbled`. Override the set with `ocr.auto_reasons` and the length
cutoff with `ocr.auto_min_chars`. On a fully digital file, `auto` performs zero OCR calls.

### Packaged engines

```bash
pip install "chunkr-pdf[ocr-rapid]"    # RapidOCR (ONNX, CPU) + onnxruntime
pip install "chunkr-pdf[ocr-paddle]"   # PaddleOCR 3.x
pip install "chunkr-pdf[ocr-easyocr]"  # EasyOCR (torch)
pip install "chunkr-pdf[ocr-surya]"    # Surya OCR 2 (needs llama.cpp or vLLM)
```

| `ocr.backend` | Engine | Languages | Notes |
| :--- | :--- | :--- | :--- |
| `tesseract` | liteparse's bundled Tesseract | 100+ | No extra install. `tessdata_path` points at custom models. |
| `rapidocr` | RapidOCR (PP-OCR ONNX) | EN, ZH and more | CPU-friendly, ~27 MB extra. |
| `paddleocr` | PaddleOCR 3.x | Best on CJK | Heavy runtime; accepts a `textline_orientation` option in `ocr.plugin.options`. |
| `easyocr` | EasyOCR | 80+ | Torch dependency. |
| `surya` | Surya OCR 2 | 90+ | VLM; GPU recommended. |
| `server` | Any server speaking the protocol below | Depends | Set `ocr.server_url`. |
| registered name | Your own callable | Any | See [Custom OCR engine](#custom-ocr-engine). |

```python
from chunkr_pdf import PDFParser

parser = PDFParser(ocr={"mode": "auto", "backend": "rapidocr"})
pages = parser.load_pages("scan.pdf")
```

The same config works through `PDFLoader`:

```python
import chunkr

pages = chunkr.PDFLoader(
    backend="auto",
    config={"ocr": {"mode": "auto", "backend": "rapidocr", "language": "en"}},
).load_pages("scan.pdf")
```

### Engine accuracy

Measured on 43 pages from the two benchmark PDFs at 200 dpi against each page's
own text layer (`benchmarks/README.md`). `char_sim` is order-sensitive text similarity;
`token_recall` is the share of words recovered.

| Engine | Where it runs | char_sim | token_recall | ms/page |
| :--- | :--- | ---: | ---: | ---: |
| `ppocr` medium | Rust, ONNX in-process | 0.854 | 0.959 | 2,860 |
| `paddleocr` | Python, Paddle runtime | 0.805 | 0.960 | 15,861 |
| `tesseract` | liteparse wheel | 0.749 | 0.957 | 1,358 |
| `ppocr` tiny | Rust, ONNX in-process | 0.738 | 0.954 | 276 |
| `rapidocr` | Python, ONNX | 0.728 | 0.956 | 1,807 |
| `ppocr` small | Rust, ONNX in-process | 0.725 | 0.958 | 742 |
| `easyocr` | Python, torch | 0.607 | 0.955 | 3,932 |

`ppocr` rows use the Rust backend below. Latency columns vary with cache and
thermals; treat them as orders of magnitude. All engines recover about 98% of the
words on the textbook; `char_sim` separates them because reading order and
segmentation differ.

### Custom OCR engine

Register a callable that takes one page image as PNG bytes and returns word-level
results:

```python
import chunkr

def my_engine(page_png: bytes, *, language="en", page_number=1, dpi=150, options=None):
    return [
        {"text": "Total revenue", "bbox": [72.0, 90.0, 210.0, 104.0], "confidence": 0.98},
    ]

chunkr.register_ocr_backend("house", my_engine)
print(chunkr.ocr_backends())            # registered engine names
chunkr.unregister_ocr_backend("house")  # -> True
```

Results are in pixel coordinates of the rendered page image, in reading order.
Each item has `text`, `bbox` (`[x1, y1, x2, y2]`), `confidence` (0 to 1), and
optionally `polygon` (`[[x, y], ...]`, four points) so rotated text can be
reoriented. Engine-specific settings are read from `ocr.plugin.options`.

A plain string return is accepted as one full-page block. It discards layout,
so prefer the list form.

When liteparse parses with a Python engine, chunkr starts a loopback-only HTTP
proxy on an ephemeral port, forwards each page image to your callable, and
returns the results to liteparse for reading order, rotation, and merging with the
existing text layer. `ocr.plugin.warmup=true` loads the engine when the parser is
built, so a missing dependency fails immediately. Set `ocr.plugin.concurrency` to
the number of pages your engine can serve at once; engines that are not
thread-safe are serialized.

### OCR over HTTP

Set `ocr.server_url` to any service implementing `POST /ocr` with
`multipart/form-data` fields `file` (PNG bytes) and `language` (ISO 639-1):

```json
{
  "results": [
    {"text": "Total revenue", "bbox": [72, 90, 210, 104], "confidence": 0.98}
  ]
}
```

```python
pages = chunkr.PDFLoader(
    backend="auto",
    config={
        "ocr": {
            "mode": "server",
            "server_url": "http://127.0.0.1:8828/ocr",
            "headers": [["Authorization", "Bearer ..."]],
            "language": "en",
            "hedge_delays_ms": [0, 250],
            "failure_fatal": false
        }
    },
).load_pages("scan.pdf")
```

`hedge_delays_ms` sends duplicate requests after each delay and keeps the first
reply, which reduces tail latency on slow remote services.
`failure_fatal=false` keeps the page's text layer when OCR fails instead of failing
the load. Reference servers for EasyOCR, PaddleOCR, and Surya OCR live in the
[liteparse repository](https://github.com/run-llama/liteparse/tree/main/ocr).

### OCR helpers

```python
chunkr.ocr_language("eng")          # 'en'  (normalizes to ISO 639-1)
chunkr.format_page_range([3, 7, 8, 9])  # '3,7-9'
```

`chunkr.pages_needing_ocr(payload, config=None)` returns the pages that the
`auto` gate would send to OCR.

---

## Configuration reference

```jsonc
{
  "ocr": {
    "mode": "off",                // off | auto | always | server
    "backend": "tesseract",       // tesseract | rapidocr | paddleocr | easyocr | surya | server | <registered>
    "language": "eng",            // ISO 639-1 or Tesseract code; normalized per backend
    "server_url": null,           // mode="server": URL of an OCR HTTP service
    "headers": [],                // extra HTTP headers as [name, value] pairs
    "hedge_delays_ms": [],        // e.g. [0, 250]
    "failure_fatal": false,       // fail the load when OCR fails
    "tessdata_path": null,        // tesseract models
    "num_workers": 0,             // 0 = engine default
    "auto_reasons": [],           // empty = scanned, no_text, garbled
    "auto_min_chars": 0,
    "ppocr": {                    // Rust pdf-ocr-ppocr builds
      "preset": "small",          // tiny | small | medium
      "models_dir": null,         // default: $OAR_HOME (~/.oar)
      "device": "cpu"             // must match the compiled accelerator
    },
    "plugin": {                   // Python engines and custom backends
      "options": {},              // forwarded to the engine
      "timeout_ms": 60000,
      "concurrency": 1,
      "warmup": true,
      "port": 0                   // 0 = ephemeral loopback port
    }
  }
}
```

Validation happens when the config is built:

- `backend="server"` or `mode="server"` requires `server_url`.
- An unknown backend name fails with the list of available backends.
- In an `ocr.auto_reasons` entry, `sparse-text` may be written as `sparse_text`;
  both name the same reason.
- `ocr.ppocr.device` must match the accelerator compiled into the build; a
  mismatch is a configuration error, not a silent fall back to CPU.

---

## Rust

| Feature | Adds |
| :--- | :--- |
| `pdf` | liteparse parser backend (`PDFLoader`, `PdfParser`). |
| `pdf-ocr` | Bundled Tesseract engine for `ocr.backend="tesseract"` (compiles Tesseract). |
| `pdf-ocr-ppocr` | In-process ONNX PP-OCR engine; models download on first use into `$OAR_HOME` unless `ocr.ppocr.models_dir` is set. |
| `pdf-ocr-ppocr-coreml` / `-cuda` / `-directml` / `-openvino` / `-tensorrt` / `-webgpu` | Match `ocr.ppocr.device` and enable one accelerator. |

```rust
use chunkr::parser::{PdfParser, ParserConfig};

let parser = PdfParser::new(ParserConfig::default());
let documents = parser.load_pages("report.pdf")?;
```

Any OCR engine for Rust can be injected with
`PdfParser::with_ocr_engine(Arc<dyn OcrEngine>)`, which re-exports liteparse's
`OcrEngine` trait. The `ocr.backend="server"` and `ocr.server_url` routes work in
Rust builds as well.

---

## See also

- [Loaders & Streaming](guides/loaders-and-streaming.md) for `PDFLoader` methods.
- [Benchmarks](benchmarks/performance.md) for PDF timings and the OCR accuracy source.
- [Troubleshooting](guides/troubleshooting.md) for common PDF extraction errors.
