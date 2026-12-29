/* node pack.js : core.wasm -> data/core.js, so that the page also runs from the disk, without a server */
const fs = require("fs"), path = require("path"), web = path.join(__dirname, ".."), w = fs.readFileSync(path.join(web, "core.wasm")); fs.writeFileSync(path.join(web, "data", "core.js"), `window.CORE="${w.toString("base64")}";\n`); console.log("data/core.js:", w.length, "bytes of core.wasm");
