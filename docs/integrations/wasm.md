# WebAssembly & Edge Runtimes

Chunkr compiles directly to WebAssembly via `wasm-bindgen`, delivering identical high-performance chunking algorithms in JavaScript/TypeScript environments with zero native C/C++ dependencies.

---

## 📦 Installation

```bash
npm install chunkr-wasm
```

---

## ⚡ Cloudflare Workers (Edge API)

Run ultra-low-latency chunking directly inside Cloudflare Workers or Vercel Edge Functions:

```javascript
import wasm from "chunkr-wasm/wasm";
import { initSync, RecursiveChunker } from "chunkr-wasm/web";

// Zero-latency synchronous initialization
initSync(wasm);

export default {
  async fetch(request) {
    const { text, chunkSize, overlap } = await request.json();
    
    const chunker = new RecursiveChunker(chunkSize || 500, overlap || 50);
    const chunks = chunker.chunk(text);
    
    return Response.json({ chunks });
  }
};
```

---

## 🌐 Client-Side Browser (Vite / Next.js / React)

Chunk sensitive files entirely inside the user's browser without sending unencrypted text to external servers:

```typescript
import { RecursiveChunker, TokenChunker, countTokens } from "chunkr-wasm";

// 1. Recursive semantic text splitting
const chunker = new RecursiveChunker(800, 100);
const chunks = chunker.chunk(userUploadedDocumentText);

console.log(`Generated ${chunks.length} chunks client-side.`);

// 2. OpenAI token calculation in browser
const tokenCount = countTokens(userUploadedDocumentText, "cl100k_base");
console.log(`Total tokens: ${tokenCount}`);

// 3. Exact OpenAI BPE token chunking
const tokenChunker = new TokenChunker(512, 50, "cl100k_base");
const tokenChunks = tokenChunker.chunk(userUploadedDocumentText);
```

---

## 📄 In-Memory PDF Parsing at the Edge

Chunkr's PDF extractor also works in WebAssembly, parsing raw PDF byte buffers completely in-memory:

```typescript
import { PDFLoader, RecursiveChunker } from "chunkr-wasm";

export async function processPdfBuffer(fileBuffer: Uint8Array) {
  const loader = new PDFLoader();
  const pages = loader.loadPagesFromBytes(fileBuffer);
  
  const chunker = new RecursiveChunker(500, 50);
  
  return pages.map(p => ({
    pageNumber: p.metadata.page_number,
    chunks: chunker.chunk(p.content)
  }));
}
```
