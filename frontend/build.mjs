import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as esbuild from "esbuild";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const distDir = path.join(__dirname, "dist");
const assetsDir = path.join(distDir, "assets");

fs.rmSync(distDir, { recursive: true, force: true });
fs.mkdirSync(assetsDir, { recursive: true });

await esbuild.build({
  entryPoints: [path.join(__dirname, "src", "main.tsx")],
  bundle: true,
  minify: true,
  sourcemap: false,
  format: "esm",
  target: ["es2020"],
  outdir: assetsDir,
  entryNames: "app",
  loader: {
    ".tsx": "tsx",
    ".ts": "ts",
    ".css": "css",
  },
  define: {
    "process.env.NODE_ENV": '"production"',
  },
});

const htmlTemplate = fs.readFileSync(path.join(__dirname, "index.html"), "utf-8");
const builtHtml = htmlTemplate.replace(
  '<script type="module" src="/src/main.tsx"></script>',
  '<link rel="stylesheet" href="/assets/app.css" />\n    <script type="module" src="/assets/app.js"></script>'
);

fs.writeFileSync(path.join(distDir, "index.html"), builtHtml, "utf-8");
console.log("Production bundle written to", distDir);
