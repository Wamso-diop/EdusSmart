// Budget CLAUDE.md : JS + CSS chargés au démarrage < 250 Ko gzip.
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";

const BUDGET = 250 * 1024;
const html = readFileSync("dist/index.html", "utf8");
const assets = [...html.matchAll(/(?:src|href)="\/(assets\/[^"]+\.(?:js|css))"/g)].map((m) => m[1]);
let total = 0;
for (const a of assets) {
  const size = gzipSync(readFileSync(`dist/${a}`)).length;
  total += size;
  console.log(`${a}: ${(size / 1024).toFixed(1)} Ko gzip`);
}
console.log(`Total initial : ${(total / 1024).toFixed(1)} Ko gzip (budget 250 Ko)`);
if (assets.length === 0 || total > BUDGET) process.exit(1);
