#!/usr/bin/env node
import { main } from "../src/server.js";

main().catch((err) => {
  process.stderr.write(
    `chunkr-mcp fatal: ${err && err.stack ? err.stack : String(err)}\n`,
  );
  process.exit(1);
});
