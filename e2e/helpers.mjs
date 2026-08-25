import { createRequire } from "node:module";
import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import path from "node:path";

const require = createRequire(import.meta.url);
const playwrightRoot = process.env.PLAYWRIGHT_ROOT || "/tmp/notolab-playwright";
const { chromium } = require(path.join(playwrightRoot, "node_modules/playwright"));

export { chromium };

export function percentile(values, fraction) {
  const xs = [...values].sort((a, b) => a - b);
  if (!xs.length) return 0;
  if (xs.length === 1) return xs[0];
  const k = (xs.length - 1) * fraction;
  const lo = Math.floor(k);
  const hi = Math.ceil(k);
  return xs[lo] + (xs[hi] - xs[lo]) * (k - lo);
}

export function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

export function prepareHome(repoRoot, dataset) {
  const home = path.join("/tmp", `notolab-cockpit-e2e-${dataset}-${process.pid}`);
  fs.rmSync(home, { recursive: true, force: true });
  fs.mkdirSync(path.join(home, "kanban/boards/perf"), { recursive: true });
  fs.mkdirSync(path.join(home, "fixtures"), { recursive: true });
  execFileSync("bash", [path.join(repoRoot, "scripts/install.sh")], {
    cwd: repoRoot,
    env: { ...process.env, HERMES_HOME: home },
    stdio: "inherit",
  });
  for (const name of fs.readdirSync(path.join(repoRoot, "dashboard/fixtures"))) {
    if (name.endsWith(".json")) {
      fs.copyFileSync(path.join(repoRoot, "dashboard/fixtures", name), path.join(home, "fixtures", name));
    }
  }
  const seedCode = [
    "import json,sys",
    "from pathlib import Path",
    "sys.path.insert(0,sys.argv[1])",
    "import run_bench",
    "repo=Path(sys.argv[2]); home=Path(sys.argv[3]); dataset=sys.argv[4]",
    "fixture=json.load(open(repo/'dashboard/fixtures'/f'perf-{dataset}.json',encoding='utf-8'))",
    "run_bench.seed_db(home/'kanban/boards/perf/kanban.db',fixture)",
    "(home/'kanban/boards/perf/board.json').write_text(json.dumps({'name':'perf','slug':'perf','archived':False}),encoding='utf-8')",
    "(home/'kanban/current').write_text('perf\\n',encoding='utf-8')",
  ].join(";");
  execFileSync("uv", [
    "run", "--no-project", "--with", "fastapi", "--with", "pyyaml",
    "python", "-c", seedCode, path.join(repoRoot, "benchmarks"), repoRoot, home, dataset,
  ], { cwd: repoRoot, stdio: "inherit" });
  return home;
}

export async function startDashboard(home) {
  const port = await freePort();
  const env = {
    ...process.env,
    HERMES_HOME: home,
    HERMES_KANBAN_HOME: home,
    HERMES_KANBAN_BOARD: "perf",
  };
  delete env.HERMES_KANBAN_DB;
  const child = spawn("hermes", [
    "dashboard", "--isolated", "--port", String(port), "--skip-build", "--no-open",
  ], { env, stdio: ["ignore", "pipe", "pipe"] });
  let output = "";
  const ready = new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`dashboard readiness timeout: ${output}`)), 30000);
    const onData = (chunk) => {
      output += chunk.toString();
      if (output.includes("HERMES_DASHBOARD_READY")) {
        clearTimeout(timer);
        resolve();
      }
    };
    child.stdout.on("data", onData);
    child.stderr.on("data", onData);
    child.once("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`dashboard exited ${code}: ${output}`));
    });
  });
  await ready;
  return {
    baseURL: `http://127.0.0.1:${port}`,
    output: () => output,
    stop: async () => {
      if (child.exitCode !== null) return;
      child.kill("SIGTERM");
      await Promise.race([
        new Promise((resolve) => child.once("exit", resolve)),
        new Promise((resolve) => setTimeout(resolve, 3000)),
      ]);
      if (child.exitCode === null) child.kill("SIGKILL");
    },
  };
}

export function insertLiveComment(home, taskId, sentinel) {
  const db = path.join(home, "kanban/boards/perf/kanban.db");
  const code = [
    "import sqlite3,sys,time,json",
    "db,tid,sentinel=sys.argv[1:4]",
    "c=sqlite3.connect(db)",
    "cid=c.execute('select coalesce(max(id),0)+1 from task_comments').fetchone()[0]",
    "eid=c.execute('select coalesce(max(id),0)+1 from task_events').fetchone()[0]",
    "ts=int(time.time())",
    "body='[UPDATE] <img src=x onerror=alert(1)>'+sentinel+'</img>'",
    "c.execute('insert into task_comments(id,task_id,author,body,created_at) values(?,?,?,?,?)',(cid,tid,'kongyi',body,ts))",
    "c.execute('insert into task_events(id,task_id,run_id,kind,payload,created_at) values(?,?,?,?,?,?)',(eid,tid,None,'commented',json.dumps({'author':'kongyi'}),ts))",
    "c.commit()",
    "c.close()",
  ].join(";");
  execFileSync("python3", ["-c", code, db, taskId, sentinel]);
}

export function cleanHome(home) {
  fs.rmSync(home, { recursive: true, force: true });
}
