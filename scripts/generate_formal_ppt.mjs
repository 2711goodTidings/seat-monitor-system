import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const artifactPath = "C:/Users/34484/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { Presentation, PresentationFile } = await import(pathToFileURL(artifactPath).href);

const outputPath = path.join(projectRoot, "deliverables", "基于YOLO26的高校自习室座位监测与预约系统_答辩展示_宋体长版仿格式版.pptx");
const FONT = "宋体";
const W = 1280;
const H = 720;
const T = {
  title: "基于 YOLO26 的高校自习室座位监测与预约系统",
  members: "汇报人：【需手动补充：A / B / C 同学姓名】",
};

const statusPath = path.join(projectRoot, "outputs", "b_status", "seat_runtime_status.json");
const statusData = JSON.parse(await fs.readFile(statusPath, "utf8").catch(() => '{"seats":{},"model":"【需手动补充】"}'));
const seats = statusData.seats || {};

function transparent() {
  return "#00000000";
}

function line(fill = transparent(), width = 0, style = "solid") {
  return { style, fill, width };
}

function addShape(slide, { x, y, w, h, fill = transparent(), stroke = transparent(), strokeWidth = 0, geometry = "rect" }) {
  return slide.shapes.add({
    geometry,
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: line(stroke, strokeWidth),
  });
}

function addText(
  slide,
  text,
  { x, y, w, h, fontSize = 26, bold = false, color = "#111111", align = "left", valign = "top", fill = transparent() },
) {
  const shape = addShape(slide, { x, y, w, h, fill });
  shape.text = text;
  shape.text.fontSize = fontSize;
  shape.text.typeface = FONT;
  shape.text.color = color;
  shape.text.bold = bold;
  shape.text.alignment = align;
  shape.text.verticalAlignment = valign;
  shape.text.insets = { left: 10, right: 10, top: 6, bottom: 6 };
  return shape;
}

async function addImage(slide, imagePath, { x, y, w, h, fit = "contain", alt = "" }) {
  const bytes = await fs.readFile(imagePath).catch(() => undefined);
  if (!bytes) {
    addText(slide, `【需手动补充图片：${path.basename(imagePath)}】`, { x, y, w, h, fontSize: 22, align: "center", valign: "middle" });
    return;
  }
  const image = slide.images.add({
    blob: bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    fit,
    alt,
  });
  image.position = { left: x, top: y, width: w, height: h };
}

function addWhiteBackground(slide) {
  addShape(slide, { x: 0, y: 0, w: W, h: H, fill: "#FFFFFF" });
}

function addLogo(slide) {
  addText(slide, "LOGO", { x: 38, y: 32, w: 130, h: 58, fontSize: 30, bold: true, color: "#222222", align: "center" });
}

function addFooter(slide, label = "高校自习室座位监测与预约系统") {
  addShape(slide, { x: 58, y: 654, w: 1164, h: 1.5, fill: "#D9D9D9" });
  addText(slide, label, { x: 72, y: 666, w: 520, h: 30, fontSize: 16, color: "#555555" });
}

function sectionSlide(title) {
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addText(slide, title, { x: 250, y: 300, w: 780, h: 95, fontSize: 54, bold: true, align: "center", valign: "middle" });
  addShape(slide, { x: 420, y: 405, w: 440, h: 3, fill: "#333333" });
  return slide;
}

function contentSlide(title, paragraphs, { footer = "高校自习室座位监测与预约系统" } = {}) {
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addLogo(slide);
  if (title) {
    addText(slide, title, { x: 190, y: 42, w: 940, h: 62, fontSize: 34, bold: true, align: "center" });
  }
  addShape(slide, { x: 86, y: 122, w: 1108, h: 1.5, fill: "#D9D9D9" });
  let y = 152;
  for (const paragraph of paragraphs) {
    addText(slide, paragraph, { x: 118, y, w: 1040, h: 82, fontSize: 24, color: "#111111" });
    y += 102;
  }
  addFooter(slide, footer);
  return slide;
}

function compactContentSlide(title, paragraphs) {
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addLogo(slide);
  addText(slide, title, { x: 190, y: 42, w: 940, h: 62, fontSize: 34, bold: true, align: "center" });
  addShape(slide, { x: 86, y: 122, w: 1108, h: 1.5, fill: "#D9D9D9" });
  let y = 154;
  for (const paragraph of paragraphs) {
    addText(slide, paragraph, { x: 116, y, w: 1048, h: 72, fontSize: 22, color: "#111111" });
    y += 82;
  }
  addFooter(slide);
  return slide;
}

function buildSeatTable(slide, startY = 180) {
  const headers = ["座位", "最终状态", "可预约", "主要依据"];
  const widths = [130, 260, 150, 420];
  let x = 160;
  for (let i = 0; i < headers.length; i += 1) {
    addShape(slide, { x, y: startY, w: widths[i], h: 34, fill: "#E8E8E8", stroke: "#BFBFBF", strokeWidth: 1 });
    addText(slide, headers[i], { x, y: startY + 1, w: widths[i], h: 32, fontSize: 17, bold: true, align: "center", valign: "middle" });
    x += widths[i];
  }
  let rowY = startY + 34;
  for (const [seatId, seat] of Object.entries(seats)) {
    x = 160;
    const objects = seat.detected_objects || {};
    const evidence = Object.keys(objects).length
      ? Object.entries(objects)
          .sort((a, b) => b[1] - a[1])
          .slice(0, 3)
          .map(([name, count]) => `${name}(${count})`)
          .join("，")
      : "当前无物品";
    const values = [seatId, seat.status_cn || seat.status || "", seat.can_reserve ? "是" : "否", evidence];
    for (let i = 0; i < values.length; i += 1) {
      addShape(slide, { x, y: rowY, w: widths[i], h: 30, fill: "#FFFFFF", stroke: "#BFBFBF", strokeWidth: 1 });
      addText(slide, values[i], {
        x,
        y: rowY + 1,
        w: widths[i],
        h: 28,
        fontSize: i === 3 ? 14 : 16,
        color: values[i] === "疑似物品占座" ? "#C00000" : "#111111",
        align: "center",
        valign: "middle",
      });
      x += widths[i];
    }
    rowY += 30;
  }
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });

{
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addText(slide, T.members, { x: 342, y: 186, w: 596, h: 54, fontSize: 28, align: "center" });
  addText(slide, T.title, { x: 128, y: 300, w: 1024, h: 126, fontSize: 44, bold: true, align: "center", valign: "middle" });
}

sectionSlide("目录");

contentSlide("汇报内容", [
  "一、项目背景与研究意义：说明为什么要做自习室座位监测与预约系统。",
  "二、系统总体设计：介绍系统功能、模块划分、数据流和技术路线。",
  "三、模型与算法实现：说明 YOLO26n 检测、ROI 映射和状态判断规则。",
  "四、成果展示与总结：展示运行页面、识别结果、项目分工和后续改进方向。"
]);

sectionSlide("项目背景");

contentSlide("现实问题", [
  "高校自习室在考试周、晚自习和图书馆高峰时段经常出现座位紧张问题，学生寻找空座需要花费较多时间。",
  "部分座位存在“人离开但物品还在”的情况，人工巡查难以及时发现，也很难形成可追踪的数据记录。",
  "如果能够自动识别座位状态，并把结果展示在预约页面上，就可以提升座位资源利用效率。"
]);

contentSlide("研究意义", [
  "从管理角度看，系统可以辅助管理员了解座位使用情况，减少单纯依靠人工巡查带来的滞后性。",
  "从学生角度看，系统可以让学生提前了解哪些座位可预约，减少反复寻找座位的时间成本。",
  "从课程实践角度看，本项目把目标检测、规则判断和可视化交互串成完整流程，能体现计算机视觉在实际场景中的应用价值。"
]);

contentSlide("项目目标", [
  "目标一：能够读取自习室固定机位视频，并识别画面中的人员和常见学习物品。",
  "目标二：能够将检测结果映射到具体座位，输出空座、有人、疑似物品占座等状态。",
  "目标三：能够通过网页展示座位状态，并支持预约、取消预约和超时释放等基本操作。"
]);

contentSlide("需求分析", [
  "功能需求：座位状态展示、可预约判断、预约记录保存、预约取消、超时自动释放、演示素材播放。",
  "数据需求：视频输入、座位 ROI 配置、检测结果 JSON、座位状态 JSON、预约记录 JSON。",
  "展示需求：页面需要适合答辩现场快速说明，让老师能直观看到识别结果和预约逻辑。"
]);

sectionSlide("总体设计");

contentSlide("系统模块划分", [
  "A 模块：负责视频处理、模型调用、座位 ROI 配置和基础检测结果输出。",
  "B 模块：负责根据检测结果判断座位状态，并形成统一 JSON 数据接口。",
  "C 模块：负责展示页面、预约交互、统计图表、演示素材和课程文档整理。"
]);

contentSlide("系统数据流", [
  "第一步：输入演示视频 data/videos/demo.mp4，并读取座位区域配置 data/seats.json。",
  "第二步：模型对视频帧进行目标检测，生成包含类别、置信度和检测框的结果文件。",
  "第三步：状态判断模块把检测对象映射到具体座位，输出 seat_runtime_status.json。",
  "第四步：Streamlit 页面读取 JSON，展示座位图、动态效果、预约状态和统计信息。"
]);

contentSlide("技术路线", [
  "视觉检测：使用 YOLO26n 完成人、书本、瓶子、水杯、电脑等对象的检测。",
  "区域映射：通过 ROI 把检测框与 A01 至 A05 的座位区域建立对应关系。",
  "状态判断：结合是否有人、是否有物品、持续时间和预约状态，得到最终座位状态。",
  "前端展示：使用 Streamlit 快速搭建适合答辩演示的交互界面。"
]);

contentSlide("项目分工", [
  "A 同学：主要负责视频检测流程、模型文件接入、检测脚本和座位区域配置。",
  "B 同学：主要负责座位状态判断、统一 JSON 输出和模块间数据交接。",
  "C 同学：主要负责展示端、预约模块、演示资源、答辩页面优化和文档 PPT 整理。",
  "说明：姓名、学号、班级等个人信息需要最后由小组手动补充。"
]);

sectionSlide("所用模型介绍");

contentSlide("", [
  "YOLO26n 是本项目演示所使用的目标检测模型，模型文件为 models/yolo26n.pt。YOLO 系列模型属于单阶段目标检测方法，能够在一张图像中同时预测目标类别和目标位置。",
  "在本项目中，模型主要检测人、书本、水杯、瓶子、电脑等与座位状态有关的目标。检测结果会进一步与座位 ROI 区域进行匹配，从而判断每个座位当前是否有人或是否存在遗留物品。",
  "选择 YOLO26n 的原因是模型体积较小、推理速度较快，适合课程项目中的实时演示和前端展示。"
]);

contentSlide("YOLO 检测思路", [
  "YOLO 的核心思想是把目标定位和类别识别放在同一次前向推理中完成，因此适合处理连续视频帧。",
  "模型输出的每个检测框包含类别、置信度和坐标信息，后续程序可以根据这些信息判断目标是否落在某个座位区域内。",
  "相比只做图片分类，目标检测更适合本项目，因为我们不仅要知道画面里有什么，还要知道目标位于哪个座位。"
]);

contentSlide("检测类别选择", [
  "人员类别用于判断座位是否正在被使用，这是座位状态判断中最直接的依据。",
  "书本、瓶子、水杯、电脑等物品类别用于辅助判断是否存在遗留物品或疑似占座情况。",
  "实际部署时可以根据学校管理规则继续扩展类别，例如书包、外套、纸张等更贴近自习室场景的目标。"
]);

contentSlide("", [
  "本系统并不只依赖单帧检测结果，而是将目标检测、座位区域映射和状态规则结合起来。程序先根据座位编号配置 ROI 区域，再把检测到的目标归属到 A01、A02、A03 等具体座位。",
  "当某个座位检测到人时，可判断为有人使用；当没有检测到人但持续检测到书本、瓶子等物品时，可判断为疑似物品占座；当无人员、无物品时，座位可进入可预约状态。",
  "这种方法结构清晰，便于解释，也方便后续根据真实管理规则调整占座阈值和预约释放时间。"
]);

contentSlide("座位 ROI 标定", [
  "ROI 是 Region of Interest 的缩写，表示画面中需要重点关注的区域。本项目中每个 ROI 对应一个具体座位。",
  "座位 ROI 通过 data/seats.json 保存，包含座位编号和区域坐标。程序读取配置后，就能把检测到的目标映射到 A01、A02 等座位。",
  "这种方式实现简单、解释性强，适合固定机位的教室或图书馆场景。"
]);

contentSlide("状态判断规则", [
  "空座：座位区域内没有检测到人，也没有检测到明显遗留物品，系统允许预约。",
  "有人使用：座位区域内检测到人员目标，说明座位正在被使用，一般不允许预约。",
  "疑似物品占座：座位区域内没有检测到人，但持续检测到书本、瓶子等物品，需要管理员或规则进一步处理。"
]);

sectionSlide("程序实现");

contentSlide("", [
  "数据采集和预处理：项目使用固定视角拍摄的自习室演示视频作为输入。首先对视频画面中的座位进行 ROI 标定，并将座位编号与区域坐标写入 data/seats.json。",
  "预处理阶段主要完成视频读取、抽帧、尺寸统一和座位区域配置检查，为后续目标检测和状态映射提供稳定输入。",
  "为了适合答辩展示，系统还生成了座位平面图、动态演示图和状态汇总文件。"
]);

contentSlide("关键文件说明", [
  "data/videos/demo.mp4：项目使用的演示视频，是检测和展示的主要输入。",
  "data/seats.json：保存座位 ROI 坐标，是把检测框映射到具体座位的关键配置。",
  "outputs/b_status/seat_runtime_status.json：B 模块输出的统一状态数据，是 C 模块展示页面读取的主要数据源。",
  "outputs/c_assets/status_demo.gif：用于答辩页面展示的动态演示素材。"
]);

contentSlide("", [
  "目标检测与座位映射：src/detect.py 负责调用 YOLO26n 模型处理视频帧，输出每一帧中的目标类别、置信度和检测框坐标。",
  "src/seat_status.py 根据检测框与 ROI 的对应关系，将人和物品映射到具体座位，并统计每个座位在连续帧中的检测情况。",
  "该步骤把普通的视频检测结果转化为座位级别的数据，为后续预约和展示提供统一依据。"
]);

contentSlide("统一 JSON 接口", [
  "B 模块输出的 JSON 中包含每个座位的 status、status_cn、can_reserve、has_person、has_object、away_seconds 等字段。",
  "C 模块不直接关心检测模型细节，只需要读取统一 JSON，就可以完成页面展示和预约判断。",
  "这种接口设计降低了模块耦合度，也方便小组成员并行开发和最后整合。"
]);

contentSlide("", [
  "状态判断与预约逻辑：B 模块输出统一 JSON，C 模块通过 src/read_b_input.py 读取该 JSON，并在 app/app.py 中展示座位状态。",
  "src/reservation.py 负责预约数据保存、取消预约和超时释放。若座位为空且未被预约，用户可以预约；若预约超过设定时间未使用，系统会自动释放。",
  "前端页面使用 Streamlit 实现，能够展示座位图、动态图、状态统计和预约操作，适合课堂答辩现场演示。"
]);

contentSlide("预约模块实现", [
  "预约信息使用 JSON 文件保存，便于课程项目演示和本地运行，不需要额外配置数据库。",
  "用户选择可预约座位后，系统会记录预约人、座位编号和预约时间，并在页面中更新座位状态。",
  "若预约记录超过设定时间仍未使用，系统会自动释放该座位，避免预约状态长期占用。"
]);

contentSlide("展示页面设计", [
  "页面顶部展示项目名称和核心状态，让老师一打开页面就能看懂系统正在做什么。",
  "中间区域展示座位平面图和动态演示图，用来说明系统如何从视频画面得到座位状态。",
  "底部区域展示预约操作和统计信息，用来说明系统不仅能识别状态，还能支持简单管理流程。"
]);

contentSlide("", [
  "模型评估和优化：当前项目以课程设计演示为主，重点验证“视频输入、目标检测、状态判断、预约展示”的完整流程是否连贯。",
  "从当前 demo 结果看，系统能够识别出 A02 的疑似物品占座状态，并将 A01、A03、A04、A05 判断为空座且可预约。",
  "后续可通过增加真实视频样本、优化光照和遮挡场景、调整占座时间阈值、引入多摄像头融合等方式提升系统稳定性。"
]);

contentSlide("调试与页面优化", [
  "整合过程中修复了预约函数导入问题，补齐了 load_reservations、save 等接口，保证页面能够正常启动。",
  "针对视频兼容问题，页面增加了动态图演示素材，使答辩时即使视频播放受浏览器限制，也能稳定展示动态效果。",
  "针对隐私问题，动态图中对人脸区域进行了马赛克处理，减少真实场景展示时的隐私风险。"
]);

sectionSlide("成果展示");

{
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addLogo(slide);
  addText(slide, "座位平面图展示", { x: 190, y: 42, w: 940, h: 62, fontSize: 34, bold: true, align: "center" });
  addShape(slide, { x: 86, y: 122, w: 1108, h: 1.5, fill: "#D9D9D9" });
  await addImage(slide, path.join(projectRoot, "outputs", "c_assets", "seat_map.png"), { x: 166, y: 146, w: 948, h: 533, fit: "contain", alt: "座位平面图" });
  addFooter(slide);
}

{
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addLogo(slide);
  addText(slide, "动态演示画面", { x: 190, y: 42, w: 940, h: 62, fontSize: 34, bold: true, align: "center" });
  addShape(slide, { x: 86, y: 122, w: 1108, h: 1.5, fill: "#D9D9D9" });
  await addImage(slide, path.join(projectRoot, "deliverables", "assets", "status_demo_preview.png"), { x: 160, y: 150, w: 960, h: 540, fit: "contain", alt: "动态图首帧" });
  addFooter(slide);
}

{
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addLogo(slide);
  addText(slide, "座位状态结果表", { x: 190, y: 42, w: 940, h: 62, fontSize: 34, bold: true, align: "center" });
  addShape(slide, { x: 86, y: 122, w: 1108, h: 1.5, fill: "#D9D9D9" });
  addText(slide, "当前 demo 中，A02 被判断为疑似物品占座，其余座位为空座并可预约。", {
    x: 120,
    y: 146,
    w: 1040,
    h: 44,
    fontSize: 22,
    align: "center",
  });
  buildSeatTable(slide, 210);
  addFooter(slide);
}

contentSlide("演示流程", [
  "第一步：打开 Streamlit 页面，先展示系统标题、当前座位平面图和动态演示图。",
  "第二步：向老师说明 A02 因检测到遗留物品，被系统判断为疑似物品占座。",
  "第三步：选择一个可预约座位进行预约，再演示取消预约或等待超时释放。",
  "第四步：结合 JSON 输出说明 A、B、C 三个模块之间的数据传递关系。"
]);

contentSlide("当前实验结论", [
  "系统能够完成从视频输入到座位状态输出的完整链路，说明整体设计是可运行的。",
  "系统能够把视觉检测结果转化为可预约判断，说明检测模块和业务规则之间已经打通。",
  "系统能够通过网页展示结果并完成预约交互，说明 C 模块具备答辩演示所需的基本功能。"
]);

sectionSlide("项目总结");

contentSlide("项目亮点", [
  "完整性：覆盖视频检测、状态判断、预约管理、页面展示和课程文档整理。",
  "可解释性：每个座位状态都能追溯到检测结果、ROI 区域和规则判断。",
  "展示性：页面和 PPT 都围绕答辩场景进行了整理，老师能够直接看到系统效果。"
]);

contentSlide("不足之处", [
  "当前 demo 主要基于固定机位和少量座位，真实部署时需要更多视频样本验证。",
  "ROI 标定依赖固定视角，如果摄像头位置变化，需要重新标定座位区域。",
  "物品占座判断仍然依赖规则阈值，后续可以结合更多数据优化判断准确率。"
]);

contentSlide("后续改进方向", [
  "数据层面：采集更多自习室场景视频，覆盖不同光照、遮挡和座位布局。",
  "模型层面：补充自习室常见物品类别，并针对误检、漏检情况继续优化。",
  "系统层面：接入数据库、管理员审核、消息提醒和多摄像头融合，提高系统实用性。"
]);

contentSlide("手动补充内容", [
  "封面中的汇报人姓名、学号、专业年级、完成时间需要由小组最后确认。",
  "如果老师要求量化实验，可以补充测试视频时长、测试帧数、误检案例和准确率统计。",
  "如果答辩现场需要展示真实运行过程，需要提前启动 Streamlit 服务并确认浏览器可以访问页面。"
]);

{
  const slide = presentation.slides.add();
  addWhiteBackground(slide);
  addText(slide, "谢谢老师观看", {
    x: 250,
    y: 270,
    w: 780,
    h: 90,
    fontSize: 52,
    bold: true,
    align: "center",
    valign: "middle",
  });
  addText(slide, "欢迎批评指正", {
    x: 360,
    y: 382,
    w: 560,
    h: 70,
    fontSize: 30,
    align: "center",
  });
}

await fs.mkdir(path.dirname(outputPath), { recursive: true });
const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(outputPath);

console.log(outputPath);
