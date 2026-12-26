import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const server = spawn(process.execPath, ["Scripts/serve.mjs"], {
  cwd: projectRoot,
  stdio: ["ignore", "pipe", "pipe"],
});

try {
  let response;
  let lastError;
  for (let attempt = 0; attempt < 20; attempt += 1) {
    try {
      response = await fetch("http://127.0.0.1:5173/");
      break;
    } catch (error) {
      lastError = error;
      await delay(250);
    }
  }
  if (!response || response.status !== 200) {
    throw lastError || new Error(`HTTP ${response?.status ?? "no response"}`);
  }
  console.log(`[VALIDATION][PASS] HTTP ${response.status}`);
} finally {
  server.kill();
}
