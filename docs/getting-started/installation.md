# Installation

Pre-compiled binaries are published for Python, Rust, the CLI, and WebAssembly.

---

## Python (`chunkr-rs`)

Install from PyPI with `pip`, or with `uv`, `poetry`, or `pdm`:

```bash
pip install chunkr-rs
```

```bash
uv add chunkr-rs
```

/// note | Package Naming
The PyPI package is **`chunkr-rs`**. The module you import is **`chunkr`**:
```python
import chunkr
```
///

### Pre-compiled wheels
Wheels are built with Maturin and cover:
- **Linux**: `x86_64` (glibc and musl), `aarch64`
- **macOS**: `x86_64`, `arm64`
- **Windows**: `x86_64`
- **Python**: 3.8, 3.9, 3.10, 3.11, 3.12, 3.13

Installing a wheel needs no Rust toolchain and no C compiler.

Optional extras add PDF and OCR backends, for example `pip install "chunkr-rs[pdf]"`. See
[Parser & OCR Backends](../backends.md).

### Framework adapters

Install a drop-in adapter for your framework (each pulls in `chunkr-rs`). Both
adapter packages are live at 0.1.0 on PyPI:

```bash
pip install langchain-chunkr-rs                 # ChunkrTextSplitter (LangChain)
pip install llama-index-node-parser-chunkr-rs   # ChunkrNodeParser (LlamaIndex)
```

The base extras `chunkr-rs[langchain]` and `chunkr-rs[llamaindex]` are not in
`chunkr-rs` 1.7.0 yet; they resolve the adapters from the next `chunkr-rs`
release onward.

See [LangChain](../integrations/langchain.md), [LlamaIndex](../integrations/llamaindex.md),
and [MCP Server](../integrations/mcp.md) guides. The MCP server (`chunkr-mcp`) is
not yet published to npm; until then run it from a checkout
(`cd packages/chunkr-mcp && npm install`, then `node bin/chunkr-mcp.js`).

### Building from source (Python)
For development or for a platform without a wheel:

```bash
git clone https://github.com/d1pankarmedhi/chunkr.git
cd chunkr

pip install maturin
maturin develop --release
```

---

## Rust crate (`chunkr`)

Add the crate to `Cargo.toml`:

```toml
[dependencies]
chunkr = "1.7"
```

Or run `cargo add chunkr`.

### Feature flags

| Feature | Description | Default |
| :--- | :--- | :--- |
| `cli` | Clap CLI dependencies and the `chunkr` binary | **Yes** |
| `python` | PyO3 bindings and the CPython extension module | No |
| `wasm` | `wasm-bindgen` bindings for web runtimes | No |

To use the crate as a library without the CLI dependencies:

```toml
[dependencies]
chunkr = { version = "1.7", default-features = false }
```

PDF and OCR features (`pdf`, `pdf-ocr`, `pdf-ocr-ppocr`, and others) are listed in
[Parser & OCR Backends](../backends.md).

---

## WebAssembly (`chunkr-wasm`)

Install the npm package for browsers, Node.js, and edge runtimes such as Cloudflare
Workers, Deno, and Bun:

```bash
npm install chunkr-wasm
```

### Building Wasm from source

```bash
# On Linux / macOS
./scripts/build_wasm.sh

# On Windows (PowerShell)
.\scripts\build_wasm.ps1
```

---

## CLI (`chunkr`)

Install the `chunkr` binary into your path:

```bash
cargo install --path . --bin chunkr
```

Check that it runs:

```bash
chunkr --help
```

See the [CLI Reference](../cli/reference.md) for flags and examples.
