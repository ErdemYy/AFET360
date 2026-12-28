import { spawn, spawnSync, type ChildProcess } from "node:child_process";
import { createConnection, createServer, type Socket } from "node:net";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../../", import.meta.url));
const web = fileURLToPath(new URL("../", import.meta.url));
const next = fileURLToPath(new URL("../node_modules/next/dist/bin/next", import.meta.url));
const host = "127.0.0.1";

async function relay(target?: number) {
  const sockets = new Set<Socket>();
  let enabled = true;
  const server = createServer((incoming) => {
    if (!enabled || !target) {
      incoming.destroy();
      return;
    }
    const outgoing = createConnection({ host, port: target });
    for (const connection of [incoming, outgoing]) {
      sockets.add(connection);
      connection.once("close", () => sockets.delete(connection));
      connection.on("error", () => { incoming.destroy(); outgoing.destroy(); });
    }
    incoming.once("close", () => outgoing.destroy());
    outgoing.once("close", () => incoming.destroy());
    incoming.pipe(outgoing).pipe(incoming);
  });
  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, host, resolve);
  });
  const address = server.address();
  if (!address || typeof address === "string") throw new Error("Isolated port missing");
  return {
    port: address.port,
    setEnabled(value: boolean) {
      enabled = value;
      if (!value) sockets.forEach((socket) => socket.destroy());
    },
    async close() {
      sockets.forEach((socket) => socket.destroy());
      await new Promise<void>((resolve) => { server.close(() => resolve()); });
    },
  };
}

async function freePort() {
  const reservation = await relay();
  await reservation.close();
  return reservation.port;
}

async function waitForHttp(child: ChildProcess, url: string) {
  const end = Date.now() + 25_000;
  while (Date.now() < end) {
    if (child.exitCode !== null || child.signalCode || !child.pid) {
      throw new Error("An isolated test process stopped during startup.");
    }
    try {
      if ((await fetch(url, { signal: AbortSignal.timeout(1000) })).ok) return;
    } catch {
      // The isolated process may still be initializing.
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error("An isolated test endpoint did not become healthy.");
}

function stop(child?: ChildProcess) {
  if (!child?.pid || child.exitCode !== null || child.signalCode) return;
  if (process.platform === "win32") {
    const result = spawnSync("taskkill.exe", ["/PID", String(child.pid), "/T", "/F"], {
      stdio: "ignore", windowsHide: true, timeout: 8000,
    });
    if (result.status !== 0) child.kill();
  } else {
    child.kill("SIGTERM");
  }
}

export async function isolatedStack() {
  const python = process.env.AFET360_E2E_PYTHON;
  const raw = process.env.AFET360_E2E_DATABASE_URL;
  if (!python || !raw) throw new Error("Run Playwright through the isolated quality gate.");
  const database = new URL(raw);
  if (database.hostname !== host || database.port !== "55432" ||
      database.username !== "afet360_app" || !/^\/afet360_test_[0-9a-f]{32}$/.test(database.pathname)) {
    throw new Error("The browser suite requires an isolated PostgreSQL database.");
  }

  const apiPort = await freePort();
  const webPort = await freePort();
  const dbRelay = await relay(Number(database.port));
  let apiRelay: Awaited<ReturnType<typeof relay>> | undefined;
  let api: ChildProcess | undefined;
  let ui: ChildProcess | undefined;
  async function close() {
    stop(ui);
    stop(api);
    await Promise.all([dbRelay.close(), apiRelay?.close()]);
  }

  try {
    apiRelay = await relay(apiPort);
    database.port = String(dbRelay.port);
    const baseApi = "http://" + host + ":" + apiPort;
    const baseWeb = "http://" + host + ":" + webPort;
    const env = { ...process.env };
    delete env.AFET360_E2E_DATABASE_URL;
    api = spawn(python, ["-B", "-m", "afet360_api"], {
      cwd: root, stdio: "ignore", windowsHide: true,
      env: { ...env, AFET360_ENV: "test", AFET360_API_PORT: String(apiPort), AFET360_API_HOST: host,
        AFET360_DATABASE_URL: database.toString(), AFET360_READINESS_TIMEOUT: "1" },
    });
    ui = spawn(process.execPath, [next, "start", "--hostname", host, "--port", String(webPort)], {
      cwd: web, stdio: "ignore", windowsHide: true,
      env: { ...env, NEXT_TELEMETRY_DISABLED: "1", AFET360_QUALITY_BUILD: "1", AFET360_EARTHQUAKE_LOCAL_RESEARCH: "1",
        AFET360_WEB_API_BASE_URL: "http://" + host + ":" + apiRelay.port },
    });
    await Promise.all([waitForHttp(api, baseApi + "/health/ready"), waitForHttp(ui, baseWeb + "/")]);
    return { baseApi, baseWeb, dbRelay, apiRelay, close };
  } catch (error) {
    await close();
    throw error;
  }
}
