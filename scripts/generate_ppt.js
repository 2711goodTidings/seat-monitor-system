const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const projectRoot = path.resolve(__dirname, "..");
const deliverableDir = path.join(projectRoot, "deliverables");
const assetDir = path.join(deliverableDir, "assets");
const outputPath = path.join(
  deliverableDir,
  "基于YOLO26的高校自习室座位监测与预约系统_答辩展示.pptx"
);

const title = "基于 YOLO26 的高校自习室座位监测与预约系统";
const statusPath = path.join(projectRoot, "outputs", "b_status", "seat_runtime_status.json");
const statusData = fs.existsSync(statusPath) ? JSON.parse(fs.readFileSync(statusPath, "utf8")) : { seats: {}, rules: {} };
const seats = statusData.seats || {};

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "seat-monitor-system";
pptx.subject = "课程项目答辩展示";
pptx.title = title;
pptx.company = "课程项目小组";
pptx.lang = "zh-CN";
pptx.theme = {
  headFontFace: "Microsoft YaHei",
  bodyFontFace: "Microsoft YaHei",
  lang: "zh-CN",
};
pptx.defineLayout({ name: "CUSTOM_WIDE", width: 13.333, height: 7.5 });
pptx.layout = "CUSTOM_WIDE";
pptx.margin = 0;

const C = {
  ink: "172033",
  text: "263344",
  muted: "667085",
  bg: "F7F8FA",
  paper: "FFFFFF",
  green: "1C855B",
  blue: "3157D5",
  amber: "B7791F",
  red: "C94A45",
  violet: "6D5BD0",
  line: "D7DEE8",
  cream: "FFF8EC",
};

function addBg(slide, inverse = false) {
  slide.background = { color: inverse ? C.ink : C.bg };
  if (!inverse) {
    slide.addShape(pptx.ShapeType.rect, {
      x: 0,
      y: 0,
      w: 13.333,
      h: 0.12,
      fill: { color: C.green },
      line: { color: C.green },
    });
    slide.addShape(pptx.ShapeType.rect, {
      x: 0,
      y: 0.12,
      w: 13.333,
      h: 0.04,
      fill: { color: C.red },
      line: { color: C.red },
    });
  }
}

function titleSlide() {
  const slide = pptx.addSlide();
  addBg(slide, true);
  slide.addShape(pptx.ShapeType.rect, {
    x: 0.55,
    y: 0.5,
    w: 12.22,
    h: 6.5,
    fill: { color: C.ink, transparency: 100 },
    line: { color: "405069", transparency: 30, width: 1.2 },
  });
  slide.addText("2026 课程项目答辩", {
    x: 0.78,
    y: 0.72,
    w: 3.2,
    h: 0.3,
    fontFace: "Microsoft YaHei",
    fontSize: 13,
    bold: true,
    color: "9FE0C1",
    charSpace: 1,
    margin: 0,
  });
  slide.addText(title, {
    x: 0.78,
    y: 1.62,
    w: 11.6,
    h: 1.55,
    fontFace: "Microsoft YaHei",
    fontSize: 31,
    bold: true,
    color: "FFFFFF",
    breakLine: false,
    fit: "shrink",
    margin: 0,
  });
  slide.addText("从视觉检测到状态判断，再到座位预约与答辩演示界面", {
    x: 0.82,
    y: 3.38,
    w: 9.4,
    h: 0.38,
    fontFace: "Microsoft YaHei",
    fontSize: 18,
    color: "DDE5EF",
    margin: 0,
  });
  slide.addText("汇报人：【需手动补充：A/B/C 成员姓名】\n日期：【需手动补充：答辩日期】", {
    x: 0.82,
    y: 5.72,
    w: 6.2,
    h: 0.62,
    fontFace: "Microsoft YaHei",
    fontSize: 14,
    color: "E9EEF5",
    breakLine: false,
    margin: 0.04,
  });
  addBadge(slide, 9.28, 5.64, "YOLO26n", C.green);
  addBadge(slide, 10.55, 5.64, "ROI", C.amber);
  addBadge(slide, 11.72, 5.64, "Streamlit", C.red);
}

function addBadge(slide, x, y, text, color) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w: 0.95,
    h: 0.34,
    rectRadius: 0.08,
    fill: { color },
    line: { color },
  });
  slide.addText(text, {
    x,
    y: y + 0.065,
    w: 0.95,
    h: 0.15,
    fontFace: "Microsoft YaHei",
    fontSize: 9,
    bold: true,
    color: "FFFFFF",
    align: "center",
    margin: 0,
  });
}

function addHeader(slide, page, heading, note) {
  addBg(slide);
  slide.addText(String(page).padStart(2, "0"), {
    x: 0.58,
    y: 0.46,
    w: 0.68,
    h: 0.36,
    fontFace: "Microsoft YaHei",
    fontSize: 14,
    bold: true,
    color: C.red,
    margin: 0,
  });
  slide.addText(heading, {
    x: 1.32,
    y: 0.36,
    w: 7.2,
    h: 0.5,
    fontFace: "Microsoft YaHei",
    fontSize: 24,
    bold: true,
    color: C.ink,
    margin: 0,
  });
  if (note) {
    slide.addText(note, {
      x: 8.2,
      y: 0.48,
      w: 4.45,
      h: 0.3,
      fontFace: "Microsoft YaHei",
      fontSize: 10.5,
      color: C.muted,
      align: "right",
      margin: 0,
    });
  }
  slide.addShape(pptx.ShapeType.line, {
    x: 0.58,
    y: 1.02,
    w: 12.15,
    h: 0,
    line: { color: C.line, width: 1 },
  });
}

function addFooter(slide) {
  slide.addText("高校自习室座位状态实时监测与智能预约系统", {
    x: 0.58,
    y: 7.08,
    w: 5.5,
    h: 0.2,
    fontFace: "Microsoft YaHei",
    fontSize: 8.5,
    color: "8B98AA",
    margin: 0,
  });
}

function addCard(slide, x, y, w, h, titleText, bodyLines, color = C.green) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w,
    h,
    rectRadius: 0.05,
    fill: { color: C.paper },
    line: { color: C.line, width: 1 },
    shadow: { type: "outer", color: "AAB3C2", opacity: 0.14, blur: 1, angle: 45, distance: 1 },
  });
  slide.addShape(pptx.ShapeType.rect, {
    x,
    y,
    w: 0.08,
    h,
    fill: { color },
    line: { color },
  });
  slide.addText(titleText, {
    x: x + 0.22,
    y: y + 0.16,
    w: w - 0.35,
    h: 0.25,
    fontFace: "Microsoft YaHei",
    fontSize: 14,
    bold: true,
    color: C.ink,
    margin: 0,
  });
  slide.addText(bodyLines.map((t) => `• ${t}`).join("\n"), {
    x: x + 0.22,
    y: y + 0.55,
    w: w - 0.35,
    h: h - 0.68,
    fontFace: "Microsoft YaHei",
    fontSize: 10.6,
    color: C.text,
    breakLine: false,
    fit: "shrink",
    valign: "mid",
    margin: 0.02,
    paraSpaceAfterPt: 5,
  });
}

function addImage(slide, imgPath, x, y, w, h) {
  if (!fs.existsSync(imgPath)) return false;
  slide.addImage({ path: imgPath, x, y, w, h, sizingCrop: false });
  return true;
}

function directorySlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 1, "目录", "答辩展示结构");
  const items = [
    ["01", "项目介绍", "场景痛点、项目目标和整体价值"],
    ["02", "实验模型", "YOLO26n、座位 ROI、状态机与预约模块"],
    ["03", "实验方案", "A/B/C 分工、接口文件和运行流程"],
    ["04", "实验结果", "当前 demo 识别结果、界面展示和演示流程"],
  ];
  items.forEach((item, idx) => {
    const y = 1.55 + idx * 1.22;
    slide.addShape(pptx.ShapeType.roundRect, {
      x: 1.05,
      y,
      w: 11.2,
      h: 0.84,
      rectRadius: 0.04,
      fill: { color: idx % 2 === 0 ? "FFFFFF" : "F3F6FA" },
      line: { color: C.line, width: 1 },
    });
    slide.addText(item[0], {
      x: 1.32,
      y: y + 0.22,
      w: 0.7,
      h: 0.26,
      fontFace: "Microsoft YaHei",
      fontSize: 14,
      bold: true,
      color: [C.green, C.blue, C.amber, C.red][idx],
      margin: 0,
    });
    slide.addText(item[1], {
      x: 2.25,
      y: y + 0.18,
      w: 2.3,
      h: 0.3,
      fontFace: "Microsoft YaHei",
      fontSize: 16,
      bold: true,
      color: C.ink,
      margin: 0,
    });
    slide.addText(item[2], {
      x: 4.82,
      y: y + 0.22,
      w: 6.2,
      h: 0.28,
      fontFace: "Microsoft YaHei",
      fontSize: 12,
      color: C.muted,
      margin: 0,
    });
  });
  addFooter(slide);
}

function projectIntroSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 2, "项目介绍", "从“找座难”和“物品占座”出发");
  addCard(slide, 0.72, 1.42, 3.7, 4.75, "现实问题", [
    "自习室高峰期座位紧张",
    "人工巡查效率低，状态更新滞后",
    "无法区分真正空座和物品占座",
    "学生缺少可视化预约入口",
  ], C.red);
  addCard(slide, 4.82, 1.42, 3.7, 4.75, "项目目标", [
    "基于视频识别座位状态",
    "输出空座、有人、临时离开、疑似占座",
    "提供座位预约、取消和超时释放",
    "形成可答辩演示的完整系统闭环",
  ], C.green);
  addCard(slide, 8.92, 1.42, 3.7, 4.75, "当前 Demo", [
    "固定机位监测 A01-A05",
    "A02 最终判定为疑似物品占座",
    "A01/A03/A04/A05 可预约",
    "演示界面支持状态图、动图和统计",
  ], C.blue);
  addFooter(slide);
}

function architectureSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 3, "系统总体流程", "A/B/C 模块解耦");
  addImage(slide, path.join(assetDir, "system_architecture.png"), 0.58, 1.23, 12.2, 5.72);
  addFooter(slide);
}

function modelSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 4, "实验模型与核心规则", "视觉检测 + ROI + 状态机");
  addCard(slide, 0.72, 1.28, 3.9, 2.15, "YOLO26n 目标检测", [
    "检测 person、book、bottle、cup、laptop 等类别",
    "生成检测框、类别、置信度和逐帧日志",
    "当前演示版本使用 yolo26n.pt 轻量权重",
  ], C.green);
  addCard(slide, 4.95, 1.28, 3.9, 2.15, "固定机位 ROI 映射", [
    "用 data/seats.json 配置 A01-A05 多边形",
    "将检测目标映射到具体座位",
    "补充 seat_object 识别平放课本等遗留物",
  ], C.blue);
  addCard(slide, 9.18, 1.28, 3.38, 2.15, "状态机判断", [
    "empty：空座可预约",
    "occupied：有人使用",
    "object_only：疑似占座，不可预约",
  ], C.amber);
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 0.72,
    y: 4.05,
    w: 11.84,
    h: 1.44,
    rectRadius: 0.04,
    fill: { color: C.cream },
    line: { color: "EAC085", width: 1 },
  });
  slide.addText("重要说明", {
    x: 1.0,
    y: 4.25,
    w: 1.3,
    h: 0.25,
    fontFace: "Microsoft YaHei",
    fontSize: 14,
    bold: true,
    color: "7A4E1E",
    margin: 0,
  });
  slide.addText(
    "系统连续判断主要依赖 YOLO26n 逐帧检测、固定机位 ROI 映射和状态机计时规则，更符合实际代码实现；后续可加入目标追踪模块增强跨帧稳定性。",
    {
      x: 2.2,
      y: 4.18,
      w: 9.88,
      h: 0.48,
      fontFace: "Microsoft YaHei",
      fontSize: 12,
      color: "7A4E1E",
      fit: "shrink",
      margin: 0,
    }
  );
  slide.addText("演示阈值：无人但有物品持续 3 秒后判为疑似物品占座；真实场景建议改为 15-30 分钟。", {
    x: 1.0,
    y: 4.86,
    w: 10.9,
    h: 0.32,
    fontFace: "Microsoft YaHei",
    fontSize: 12,
    color: "7A4E1E",
    margin: 0,
  });
  addFooter(slide);
}

function moduleSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 5, "A/B/C 模块分工", "代码实现与接口");
  addCard(slide, 0.72, 1.36, 3.72, 4.78, "A：目标检测与数据处理", [
    "src/detect.py：YOLO26n 检测",
    "src/seat_status.py：ROI 映射与状态汇总",
    "输出 demo_detections.json、demo_seat_status.json",
    "补充静态 ROI 差分识别课本类遗留物",
  ], C.green);
  addCard(slide, 4.82, 1.36, 3.72, 4.78, "B：状态判断与接口", [
    "src/read_b_input.py：读取 A 输出",
    "维护 temporarily_away/object_only 状态",
    "输出 seat_runtime_status.json",
    "为 C 提供统一 can_reserve 字段",
  ], C.amber);
  addCard(slide, 8.92, 1.36, 3.72, 4.78, "C：可视化与预约", [
    "app/app.py：Streamlit 展示界面",
    "src/reservation.py：预约与超时释放",
    "src/visual_assets.py：状态图、GIF、人脸马赛克",
    "支持答辩现场完整演示",
  ], C.red);
  addFooter(slide);
}

function interfaceSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 6, "核心接口与预约逻辑", "C 模块主要读取 B 输出 JSON");
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 0.75,
    y: 1.35,
    w: 5.95,
    h: 4.95,
    rectRadius: 0.04,
    fill: { color: C.ink },
    line: { color: "405069", width: 1 },
  });
  const code = `outputs/b_status/seat_runtime_status.json\n\nseats.A02 = {\n  status: "object_only",\n  status_cn: "疑似物品占座",\n  can_reserve: false,\n  has_person: false,\n  has_object: true,\n  away_seconds: 6.27\n}`;
  slide.addText(code, {
    x: 1.02,
    y: 1.72,
    w: 5.42,
    h: 3.9,
    fontFace: "Consolas",
    fontSize: 13,
    color: "E9EEF5",
    margin: 0,
    breakLine: false,
    fit: "shrink",
  });
  addCard(slide, 7.05, 1.35, 5.52, 1.38, "预约判断", [
    "can_reserve=true：允许预约",
    "can_reserve=false：按钮禁用",
  ], C.green);
  addCard(slide, 7.05, 3.03, 5.52, 1.38, "预约保存", [
    "保存到 outputs/c_reservations/reservations.json",
    "记录 reserved_by、reserved_at、expires_at",
  ], C.blue);
  addCard(slide, 7.05, 4.71, 5.52, 1.38, "演示释放", [
    "预约后 30 秒自动释放",
    "也可以手动取消预约",
  ], C.red);
  addFooter(slide);
}

function resultSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 7, "实验结果", "当前 demo 的最终状态");
  addImage(slide, path.join(assetDir, "result_summary.png"), 0.58, 1.2, 12.2, 5.75);
  addFooter(slide);
}

function visualSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 8, "展示界面与动态效果", "适合答辩现场演示");
  const seatMap = path.join(projectRoot, "outputs", "c_assets", "seat_map.png");
  const preview = path.join(assetDir, "status_demo_preview.png");
  slide.addText("最终座位状态图", {
    x: 0.74,
    y: 1.22,
    w: 3.2,
    h: 0.28,
    fontFace: "Microsoft YaHei",
    fontSize: 14,
    bold: true,
    color: C.ink,
    margin: 0,
  });
  slide.addText("动态演示预览（完整 GIF 文件在 outputs/c_assets/status_demo.gif）", {
    x: 6.9,
    y: 1.22,
    w: 5.2,
    h: 0.28,
    fontFace: "Microsoft YaHei",
    fontSize: 14,
    bold: true,
    color: C.ink,
    margin: 0,
  });
  addImage(slide, seatMap, 0.74, 1.62, 5.75, 3.42);
  addImage(slide, preview, 6.9, 1.62, 5.65, 3.42);
  addCard(slide, 0.74, 5.28, 11.82, 1.02, "演示重点", [
    "A02 被标记为疑似物品占座，不允许预约；A01/A03/A04/A05 可预约；动图中已对人脸区域做马赛克处理",
  ], C.red);
  addFooter(slide);
}

function demoFlowSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 9, "答辩现场演示流程", "建议按这个顺序讲");
  const steps = [
    ["1", "打开页面", "运行 Streamlit，进入 http://127.0.0.1:8501"],
    ["2", "解释状态", "指出 A02 是疑似物品占座，其余为空座"],
    ["3", "执行预约", "预约 A01 或 A03，观察统计指标变化"],
    ["4", "释放座位", "取消预约或等待 30 秒自动释放"],
    ["5", "总结接口", "说明 C 只读 B 的 JSON，模块之间解耦"],
  ];
  steps.forEach((step, idx) => {
    const x = 0.82 + idx * 2.46;
    slide.addShape(pptx.ShapeType.ellipse, {
      x,
      y: 1.42,
      w: 0.7,
      h: 0.7,
      fill: { color: [C.green, C.blue, C.amber, C.red, C.violet][idx] },
      line: { color: [C.green, C.blue, C.amber, C.red, C.violet][idx] },
    });
    slide.addText(step[0], {
      x,
      y: 1.57,
      w: 0.7,
      h: 0.18,
      fontFace: "Microsoft YaHei",
      fontSize: 16,
      bold: true,
      color: "FFFFFF",
      align: "center",
      margin: 0,
    });
    if (idx < steps.length - 1) {
      slide.addShape(pptx.ShapeType.line, {
        x: x + 0.78,
        y: 1.77,
        w: 1.48,
        h: 0,
        line: { color: C.line, width: 2, beginArrowType: "none", endArrowType: "triangle" },
      });
    }
    slide.addText(step[1], {
      x: x - 0.24,
      y: 2.38,
      w: 1.25,
      h: 0.24,
      fontFace: "Microsoft YaHei",
      fontSize: 14,
      bold: true,
      color: C.ink,
      align: "center",
      margin: 0,
    });
    slide.addText(step[2], {
      x: x - 0.62,
      y: 2.82,
      w: 2.05,
      h: 0.68,
      fontFace: "Microsoft YaHei",
      fontSize: 10.5,
      color: C.muted,
      align: "center",
      fit: "shrink",
      margin: 0,
    });
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 1.15,
    y: 4.55,
    w: 11.08,
    h: 1.15,
    rectRadius: 0.04,
    fill: { color: "FFFFFF" },
    line: { color: C.line, width: 1 },
  });
  slide.addText("一句话讲清项目", {
    x: 1.48,
    y: 4.82,
    w: 1.55,
    h: 0.24,
    fontFace: "Microsoft YaHei",
    fontSize: 13,
    bold: true,
    color: C.red,
    margin: 0,
  });
  slide.addText(
    "我们把摄像头视频中的人和物品检测结果，转化为座位是否可预约的业务状态，并通过可视化页面完成预约演示。",
    {
      x: 3.12,
      y: 4.79,
      w: 8.6,
      h: 0.3,
      fontFace: "Microsoft YaHei",
      fontSize: 13,
      color: C.text,
      margin: 0,
    }
  );
  addFooter(slide);
}

function contributionSlide() {
  const slide = pptx.addSlide();
  addHeader(slide, 10, "分工与需要补充", "提交前务必检查");
  const rows = [
    ["A 同学", "目标检测与数据处理", "【需手动补充：姓名、学号、截图】"],
    ["B 同学", "状态机与统一 JSON 接口", "【需手动补充：姓名、学号、截图】"],
    ["C 同学", "Streamlit 可视化与预约", "【需手动补充：你的姓名、学号】"],
  ];
  slide.addTable([["成员", "负责模块", "需要补充"], ...rows], {
    x: 0.8,
    y: 1.35,
    w: 11.75,
    h: 2.25,
    border: { type: "solid", color: C.line, pt: 1 },
    color: C.text,
    fontFace: "Microsoft YaHei",
    fontSize: 12,
    margin: 0.06,
    fill: "FFFFFF",
    autoFit: false,
    colW: [2.0, 4.2, 5.55],
    rowH: [0.48, 0.55, 0.55, 0.55],
    valign: "mid",
    align: "center",
  });
  addCard(slide, 0.8, 4.15, 3.7, 1.48, "必须补", [
    "姓名、学号、专业年级、指导教师",
    "真实答辩日期和课程要求格式",
  ], C.red);
  addCard(slide, 4.82, 4.15, 3.7, 1.48, "建议补", [
    "准确率、召回率、FPS、测试视频数量",
    "误检漏检案例和优化方向",
  ], C.amber);
  addCard(slide, 8.84, 4.15, 3.7, 1.48, "演示带上", [
    "Streamlit 页面、GIF、座位状态图",
    "原视频或检测视频作为备用",
  ], C.green);
  addFooter(slide);
}

function finalSlide() {
  const slide = pptx.addSlide();
  addBg(slide, true);
  slide.addText("谢谢观看", {
    x: 0.88,
    y: 2.1,
    w: 6.6,
    h: 0.75,
    fontFace: "Microsoft YaHei",
    fontSize: 42,
    bold: true,
    color: "FFFFFF",
    margin: 0,
  });
  slide.addText("欢迎老师批评指正", {
    x: 0.92,
    y: 3.05,
    w: 5.6,
    h: 0.35,
    fontFace: "Microsoft YaHei",
    fontSize: 18,
    color: "DDE5EF",
    margin: 0,
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 7.58,
    y: 1.58,
    w: 4.85,
    h: 3.4,
    rectRadius: 0.04,
    fill: { color: "FFFFFF", transparency: 92 },
    line: { color: "405069", width: 1 },
  });
  slide.addText("项目总结", {
    x: 7.94,
    y: 1.92,
    w: 1.5,
    h: 0.28,
    fontFace: "Microsoft YaHei",
    fontSize: 15,
    bold: true,
    color: "9FE0C1",
    margin: 0,
  });
  slide.addText(
    "完成了视频检测、状态判断、统一接口、可视化预约和答辩演示闭环。\n\n当前 demo 已能清楚展示 A02 疑似占座与空座预约流程。",
    {
      x: 7.94,
      y: 2.42,
      w: 4.02,
      h: 1.52,
      fontFace: "Microsoft YaHei",
      fontSize: 13,
      color: "E9EEF5",
      breakLine: false,
      fit: "shrink",
      margin: 0,
    }
  );
}

titleSlide();
directorySlide();
projectIntroSlide();
architectureSlide();
modelSlide();
moduleSlide();
interfaceSlide();
resultSlide();
visualSlide();
demoFlowSlide();
contributionSlide();
finalSlide();

fs.mkdirSync(deliverableDir, { recursive: true });
pptx.writeFile({ fileName: outputPath });
console.log(outputPath);
