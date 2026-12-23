import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const binPath = fileURLToPath(new URL("../bin/chunkr-mcp.js", import.meta.url));
const pdfFixture = fileURLToPath(
  new URL("../../../tests/test_files/sample_doc.pdf", import.meta.url),
);

let client;
let transport;
let stderrOutput = "";

before(async () => {
  transport = new StdioClientTransport({
    command: process.execPath,
    args: [binPath],
    stderr: "pipe",
  });
  if (transport.stderr) {
    transport.stderr.on("data", (chunk) => {
      stderrOutput += chunk.toString();
    });
  }
  client = new Client({ name: "chunkr-mcp-test", version: "1.0.0" });
  await client.connect(transport);
});

after(async () => {
  if (client) {
    await client.close();
  }
});

async function callToolJson(name, args) {
  const result = await client.callTool({ name, arguments: args });
  assert.equal(result.isError, undefined, `unexpected tool error: ${JSON.stringify(result.content)}`);
  assert.equal(result.content.length, 1);
  assert.equal(result.content[0].type, "text");
  return JSON.parse(result.content[0].text);
}

async function expectToolError(name, args, pattern) {
  let message;
  try {
    const result = await client.callTool({ name, arguments: args });
    if (result.isError === true) {
      message = result.content?.[0]?.text ?? "";
    }
  } catch (err) {
    message = err instanceof Error ? err.message : String(err);
  }
  assert.ok(message !== undefined, "expected a tool error but call succeeded");
  if (pattern) {
    assert.match(message, pattern);
  }
  return message;
}

test("listTools exposes list_strategies, chunk_text and chunk_file", async () => {
  const { tools } = await client.listTools();
  const byName = new Map(tools.map((tool) => [tool.name, tool]));
  assert.deepEqual(
    [...byName.keys()].sort(),
    ["chunk_file", "chunk_text", "list_strategies"],
  );

  const chunkTextSchema = byName.get("chunk_text").inputSchema;
  assert.ok(chunkTextSchema.required.includes("text"));
  assert.equal(chunkTextSchema.properties.strategy.type, "string");
  assert.ok(chunkTextSchema.properties.strategy.enum.includes("recursive"));
  assert.ok(chunkTextSchema.properties.strategy.enum.includes("semantic"));
  assert.equal(chunkTextSchema.properties.chunk_size.default, 1000);

  const chunkFileSchema = byName.get("chunk_file").inputSchema;
  assert.ok(chunkFileSchema.required.includes("path"));
  assert.ok(chunkFileSchema.properties.strategy.enum.includes("auto"));
});

test("list_strategies describes supported strategies and options", async () => {
  const payload = await callToolJson("list_strategies", {});
  assert.equal(payload.strategies.length, 12);
  const names = payload.strategies.map((s) => s.name);
  for (const name of [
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
  ]) {
    assert.ok(names.includes(name), `missing strategy ${name}`);
  }
  for (const strategy of payload.strategies) {
    assert.ok(strategy.best_for.length > 0);
    assert.ok(Object.keys(strategy.options).length > 0);
  }
});

test("chunk_text recursive returns chunks with content and metadata", async () => {
  const text = "Hello world. ".repeat(40);
  const payload = await callToolJson("chunk_text", {
    text,
    strategy: "recursive",
    chunk_size: 100,
    overlap: 20,
  });
  assert.equal(payload.strategy, "recursive");
  assert.equal(payload.count, payload.chunks.length);
  assert.ok(payload.count > 1);
  assert.equal(payload.chunks[0].content.slice(0, 12), "Hello world.");
  assert.equal(typeof payload.chunks[0].metadata, "object");
  assert.equal(payload.chunks[0].metadata.chunk_index, 0);
});

test("chunk_text defaults to recursive with chunk_size 1000", async () => {
  const payload = await callToolJson("chunk_text", {
    text: "Short text to chunk.",
  });
  assert.equal(payload.strategy, "recursive");
  assert.equal(payload.count, 1);
  assert.equal(payload.chunks[0].content, "Short text to chunk.");
});

test("chunk_text markdown exposes heading metadata", async () => {
  const markdown =
    "# Title\n\nIntro paragraph.\n\n## Section A\n\nContent for section A.\n\n## Section B\n\nMore content.\n";
  const payload = await callToolJson("chunk_text", {
    text: markdown,
    strategy: "markdown",
    chunk_size: 100,
    overlap: 20,
  });
  assert.equal(payload.strategy, "markdown");
  assert.ok(payload.count >= 3);
  const paths = payload.chunks.map((chunk) => chunk.metadata.header_path);
  assert.ok(paths.includes("Title"));
  assert.ok(paths.includes("Title > Section A"));
  assert.ok(paths.includes("Title > Section B"));
  assert.deepEqual(payload.chunks[1].metadata.headers, ["Title", "Section A"]);
});

test("chunk_text token works with token-based sizing and encoding", async () => {
  const text = "Token chunking test sentence. ".repeat(60);
  const payload = await callToolJson("chunk_text", {
    text,
    strategy: "token",
    chunk_size: 50,
    overlap: 10,
    encoding: "o200k_base",
  });
  assert.equal(payload.strategy, "token");
  assert.ok(payload.count > 1);
  assert.equal(typeof payload.chunks[0].metadata, "object");
});

test("chunk_text supports json, table, sentence and paragraph options", async () => {
  const jsonPayload = await callToolJson("chunk_text", {
    text: JSON.stringify({ a: 1, b: [1, 2, 3], c: { d: "hello" } }),
    strategy: "json",
    chunk_size: 60,
    pretty: true,
  });
  assert.equal(jsonPayload.strategy, "json");
  assert.ok(jsonPayload.count >= 1);
  assert.equal(jsonPayload.chunks[0].metadata.is_json, true);

  const tablePayload = await callToolJson("chunk_text", {
    text: "name,age\nalice,30\nbob,25\ncarol,40\n",
    strategy: "table",
    format: "csv",
    rows_per_chunk: 2,
    overlap_rows: 0,
  });
  assert.equal(tablePayload.strategy, "table");
  assert.ok(tablePayload.count >= 2);
  assert.match(tablePayload.chunks[0].content, /name/);

  const sentencePayload = await callToolJson("chunk_text", {
    text: "One sentence. Two sentence. Three sentence. Four sentence. Five sentence.",
    strategy: "sentence",
    sentences_per_chunk: 2,
    overlap: 1,
    max_characters: 200,
  });
  assert.equal(sentencePayload.strategy, "sentence");
  assert.ok(sentencePayload.count >= 2);

  const paragraphPayload = await callToolJson("chunk_text", {
    text: "Para one.\n\nPara two.\n\nPara three.\n\nPara four.",
    strategy: "paragraph",
    paragraphs_per_chunk: 2,
  });
  assert.equal(paragraphPayload.strategy, "paragraph");
  assert.equal(paragraphPayload.count, 2);
});

test("chunk_text rejects an unsupported strategy with a clear error", async () => {
  await expectToolError(
    "chunk_text",
    { text: "some text", strategy: "does_not_exist" },
    /strategy|Invalid|expected/i,
  );
});

test("chunk_file auto-detects markdown and attaches source metadata", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "chunkr-mcp-"));
  try {
    const filePath = path.join(dir, "doc.md");
    fs.writeFileSync(
      filePath,
      "# Title\n\nIntro.\n\n## Part\n\nBody content here.\n",
    );
    const payload = await callToolJson("chunk_file", { path: filePath });
    assert.equal(payload.path, path.resolve(filePath));
    assert.equal(payload.format, "md");
    assert.equal(payload.strategy, "markdown");
    assert.ok(payload.count >= 2);
    for (const chunk of payload.chunks) {
      assert.equal(chunk.metadata.source, path.resolve(filePath));
      assert.equal(chunk.metadata.file_name, "doc.md");
    }
    assert.ok(
      payload.chunks.some((chunk) => chunk.metadata.header_path === "Title > Part"),
    );
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("chunk_file auto-detects plain text, csv and python code", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "chunkr-mcp-"));
  try {
    const txtPath = path.join(dir, "notes.txt");
    fs.writeFileSync(txtPath, "Plain text file. ".repeat(30));
    const txtPayload = await callToolJson("chunk_file", {
      path: txtPath,
      chunk_size: 100,
      overlap: 20,
    });
    assert.equal(txtPayload.format, "txt");
    assert.equal(txtPayload.strategy, "recursive");
    assert.ok(txtPayload.count > 1);
    assert.equal(txtPayload.chunks[0].metadata.file_name, "notes.txt");

    const csvPath = path.join(dir, "data.csv");
    fs.writeFileSync(csvPath, "a,b\n1,2\n3,4\n5,6\n7,8\n");
    const csvPayload = await callToolJson("chunk_file", {
      path: csvPath,
      rows_per_chunk: 2,
    });
    assert.equal(csvPayload.format, "csv");
    assert.equal(csvPayload.strategy, "table");
    assert.ok(csvPayload.count >= 2);
    assert.equal(csvPayload.chunks[0].metadata.file_name, "data.csv");

    const pyPath = path.join(dir, "script.py");
    fs.writeFileSync(
      pyPath,
      "def alpha():\n    return 1\n\ndef beta():\n    return 2\n",
    );
    const pyPayload = await callToolJson("chunk_file", { path: pyPath });
    assert.equal(pyPayload.strategy, "code");
    assert.equal(pyPayload.format, "py");
    assert.ok(pyPayload.count >= 1);
    assert.equal(pyPayload.chunks[0].metadata.language, "python");
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("chunk_file parses PDF pages and keeps page metadata", async () => {
  const payload = await callToolJson("chunk_file", { path: pdfFixture });
  assert.equal(payload.format, "pdf");
  assert.equal(payload.strategy, "recursive");
  assert.ok(payload.count > 0);
  for (const chunk of payload.chunks) {
    assert.equal(chunk.metadata.source, path.resolve(pdfFixture));
    assert.equal(chunk.metadata.file_name, "sample_doc.pdf");
    assert.equal(typeof chunk.metadata.page_number, "number");
    assert.equal(typeof chunk.metadata.total_pages, "number");
    assert.ok(chunk.metadata.page_number >= 1);
    assert.ok(chunk.metadata.page_number <= chunk.metadata.total_pages);
  }
  assert.ok(
    payload.chunks.some((chunk) => /Sample PDF Document/i.test(chunk.content)),
  );
});

test("chunk_file returns readable tool errors for missing paths and directories", async () => {
  await expectToolError(
    "chunk_file",
    { path: path.join(os.tmpdir(), "chunkr-mcp-does-not-exist.txt") },
    /File not found/,
  );
  await expectToolError(
    "chunk_file",
    { path: os.tmpdir() },
    /directory/i,
  );
});

test("server keeps stdout protocol-clean (no stray stderr noise)", async () => {
  assert.equal(stderrOutput.trim(), "", `unexpected stderr: ${stderrOutput}`);
});
