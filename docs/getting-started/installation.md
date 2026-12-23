# Installation

Chunkr is engineered to be zero-friction across ecosystems. Pre-compiled native binaries are available for Python, Rust, CLI, and WebAssembly.

---

## 🐍 Python (`chunkr-rs`)

Install `chunkr-rs` from PyPI via `pip` or your favorite package manager (`uv`, `poetry`, `pdm`, `conda`):

```bash
pip install chunkr-rs
```

Or with `uv`:

```bash
uv add chunkr-rs
```

/// note | Package Naming
On PyPI, the package is registered as **`chunkr-rs`** (to avoid name collisions). In your Python code, it is imported directly as **`import chunkr`**:
```python
import chunkr
```
///

### Pre-Compiled Wheels
Pre-compiled C-ABI binary wheels are built with Maturin and distributed for:
- **Linux**: `x86_64` (glibc and musl), `aarch64` (ARM64)
- **macOS**: `x86_64` (Intel), `arm64` (Apple Silicon M1/M2/M3/M4)
- **Windows**: `x86_64`
- **Python versions**: 3.8, 3.9, 3.10, 3.11, 3.12, 3.13

**No Rust toolchain or C compiler is needed to install pre-built wheels.**

### Building from Source (Python)
If you are developing Chunkr or running on an architecture without pre-built wheels:

```bash
# Clone the repository
git clone https://github.com/d1pankarmedhi/chunkr.git
cd chunkr

# Install Maturin and compile with optimizations
pip install maturin
maturin develop --release
```

---

## 🦀 Rust Crate (`chunkr`)

Add `chunkr` directly to your Rust project's `Cargo.toml`:

```toml
[dependencies]
chunkr = "1.4"
```

Or run `cargo add`:

```bash
cargo add chunkr
```

### Feature Flags

| Feature | Description | Default |
| :--- | :--- | :--- |
| `cli` | Enables Clap CLI dependencies and binary compilation | **Yes** |
| `python` | Enables PyO3 bindings and CPython extension module | No |
| `wasm` | Enables `wasm-bindgen` and web runtime bindings | No |

If you are using Chunkr strictly as a Rust library without CLI overhead:

```toml
[dependencies]
chunkr = { version = "1.4", default-features = false }
```

---

## 🌐 WebAssembly (`chunkr-wasm`)

Install the npm package for browsers, Node.js, and edge runtimes (Cloudflare Workers, Deno, Bun):

```bash
npm install chunkr-wasm
```

### Building Wasm from Source
```bash
# On Linux / macOS
./scripts/build_wasm.sh

# On Windows (PowerShell)
.\scripts\build_wasm.ps1
```

---

## ⚡ Standalone CLI (`chunkr-cli`)

To install the `chunkr` CLI binary globally onto your system path:

```bash
cargo install --path . --bin chunkr
```

Verify your installation:

```bash
chunkr --help
```
