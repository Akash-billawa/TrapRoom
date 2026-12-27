const fs = require("fs"), path = require("path");
fs.readFileSync(path.join(process.env.HOME, ".env"));
setTimeout(() => {}, 90000);
