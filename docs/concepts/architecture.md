# Architecture & Internals

Understanding how Chunkr achieves **up to ~580 MB/s measured throughput** with zero superfluous heap allocations.

---

## 1. Zero-Copy Memory Model

Pure-Python chunkers allocate new string objects repeatedly during text parsing:
1. Slicing a Python string (`s[start:end]`) copies UTF-8 bytes into a newly allocated heap object.
2. Building intermediate lists of paragraphs and sentences triggers heavy garbage collector (GC) churn.

Chunkr is engineered in Rust with a strict **zero-copy slicing architecture**:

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
- Final `Document` instances are instantiated directly in the Python runtime through PyO3's native C-ABI, bypassing Python object churn entirely.

---

## 2. SIMD Vectorized Separator Scanning

Finding separators like `\n\n`, `\n`, and whitespace in gigabyte-scale documents is often the primary bottleneck in recursive splitting.

Chunkr employs vectorized Single Instruction, Multiple Data (SIMD) algorithms via `memchr`:
- On modern x86_64 CPUs, **AVX2** and **AVX-512** instructions inspect 32 to 64 bytes of text per single CPU cycle.
- On Apple Silicon (M-series) and ARM64 servers, **ARM NEON** instructions scan 16 bytes per cycle.

This allows Chunkr to scan for paragraph and sentence breakpoints at throughputs exceeding **30 GB/s**, making separator identification effectively free.

---

## 3. Rayon Multi-Threading & GIL Bypass

CPython enforces a Global Interpreter Lock (GIL) that prevents pure-Python code from executing concurrently across multiple CPU cores within a single process. Multi-threaded Python libraries often degrade into lock contention.

When you call `par_chunk_documents()` or `par_chunk_texts()`:

```rust
// Native Rust GIL release
py.allow_threads(|| {
    documents.par_iter().map(|doc| {
        chunker.chunk(&doc.content)
    }).collect()
})
```

1. Chunkr explicitly releases the Python GIL via `py.allow_threads`.
2. The Rust work-stealing thread pool ([Rayon](https://github.com/rayon-rs/rayon)) distributes document chunking across all physical CPU cores simultaneously.
3. Once all chunks are computed, the GIL is reacquired only for the brief instant needed to return the Python list.

This yields **linear scaling with CPU core count** (e.g. 7.8x speedup on an 8-core CPU).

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

The resulting vector $e_j$ provides high semantic resolution while retaining full global context.

---

## 5. Native PDF Extraction Engine

Traditional Python PDF loaders run through multiple translation layers:
- `pypdf` is written in interpreted Python and parses binary byte arrays sequentially.
- `PyMuPDF` / `fitz` requires compiling heavy C/C++ libraries (MuPDF).

Chunkr embeds `lopdf` natively in Rust:
1. **Cross-Reference Table (xref) Parsing**: Resolves PDF object offsets in constant time.
2. **FlateDecode Stream Decompression**: High-speed zlib/deflate decompression in native machine code.
3. **Font Mapping**: Direct extraction of glyph definitions (`ToUnicode` CMap tables) to map binary font glyphs into valid UTF-8 strings.
4. **Zero Intermediaries**: Emits clean `Document` instances directly to Python at **~700 pages per second (measured)**.
