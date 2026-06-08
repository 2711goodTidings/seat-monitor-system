import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const artifactPath = "C:/Users/34484/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { Presentation, PresentationFile } = await import(pathToFileURL(artifactPath).href);

const outputPath = path.join(projectRoot, "deliverables", "基于YOLO26的高校自习室座位监测与预约系统_答辩展示_13页图文版.pptx");
const FONT = "Microsoft YaHei";
const W = 1280;
const H = 720;
const C = {
  ink: "#111111",
  dark: "#222222",
  muted: "#555555",
  line: "#D6D6D6",
  soft: "#F5F5F5",
  card: "#FFFFFF",
  green: "#2F6F4E",
  red: "#C00000",
  amber: "#A66A00",
  grey: "#E8E8E8",
};

const statusPath = path.join(projectRoot, "outputs", "b_status", "seat_runtime_status.json");
const statusData = JSON.parse(await fs.readFile(statusPath, "utf8").catch(() => '{"seats":{}}'));
const seats = statusData.seats || {};

const assets = {
  seatMap: path.join(projectRoot, "outputs", "c_assets", "seat_map.png"),
  gifPreview: path.join(projectRoot, "deliverables", "assets", "status_demo_preview.png"),
  resultSummary: path.join(projectRoot, "deliverables", "assets", "result_summary.png"),
  detectFrame: path.join(projectRoot, "outputs", "seat_status", "demo_frames", "frame_000616_seat_status.jpg"),
  codeDetect: path.join(projectRoot, "deliverables", "assets", "code_placeholder_detect.png"),
  codeStatus: path.join(projectRoot, "deliverables", "assets", "code_placeholder_status.png"),
  codeReservation: path.join(projectRoot, "deliverables", "assets", "code_placeholder_reservation.png"),
  codeApp: path.join(projectRoot, "deliverables", "assets", "code_placeholder_app.png"),
};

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

function addText(slide, text, { x, y, w, h, fontSize = 24, bold = false, color = C.ink, align = "left", valign = "top", fill = transparent() }) {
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
    addShape(slide, { x, y, w, h, fill: C.soft, stroke: C.line, strokeWidth: 2 });
    addText(slide, `需要补充图片\n${path.basename(imagePath)}`, { x, y: y + h / 2 - 40, w, h: 80, fontSize: 22, align: "center", valign: "middle", color: C.muted });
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

function header(slide, title, page) {
  background(slide);
  addText(slide, title, { x: 86, y: 38, w: 940, h: 60, fontSize: 32, bold: true });
  addText(slide, String(page).padStart(2, "0"), { x: 1110, y: 44, w: 80, h: 44, fontSize: 24, bold: true, color: C.green, align: "right" });
  addShape(slide, { x: 86, y: 112, w: 1108, h: 2, fill: C.line });
  addText(slide, "高校自习室座位监测与预约系统", { x: 86, y: 666, w: 560, h: 28, fontSize: 14, color: C.muted });
}

function card(slide, x, y, w, h, title, body, accent = C.green) {
  addShape(slide, { x, y, w, h, fill: C.card, stroke: C.line, strokeWidth: 1.4 });
  addShape(slide, { x, y, w: 7, h, fill: accent });
  addText(slide, title, { x: x + 18, y: y + 16, w: w - 30, h: 34, fontSize: 20, bold: true });
  addText(slide, body, { x: x + 18, y: y + 58, w: w - 32, h: h - 70, fontSize: 16, color: C.dark });
}

function arrow(slide, x1, y1, x2, y2) {
  addShape(slide, { x: x1, y: y1 - 2, w: x2 - x1 - 18, h: 4, fill: C.dark });
  addShape(slide, { x: x2 - 22, y: y2 - 12, w: 22, h: 24, fill: C.dark, geometry: "triangle" });
}

function bullets(slide, lines, x, y, w, gap = 64, fontSize = 22) {
  let top = y;
  for (const item of lines) {
    addShape(slide, { x, y: top + 13, w: 10, h: 10, fill: C.green });
    addText(slide, item, { x: x + 24, y: top, w, h: 52, fontSize });
    top += gap;
  }
}

function seatTable(slide, x0 = 120, y0 = 164) {
  const headers = ["座位", "最终状态", "可预约", "主要依据"];
  const widths = [126, 252, 142, 438];
  let x = x0;
  for (let i = 0; i < headers.length; i += 1) {
    addShape(slide, { x, y: y0, w: widths[i], h: 42, fill: C.grey, stroke: "#BFBFBF", strokeWidth: 1 });
    addText(slide, headers[i], { x, y: y0 + 2, w: widths[i], h: 38, fontSize: 17, bold: true, align: "center", valign: "middle" });
    x += widths[i];
  }
  let rowY = y0 + 42;
  for (const [seatId, seat] of Object.entries(seats)) {
    x = x0;
    const objects = seat.detected_objects || {};
    const evidence = seat.has_object && Object.keys(objects).length
      ? Object.entries(objects).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([name, count]) => `${name}(${count})`).join("，")
      : "当前无物品";
    const values = [seatId, seat.status_cn || seat.status || "", seat.can_reserve ? "是" : "否", evidence];
    for (let i = 0; i < values.length; i += 1) {
      addShape(slide, { x, y: rowY, w: widths[i], h: 40, fill: "#FFFFFF", stroke: "#BFBFBF", strokeWidth: 1 });
      addText(slide, values[i], {
        x,
        y: rowY + 2,
        w: widths[i],
        h: 36,
        fontSize: i === 3 ? 15 : 17,
        color: values[i] === "疑似物品占座" ? C.red : C.ink,
        align: "center",
        valign: "middle",
      });
      x += widths[i];
    }
    rowY += 40;
  }
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });
let page = 1;

{
  const slide = presentation.slides.add();
  background(slide);
  await addImage(slide, assets.seatMap, { x: 0, y: 0, w: W, h: H, fit: "cover", alt: "座位画面背景" });
  addShape(slide, { x: 0, y: 0, w: W, h: H, fill: "#FFFFFFCC" });
  addText(slide, "基于 YOLO26 的高校自习室座位监测与预约系统", { x: 126, y: 230, w: 1028, h: 116, fontSize: 42, bold: true, align: "center", valign: "middle" });
  addText(slide, "汇报人：【需手动补充：A / B / C 同学姓名】", { x: 322, y: 370, w: 636, h: 44, fontSize: 23, align: "center" });
  addText(slide, "计算机视觉课程项目设计", { x: 414, y: 452, w: 452, h: 40, fontSize: 21, color: C.muted, align: "center" });
}

{
  const slide = presentation.slides.add();
  header(slide, "汇报目录", page++);
  const items = [
    ["项目背景", "座位紧张、物品占座、人工巡查滞后"],
    ["总体设计", "A/B/C 模块、数据流、统一 JSON 接口"],
    ["模型算法", "YOLO26n、ROI 映射、状态规则判断"],
    ["成果展示", "座位图、动态图、状态表、代码占位"],
  ];
  items.forEach(([title, body], idx) => card(slide, 126 + (idx % 2) * 528, 172 + Math.floor(idx / 2) * 180, 460, 128, title, body, idx === 0 ? C.green : idx === 1 ? C.amber : idx === 2 ? C.red : C.dark));
}

{
  const slide = presentation.slides.add();
  header(slide, "项目背景与痛点", page++);
  await addImage(slide, assets.gifPreview, { x: 690, y: 156, w: 472, h: 266, fit: "contain", alt: "自习室演示画面" });
  card(slide, 104, 158, 508, 100, "座位资源紧张", "高峰期找座困难，空座信息不透明。", C.green);
  card(slide, 104, 288, 508, 100, "物品占座常见", "人离开后物品仍占用桌面，人工判断成本高。", C.red);
  card(slide, 104, 418, 508, 100, "管理缺少实时数据", "传统巡查无法持续记录座位状态。", C.amber);
  addText(slide, "项目目标：用视觉检测把座位状态转化为可展示、可预约、可管理的数据。", { x: 692, y: 450, w: 472, h: 78, fontSize: 22, bold: true, color: C.green });
}

{
  const slide = presentation.slides.add();
  header(slide, "系统总体架构", page++);
  const xs = [90, 352, 614, 876];
  const titles = ["视频输入", "A 模块检测", "B 模块判断", "C 模块展示"];
  const bodies = ["demo.mp4\nseats.json", "YOLO26n\n目标检测与 ROI", "统一 JSON\n座位状态输出", "Streamlit\n预约与统计"];
  xs.forEach((x, i) => {
    card(slide, x, 214, 210, 170, titles[i], bodies[i], [C.dark, C.green, C.amber, C.red][i]);
    if (i < xs.length - 1) arrow(slide, x + 220, 300, xs[i + 1] - 18, 300);
  });
  addText(slide, "核心思路：检测结果不直接展示，而是先转成座位级状态，再由页面统一读取。", { x: 156, y: 456, w: 968, h: 56, fontSize: 24, align: "center", bold: true });
}

{
  const slide = presentation.slides.add();
  header(slide, "数据流与关键文件", page++);
  const flow = [
    ["data/videos/demo.mp4", "演示视频"],
    ["data/seats.json", "座位 ROI 配置"],
    ["outputs/b_status/*.json", "B 模块状态接口"],
    ["app/app.py", "展示与预约页面"],
  ];
  flow.forEach(([file, desc], i) => {
    const x = 92 + i * 292;
    card(slide, x, 178, 244, 132, file, desc, i % 2 === 0 ? C.green : C.amber);
    if (i < flow.length - 1) arrow(slide, x + 252, 244, x + 286, 244);
  });
  addShape(slide, { x: 130, y: 390, w: 1020, h: 128, fill: C.soft, stroke: C.line, strokeWidth: 1.5 });
  addText(slide, "统一 JSON 字段示例：status_cn / can_reserve / has_person / has_object / away_seconds", { x: 160, y: 420, w: 960, h: 42, fontSize: 23, bold: true, align: "center" });
  addText(slide, "这样 C 模块不需要关心模型内部细节，只需要读取标准化状态数据即可完成展示和预约。", { x: 188, y: 474, w: 904, h: 42, fontSize: 20, align: "center" });
}

{
  const slide = presentation.slides.add();
  header(slide, "YOLO26n 目标检测", page++);
  await addImage(slide, assets.detectFrame, { x: 92, y: 150, w: 560, h: 315, fit: "contain", alt: "检测帧" });
  card(slide, 710, 154, 410, 96, "模型文件", "models/yolo26n.pt", C.green);
  card(slide, 710, 278, 410, 96, "检测目标", "人、书本、瓶子、水杯、电脑等", C.amber);
  card(slide, 710, 402, 410, 96, "输出信息", "类别、置信度、检测框坐标", C.red);
  addText(slide, "YOLO26n 负责把视频帧中的人和物品找出来，为后续座位状态判断提供依据。", { x: 126, y: 502, w: 1028, h: 50, fontSize: 22, align: "center" });
}

{
  const slide = presentation.slides.add();
  header(slide, "ROI 映射与状态规则", page++);
  await addImage(slide, assets.seatMap, { x: 74, y: 146, w: 626, h: 352, fit: "contain", alt: "ROI 座位图" });
  card(slide, 748, 150, 388, 86, "空座", "无人、无明显物品，可以预约。", C.green);
  card(slide, 748, 260, 388, 86, "有人使用", "检测到人员目标，不允许预约。", C.dark);
  card(slide, 748, 370, 388, 86, "疑似物品占座", "无人但持续检测到书本、瓶子等物品。", C.red);
  addText(slide, "固定机位下，ROI 标定让检测框能够对应到 A01、A02、A03 等具体座位。", { x: 96, y: 524, w: 1048, h: 42, fontSize: 22, align: "center" });
}

{
  const slide = presentation.slides.add();
  header(slide, "展示端与预约逻辑", page++);
  await addImage(slide, assets.gifPreview, { x: 720, y: 150, w: 420, h: 236, fit: "contain", alt: "动态演示" });
  bullets(slide, [
    "Streamlit 页面读取 B 模块统一 JSON。",
    "页面展示座位图、动态图、状态统计和预约按钮。",
    "空座可以预约；预约后可取消；超过时间可自动释放。",
    "演示素材用于保证答辩现场稳定展示。"
  ], 112, 158, 520, 74, 22);
  addText(slide, "C 模块重点：把算法输出变成老师看得懂、能操作的演示页面。", { x: 694, y: 430, w: 472, h: 72, fontSize: 23, bold: true, color: C.green });
}

{
  const slide = presentation.slides.add();
  header(slide, "关键代码截图占位（一）", page++);
  await addImage(slide, assets.codeDetect, { x: 70, y: 150, w: 552, h: 324, fit: "contain", alt: "目标检测代码占位" });
  await addImage(slide, assets.codeStatus, { x: 658, y: 150, w: 552, h: 324, fit: "contain", alt: "状态判断代码占位" });
  addText(slide, "提交前建议替换为真实代码截图：src/detect.py 与 src/seat_status.py。", { x: 110, y: 514, w: 1060, h: 50, fontSize: 22, align: "center", bold: true });
}

{
  const slide = presentation.slides.add();
  header(slide, "关键代码截图占位（二）", page++);
  await addImage(slide, assets.codeReservation, { x: 70, y: 150, w: 552, h: 324, fit: "contain", alt: "预约逻辑代码占位" });
  await addImage(slide, assets.codeApp, { x: 658, y: 150, w: 552, h: 324, fit: "contain", alt: "页面代码占位" });
  addText(slide, "提交前建议替换为真实代码截图：src/reservation.py 与 app/app.py。", { x: 110, y: 514, w: 1060, h: 50, fontSize: 22, align: "center", bold: true });
}

{
  const slide = presentation.slides.add();
  header(slide, "成果展示：页面效果", page++);
  await addImage(slide, assets.seatMap, { x: 70, y: 150, w: 552, h: 310, fit: "contain", alt: "座位平面图" });
  await addImage(slide, assets.gifPreview, { x: 658, y: 150, w: 552, h: 310, fit: "contain", alt: "动态演示图" });
  addText(slide, "左侧展示当前座位状态，右侧展示动态演示画面。A02 被识别为疑似物品占座。", { x: 116, y: 500, w: 1048, h: 50, fontSize: 22, align: "center" });
}

{
  const slide = presentation.slides.add();
  header(slide, "成果展示：状态结果", page++);
  seatTable(slide, 126, 158);
  card(slide, 170, 520, 940, 70, "当前实验结论", "A02 为疑似物品占座，其余座位为空座且可预约，说明检测、判断、展示和预约链路已经打通。", C.green);
}

{
  const slide = presentation.slides.add();
  header(slide, "总结与答辩讲法", page++);
  card(slide, 96, 154, 330, 130, "项目完成内容", "视频检测、ROI 映射、状态判断、预约展示、文档整理。", C.green);
  card(slide, 474, 154, 330, 130, "项目亮点", "模块划分清楚，结果可解释，答辩页面可直接演示。", C.amber);
  card(slide, 852, 154, 330, 130, "后续改进", "增加真实视频、优化占座阈值、接入数据库和管理员审核。", C.red);
  addText(slide, "讲述顺序建议：先讲痛点，再讲 A/B/C 模块，接着讲 YOLO26n 和 ROI，最后展示页面和结果表。", { x: 116, y: 380, w: 1048, h: 80, fontSize: 25, bold: true, align: "center" });
  addText(slide, "手动补充：姓名、学号、班级、完成时间，以及真实代码截图。", { x: 214, y: 494, w: 852, h: 54, fontSize: 23, align: "center" });
}

await fs.mkdir(path.dirname(outputPath), { recursive: true });
const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(outputPath);

console.log(outputPath);
