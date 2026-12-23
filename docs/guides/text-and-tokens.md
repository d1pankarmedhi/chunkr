# Text & Token Splitting

Text and token-based chunkers form the core foundation of text processing in Chunkr.

---

## RecursiveChunker

The `RecursiveChunker` recursively tests a list of separators (by default: `["\n\n", "\n", " ", ""]`) to break text into chunks that satisfy `chunk_size` and `overlap` constraints.

### Python Usage

```python
import chunkr

# Standard setup
chunker = chunkr.RecursiveChunker(
    chunk_size=1000,
    overlap=200,
    separators=["\n\n", "\n", ". ", " ", ""]  # Optional custom separator list
)

# Chunk a single raw string
docs = chunkr.chunk("Your long text here...")

# Chunk existing Document objects
docs = chunker.chunk_documents([doc1, doc2])

# Multi-core parallel chunking across all CPU cores (Rayon-backed)
parallel_docs = chunker.par_chunk_documents([doc1, doc2, doc3])
parallel_texts = chunker.par_chunk_texts(["text1", "text2", "text3"])
```

### Rust Usage

```rust
use chunkr::prelude::*;

let chunker = RecursiveChunker::new()
    .with_chunk_size(1000)
    .with_overlap(200)
    .with_separators(vec!["\n\n".into(), "\n".into(), " ".into()]);

let chunks = chunker.chunk(text)?;
```

---

## TokenChunker (OpenAI BPE)

The `TokenChunker` guarantees that output chunks do not exceed a given token threshold according to OpenAI's Byte Pair Encoding (BPE). It is backed by `tiktoken-rs` in Rust and maintains a process-wide cached tokenizer.

### Supported Encodings
- `cl100k_base`: GPT-4, GPT-4 Turbo, GPT-3.5 Turbo, `text-embedding-ada-002`, `text-embedding-3-small`, `text-embedding-3-large`
- `o200k_base`: GPT-4o, GPT-4o-mini
- `p50k_base`: Code models (Codex, text-davinci-002/003)
- `r50k_base`: Legacy GPT-3 models

### Python Usage

```python
import chunkr

chunker = chunkr.TokenChunker(
    chunk_size=512,
    overlap=50,
    encoding="cl100k_base"
)

docs = chunker.chunk(text)

# Token counting utility
token_count = chunker.count_tokens("Calculate token length for this string.")
print(f"Token count: {token_count}")
```

---

## HFTokenChunker (Hugging Face)

The `HFTokenChunker` provides direct integration with Hugging Face tokenizers. It allows you to chunk text according to the exact vocabulary and subword tokenization of models like **Llama 3**, **Mistral**, **Qwen**, **DeepSeek**, and **BGE**.

### Initialization Modes

=== "From tokenizer.json File"

    ```python
    import chunkr

    chunker = chunkr.HFTokenChunker.from_file(
        path="path/to/tokenizer.json",
        chunk_size=512,
        overlap=50
    )
    docs = chunker.chunk(text)
    ```

=== "From Hugging Face transformers Tokenizer"

    ```python
    import chunkr
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained("meta-llama/Meta-Llama-3-8B")
    chunker = chunkr.HFTokenChunker.from_tokenizer(
        tokenizer=tok,
        chunk_size=512,
        overlap=50
    )
    docs = chunker.chunk(text)
    ```

=== "From JSON String"

    ```python
    import chunkr

    with open("tokenizer.json", "r", encoding="utf-8") as f:
        json_str = f.read()

    chunker = chunkr.HFTokenChunker.from_json(
        json_str=json_str,
        chunk_size=512,
        overlap=50
    )
    ```

---

## SentenceChunker

The `SentenceChunker` segments text into groups of sentences while protecting against false sentence boundaries:
- **Abbreviations**: `Mr.`, `Mrs.`, `Dr.`, `Prof.`, `Gen.`, `Rep.`, `Sen.`, `St.`, `etc.`, `vs.`, `i.e.`, `e.g.`, `U.S.`, `U.K.`
- **Decimals**: `3.14159`, `$19.99`
- **Ellipses**: `...`, `…`
- **Multi-byte UTF-8 Safe**: Correctly handles non-ASCII punctuation (CJK fullwidth periods `。`, exclamation `！`, question mark `？`).

```python
import chunkr

chunker = chunkr.SentenceChunker(
    sentences_per_chunk=3,
    overlap=1,
    max_characters=1000  # Optional upper bound
)

docs = chunker.chunk(text)
```

---

## ParagraphChunker

Splits text by double newline boundaries (`\n\n`), grouping a configured number of paragraphs with optional paragraph overlap:

```python
import chunkr

chunker = chunkr.ParagraphChunker(
    paragraphs_per_chunk=2,
    overlap=1,
    max_characters=2000
)

docs = chunker.chunk(text)
```

---

## CharacterChunker & WordChunker

When raw speed is paramount (e.g. log ingestion, telemetry streams, or uniform slicing), `CharacterChunker` and `WordChunker` offer unmatched throughput exceeding **300 to 450 MB/s**:

```python
import chunkr

# Fixed character slicing
char_chunker = chunkr.CharacterChunker(chunk_size=1000, overlap=100)
char_docs = char_chunker.chunk(text)

# Word count slicing
word_chunker = chunkr.WordChunker(words_per_chunk=200, overlap=20)
word_docs = word_chunker.chunk(text)
```
