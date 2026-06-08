from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DELIVERABLE_DIR = PROJECT_ROOT / "deliverables"
ASSET_DIR = DELIVERABLE_DIR / "assets"

TITLE = "基于 YOLO26 的高校自习室座位监测与预约系统"
COURSE = "计算机视觉与模式识别"
DOCX_PATH = DELIVERABLE_DIR / "基于YOLO26的高校自习室座位监测与预约系统_课程报告.docx"
CHECKLIST_PATH = DELIVERABLE_DIR / "需要手动补充清单.md"


STATUS_COLORS = {
    "empty": (28, 133, 91),
    "occupied": (37, 99, 235),
    "temporarily_away": (181, 118, 20),
    "object_only": (203, 64, 62),
    "suspected_long_absence": (160, 45, 45),
    "reserved": (109, 91, 208),
}


def load_status_data() -> dict[str, Any]:
    path = PROJECT_ROOT / "outputs" / "b_status" / "seat_runtime_status.json"
    if not path.exists():
        return {"seats": {}, "rules": {}, "timestamp": "【需手动补充：运行结果时间】"}
    return json.loads(path.read_text(encoding="utf-8"))


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/Dengb.ttf" if bold else "C:/Windows/Fonts/Deng.ttf",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    spacing: int = 8,
) -> None:
    lines = text.split("\n")
    heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + spacing * (len(lines) - 1)
    y = box[1] + ((box[3] - box[1]) - total_h) // 2
    for line, width, height in zip(lines, widths, heights):
        x = box[0] + ((box[2] - box[0]) - width) // 2
        draw.text((x, y), line, font=font, fill=fill)
        y += height + spacing


def draw_rounded_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int],
    outline: tuple[int, int, int],
    title: str,
    body: str,
    accent: tuple[int, int, int],
) -> None:
    draw.rounded_rectangle(box, radius=26, fill=fill, outline=outline, width=3)
    draw.rounded_rectangle((box[0], box[1], box[0] + 18, box[3]), radius=12, fill=accent)
    title_font = load_font(34, bold=True)
    body_font = load_font(24)
    draw.text((box[0] + 44, box[1] + 28), title, font=title_font, fill=(25, 32, 42))
    lines = wrap_text(draw, body, body_font, box[2] - box[0] - 70)
    y = box[1] + 82
    for line in lines[:4]:
        draw.text((box[0] + 44, y), line, font=body_font, fill=(86, 97, 112))
        y += 34


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        trial = current + char
        width = draw.textbbox((0, 0), trial, font=font)[2]
        if width <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = char
    if current:
        lines.append(current)
    return lines


def create_architecture_image() -> Path:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    path = ASSET_DIR / "system_architecture.png"
    width, height = 1600, 900
    img = Image.new("RGB", (width, height), (246, 248, 251))
    draw = ImageDraw.Draw(img)
    title_font = load_font(46, bold=True)
    subtitle_font = load_font(26)

    draw.text((70, 50), "系统总体流程", font=title_font, fill=(18, 32, 48))
    draw.text(
        (70, 112),
        "从视频检测到状态判断，再到可视化与预约操作，形成完整的座位管理闭环。",
        font=subtitle_font,
        fill=(92, 105, 120),
    )

    boxes = [
        ((80, 235, 405, 455), "原始视频数据", "自习室固定机位视频\n座位 ROI 配置\n演示视频 demo.mp4", (89, 122, 255)),
        ((455, 235, 780, 455), "A：视觉检测", "YOLO26n 识别人、书本、水杯等\nROI 映射到 A01-A05\n静态留存物补充检测", (35, 150, 105)),
        ((830, 235, 1155, 455), "B：状态判断", "逐帧状态汇总\n临时离开/疑似占座状态机\n输出统一 JSON 接口", (220, 134, 39)),
        ((1205, 235, 1530, 455), "C：展示预约", "Streamlit 展示座位图\n预约、取消、30秒超时释放\n统计视图辅助答辩", (196, 73, 78)),
    ]
    for box, title, body, accent in boxes:
        draw_rounded_box(draw, box, (255, 255, 255), (217, 225, 234), title, body, accent)

    arrow_y = 345
    for x in [410, 785, 1160]:
        draw.line((x, arrow_y, x + 38, arrow_y), fill=(86, 97, 112), width=6)
        draw.polygon([(x + 38, arrow_y), (x + 18, arrow_y - 14), (x + 18, arrow_y + 14)], fill=(86, 97, 112))

    output_box = (230, 610, 1370, 790)
    draw.rounded_rectangle(output_box, radius=28, fill=(18, 32, 48), outline=(18, 32, 48))
    draw_centered_text(
        draw,
        output_box,
        "核心接口：outputs/b_status/seat_runtime_status.json\n"
        "关键字段：status / status_cn / can_reserve / has_person / has_object / away_seconds",
        load_font(34, bold=True),
        (255, 255, 255),
    )

    img.save(path, quality=95)
    return path


def create_result_summary_image(data: dict[str, Any]) -> Path:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    path = ASSET_DIR / "result_summary.png"
    seats = data.get("seats", {})
    width, height = 1600, 900
    img = Image.new("RGB", (width, height), (253, 251, 247))
    draw = ImageDraw.Draw(img)
    title_font = load_font(46, bold=True)
    normal_font = load_font(28)
    small_font = load_font(22)
    draw.text((70, 54), "当前 Demo 识别结果", font=title_font, fill=(18, 32, 48))
    draw.text((70, 118), "前排 5 个座位：A02 为疑似物品占座，其余为空座并可预约。", font=normal_font, fill=(86, 97, 112))

    table_x, table_y = 70, 210
    col_widths = [180, 330, 220, 220, 420]
    headers = ["座位", "最终状态", "可预约", "离开时间", "主要依据"]
    x = table_x
    for header, w in zip(headers, col_widths):
        draw.rounded_rectangle((x, table_y, x + w - 8, table_y + 64), radius=12, fill=(18, 32, 48))
        draw_centered_text(draw, (x, table_y, x + w - 8, table_y + 64), header, small_font, (255, 255, 255))
        x += w

    y = table_y + 82
    for seat_id, seat in seats.items():
        status = seat.get("status", "empty")
        color = STATUS_COLORS.get(status, (80, 80, 80))
        row_fill = (255, 255, 255)
        x = table_x
        values = [
            seat_id,
            seat.get("status_cn", status),
            "是" if seat.get("can_reserve") else "否",
            f"{float(seat.get('away_seconds', 0) or 0):.2f} 秒",
            summarize_objects(seat),
        ]
        for value, w in zip(values, col_widths):
            draw.rounded_rectangle((x, y, x + w - 8, y + 76), radius=12, fill=row_fill, outline=(224, 230, 238), width=2)
            fill = color if value == seat.get("status_cn", status) else (42, 52, 66)
            draw_centered_text(draw, (x + 10, y, x + w - 18, y + 76), value, small_font, fill)
            x += w
        y += 92

    note = (
        "说明：演示阈值为 3 秒。真实场景中可根据管理规则改为 15-30 分钟，"
        "并由管理员对疑似长期占座进行复核。"
    )
    draw.rounded_rectangle((70, 760, 1530, 835), radius=16, fill=(255, 244, 232), outline=(234, 192, 133), width=2)
    draw.text((105, 782), note, font=small_font, fill=(118, 80, 32))
    img.save(path, quality=95)
    return path


def summarize_objects(seat: dict[str, Any]) -> str:
    if not seat.get("has_object"):
        return "当前无物品"
    objects = seat.get("detected_objects", {})
    if not objects:
        return "检测到遗留物"
    top = sorted(objects.items(), key=lambda item: item[1], reverse=True)[:3]
    return "、".join(f"{name}({count})" for name, count in top)


def create_gif_preview() -> Path | None:
    gif_path = PROJECT_ROOT / "outputs" / "c_assets" / "status_demo.gif"
    if not gif_path.exists():
        return None
    preview_path = ASSET_DIR / "status_demo_preview.png"
    with Image.open(gif_path) as gif:
        gif.seek(0)
        frame = gif.convert("RGB")
        frame.save(preview_path, quality=95)
    return preview_path


def set_cell_text(cell, text: str, bold: bool = False) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.bold = bold
    apply_run_font(run, size=10.5)


def apply_run_font(run, size: float = 10.5, bold: bool | None = None, color: RGBColor | None = None) -> None:
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def add_paragraph(doc: Document, text: str, style: str | None = None, size: float = 10.5, bold: bool = False) -> None:
    p = doc.add_paragraph(style=style)
    run = p.add_run(text)
    apply_run_font(run, size=size, bold=bold)
    if style is None:
        p.paragraph_format.first_line_indent = Pt(21)
        p.paragraph_format.line_spacing = 1.35


def add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    run = p.add_run(text)
    apply_run_font(run, size=10.5)


def add_number(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Number")
    run = p.add_run(text)
    apply_run_font(run, size=10.5)


def add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(level=level)
    run = p.add_run(text)
    apply_run_font(run, size=16 if level == 1 else 13, bold=True)


def set_doc_defaults(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)
    styles = doc.styles
    for style_name in ["Normal", "List Bullet", "List Number"]:
        style = styles[style_name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        style.font.size = Pt(10.5)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def build_docx(data: dict[str, Any], architecture: Path, result_summary: Path, gif_preview: Path | None) -> None:
    DELIVERABLE_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()
    set_doc_defaults(doc)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("中 南 财 经 政 法 大 学")
    apply_run_font(run, size=18, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("本科生课程项目设计报告")
    apply_run_font(run, size=16, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("（课程项目设计）")
    apply_run_font(run, size=14, bold=True)

    doc.add_paragraph("")
    cover_items = [
        ("论文题目", TITLE),
        ("课程名称", COURSE),
        ("完成时间", "【需手动补充：例如 2026/6/5】"),
        ("专业年级", "【需手动补充：专业 + 年级 + 班级】"),
        ("小组成员", "【需手动补充：A 同学、B 同学、C 同学姓名】"),
        ("指导教师", "【需手动补充：教师姓名】"),
    ]
    table = doc.add_table(rows=len(cover_items), cols=2)
    table.style = "Table Grid"
    for row, (key, value) in zip(table.rows, cover_items):
        set_cell_text(row.cells[0], key, bold=True)
        set_cell_text(row.cells[1], value)
        shade_cell(row.cells[0], "EAF1F8")

    doc.add_page_break()

    add_heading(doc, "项目介绍", 1)
    add_heading(doc, "背景", 2)
    add_paragraph(
        doc,
        "高校自习室在考试周、晚自习等高峰时段经常出现座位资源紧张的问题。传统管理方式主要依赖人工巡查，"
        "难以及时区分“有人正在使用”“临时离开”“物品占座”和“真正空座”等情况。学生端也缺少直观的空座信息，"
        "导致找座效率低、座位利用率不透明。"
    )
    add_paragraph(
        doc,
        "本项目围绕自习室固定机位视频，构建一套座位状态实时监测与智能预约系统。系统通过目标检测、座位区域映射、"
        "状态机判断与可视化预约界面，把视频中的视觉信息转化为可供管理和预约使用的结构化状态数据。"
    )
    add_heading(doc, "项目目标", 2)
    for item in [
        "识别自习室座位区域内的人、书本、水杯、电脑等目标，判断座位使用状态。",
        "对“无人但有物品”的情况进行连续状态判断，区分临时离开和疑似物品占座。",
        "输出统一 JSON 接口，方便前端可视化和预约模块读取。",
        "实现座位状态展示、预约、取消预约、超时释放和统计分析，形成适合答辩演示的完整闭环。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "实验模型与系统架构", 1)
    add_paragraph(
        doc,
        "系统整体分为 A、B、C 三个任务模块。A 模块负责视觉检测和座位 ROI 映射，B 模块负责连续状态判断，"
        "C 模块负责面向用户的可视化展示和预约操作。三个模块通过文件接口解耦，降低了联调难度。"
    )
    doc.add_picture(str(architecture), width=Inches(6.2))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_heading(doc, "A 模块：YOLO26n 目标检测与 ROI 映射", 2)
    add_paragraph(
        doc,
        "A 模块使用 YOLO26n 对视频帧中的 person、book、bottle、cup、laptop 等类别进行检测，并结合 data/seats.json 中配置的 "
        "A01-A05 座位多边形区域，将检测框中心点或人体落点映射到具体座位。考虑到平放课本等扁平物体在预训练模型中识别不稳定，"
        "项目额外加入固定机位 ROI 静态留存物检测，将桌面区域差分得到的遗留物补充为 seat_object。"
    )
    add_heading(doc, "B 模块：连续状态机与统一接口", 2)
    add_paragraph(
        doc,
        "B 模块读取 A 输出的逐帧状态结果，并维护每个座位的业务状态。当座位有人时判定为 occupied；当无人且无物品时判定为 empty；"
        "当无人但有物品时先进入 temporarily_away，超过演示阈值后转为 object_only。当前演示版本的离开阈值为 3 秒，真实系统可改为 "
        "15-30 分钟。"
    )
    add_paragraph(
        doc,
        "系统的连续判断主要依赖 YOLO26n 逐帧检测、固定机位 ROI 映射和状态机计时规则，"
        "这样更符合当前代码实现，也便于答辩时围绕已完成的功能进行说明。后续可加入目标追踪模块进一步增强跨帧稳定性。"
    )
    add_heading(doc, "C 模块：可视化展示与预约", 2)
    add_paragraph(
        doc,
        "C 模块读取 outputs/b_status/seat_runtime_status.json，使用 Streamlit 构建答辩展示界面。界面展示座位平面图、动态状态图、座位明细、"
        "统计比例和预约操作台。只有 can_reserve=true 的座位可以预约，预约记录保存到 outputs/c_reservations/reservations.json，演示版设置 "
        "30 秒超时释放，便于现场展示完整流程。"
    )

    add_heading(doc, "实验方案", 1)
    add_heading(doc, "数据与隐私处理", 2)
    add_paragraph(
        doc,
        "项目使用固定机位拍摄的自习室演示视频 data/videos/demo.mp4，当前监测前排 5 个座位 A01-A05。为了保护隐私，演示动图中对检测到的人脸区域进行了马赛克处理。"
    )
    add_heading(doc, "运行环境", 2)
    env_table = doc.add_table(rows=1, cols=2)
    env_table.style = "Table Grid"
    set_cell_text(env_table.rows[0].cells[0], "项目", bold=True)
    set_cell_text(env_table.rows[0].cells[1], "说明", bold=True)
    for key, value in [
        ("Python", "建议 Python 3.10"),
        ("核心依赖", "ultralytics、opencv-python、numpy、torch、Pillow、streamlit、pandas"),
        ("运行界面", "Streamlit，本地地址 http://127.0.0.1:8501"),
        ("运行命令", r"C:\Users\34484\Desktop\seat-monitor-b\python.exe -m streamlit run app\app.py --server.address 127.0.0.1 --server.port 8501"),
    ]:
        cells = env_table.add_row().cells
        set_cell_text(cells[0], key, bold=True)
        set_cell_text(cells[1], value)

    add_heading(doc, "实验流程", 2)
    for item in [
        "准备演示视频和座位 ROI 配置文件 data/seats.json。",
        "运行 A 模块检测视频并生成 outputs/logs/demo_detections.json 和 outputs/seat_status/demo_seat_status.json。",
        "运行 B 模块，将逐帧检测结果转化为可预约系统读取的 outputs/b_status/seat_runtime_status.json。",
        "运行 C 模块 Streamlit 页面，展示座位状态并进行预约、取消预约和超时释放演示。",
    ]:
        add_number(doc, item)

    add_heading(doc, "程序实现", 1)
    files_table = doc.add_table(rows=1, cols=2)
    files_table.style = "Table Grid"
    set_cell_text(files_table.rows[0].cells[0], "文件/目录", bold=True)
    set_cell_text(files_table.rows[0].cells[1], "作用", bold=True)
    for key, value in [
        ("src/detect.py", "YOLO26n 目标检测脚本，生成检测框、类别、置信度和视频日志。"),
        ("src/seat_status.py", "座位 ROI 映射、静态留存物检测和座位最终状态汇总。"),
        ("src/read_b_input.py", "B 模块读取 A 输出并生成统一业务状态 JSON。"),
        ("app/app.py", "C 模块 Streamlit 可视化界面和预约交互入口。"),
        ("src/reservation.py", "预约、取消预约、保存预约记录、30 秒超时释放。"),
        ("src/statistics.py", "座位状态统计、状态比例计算。"),
        ("src/visual_assets.py", "生成座位状态图、动态 GIF 和人脸马赛克演示素材。"),
    ]:
        cells = files_table.add_row().cells
        set_cell_text(cells[0], key, bold=True)
        set_cell_text(cells[1], value)

    add_heading(doc, "核心接口字段", 2)
    add_paragraph(
        doc,
        "C 模块主要读取 seats.<seat_id> 下的 status、status_cn、can_reserve、has_person、has_object、away_seconds 和 detected_objects。"
        "其中 can_reserve 是预约判断的优先字段，true 表示允许预约，false 表示不可预约。"
    )

    add_heading(doc, "实验结果", 1)
    doc.add_picture(str(result_summary), width=Inches(6.2))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    seats = data.get("seats", {})
    result_table = doc.add_table(rows=1, cols=6)
    result_table.style = "Table Grid"
    for cell, text in zip(result_table.rows[0].cells, ["座位", "状态", "可预约", "有人", "有物品", "说明"]):
        set_cell_text(cell, text, bold=True)
        shade_cell(cell, "EAF1F8")
    for seat_id, seat in seats.items():
        cells = result_table.add_row().cells
        values = [
            seat_id,
            seat.get("status_cn", seat.get("status", "")),
            "是" if seat.get("can_reserve") else "否",
            "是" if seat.get("has_person") else "否",
            "是" if seat.get("has_object") else "否",
            summarize_objects(seat),
        ]
        for cell, value in zip(cells, values):
            set_cell_text(cell, value)

    add_paragraph(
        doc,
        "当前 demo 的最终结果为：A01、A03、A04、A05 为空座且可预约；A02 因无人但桌面存在 seat_object、bottle、book 等物品，"
        "并持续超过演示阈值，被判定为疑似物品占座，因此不可预约。"
    )

    seat_map = PROJECT_ROOT / "outputs" / "c_assets" / "seat_map.png"
    if seat_map.exists():
        add_heading(doc, "座位状态图", 2)
        doc.add_picture(str(seat_map), width=Inches(6.2))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if gif_preview and gif_preview.exists():
        add_heading(doc, "动态演示预览", 2)
        doc.add_picture(str(gif_preview), width=Inches(6.2))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_heading(doc, "演示流程", 2)
    for item in [
        "打开 Streamlit 页面，展示当前 5 个座位状态。",
        "说明 A02 为疑似物品占座，不允许预约；A01、A03、A04、A05 可预约。",
        "选择 A01 或 A03 进行预约，观察统计指标从空座变为已预约。",
        "点击取消预约，或等待 30 秒观察预约自动释放。",
        "说明 A/B/C 模块之间通过 JSON 解耦，便于后续替换模型或接入真实摄像头。",
    ]:
        add_number(doc, item)

    add_heading(doc, "小组分工", 1)
    work_table = doc.add_table(rows=1, cols=4)
    work_table.style = "Table Grid"
    for cell, text in zip(work_table.rows[0].cells, ["成员", "任务模块", "主要工作", "需补充"]):
        set_cell_text(cell, text, bold=True)
        shade_cell(cell, "EAF1F8")
    rows = [
        ("【需手动补充：A 同学姓名】", "A：目标检测与数据处理", "视频数据处理、YOLO26n 检测、座位 ROI 映射、状态视频和检测日志输出。", "姓名、学号、真实完成内容截图"),
        ("【需手动补充：B 同学姓名】", "B：状态判断与接口", "读取 A 输出，维护临时离开/疑似占座状态机，生成 C 可读取的统一 JSON。", "姓名、学号、真实完成内容截图"),
        ("【需手动补充：C 同学姓名】", "C：可视化与预约", "Streamlit 页面、座位状态展示、预约/取消、超时释放、统计视图和答辩演示优化。", "填入你的姓名、学号"),
    ]
    for row in rows:
        cells = work_table.add_row().cells
        for cell, value in zip(cells, row):
            set_cell_text(cell, value)

    add_heading(doc, "总结与不足", 1)
    add_paragraph(
        doc,
        "本项目完成了从自习室视频目标检测到座位状态判断，再到可视化预约操作的完整演示链路。系统能够展示空座、有人使用、疑似物品占座和已预约等状态，"
        "并支持现场演示预约、取消和超时释放，具有较好的课程设计展示完整性。"
    )
    add_heading(doc, "不足与后续优化", 2)
    for item in [
        "需要进一步采集更多真实场景视频，覆盖不同光照、角度、遮挡和多人走动情况。",
        "需要补充准确率、召回率、FPS、误检漏检案例等量化实验指标。",
        "后续可以加入目标追踪模块，进一步提升人员离座连续判断的稳定性。",
        "真实部署时需要考虑摄像头隐私、数据留存周期、管理员复核流程和用户身份认证。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "需要手动补充的内容", 1)
    for item in manual_items():
        add_bullet(doc, item)

    doc.save(DOCX_PATH)


def manual_items() -> list[str]:
    return [
        "封面：学校名称、课程名称是否与老师要求一致；完成时间、专业年级、指导教师。",
        "成员信息：A/B/C 三位同学姓名、学号、具体分工和贡献比例。",
        "模型版本：当前报告按 YOLO26n 生成，需要确认演示时使用的检测日志也是重新跑过的 YOLO26n 输出。",
        "实验指标：如果老师要求量化结果，需要手动补准确率、召回率、FPS、测试视频数量、误检漏检案例。",
        "演示材料：答辩现场建议同时准备 Streamlit 页面、status_demo.gif、demo_seat_status.mp4 和原始 demo.mp4。",
        "隐私说明：如果演示视频来自真实自习室，需确认是否可以公开展示；必要时只展示已打码 GIF 或截图。",
        "学校模板：如果老师提供统一封面/页眉页脚/字号要求，需要用学校模板再套一次格式。",
    ]


def write_checklist() -> None:
    lines = [
        "# 需要手动补充清单",
        "",
        "下面这些内容我无法凭空确定，已经在 Word/PPT 中用“【需手动补充】”标出。",
        "",
    ]
    for index, item in enumerate(manual_items(), 1):
        lines.append(f"{index}. {item}")
    lines.extend(
        [
            "",
            "## 答辩时建议携带的文件",
            "",
            "- `deliverables/基于YOLO26的高校自习室座位监测与预约系统_课程报告.docx`",
            "- `deliverables/基于YOLO26的高校自习室座位监测与预约系统_答辩展示.pptx`",
            "- `outputs/c_assets/status_demo.gif`",
            "- `outputs/c_assets/seat_map.png`",
            "- `outputs/seat_status/demo_seat_status.mp4`",
            "- 如需现场运行：启动 Streamlit 页面 `http://127.0.0.1:8501`",
            "",
            "## 推荐答辩表述",
            "",
            "我们项目做的是高校自习室座位状态监测与智能预约。A 模块负责从视频中检测人和物品，B 模块把检测结果转成座位业务状态，C 模块负责展示、预约、取消和超时释放。当前 demo 中 A02 被判断为疑似物品占座，其余座位为空座可预约。",
        ]
    )
    CHECKLIST_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    data = load_status_data()
    architecture = create_architecture_image()
    result_summary = create_result_summary_image(data)
    gif_preview = create_gif_preview()
    build_docx(data, architecture, result_summary, gif_preview)
    write_checklist()
    print(DOCX_PATH)
    print(CHECKLIST_PATH)
    print(architecture)
    print(result_summary)
    if gif_preview:
        print(gif_preview)


if __name__ == "__main__":
    main()
