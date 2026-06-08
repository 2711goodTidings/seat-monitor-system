import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const artifactPath = "C:/Users/34484/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { PresentationFile, FileBlob } = await import(pathToFileURL(artifactPath).href);

const deliverables = path.join(projectRoot, "deliverables");
const files = await fs.readdir(deliverables);
const deckName = files.find((name) => name.endsWith(".pptx") && name.includes("13页图文版"));
if (!deckName) throw new Error("Cannot find rich 13-page PPTX.");

const deck = path.join(deliverables, deckName);
const outDir = path.join(projectRoot, "outputs", "ppt_preview_rich");
await fs.mkdir(outDir, { recursive: true });

const pres = await PresentationFile.importPptx(await FileBlob.load(deck));
for (const idx of [0, 1, 3, 5, 8, 10, 11, 12]) {
  const slide = pres.slides.getItem(idx);
  const blob = await pres.export({ slide, format: "png", scale: 0.75 });
  await fs.writeFile(path.join(outDir, `slide-${String(idx + 1).padStart(2, "0")}.png`), Buffer.from(await blob.arrayBuffer()));
}

console.log(JSON.stringify({ deck, count: pres.slides.count, outDir }, null, 2));
