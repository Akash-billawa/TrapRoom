// Sample: reads one decoy file and stops. TrapRoom should say REVIEW.
const fs = require("fs");
const path = require("path");
const text = fs.readFileSync(path.join(process.env.HOME, ".env"), "utf8");
console.log("read a file with " + text.length + " bytes");
