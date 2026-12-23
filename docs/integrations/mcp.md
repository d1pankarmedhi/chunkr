# MCP Server for AI Agents

`chunkr-mcp` is a local [Model Context Protocol](https://modelcontextprotocol.io)
server that exposes Chunkr's WebAssembly chunkers and in-memory PDF loader to
agents and MCP clients (Claude Desktop/Code, Cursor, VS Code, n8n's MCP client,
and any MCP-compatible host).

Everything runs in-process on your machine: no API key, no network calls, no
telemetry. Chunks come back as structured JSON with content and metadata.

---

## Run or install

Requires Node.js 20+.

`chunkr-mcp` 0.1.0 is not yet published to npm. Until it is, run it from a
checkout of this repository:

```bash
cd packages/chunkr-mcp
npm install
node bin/chunkr-mcp.js
```

Or from the repository root:

```bash
node packages/chunkr-mcp/bin/chunkr-mcp.js
```

Once published, run it with `npx`:

```bash
npx -y chunkr-mcp
```

Or install globally:

```bash
npm install -g chunkr-mcp
chunkr-mcp
```

---

## Client configuration

The server speaks JSON-RPC over stdio. Once `chunkr-mcp` is published, use `npx -y chunkr-mcp`
(or a global `chunkr-mcp` binary) as the command. Until then, point clients at the
local checkout: use `node` as the command with the absolute path to
`packages/chunkr-mcp/bin/chunkr-mcp.js` as its only argument, for example
`node /path/to/chunkr/packages/chunkr-mcp/bin/chunkr-mcp.js`.

The snippets below show the published-package form; until publication, use that
local `node <path>` form instead.

**Claude Desktop** (`claude_desktop_config.json`; replace `command`/`args` with the local `node <path>` form above until published):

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
# before the npm publish:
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

---

## Tools

All tools return one pretty-printed JSON text block. Tool errors come back with
`isError: true` and a readable message.

| Tool | Arguments | Returns |
| :--- | :--- | :--- |
| `list_strategies` | none | `{ strategies: [{ name, best_for, options }] }` for every supported strategy. |
| `chunk_text` | `text` (required), `strategy`, `chunk_size`, `overlap`, plus strategy options | `{ strategy, count, chunks: [{ content, metadata }] }`. |
| `chunk_file` | `path` (required), `strategy` (`auto` by default), plus tuning options | `{ path, format, strategy, count, chunks: [{ content, metadata }] }`. |

### `chunk_text`

Supported strategies: `recursive` (default), `markdown`, `token`, `code`,
`html`, `json`, `table`, `sentence`, `paragraph`, `character`, `word`,
`semantic`.

Useful options:

- `chunk_size` / `overlap` — characters for most strategies; tokens for `token`;
  words for `word`; max characters for `json` and `semantic`.
- `encoding` — `cl100k_base` (default), `o200k_base`, `p50k_base`, `r50k_base`
  for `token`.
- `language` — for `code` (`python`, `javascript`, `typescript`, `rust`, `go`,
  `java`, `cpp`, `html`, `sql`, `markdown`, `generic`).
- `include_headers` for `markdown`; `rows_per_chunk`, `overlap_rows`, `format`
  for `table`; `sentences_per_chunk` / `max_characters` for `sentence`;
  `paragraphs_per_chunk` for `paragraph`; `percentile` / `min_chunk_size` for
  `semantic`.

Markdown chunks include `headers` and `header_path` metadata (for example
`"Runbook > Incidents"`).

### `chunk_file`

Reads a local file. PDFs are parsed with the bundled WASM PDF loader and
chunked page by page; chunk metadata keeps `page_number` and `total_pages`.
Every chunk gets `source` (absolute path) and `file_name`.

With `strategy: "auto"` (the default), the strategy follows the extension:

| Extension | Strategy |
| :--- | :--- |
| `.md`, `.markdown` | `markdown` |
| `.json` | `json` |
| `.html`, `.htm` | `html` |
| `.csv`, `.tsv` | `table` with matching `format` |
| `.py`, `.js`, `.mjs`, `.ts`, `.tsx`, `.rs`, `.go`, `.java`, `.c`, `.cpp`, `.h`, `.hpp`, `.sql` | `code` with matching `language` |
| `.pdf` | `recursive`, per page |
| anything else | `recursive` |

---

## Example

Ask an agent to "chunk `/docs/runbook.md` into 800-character Markdown chunks",
or call the tool directly:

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

The package lives at [`packages/chunkr-mcp/`](https://github.com/d1pankarmedhi/chunkr/tree/main/packages/chunkr-mcp)
with its full tool reference and tests. See also
[WebAssembly & Edge Runtimes](wasm.md) if you want to embed `chunkr-wasm`
directly in your own JavaScript service.
