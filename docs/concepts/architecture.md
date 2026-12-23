# Architecture & Internals

How the Rust core slices text, scans separators, and releases the GIL for batch calls.

---

## 1. Zero-Copy Memory Model

Pure-Python chunkers allocate new string objects as they split:
1. Slicing a Python string (`s[start:end]`) copies UTF-8 bytes into a newly allocated heap object.
2. Building intermediate lists of paragraphs and sentences triggers heavy garbage collector (GC) churn.

Chunkr works on byte offsets into the input buffer and builds Python `Document` objects
only for the final chunks:

```mermaid
graph TD
    A["Original Input Buffer (Contiguous Memory)"] --> B["Rust Byte Slice (&str)"]
    B --> C["SIMD Boundary Scanner (Index Pointers)"]
    C --> D1["Chunk 1 Slice: offset 0..480"]
    C --> D2["Chunk 2 Slice: offset 430..910"]
    C --> D3["Chunk 3 Slice: offset 860..1340"]
    D1 & D2 & D3 --> E["PyO3 C-ABI Direct String Instantiation"]
```

- Text is passed from Python as a contiguous C-level pointer.
- The Rust engine computes start and end byte offsets (`start_char`, `end_char`) without copying memory.
- Final `Document` instances are built through PyO3 at the chunk boundary, not for every intermediate slice.

---

## 2. SIMD Vectorized Separator Scanning

Finding separators like `\n\n`, `\n`, and whitespace in gigabyte-scale documents is often the primary bottleneck in recursive splitting.

`memchr` selects a vectorized implementation at runtime: AVX2 or AVX-512 on x86_64 and
NEON on ARM64. The recursive splitter calls `memchr::memmem` to locate multi-byte
separators such as `\n\n` instead of walking the text one character at a time. This is
the only place the crate links `memchr`; the other chunkers use byte and character
iteration directly.

---

## 3. Rayon Multi-Threading & GIL Bypass

CPython's Global Interpreter Lock (GIL) stops pure-Python code from running on several
cores in one process.

When you call `par_chunk_documents()` or `par_chunk_texts()`:

```rust
// Native Rust GIL release
py.allow_threads(|| {
    documents.par_iter().map(|doc| {
        chunker.chunk(&doc.content)
    }).collect()
})
```

1. Chunkr releases the Python GIL with `py.allow_threads`.
2. The Rust thread pool ([Rayon](https://github.com/rayon-rs/rayon)) distributes document chunking across threads.
3. The GIL is reacquired to return the Python list.

On the committed `batch_100x50kb` benchmark (100 documents of 50 KB, Apple M4 with 10
cores) `par_chunk_texts` runs at 3,083 MB/s against 1,817 MB/s for a sequential `chunk()`
loop, a 1.7x difference. Single-document calls stay on one thread, so they do not scale
with core count. Numbers are in
[`benchmarks/results/chunking-20261011-005545.md`](https://github.com/d1pankarmedhi/chunkr/blob/main/benchmarks/results/chunking-20261011-005545.md).

---

## 4. Late Chunking Mathematical Formulation

Standard chunking embeds each chunk $c_j$ independently:

$$
e_j = \text{Encoder}(c_j)
$$

Because $c_j$ lacks context from earlier or later paragraphs, its vector representation is incomplete.

**Late Chunking** encodes the entire document $D = (t_1, t_2, \dots, t_N)$ with a transformer model:

$$
(h_1, h_2, \dots, h_N) = \text{Transformer}(t_1, t_2, \dots, t_N)
$$

Where $h_i \in \mathbb{R}^d$ is the contextualized token embedding of token $t_i$. Because self-attention attends to every other token across the full document:

$$
\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V
$$

Every token $h_i$ encodes global document context.

`LateChunker` snaps chunk boundaries as index intervals $S_j = [start_j, end_j]$ in token space, and computes the final chunk embedding $e_j$ via mean-pooling:

$$
e_j = \frac{1}{|S_j|} \sum_{i \in S_j} h_i
$$

The resulting vector $e_j$ covers tokens before and after the chunk boundary as well as
inside it.

---

## 5. Native PDF Extraction Engine

Traditional Python PDF loaders run through multiple translation layers:
- `pypdf` is written in interpreted Python and parses binary byte arrays sequentially.
- `PyMuPDF` / `fitz` ships compiled C libraries (MuPDF).

Chunkr embeds `lopdf` natively in Rust:
1. **Cross-reference table (xref) parsing**: resolves PDF object offsets.
2. **FlateDecode stream decompression**: zlib/deflate decompression in native code.
3. **Font mapping**: reads `ToUnicode` CMap tables to turn glyph ids into UTF-8 strings.
4. **Direct output**: emits `Document` instances to Python at 2,940 pages/s on the
   committed 2,066-page benchmark (fast backend, Apple M4). The `chunkr-rs[pdf]`
   liteparse backend runs at 909 pages/s on the same book and recovers text the fast
   backend misses on Identity-H fonts; see [Parser & OCR Backends](../backends.md).
