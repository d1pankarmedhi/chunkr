# Text & Token Splitting

The text and token chunkers split plain input; the structured and retrieval chunkers build on them.

---

## RecursiveChunker

The `RecursiveChunker` recursively tests a list of separators (by default: `["\n\n", "\n", " ", ""]`) to break text into chunks that satisfy `chunk_size` and `overlap` constraints.

### Python Usage

```python
import chunkr

# Configured chunker
chunker = chunkr.RecursiveChunker(
    chunk_size=1000,
    overlap=200,
    separators=["\n\n", "\n", ". ", " ", ""]  # Optional custom separator list
)

# Chunk a single raw string
docs = chunker.chunk("Your long text here...")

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

`TokenChunker` keeps output chunks at or under a token threshold according to OpenAI's
Byte Pair Encoding (BPE). It is backed by `tiktoken-rs` in Rust and caches the tokenizer
across calls.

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

`HFTokenChunker` chunks text with the vocabulary and subword splits of models such as
**Llama 3**, **Mistral**, **Qwen**, **DeepSeek**, and **BGE**.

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

When a slice boundary does not matter (log ingestion, telemetry, fixed-width exports),
`CharacterChunker` and `WordChunker` skip separator and sentence detection. The
committed benchmark measures `CharacterChunker` at 760 MB/s on 1 MB of prose.

```python
import chunkr

# Fixed character slicing
char_chunker = chunkr.CharacterChunker(chunk_size=1000, overlap=100)
char_docs = char_chunker.chunk(text)

# Word count slicing
word_chunker = chunkr.WordChunker(words_per_chunk=200, overlap=20)
word_docs = word_chunker.chunk(text)
```
