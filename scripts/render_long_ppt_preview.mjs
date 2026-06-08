import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
const artifactPath = "C:/Users/34484/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { PresentationFile, FileBlob } = await import(pathToFileURL(artifactPath).href);
const deck = "C:/Users/34484/Desktop/seat-monitor-system/deliverables/基于YOLO26的高校自习室座位监测与预约系统_答辩展示_宋体长版仿格式版.pptx";
const outDir = "C:/Users/34484/Desktop/seat-monitor-system/outputs/ppt_preview_long";
await fs.mkdir(outDir, { recursive: true });
const pres = await PresentationFile.importPptx(await FileBlob.load(deck));
const wanted = [0, 1, 2, Math.floor(pres.slides.count / 2), pres.slides.count - 2, pres.slides.count - 1];
for (const idx of [...new Set(wanted)]) {
  const slide = pres.slides.getItem(idx);
  const blob = await pres.export({ slide, format: "png", scale: 0.75 });
  const buf = Buffer.from(await blob.arrayBuffer());
  await fs.writeFile(path.join(outDir, `slide-${String(idx + 1).padStart(2, "0")}.png`), buf);
}
console.log(JSON.stringify({ count: pres.slides.count, outDir }, null, 2));
