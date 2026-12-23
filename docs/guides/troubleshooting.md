# Troubleshooting & Common Pitfalls

Quick solutions for common errors and edge cases encountered when deploying Chunkr.

---

## 1. `ModuleNotFoundError: No module named 'chunkr'`

### Cause
You ran `pip install chunkr` instead of `pip install chunkr-rs`.

On PyPI, the name `chunkr` belongs to a legacy OCR package that does not expose the `import chunkr` interface.

### Solution
Uninstall the incorrect package and install `chunkr-rs`:
```bash
pip uninstall chunkr
pip install chunkr-rs
```

Then verify in Python:
```python
import chunkr
print(chunkr.__doc__)
```

---

## 2. High CPU Utilization / Multi-Tenant Thread Starvation

### Symptom
When calling `par_chunk_documents()` inside a multi-tenant microservice (e.g. FastAPI with multiple Gunicorn/Uvicorn workers), CPU usage spikes to 100% across all cores.

### Cause
By default, Chunkr's underlying Rust multi-threading engine ([Rayon](https://github.com/rayon-rs/rayon)) utilizes all available physical and logical CPU cores for parallel batch processing. If you have 8 web worker processes each spawning 16 threads, CPU contention will occur.

### Solution
Limit the number of Rayon worker threads per process using the `RAYON_NUM_THREADS` environment variable:

```bash
# In your Dockerfile or shell environment
export RAYON_NUM_THREADS=4
```

Or set it in Python before importing `chunkr`:
```python
import os
os.environ["RAYON_NUM_THREADS"] = "4"
import chunkr
```

---

## 3. Out-of-Memory (OOM) on Multi-Gigabyte Files

### Symptom
Python crashes with `MemoryError` or process is killed by OS `OOMKilled` when processing multi-GB log files or database dumps.

### Cause
Reading a 5 GB file entirely into a Python `str` object allocates 5–10 GB of RAM in memory before chunking even begins.

### Solution
Use `StreamChunker`, which streams data through a constant-memory sliding window:

```python
import chunkr

streamer = chunkr.StreamChunker(chunk_size=1000, overlap=100)

# Memory footprint remains under ~10 MB regardless of file size
with open("massive_file.log", "r", encoding="utf-8") as f:
    for chunk in streamer.chunk_text(f.read(1024 * 1024)):  # Stream in 1 MB blocks
        process(chunk)
```

---

## 4. `HFTokenChunker` Fails to Load Model

### Symptom
`RuntimeError: Failed to parse tokenizer.json` when initializing `HFTokenChunker.from_file()`.

### Cause
`HFTokenChunker` expects a Hugging Face **fast tokenizer definition file** (`tokenizer.json`), which contains the subword vocabulary and BPE merges. Passing PyTorch checkpoint files (`pytorch_model.bin`, `model.safetensors`, or `tokenizer_config.json`) will fail.

### Solution
Ensure you target the `tokenizer.json` file specifically:
```python
import chunkr

# Option A: Local tokenizer.json file
chunker = chunkr.HFTokenChunker.from_file(
    path="path/to/tokenizer.json",
    chunk_size=512,
    overlap=50
)

# Option B: Load directly from Hugging Face transformers object
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("meta-llama/Meta-Llama-3-8B")
chunker = chunkr.HFTokenChunker.from_tokenizer(tok, chunk_size=512, overlap=50)
```

---

## 5. Late Chunking Embedding Shape Mismatch

### Symptom
`ValueError: Token embeddings dimension does not match token length` when calling `late_chunker.pool_embeddings(token_embeddings, chunks)`.

### Cause
`LateChunker.pool_embeddings` expects the unpooled 2D token hidden state sequence for the document (shape: `[sequence_length, hidden_dimension]`), **not** the already pooled sentence embedding (shape: `[hidden_dimension]`).

### Solution
Pass `last_hidden_state[0]` from your transformer model:

```python
import torch
import chunkr
from transformers import AutoTokenizer, AutoModel

tokenizer = AutoTokenizer.from_pretrained("jinaai/jina-embeddings-v2-base-en")
model = AutoModel.from_pretrained("jinaai/jina-embeddings-v2-base-en")

inputs = tokenizer(full_text, return_tensors="pt")
with torch.no_grad():
    outputs = model(**inputs)
    # Correct: [seq_len, hidden_dim] as Python List[List[float]]
    token_embeddings = outputs.last_hidden_state[0].tolist()

late_chunker = chunkr.LateChunker(chunk_size=400, overlap=40)
chunks = late_chunker.chunk(full_text)
pooled = late_chunker.pool_embeddings(token_embeddings, chunks)
```

---

## 6. Windows UTF-8 Encoding Issues

### Symptom
`UnicodeDecodeError: 'charmap' codec can't decode byte...` when reading text files on Windows before passing them to Chunkr.

### Cause
On Windows, standard Python `open(file)` defaults to the local legacy ANSI code page (e.g. `cp1252`), rather than UTF-8.

### Solution
Always specify `encoding="utf-8"` when reading files in Python:
```python
with open("document.md", "r", encoding="utf-8") as f:
    text = f.read()

chunks = chunkr.RecursiveChunker().chunk(text)
```
Or let Chunkr's built-in loaders handle it natively:
```python
# Chunkr's native loaders handle UTF-8 and binary decoding in Rust
loader = chunkr.DirectoryLoader()
chunks = loader.load_and_chunk("./documents")
```
