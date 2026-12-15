import { type ChildProcess, spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

let child: ChildProcess | null = null;
let startedHere = false;

async function healthOk(): Promise<boolean> {
  try {
    const response = await fetch("http://127.0.0.1:8000/health");
    return response.ok;
  } catch {
    return false;
  }
}

export async function setup(): Promise<void> {
  if (await healthOk()) return;
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
  child = spawn("python", ["-m", "uvicorn", "server.main:app", "--host", "127.0.0.1", "--port", "8000"], {
    cwd: root,
    stdio: "ignore",
    windowsHide: true,
  });
  startedHere = true;
  for (let attempt = 0; attempt < 40; attempt += 1) {
    if (await healthOk()) return;
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error("The FastAPI server did not become ready on port 8000.");
}

export async function teardown(): Promise<void> {
  if (startedHere && child && !child.killed) child.kill();
}
