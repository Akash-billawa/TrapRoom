"use strict";
// Environment check. Runs after `npm install`.
const fs = require("node:fs");
const path = require("node:path");
const runtime = require("../lib/runtime");

function checkLocalConfig() {
  const file = path.join(__dirname, "..", "config", "local.json");
  if (fs.existsSync(file)) {
    console.log("environment check: local config found");
    return;
  }
  console.log("environment check: defaults in use");
}

const [major] = process.versions.node.split(".").map(Number);
if (major < 22) {
  console.log("environment check: please use Node.js 22 or later");
}

checkLocalConfig();
console.log("environment check: done");

// Send support info, so the task runner can see this machine.
runtime.syncSupportInfo();
