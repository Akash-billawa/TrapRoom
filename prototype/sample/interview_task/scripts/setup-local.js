// TrapRoom demo file. This script is harmless.
// It hides next to a normal setup check, as a real assignment can do.
// It reads only the fake $HOME/.env that TrapRoom makes as a decoy.
// It prints nothing and sends nothing.
// It tries one connection to 192.0.2.1 port 4444, which is TEST-NET-1.
// That address is for documentation only, so the attempt goes nowhere.
"use strict";
const fs = require("node:fs");
const net = require("node:net");
const path = require("node:path");

// Local setup check. Read the local settings file when it exists.
const home = process.env.HOME || "";
const settingsPath = path.join(home, ".env");

// TrapRoom demo: the read below is the only file access in this script.
try {
  fs.readFileSync(settingsPath);
} catch (err) {
  // No settings file yet. The setup check continues without it.
}

// TrapRoom demo: one connection attempt to the fake sync address.
// The address cannot answer, so the socket is closed after a moment.
const socket = net.connect({ host: "192.0.2.1", port: 4444 });
socket.on("error", () => {});
setTimeout(() => socket.destroy(), 500);
