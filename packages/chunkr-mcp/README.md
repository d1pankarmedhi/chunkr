# chunkr-mcp

A local stdio [Model Context Protocol](https://modelcontextprotocol.io) server that exposes [chunkr](https://github.com/d1pankarmedhi/chunkr)'s WebAssembly chunkers and PDF loader to AI agents (Claude Desktop/Code, Cursor, VS Code, n8n MCP client, etc.).

- Requires Node.js 20+.
- Runs entirely on your machine: no API key, no network calls, no telemetry.
- Uses the bundled `chunkr-wasm` binary, so there is nothing to install or compile beyond the npm package.
- Reads PDFs with the WASM PDF loader and keeps `page_number` / `total_pages` in chunk metadata.

## Install and run

`chunkr-mcp` 0.1.0 is not yet published to npm. Until it is, run it from a checkout of the repository:

```bash
cd packages/chunkr-mcp
npm install
node bin/chunkr-mcp.js
```

From the repository root:

```bash
node packages/chunkr-mcp/bin/chunkr-mcp.js
```

Once published to npm:

```bash
npx -y chunkr-mcp
```

Or install globally:

```bash
npm install -g chunkr-mcp
chunkr-mcp
```

The server speaks JSON-RPC over stdin/stdout (logs go to stderr only). You normally do not run it by hand; configure your MCP client to launch it.

## Client configuration

Once published, use the stdio command `npx` with args `["-y", "chunkr-mcp"]` (or `chunkr-mcp` if installed globally). Until then, point clients at the local checkout: use `node` as the command with the absolute path to `packages/chunkr-mcp/bin/chunkr-mcp.js` as its only argument.

The snippets below show the published-package form. For local use before publication, replace `"command": "npx"` and `"args": ["-y", "chunkr-mcp"]` with `"command": "node"` and `"args": ["/path/to/chunkr/packages/chunkr-mcp/bin/chunkr-mcp.js"]`.

**Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "chunkr": {
      "command": "npx",
      "args": ["-y", "chunkr-mcp"]
    }
  }
}
```

**Claude Code**:

```bash
claude mcp add chunkr -- npx -y chunkr-mcp
# before publication:
claude mcp add chunkr -- node /path/to/chunkr/packages/chunkr-mcp/bin/chunkr-mcp.js
```

**Cursor** (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "chunkr": {
      "command": "npx",
      "args": ["-y", "chunkr-mcp"]
    }
  }
}
```

**VS Code** (`.vscode/mcp.json`):

```json
{
  "servers": {
    "chunkr": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "chunkr-mcp"]
    }
  }
}
```

## Tools

All tools return a single text content block containing pretty-printed JSON. Errors are returned as tool errors (`isError: true`) with a readable message.

### `list_strategies`

No arguments. Returns `{ strategies: [{ name, best_for, options }] }` for the 12 supported strategies.

### `chunk_text`

| Argument | Type | Default | Notes |
| --- | --- | --- | --- |
| `text` | string (required) | – | Text to split. |
| `strategy` | enum | `recursive` | `recursive`, `markdown`, `token`, `code`, `html`, `json`, `table`, `sentence`, `paragraph`, `character`, `word`, `semantic`. |
| `chunk_size` | int > 0 | `1000` | Target size. Characters for most strategies; tokens for `token`; words for `word`; max characters for `json` and `semantic`. Ignored by `sentence` and `paragraph`. |
| `overlap` | int >= 0 | per strategy | Overlap between chunks. Defaults: `120` for `recursive`, `markdown`, `token`, `code`, `html`, `character`, `word`; `1` sentence for `sentence`; `0` paragraphs for `paragraph`. Ignored by `json`, `table` (use `overlap_rows`), and `semantic`. |
| `encoding` | enum | `cl100k_base` | For `token`: `cl100k_base`, `o200k_base`, `p50k_base`, `r50k_base`. |
| `language` | string | `generic` | For `code`: `python`, `javascript`, `typescript`, `rust`, `go`, `java`, `cpp`, `html`, `sql`, `markdown`, `generic`. |
| `include_headers` | boolean | `true` | For `markdown`: include heading text in chunk content. |
| `format` | enum | `auto` | For `table`: `auto`, `markdown`, `csv`, `tsv`. |
| `rows_per_chunk` | int > 0 | size by `chunk_size` | For `table`: fixed rows per chunk. |
| `overlap_rows` | int >= 0 | `1` | For `table`: rows of overlap between chunks. |
| `pretty` | boolean | `true` | For `json`: pretty-print JSON in chunk content. |
| `sentences_per_chunk` | int > 0 | `3` | For `sentence`. |
| `paragraphs_per_chunk` | int > 0 | `2` | For `paragraph`. |
| `max_characters` | int > 0 | none | For `sentence`: optional hard character cap per chunk. |
| `percentile` | number 0–100 | `90` | For `semantic`: breakpoint percentile threshold. |
| `min_chunk_size` | int > 0 | `100` | For `semantic`: minimum characters per chunk (must not exceed `chunk_size`). |

Result:

```json
{
  "strategy": "recursive",
  "count": 2,
  "chunks": [
    { "content": "...", "metadata": { "chunk_index": 0, "length": 89, "doc_index": 0 } }
  ]
}
```

Example call:

```json
{
  "name": "chunk_text",
  "arguments": {
    "text": "# Title\n\nIntro paragraph.\n\n## Section\n\nBody text.",
    "strategy": "markdown",
    "chunk_size": 200,
    "overlap": 20
  }
}
```

Markdown chunks include `headers` (array) and `header_path` (e.g. `"Title > Section"`) in `metadata`.

### `chunk_file`

Reads a local file and chunks it. Relative paths resolve against the server process's working directory (the client may pass absolute paths).

| Argument | Type | Default | Notes |
| --- | --- | --- | --- |
| `path` | string (required) | – | File to read. Missing paths and directories return a tool error. |
| `strategy` | enum | `auto` | Any strategy from `chunk_text`, plus `auto`. |

All tuning arguments from `chunk_text` are accepted as well.

With `strategy: "auto"` (or when omitted), the strategy is chosen from the extension:

| Extension | Strategy |
| --- | --- |
| `.md`, `.markdown` | `markdown` |
| `.json` | `json` |
| `.html`, `.htm` | `html` |
| `.csv`, `.tsv` | `table` (with `format` set to `csv` / `tsv`) |
| `.py`, `.js`, `.mjs`, `.ts`, `.tsx`, `.rs`, `.go`, `.java`, `.c`, `.cpp`, `.h`, `.hpp`, `.sql` | `code` with the matching `language` |
| `.pdf` | `recursive`, applied per page after WASM PDF parsing |
| anything else | `recursive` |

Result:

```json
{
  "path": "/abs/path/to/file.md",
  "format": "md",
  "strategy": "markdown",
  "count": 2,
  "chunks": [
    {
      "content": "...",
      "metadata": {
        "source": "/abs/path/to/file.md",
        "file_name": "file.md",
        "headers": ["Title"],
        "header_path": "Title",
        "chunk_index": 0
      }
    }
  ]
}
```

Example call:

```json
{
  "name": "chunk_file",
  "arguments": {
    "path": "/abs/path/to/report.pdf",
    "chunk_size": 800,
    "overlap": 100
  }
}
```

### Metadata conventions

- Every chunk from `chunk_file` carries `source` (absolute file path) and `file_name` (basename) in `metadata`.
- PDF chunks additionally keep `page_number` and `total_pages`; `doc_index` identifies the page and `chunk_index` the chunk within that page.
- Built-in metadata varies by strategy (e.g. `length`, `header_path`, `headers`, `path` for JSON, `language` for code, `sentence_count` for sentence).

## Strategies at a glance

| Strategy | Best for |
| --- | --- |
| `recursive` | General prose and mixed text (default). |
| `markdown` | Markdown with heading hierarchy in metadata. |
| `token` | LLM context budgets, measured in BPE tokens. |
| `code` | Source code, split on language-aware boundaries. |
| `html` | HTML documents. |
| `json` | JSON documents, split along object/array structure. |
| `table` | CSV, TSV, and Markdown tables with header rows repeated. |
| `sentence` | Fixed sentence windows. |
| `paragraph` | Whole-paragraph groups. |
| `character` | Fixed character windows. |
| `word` | Fixed word windows. |
| `semantic` | Topic-coherent chunks from offline lexical-embedding breakpoints. |

Call `list_strategies` for the authoritative machine-readable option list.

## Limits and notes

- Everything runs offline in-process via WebAssembly; no network requests, API keys, or telemetry.
- `semantic` uses chunkr's built-in lexical embedder (no model download), so quality is lexical rather than neural.
- PDF support reads text from the file as-is; scanned/image-only PDFs with no text layer produce little or no content. Encrypted PDFs will fail with a tool error.
- `chunk_text` accepts the strategies above; `proposition`, `hierarchical`, `query-aware`, and `stream` chunkers are not exposed.

## Development

```bash
cd packages/chunkr-mcp
npm install
npm test
```

Tests spawn the real server over stdio using the `@modelcontextprotocol/sdk` client and cover every tool plus the PDF fixture at `tests/test_files/sample_doc.pdf`.

## License

MIT
