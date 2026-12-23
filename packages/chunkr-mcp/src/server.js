import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const require = createRequire(import.meta.url);
// The Node (CommonJS) entry loads its bundled wasm synchronously and without
// ESM wasm-import experimental warnings.
const chunkr = require("chunkr-wasm");
const pkg = JSON.parse(
  fs.readFileSync(new URL("../package.json", import.meta.url), "utf8"),
);

export const STRATEGY_NAMES = [
  "recursive",
  "markdown",
  "token",
  "code",
  "html",
  "json",
  "table",
  "sentence",
  "paragraph",
  "character",
  "word",
  "semantic",
];

const TEXT_ENCODINGS = ["cl100k_base", "o200k_base", "p50k_base", "r50k_base"];
const TABLE_FORMATS = ["auto", "markdown", "csv", "tsv"];

const CODE_LANGUAGE_BY_EXT = {
  ".py": "python",
  ".js": "javascript",
  ".mjs": "javascript",
  ".ts": "typescript",
  ".tsx": "typescript",
  ".rs": "rust",
  ".go": "go",
  ".java": "java",
  ".c": "cpp",
  ".cpp": "cpp",
  ".h": "cpp",
  ".hpp": "cpp",
  ".sql": "sql",
};

const DEFAULT_CHUNK_SIZE = 1000;

export const STRATEGIES = [
  {
    name: "recursive",
    best_for:
      "General-purpose prose and mixed text; splits on paragraph, sentence, and word boundaries.",
    options: {
      chunk_size: "Target characters per chunk (default 1000).",
      overlap: "Characters of overlap between chunks (default 120).",
    },
  },
  {
    name: "markdown",
    best_for:
      "Markdown documents; respects heading structure and records headers / header_path metadata.",
    options: {
      chunk_size: "Target characters per chunk (default 1000).",
      overlap: "Characters of overlap between chunks (default 120).",
      include_headers:
        "Include heading text in chunk content (default true).",
    },
  },
  {
    name: "token",
    best_for:
      "LLM context budgeting; chunk sizes are measured in BPE tokens.",
    options: {
      chunk_size: "Tokens per chunk (default 1000).",
      overlap: "Tokens of overlap between chunks (default 120).",
      encoding:
        "Token encoding: cl100k_base (default), o200k_base, p50k_base, r50k_base.",
    },
  },
  {
    name: "code",
    best_for:
      "Source code; splits along language-specific syntactic boundaries.",
    options: {
      language:
        "python, javascript, typescript, rust, go, java, cpp, html, sql, markdown, or generic (default).",
      chunk_size: "Target characters per chunk (default 1000).",
      overlap: "Characters of overlap between chunks (default 120).",
    },
  },
  {
    name: "html",
    best_for: "HTML documents; splits on block-level HTML structure.",
    options: {
      chunk_size: "Target characters per chunk (default 1000).",
      overlap: "Characters of overlap between chunks (default 120).",
    },
  },
  {
    name: "json",
    best_for:
      "JSON documents; walks the object/array structure and records the JSON path per chunk.",
    options: {
      chunk_size: "Maximum characters per chunk (default 1000).",
      pretty: "Pretty-print JSON in chunk content (default true).",
    },
  },
  {
    name: "table",
    best_for:
      "CSV, TSV, and Markdown tables; repeats header rows in each chunk.",
    options: {
      chunk_size: "Maximum characters per chunk (default 1000).",
      rows_per_chunk:
        "Fixed number of rows per chunk; when omitted, chunks are sized by chunk_size.",
      overlap_rows: "Rows of overlap between chunks (default 1).",
      format: "Input table format: auto (default), markdown, csv, tsv.",
    },
  },
  {
    name: "sentence",
    best_for: "Sentence-window chunks for sentence-level retrieval.",
    options: {
      sentences_per_chunk: "Sentences per chunk (default 3).",
      overlap: "Sentences of overlap between chunks (default 1).",
      max_characters: "Optional hard character cap per chunk.",
    },
  },
  {
    name: "paragraph",
    best_for: "Paragraph-group chunks that keep whole paragraphs intact.",
    options: {
      paragraphs_per_chunk: "Paragraphs per chunk (default 2).",
      overlap: "Paragraphs of overlap between chunks (default 0).",
    },
  },
  {
    name: "character",
    best_for: "Fixed-size character windows with predictable boundaries.",
    options: {
      chunk_size: "Characters per chunk (default 1000).",
      overlap: "Characters of overlap between chunks (default 120).",
    },
  },
  {
    name: "word",
    best_for: "Fixed-size word windows.",
    options: {
      chunk_size: "Words per chunk (default 1000).",
      overlap: "Words of overlap between chunks (default 120).",
    },
  },
  {
    name: "semantic",
    best_for:
      "Topic-coherent chunks from lexical-embedding breakpoints; runs fully offline with no model download.",
    options: {
      percentile:
        "Breakpoint percentile threshold, 0-100 (default 90).",
      min_chunk_size: "Minimum characters per chunk (default 100).",
      chunk_size: "Maximum characters per chunk (default 1000).",
    },
  },
];

export function buildChunker(args) {
  const strategy = args.strategy ?? "recursive";
  const chunkSize = args.chunk_size ?? DEFAULT_CHUNK_SIZE;
  const overlap = args.overlap;

  switch (strategy) {
    case "recursive":
      return new chunkr.RecursiveChunker(chunkSize, overlap ?? 120);
    case "markdown":
      return new chunkr.MarkdownChunker(
        chunkSize,
        overlap ?? 120,
        args.include_headers ?? true,
      );
    case "token":
      return new chunkr.TokenChunker(
        chunkSize,
        overlap ?? 120,
        args.encoding ?? "cl100k_base",
      );
    case "code":
      return new chunkr.CodeChunker(
        args.language ?? "generic",
        chunkSize,
        overlap ?? 120,
      );
    case "html":
      return new chunkr.HtmlChunker(chunkSize, overlap ?? 120);
    case "json":
      return new chunkr.JsonChunker(chunkSize, args.pretty ?? true);
    case "table":
      return new chunkr.TableChunker(
        chunkSize,
        args.rows_per_chunk,
        args.overlap_rows,
        args.format ?? "auto",
      );
    case "sentence":
      return new chunkr.SentenceChunker(
        args.sentences_per_chunk ?? 3,
        overlap ?? 1,
        args.max_characters,
      );
    case "paragraph":
      return new chunkr.ParagraphChunker(
        args.paragraphs_per_chunk ?? 2,
        overlap ?? 0,
      );
    case "character":
      return new chunkr.CharacterChunker(chunkSize, overlap ?? 120);
    case "word":
      return new chunkr.WordChunker(chunkSize, overlap ?? 120);
    case "semantic": {
      const minChunkSize = args.min_chunk_size ?? 100;
      if (minChunkSize > chunkSize) {
        throw new Error(
          `min_chunk_size (${minChunkSize}) must not exceed chunk_size (${chunkSize}) for strategy 'semantic'`,
        );
      }
      return new chunkr.SemanticChunker(
        args.percentile ?? 90,
        minChunkSize,
        chunkSize,
      );
    }
    default:
      throw new Error(
        `Unsupported strategy: '${strategy}'. Supported: ${STRATEGY_NAMES.join(", ")}`,
      );
  }
}

function toPlainChunks(chunks) {
  if (!Array.isArray(chunks)) {
    return [];
  }
  return chunks.map((chunk) => ({
    content: chunk.content,
    metadata: chunk.metadata,
  }));
}

export function runChunkText(args) {
  const strategy = args.strategy ?? "recursive";
  const chunker = buildChunker({ ...args, strategy });
  try {
    const chunks = toPlainChunks(chunker.chunk(args.text));
    return { strategy, count: chunks.length, chunks };
  } finally {
    chunker.free();
  }
}

export function detectFormat(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  const format = ext ? ext.slice(1) : "text";
  if (ext === ".pdf") {
    return { format, strategy: "recursive", isPdf: true };
  }
  if (ext === ".md" || ext === ".markdown") {
    return { format, strategy: "markdown", isPdf: false };
  }
  if (ext === ".json") {
    return { format, strategy: "json", isPdf: false };
  }
  if (ext === ".html" || ext === ".htm") {
    return { format, strategy: "html", isPdf: false };
  }
  if (ext === ".csv") {
    return { format, strategy: "table", tableFormat: "csv", isPdf: false };
  }
  if (ext === ".tsv") {
    return { format, strategy: "table", tableFormat: "tsv", isPdf: false };
  }
  if (CODE_LANGUAGE_BY_EXT[ext]) {
    return {
      format,
      strategy: "code",
      language: CODE_LANGUAGE_BY_EXT[ext],
      isPdf: false,
    };
  }
  return { format, strategy: "recursive", isPdf: false };
}

export function runChunkFile(args) {
  const requestedPath = args.path;
  if (typeof requestedPath !== "string" || requestedPath.trim() === "") {
    throw new Error("A non-empty 'path' argument is required");
  }

  const resolvedPath = path.resolve(requestedPath);
  let stat;
  try {
    stat = fs.statSync(resolvedPath);
  } catch (err) {
    if (err && err.code === "ENOENT") {
      throw new Error(`File not found: ${requestedPath}`);
    }
    throw err;
  }
  if (stat.isDirectory()) {
    throw new Error(`Path is a directory, not a file: ${requestedPath}`);
  }

  const detected = detectFormat(resolvedPath);
  const strategy =
    args.strategy === undefined || args.strategy === "auto"
      ? detected.strategy
      : args.strategy;

  const tuning = { ...args, strategy, chunk_size: args.chunk_size ?? DEFAULT_CHUNK_SIZE };
  if (
    strategy === "code" &&
    (args.language ?? "generic") === "generic" &&
    detected.language
  ) {
    tuning.language = detected.language;
  }
  if (
    strategy === "table" &&
    args.format === undefined &&
    detected.tableFormat
  ) {
    tuning.format = detected.tableFormat;
  }

  const fileName = path.basename(resolvedPath);
  const sourceMetadata = { source: resolvedPath, file_name: fileName };
  let chunks;

  if (detected.isPdf) {
    const bytes = new Uint8Array(fs.readFileSync(resolvedPath));
    const loader = new chunkr.PDFLoader();
    try {
      const pages = loader.loadPagesFromBytes(bytes);
      if (!Array.isArray(pages) || pages.length === 0) {
        chunks = [];
      } else {
        const pageDocs = pages.map((page) => ({
          content: page.content,
          metadata: { ...(page.metadata ?? {}), ...sourceMetadata },
        }));
        const chunker = buildChunker(tuning);
        try {
          chunks = toPlainChunks(chunker.chunkDocuments(pageDocs));
        } finally {
          chunker.free();
        }
      }
    } finally {
      loader.free();
    }
  } else {
    const text = fs.readFileSync(resolvedPath, "utf8");
    const chunker = buildChunker(tuning);
    try {
      chunks = toPlainChunks(
        chunker.chunkDocuments([{ content: text, metadata: sourceMetadata }]),
      );
    } finally {
      chunker.free();
    }
  }

  return {
    path: resolvedPath,
    format: detected.format,
    strategy,
    count: chunks.length,
    chunks,
  };
}

const chunkTuningShape = {
  chunk_size: z
    .number()
    .int()
    .positive()
    .default(DEFAULT_CHUNK_SIZE)
    .describe(
      "Target chunk size (default 1000). Characters for most strategies; tokens for 'token'; words for 'word'; max characters for 'json' and 'semantic'; ignored by 'sentence' and 'paragraph'.",
    ),
  overlap: z
    .number()
    .int()
    .nonnegative()
    .optional()
    .describe(
      "Overlap between chunks. Defaults: 120 for recursive/markdown/token/code/html/character/word; 1 sentence for 'sentence'; 0 paragraphs for 'paragraph'. Ignored by 'json', 'table' (use overlap_rows), and 'semantic'.",
    ),
  encoding: z
    .enum(TEXT_ENCODINGS)
    .optional()
    .describe("Token encoding for strategy 'token' (default 'cl100k_base')."),
  language: z
    .string()
    .optional()
    .describe(
      "Source language for strategy 'code': python, javascript, typescript, rust, go, java, cpp, html, sql, markdown, generic (default 'generic').",
    ),
  include_headers: z
    .boolean()
    .optional()
    .describe(
      "For strategy 'markdown': include heading text in chunk content (default true).",
    ),
  format: z
    .enum(TABLE_FORMATS)
    .optional()
    .describe(
      "For strategy 'table': input table format, one of auto, markdown, csv, tsv (default 'auto').",
    ),
  rows_per_chunk: z
    .number()
    .int()
    .positive()
    .optional()
    .describe(
      "For strategy 'table': fixed number of rows per chunk (default: size chunks by chunk_size).",
    ),
  overlap_rows: z
    .number()
    .int()
    .nonnegative()
    .optional()
    .describe("For strategy 'table': rows of overlap between chunks (default 1)."),
  pretty: z
    .boolean()
    .optional()
    .describe("For strategy 'json': pretty-print JSON content (default true)."),
  sentences_per_chunk: z
    .number()
    .int()
    .positive()
    .optional()
    .describe("For strategy 'sentence': sentences per chunk (default 3)."),
  paragraphs_per_chunk: z
    .number()
    .int()
    .positive()
    .optional()
    .describe("For strategy 'paragraph': paragraphs per chunk (default 2)."),
  max_characters: z
    .number()
    .int()
    .positive()
    .optional()
    .describe(
      "For strategy 'sentence': optional hard maximum characters per chunk.",
    ),
  percentile: z
    .number()
    .min(0)
    .max(100)
    .optional()
    .describe(
      "For strategy 'semantic': breakpoint percentile threshold, 0-100 (default 90).",
    ),
  min_chunk_size: z
    .number()
    .int()
    .positive()
    .optional()
    .describe(
      "For strategy 'semantic': minimum characters per chunk (default 100).",
    ),
};

function toolError(err) {
  const message = err instanceof Error ? err.message : String(err);
  return {
    isError: true,
    content: [{ type: "text", text: message }],
  };
}

function jsonResult(payload) {
  return {
    content: [{ type: "text", text: JSON.stringify(payload, null, 2) }],
  };
}

export function createServer() {
  const server = new McpServer({
    name: "chunkr-mcp",
    version: pkg.version,
  });

  server.registerTool(
    "list_strategies",
    {
      title: "List chunking strategies",
      description:
        "List the chunking strategies supported by chunkr, what each is best for, and their options. Returns JSON {strategies: [{name, best_for, options}]}.",
      annotations: { readOnlyHint: true },
    },
    async () => jsonResult({ strategies: STRATEGIES }),
  );

  server.registerTool(
    "chunk_text",
    {
      title: "Chunk text",
      description:
        "Split text into chunks with a chunkr WASM chunking strategy. Returns JSON {strategy, count, chunks: [{content, metadata}]}. Call list_strategies first if unsure which strategy and options to use.",
      inputSchema: {
        text: z.string().describe("The text to split into chunks."),
        strategy: z
          .enum(STRATEGY_NAMES)
          .default("recursive")
          .describe(
            "Chunking strategy (default 'recursive'). See list_strategies for guidance.",
          ),
        ...chunkTuningShape,
      },
      annotations: { readOnlyHint: true },
    },
    async (args) => {
      try {
        return jsonResult(runChunkText(args));
      } catch (err) {
        return toolError(err);
      }
    },
  );

  server.registerTool(
    "chunk_file",
    {
      title: "Chunk a local file",
      description:
        "Read a local file from disk and split it into chunks. PDFs are parsed with the bundled WASM PDF loader page-by-page; chunk metadata keeps page_number and total_pages plus source and file_name. With strategy 'auto' (default), the strategy is chosen from the extension: .md/.markdown -> markdown, .json -> json, .html/.htm -> html, .csv/.tsv -> table (format csv/tsv), source code -> code with matching language, .pdf -> recursive per page, anything else -> recursive. Returns JSON {path, format, strategy, count, chunks: [{content, metadata}]}.",
      inputSchema: {
        path: z
          .string()
          .describe(
            "Path to a local file (relative paths resolve against the server's working directory).",
          ),
        strategy: z
          .enum([...STRATEGY_NAMES, "auto"])
          .default("auto")
          .describe(
            "Chunking strategy, or 'auto' (default) to choose from the file extension.",
          ),
        ...chunkTuningShape,
      },
      annotations: { readOnlyHint: true },
    },
    async (args) => {
      try {
        return jsonResult(runChunkFile(args));
      } catch (err) {
        return toolError(err);
      }
    },
  );

  return server;
}

export async function main() {
  const server = createServer();
  const transport = new StdioServerTransport();
  await server.connect(transport);
}
