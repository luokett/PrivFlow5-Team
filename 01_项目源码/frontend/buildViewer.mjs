// Produce a portable, single-file viewer without network requests or a local database.
import { build } from "esbuild";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../..");
const load = (name) =>
  fs.readFileSync(path.join(root, "04_实验结果与图表", name));
const json = (name) => JSON.parse(load(name).toString("utf8"));
const library = JSON.parse(
  fs.readFileSync(
    path.join(root, "08_现场演示与部署", "界面回放.json"),
    "utf8",
  ),
);
const entries = library.records;
if (
  library.version !== 1 ||
  entries.length !== 11 ||
  entries[0].claim.ref !== "DEMO-001"
)
  throw Error("缺少完整的演示记录");
for (const sample of entries) {
  for (const [label, compare] of [
    ["strategies", false],
    ["variants", true],
  ]) {
    const record = sample[label];
    if (
      !record.done ||
      record.compare !== compare ||
      record.outputs.length !== 3 ||
      record.ref !== sample.claim.ref
    )
      throw Error("回放记录不完整");
    for (const line of record.outputs) {
      if (
        line.k !== 2 ||
        line.ref !== record.ref ||
        line.calls.length !== (line.profile === "mixed" ? 3 : 5) ||
        line.result.error ||
        line.calls.some((c) => c.cached || c.key || !c.tokens) ||
        line.refs ||
        !line.task.startsWith("replay-")
      )
        throw Error("回放记录包含不符合要求的字段");
    }
  }
}
const files = {};
for (const file of [
  "metrics.csv",
  "five_metrics.csv",
  "summary.json",
  "composition.json",
]) {
  files[file] = load(file).toString("base64");
}
const snapshot = {
  library,
  results: {
    study: json("summary.json"),
    composition: json("composition.json"),
  },
  risk: { travel: json("risk_s4.json").travel },
  priors: load("side_info.jsonl")
    .toString("utf8")
    .trim()
    .split(/\r?\n/)
    .filter(Boolean)
    .map((row) => JSON.parse(row)),
  team: {
    summary: json("five_summary.json"),
    cases: json("five_explorer.json"),
  },
  files,
};
const { outputFiles } = await build({
  entryPoints: [path.join(here, "main.tsx")],
  outfile: path.join(here, "viewer.js"),
  bundle: true,
  minify: true,
  format: "iife",
  splitting: false,
  write: false,
  jsx: "automatic",
  legalComments: "inline",
  target: "es2022",
  loader: { ".svg": "dataurl" },
  define: { "process.env.NODE_ENV": '"production"' },
});
const get = (ext) => outputFiles.find((f) => f.path.endsWith(ext)).text;
const icon =
  "data:image/svg+xml;base64," +
  fs.readFileSync(path.join(here, "mark.svg")).toString("base64");
const html = [
  '<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8">',
  '<meta name="viewport" content="width=device-width,initial-scale=1">',
  "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; base-uri 'none'; form-action 'none'\">",
  '<title>PrivFlow 5 · 离线工作台</title><link rel="icon" href="' + icon + '">',
  "<style>",
  get(".css").replaceAll("</style", "<\\/style"),
  "</style></head>",
  '<body><div id="root"></div>',
  '<script type="application/json" id="privflow-records">',
  JSON.stringify(snapshot).replaceAll("<", "\\u003c"),
  "</script>",
  "<script>",
  get(".js").replaceAll("</script", "<\\/script"),
  "</script></body></html>",
].join("");
const name = path.join(root, "离线工作台.html");
fs.writeFileSync(name, html);
console.log(path.basename(name), Buffer.byteLength(html), "bytes");
