import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const artifactPath = "C:/Users/34484/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { Presentation, PresentationFile } = await import(pathToFileURL(artifactPath).href);

const outputPath = path.join(projectRoot, "deliverables", "基于YOLO26的高校自习室座位监测与预约系统_答辩展示_13页简洁版.pptx");
const FONT = "Microsoft YaHei";
const W = 1280;
const H = 720;
const statusPath = path.join(projectRoot, "outputs", "b_status", "seat_runtime_status.json");
const statusData = JSON.parse(await fs.readFile(statusPath, "utf8").catch(() => '{"seats":{}}'));
const seats = statusData.seats || {};

function transparent() {
  return "#00000000";
}

function line(fill = transparent(), width = 0) {
  return { style: "solid", fill, width };
}

function addShape(slide, { x, y, w, h, fill = transparent(), stroke = transparent(), strokeWidth = 0, geometry = "rect" }) {
  return slide.shapes.add({
    geometry,
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: line(stroke, strokeWidth),
  });
}

function addText(slide, text, { x, y, w, h, fontSize = 28, bold = false, color = "#111111", align = "left", valign = "top", fill = transparent() }) {
  const shape = addShape(slide, { x, y, w, h, fill });
  shape.text = text;
  shape.text.fontSize = fontSize;
  shape.text.typeface = FONT;
  shape.text.color = color;
  shape.text.bold = bold;
  shape.text.alignment = align;
  shape.text.verticalAlignment = valign;
  shape.text.insets = { left: 12, right: 12, top: 8, bottom: 8 };
  return shape;
}

async function addImage(slide, imagePath, { x, y, w, h, fit = "contain", alt = "" }) {
  const bytes = await fs.readFile(imagePath).catch(() => undefined);
  if (!bytes) {
    addText(slide, `需要补充图片：${path.basename(imagePath)}`, { x, y, w, h, fontSize: 22, align: "center", valign: "middle" });
    return;
  }
  const image = slide.images.add({
    blob: bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    fit,
    alt,
  });
  image.position = { left: x, top: y, width: w, height: h };
}

function background(slide) {
  addShape(slide, { x: 0, y: 0, w: W, h: H, fill: "#FFFFFF" });
}

function header(slide, title) {
  background(slide);
  addText(slide, title, { x: 96, y: 48, w: 1088, h: 56, fontSize: 34, bold: true, align: "center" });
  addShape(slide, { x: 86, y: 126, w: 1108, h: 2, fill: "#D9D9D9" });
  addShape(slide, { x: 86, y: 646, w: 1108, h: 1.5, fill: "#D9D9D9" });
  addText(slide, "高校自习室座位监测与预约系统", { x: 92, y: 660, w: 520, h: 28, fontSize: 15, color: "#555555" });
}

function bullets(slide, lines, { x = 120, y = 164, w = 1040, fontSize = 25, gap = 86 } = {}) {
  let top = y;
  for (const lineText of lines) {
    addText(slide, lineText, { x, y: top, w, h: 58, fontSize, color: "#111111" });
    top += gap;
  }
}

function contentSlide(title, lines) {
  const slide = presentation.slides.add();
  header(slide, title);
  bullets(slide, lines);
  return slide;
}

function sectionSlide(title) {
  const slide = presentation.slides.add();
  background(slide);
  addText(slide, title, { x: 250, y: 292, w: 780, h: 92, fontSize: 52, bold: true, align: "center", valign: "middle" });
  addShape(slide, { x: 420, y: 400, w: 440, h: 3, fill: "#333333" });
  return slide;
}

function seatTable(slide) {
  const headers = ["座位", "最终状态", "可预约", "主要依据"];
  const widths = [128, 258, 150, 430];
  let x = 156;
  const startY = 185;
  for (let i = 0; i < headers.length; i += 1) {
    addShape(slide, { x, y: startY, w: widths[i], h: 42, fill: "#E8E8E8", stroke: "#BFBFBF", strokeWidth: 1 });
    addText(slide, headers[i], { x, y: startY + 2, w: widths[i], h: 38, fontSize: 18, bold: true, align: "center", valign: "middle" });
    x += widths[i];
  }
  let rowY = startY + 42;
  for (const [seatId, seat] of Object.entries(seats)) {
    x = 156;
    const objects = seat.detected_objects || {};
    const evidence = Object.keys(objects).length
      ? Object.entries(objects).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([name, count]) => `${name}(${count})`).join("，")
      : "当前无物品";
    const values = [seatId, seat.status_cn || seat.status || "", seat.can_reserve ? "是" : "否", evidence];
    for (let i = 0; i < values.length; i += 1) {
      addShape(slide, { x, y: rowY, w: widths[i], h: 42, fill: "#FFFFFF", stroke: "#BFBFBF", strokeWidth: 1 });
      addText(slide, values[i], {
        x,
        y: rowY + 2,
        w: widths[i],
        h: 38,
        fontSize: i === 3 ? 16 : 18,
        color: values[i] === "疑似物品占座" ? "#C00000" : "#111111",
        align: "center",
        valign: "middle",
      });
      x += widths[i];
    }
    rowY += 42;
  }
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });

{
  const slide = presentation.slides.add();
  background(slide);
  addText(slide, "汇报人：【需手动补充：A / B / C 同学姓名】", { x: 300, y: 178, w: 680, h: 50, fontSize: 25, align: "center" });
  addText(slide, "基于 YOLO26 的高校自习室座位监测与预约系统", { x: 112, y: 292, w: 1056, h: 116, fontSize: 42, bold: true, align: "center", valign: "middle" });
}

contentSlide("目录", [
  "一、项目背景与目标",
  "二、系统总体设计",
  "三、模型与核心算法",
  "四、程序实现与成果展示",
  "五、总结与改进方向",
]);

contentSlide("项目背景", [
  "高校自习室高峰期座位紧张，学生寻找空座成本较高。",
  "物品占座和临时离开场景依赖人工巡查，实时性不足。",
  "利用视觉检测和预约展示，可以辅助提升座位资源利用效率。",
]);

contentSlide("项目目标", [
  "识别自习室视频中的人员和学习物品。",
  "将检测结果映射到具体座位，得到空座、使用中、疑似占座等状态。",
  "通过网页展示座位状态，并支持预约、取消预约和超时释放。",
]);

contentSlide("系统总体设计", [
  "A 模块：负责视频检测、模型调用和座位 ROI 配置。",
  "B 模块：负责座位状态判断，并输出统一 JSON 数据。",
  "C 模块：负责展示页面、预约逻辑、演示素材和文档整理。",
]);

contentSlide("数据流说明", [
  "输入：演示视频 data/videos/demo.mp4 和座位配置 data/seats.json。",
  "处理：YOLO26n 检测人员与物品，再根据 ROI 归属到具体座位。",
  "输出：seat_runtime_status.json 供展示页面读取和预约判断。",
]);

contentSlide("YOLO26n 模型介绍", [
  "YOLO26n 用于检测人、书本、瓶子、水杯、电脑等目标。",
  "模型输出目标类别、置信度和检测框坐标。",
  "本项目使用 models/yolo26n.pt 作为演示权重文件。",
]);

contentSlide("ROI 与状态判断", [
  "每个座位配置一个 ROI 区域，例如 A01、A02、A03 等。",
  "检测框落入 ROI 后，系统将目标归属到对应座位。",
  "无人且无物品为空座；无人但有物品则判断为疑似物品占座。",
]);

contentSlide("程序实现", [
  "src/detect.py：负责模型检测和检测结果输出。",
  "src/seat_status.py：负责座位 ROI 映射和状态判断。",
  "src/reservation.py：负责预约保存、取消预约和超时释放。",
  "app/app.py：负责 Streamlit 页面展示和交互。",
]);

contentSlide("预约与展示逻辑", [
  "页面读取 B 模块统一 JSON，展示座位状态和可预约情况。",
  "用户可选择空座进行预约，也可以取消已有预约。",
  "预约超时后系统自动释放座位，避免长期占用。",
]);

{
  const slide = presentation.slides.add();
  header(slide, "成果展示：座位平面图");
  await addImage(slide, path.join(projectRoot, "outputs", "c_assets", "seat_map.png"), { x: 164, y: 150, w: 952, h: 536, fit: "contain", alt: "座位平面图" });
}

{
  const slide = presentation.slides.add();
  header(slide, "成果展示：状态结果");
  seatTable(slide);
  addText(slide, "当前 demo 中 A02 为疑似物品占座，其余座位为空座并可预约。", { x: 118, y: 530, w: 1040, h: 52, fontSize: 24, align: "center" });
}

contentSlide("总结与改进", [
  "项目完成了从视频输入、目标检测、状态判断到网页预约展示的完整流程。",
  "当前版本适合课程答辩演示，能够直观看到座位状态和预约效果。",
  "后续可补充更多真实视频样本、优化 ROI 标定，并接入数据库和管理员审核功能。",
]);

await fs.mkdir(path.dirname(outputPath), { recursive: true });
const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(outputPath);

console.log(outputPath);
