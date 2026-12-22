// Shows what a "Board check" line will do on the page. usage: node try.js "2026-12-22 18:05 | red j27 ^+ | ..."
const fs = require("fs"), path = require("path"), root = path.join(__dirname, "../../.."), { judge, parse, words } = require(path.join(root, "assets/check.js"));
const html = fs.readFileSync(path.join(root, "projects/spin-a-fan.html"), "utf8");
const info = JSON.parse(html.match(/data-guide="([^"]+)"/)[1].replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, "&")), ids = [...html.matchAll(/data-step="([^"]+)"/g)].map(m => m[1]);
const c = parse(process.argv[2]); if (!c) { console.log("This line can't be read. Check the time and each part."); process.exit(1); }
const r = judge(c.seen, info.wires, ids);
if (r.blurry) console.log("Asks for a clearer photo.");
for (const [id, m] of Object.entries(r.steps)) console.log(m.level === "bad" ? "RED   " : "YELLOW", "step", ids.indexOf(id) + 1, id, m.want ? `${m.missing ? "missing" : words(m.now)} -> ${words(m.want)}` : `${m.kind} ${m.now || m.column || ""}`);
console.log("Right:", r.good, "| Not seen:", r.unseen.join(", ") || "none", "| Extra wires:", r.extra.length);
