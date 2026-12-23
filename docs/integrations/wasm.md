# WebAssembly & Edge Runtimes

The `chunkr-wasm` package compiles the Rust chunkers to WebAssembly with `wasm-bindgen`,
so the same chunkers run in JavaScript and TypeScript environments without native C or
C++ dependencies.

---

## Installation

```bash
npm install chunkr-wasm
```

---

## Cloudflare Workers and edge functions

Run chunking inside a Cloudflare Worker or Vercel Edge Function:

```javascript
import wasm from "chunkr-wasm/wasm";
import { initSync, RecursiveChunker } from "chunkr-wasm/web";

// Initialize synchronously from the bundled wasm module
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

## Browser (Vite, Next.js, React)

Chunk files inside the page so the text does not leave the browser:

```typescript
import { RecursiveChunker, TokenChunker, countTokens } from "chunkr-wasm";

// 1. Recursive splitting
const chunker = new RecursiveChunker(800, 100);
const chunks = chunker.chunk(userUploadedDocumentText);

console.log(`Generated ${chunks.length} chunks client-side.`);

// 2. Token counting in the browser
const tokenCount = countTokens(userUploadedDocumentText, "cl100k_base");
console.log(`Total tokens: ${tokenCount}`);

// 3. Exact OpenAI BPE token splitting
const tokenChunker = new TokenChunker(512, 50, "cl100k_base");
const tokenChunks = tokenChunker.chunk(userUploadedDocumentText);
```

---

## PDF parsing in WebAssembly

The PDF extractor also builds for WebAssembly and accepts raw PDF bytes in memory:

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
