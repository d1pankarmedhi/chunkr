# CLI Reference

The `chunkr` binary runs the chunkers from the command line for shell pipelines and
batch jobs.

---

## Installation

Build and install the CLI binary globally from source:

```bash
cargo install --path . --bin chunkr
```

Verify the installation:

```bash
chunkr --help
```

---

## Command Syntax

```bash
chunkr [INPUT] [OPTIONS]
```

If `[INPUT]` is omitted or set to `-`, Chunkr reads from `STDIN`.

---

## Arguments & Options

### Core Options

| Option | Flag | Type / Choices | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `[INPUT]` | Positional | `string` | `STDIN` | Input file path, directory path, or `-` for STDIN. |
| `--strategy` | `-s` | `recursive`, `token`, `sentence`, `paragraph`, `markdown`, `table`, `json`, `html`, `late`, `stream`, `dir` | `recursive` | Chunking strategy to run. |
| `--chunk-size` | `-c` | `integer` | `1000` | Target chunk size (characters or tokens depending on strategy). |
| `--overlap` | `-o` | `integer` | `150` | Chunk overlap (characters or tokens). |
| `--format` | `-f` | `jsonl`, `json`, `text` | `jsonl` | Output serialization format. |
| `--out-file` | None | `path` | `STDOUT` | File to write output to instead of standard output. |

### Post-Processing Pipeline Flags

| Flag | Argument | Description |
| :--- | :--- | :--- |
| `--pack` | `<BUDGET>` | Greedy bin-packs small chunks up to a character budget. |
| `--min-chars` | `<N>` | Filters out chunks with fewer than `N` characters. |
| `--min-words` | `<N>` | Filters out chunks with fewer than `N` words. |
| `--min-alpha-ratio` | `<RATIO>` | Filters out chunks with lower than `<RATIO>` alphanumeric density (e.g. `0.5`). |
| `--dedup` | Flag | Deduplicates identical chunks. |
| `--enrich` | Flag | Enriches chunks with SHA-256 content hashes, char counts, and deterministic IDs. |

### Audio options

Available in builds with the `audio` feature.

| Flag | Argument | Description |
| :--- | :--- | :--- |
| `--asr` | `<MODEL>` | Transcribe audio with a local whisper.cpp build. |
| `--offline` | Flag | Skip the model download and fail if the model is not cached. |

### Subcommands

| Command | Description |
| :--- | :--- |
| `chunkr models list` | Show the pinned speech models, their size, and whether each is downloaded. |
| `chunkr models pull <MODEL>...` | Download models and verify size and SHA-256. |
| `chunkr models dir` | Print the model cache directory. |

---

## Examples

### 1. Chunk a Markdown File to JSONL
```bash
chunkr README.md -s markdown -c 500 -o 50 -f jsonl > chunks.jsonl
```

### 2. Stream a Multi-Gigabyte File with Constant Memory
```bash
chunkr large_log.txt -s stream -c 1000 -o 100 -f jsonl --out-file stream_chunks.jsonl
```

### 3. Ingest and Auto-Route an Entire Directory
```bash
chunkr ./knowledge_base -s dir -f jsonl --out-file knowledge_chunks.jsonl
```

### 4. UNIX Pipe from STDIN with Quality Filters and Packing
```bash
cat raw_dump.txt | chunkr -s recursive -c 800 --min-chars 40 --dedup --enrich --pack 1200 > clean.jsonl
```

---

## Output Formats

### JSONL (`-f jsonl`)
Each line contains a serialized JSON object:
```json
{"content":"Chunk content string...","metadata":{"chunk_id":"doc_1a2b3c...","start_char":0,"end_char":150,"char_count":150}}
```

### JSON (`-f json`)
A single JSON array containing all chunk objects:
```json
[
  {
    "content": "First chunk content...",
    "metadata": {"chunk_id": "doc_0", "start_char": 0, "end_char": 100}
  }
]
```

### Text (`-f text`)
Human-readable chunk blocks separated by delimiters:
```
--- CHUNK 1 (150 chars) ---
First chunk content...

--- CHUNK 2 (142 chars) ---
Second chunk content...
```
