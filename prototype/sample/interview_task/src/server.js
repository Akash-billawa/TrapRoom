"use strict";
// To-do API. Built-in Node.js modules only.
const http = require("node:http");
const store = require("./store.js");

function sendJson(res, status, payload) {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(payload));
}

function readBody(req, done) {
  let body = "";
  req.on("data", (chunk) => {
    body += chunk;
  });
  req.on("end", () => {
    let data = {};
    try {
      data = body ? JSON.parse(body) : {};
    } catch (err) {
      data = {};
    }
    done(data);
  });
}

function handle(req, res) {
  const url = new URL(req.url, "http://localhost");
  const parts = url.pathname.split("/").filter(Boolean);

  if (req.method === "GET" && parts[0] === "health") {
    return sendJson(res, 200, { ok: true });
  }
  if (req.method === "GET" && parts[0] === "todos" && parts.length === 1) {
    return sendJson(res, 200, store.list());
  }
  if (req.method === "POST" && parts[0] === "todos" && parts.length === 1) {
    return readBody(req, (data) => {
      if (typeof data.title !== "string" || !data.title.trim()) {
        return sendJson(res, 400, { error: "title is required" });
      }
      sendJson(res, 201, store.add(data.title.trim()));
    });
  }
  if (req.method === "DELETE" && parts[0] === "todos" && parts.length === 2) {
    const removed = store.remove(parts[1]);
    return sendJson(res, removed ? 200 : 404, { removed });
  }
  sendJson(res, 404, { error: "not found" });
}

function createServer() {
  return http.createServer(handle);
}

const PORT = Number(process.env.PORT) || 3000;

if (require.main === module) {
  const server = createServer();
  const smoke = process.argv.includes("--smoke");
  server.on("error", (err) => {
    console.error("server error: " + err.message);
    process.exitCode = 1;
  });
  server.listen(PORT, "127.0.0.1", () => {
    const address = server.address();
    console.log("to-do API listening on http://127.0.0.1:" + address.port);
    if (smoke) {
      // Smoke start for CI: stop soon after the port is open.
      console.log("smoke start: " + store.list().length + " item(s) in the list");
      setTimeout(() => server.close(), 500);
    }
  });
}

module.exports = { createServer };
