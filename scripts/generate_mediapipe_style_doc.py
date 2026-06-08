from __future__ import annotations

import csv
import json
import re
import zipfile
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DELIVERABLE_DIR = PROJECT_ROOT / "deliverables"
ASSET_DIR = DELIVERABLE_DIR / "assets"

TITLE = "基于 YOLO26 的高校自习室座位监测与预约系统"
DOCX_PATH = DELIVERABLE_DIR / "基于YOLO26的高校自习室座位监测与预约系统_课程报告_MediaPipe样例优化版.docx"
CHECKLIST_PATH = DELIVERABLE_DIR / "需要手动补充清单_MediaPipe样例优化版.md"
FONT = "宋体"


def set_run_font(run, size: float | None = None, bold: bool | None = None, font: str = FONT) -> None:
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run._element.rPr.rFonts.set(qn("w:ascii"), font)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), font)
    run.font.color.rgb = RGBColor(0, 0, 0)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def set_style_font(style, size: float, bold: bool | None = None) -> None:
    style.font.name = FONT
    style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    style._element.rPr.rFonts.set(qn("w:ascii"), FONT)
    style._element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        style.font.bold = bold


def setup_styles(doc: Document) -> None:
    set_style_font(doc.styles["Normal"], 10.5)
    set_style_font(doc.styles["Heading 1"], 16, True)
    set_style_font(doc.styles["Heading 2"], 14, True)
    set_style_font(doc.styles["Heading 3"], 12, True)
    if "Heading 4" in doc.styles:
        set_style_font(doc.styles["Heading 4"], 11, True)

    body_style = doc.styles.add_style("本科论文正文", 1) if "本科论文正文" not in doc.styles else doc.styles["本科论文正文"]
    set_style_font(body_style, 10.5)
    body_style.paragraph_format.line_spacing = 1.5
    body_style.paragraph_format.first_line_indent = Pt(21)

    code_style = doc.styles.add_style("代码段", 1) if "代码段" not in doc.styles else doc.styles["代码段"]
    code_style.font.name = "JetBrains Mono"
    code_style._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    code_style._element.rPr.rFonts.set(qn("w:ascii"), "JetBrains Mono")
    code_style._element.rPr.rFonts.set(qn("w:hAnsi"), "JetBrains Mono")
    code_style.font.size = Pt(9)
    code_style.font.color.rgb = RGBColor(0, 0, 0)
    code_style.paragraph_format.line_spacing = 1.05
    code_style.paragraph_format.first_line_indent = Pt(0)
    code_style.paragraph_format.space_before = Pt(0)
    code_style.paragraph_format.space_after = Pt(0)


def add_para(
    doc: Document,
    text: str,
    *,
    style: str = "本科论文正文",
    size: float | None = None,
    bold: bool = False,
    align: WD_ALIGN_PARAGRAPH | None = None,
    first_line: bool | None = None,
    before: float = 0,
    after: float = 0,
) -> Any:
    paragraph = doc.add_paragraph(style=style)
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.5
    if first_line is not None:
        paragraph.paragraph_format.first_line_indent = Pt(21) if first_line else Pt(0)
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return paragraph


def add_heading(doc: Document, text: str, level: int) -> None:
    paragraph = doc.add_heading(text, level=level)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_before = Pt(1 if level == 1 else 2.5)
    paragraph.paragraph_format.space_after = Pt(0)
    if level == 3:
        paragraph.paragraph_format.first_line_indent = Pt(10)
    for run in paragraph.runs:
        set_run_font(run, size={1: 16, 2: 14, 3: 12, 4: 11}.get(level, 10.5), bold=True)


def set_cell_text(cell, text: str, *, size: float = 10.5, bold: bool = False) -> None:
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.line_spacing = 1.2
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold)


def set_cell_margins(cell, top: int = 120, start: int = 120, bottom: int = 120, end: int = 120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for name, value in {"top": top, "start": start, "bottom": bottom, "end": end}.items():
        node = tc_mar.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def load_status() -> dict[str, Any]:
    path = PROJECT_ROOT / "outputs" / "b_status" / "seat_runtime_status.json"
    if not path.exists():
        return {"model": "【需手动补充】", "seats": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def load_summary_rows() -> list[dict[str, str]]:
    path = PROJECT_ROOT / "outputs" / "seat_status" / "demo_seat_summary.csv"
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_placeholder_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/simhei.ttf" if bold else "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def draw_wrapped(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont, width: int) -> int:
    x, y = xy
    line = ""
    for char in text:
        trial = line + char
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= width or not line:
            line = trial
        else:
            draw.text((x, y), line, font=font, fill=(0, 0, 0))
            y += 42
            line = char
    if line:
        draw.text((x, y), line, font=font, fill=(0, 0, 0))
        y += 42
    return y


def create_code_placeholder_images() -> list[tuple[Path, str]]:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    items = [
        ("code_placeholder_detect.png", "目标检测模块代码截图占位", "请截图 src/detect.py 中模型加载、视频逐帧检测、检测结果保存的关键代码。"),
        ("code_placeholder_status.png", "座位状态判断代码截图占位", "请截图 src/seat_status.py 中 ROI 映射、人员/物品判断、状态输出的关键代码。"),
        ("code_placeholder_reservation.png", "预约逻辑代码截图占位", "请截图 src/reservation.py 中预约保存、取消预约、超时释放的关键代码。"),
        ("code_placeholder_app.png", "展示页面代码截图占位", "请截图 app/app.py 中读取 JSON、展示座位图、预约交互的关键代码。"),
    ]
    title_font = load_placeholder_font(42, True)
    body_font = load_placeholder_font(28)
    mono_font = load_placeholder_font(24)
    results: list[tuple[Path, str]] = []
    for filename, title, instruction in items:
        path = ASSET_DIR / filename
        img = Image.new("RGB", (1400, 820), (250, 250, 250))
        draw = ImageDraw.Draw(img)
        draw.rectangle((34, 34, 1366, 786), outline=(38, 38, 38), width=4)
        draw.rectangle((64, 78, 1336, 190), fill=(235, 235, 235), outline=(160, 160, 160), width=2)
        draw.text((95, 112), title, font=title_font, fill=(0, 0, 0))
        y = draw_wrapped(draw, (94, 230), instruction, body_font, 1200)
        y += 22
        draw.text((94, y), "后续操作：用真实代码截图替换本占位图", font=body_font, fill=(0, 0, 0))
        y += 70
        draw.rectangle((94, y, 1306, y + 210), fill=(255, 255, 255), outline=(180, 180, 180), width=2)
        for index, code in enumerate(
            [
                "01  # code screenshot placeholder",
                "02  def main():",
                "03      load_input_data()",
                "04      run_project_logic()",
                "05      save_or_render_result()",
            ]
        ):
            draw.text((124, y + 26 + index * 34), code, font=mono_font, fill=(70, 70, 70))
        img.save(path, quality=95)
        results.append((path, title))
    return results


def first_frame_from_gif() -> Path | None:
    gif_path = PROJECT_ROOT / "outputs" / "c_assets" / "status_demo.gif"
    if not gif_path.exists():
        return None
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    preview = ASSET_DIR / "status_demo_preview_formal.png"
    with Image.open(gif_path) as img:
        img.seek(0)
        img.convert("RGB").save(preview, quality=95)
    return preview


def add_image(doc: Document, path: Path, width_cm: float, caption: str) -> None:
    if path.exists():
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run().add_picture(str(path), width=Cm(width_cm))
    else:
        add_para(doc, f"【需手动补充图片：{path.name}】", align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_para(doc, caption, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False, after=6)


def add_code_block(doc: Document, code: str) -> None:
    for line in code.strip("\n").splitlines():
        paragraph = doc.add_paragraph(style="代码段")
        paragraph.paragraph_format.left_indent = Pt(0)
        run = paragraph.add_run(line)
        set_run_font(run, size=9, font="JetBrains Mono")


def force_text_colors_black(path: Path) -> None:
    tmp = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path, "r") as source, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename.startswith("word/") and item.filename.endswith(".xml"):
                text = data.decode("utf-8", errors="ignore")
                text = re.sub(r'(w:color\s+w:val=")([^"]+)(")', r"\g<1>000000\3", text)
                data = text.encode("utf-8")
            target.writestr(item, data)
    tmp.replace(path)


def build_document() -> None:
    DELIVERABLE_DIR.mkdir(parents=True, exist_ok=True)
    data = load_status()
    seats = data.get("seats", {})
    summary_rows = load_summary_rows()
    placeholders = create_code_placeholder_images()

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)
    setup_styles(doc)

    for _ in range(5):
        doc.add_paragraph()
    add_para(doc, "中 南 财 经 政 法 大 学", style="Normal", size=26, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_para(doc, "本 科 生 课 程 考 试 试 卷", style="Normal", size=26, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_para(doc, "（课程项目设计）", style="Normal", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False, after=18)
    add_para(doc, f"论文题目         {TITLE}", style="Normal", size=14, first_line=False, after=4)
    add_para(doc, "课程名称         计算机视觉与模式识别", style="Normal", size=14, first_line=False, after=4)
    add_para(doc, "完成时间         【需手动补充：完成时间】", style="Normal", size=14, first_line=False, after=4)
    add_para(doc, "专业年级         【需手动补充：专业年级班级】", style="Normal", size=14, first_line=False, after=18)

    table = doc.add_table(rows=2, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for row_data, row in zip(
        [
            ["姓  名", "【A同学】", "【B同学】", "【C同学】", "成  绩", ""],
            ["学  号", "【学号】", "【学号】", "【学号】", "评卷人", ""],
        ],
        table.rows,
    ):
        for text, cell in zip(row_data, row.cells):
            set_cell_text(cell, text)
            set_cell_margins(cell)

    doc.add_page_break()

    add_heading(doc, "项目介绍", 1)
    add_heading(doc, "背景", 3)
    add_para(
        doc,
        "随着高校图书馆和自习室使用频率不断提高，座位资源紧张、物品占座和临时离开等现象逐渐成为日常管理中的常见问题。"
        "传统方式主要依赖人工巡查，实时性不足，也难以形成连续、可追踪的座位使用记录。因此，研究一种基于计算机视觉的座位状态监测与预约系统具有较强的现实意义。",
    )
    add_heading(doc, "座位监测技术分类", 3)
    add_para(
        doc,
        "自习室座位监测可以分为传感器检测、人工登记和视觉检测等方式。传感器方式需要额外硬件，人工登记方式效率较低，视觉检测方式能够利用已有摄像头画面，"
        "通过目标检测识别人和物品，再结合座位区域映射得到具体座位状态。本项目采用视觉检测方案，并将检测结果进一步用于网页展示和预约管理。",
    )
    add_image(doc, ASSET_DIR / "system_architecture.png", 14.6, "图 1  系统总体流程示意图")
    add_para(
        doc,
        "本项目围绕 A、B、C 三个模块展开：A 模块负责视频检测和 ROI 配置，B 模块负责座位状态判断与统一 JSON 输出，C 模块负责 Streamlit 页面展示、预约逻辑和答辩演示资源整理。",
    )

    add_heading(doc, "实验模型", 1)
    add_para(
        doc,
        "本项目采用 YOLO26n 模型完成目标检测，模型文件为 models/yolo26n.pt。YOLO 系列模型属于单阶段目标检测方法，能够在一张图像中同时预测目标类别和检测框坐标，"
        "适合处理连续视频帧中的人员和物品检测任务。由于课程项目更强调系统链路的完整性，本项目没有重新训练大规模模型，而是在已有检测模型基础上完成场景适配、座位区域映射和业务状态判断。"
    )
    add_para(
        doc,
        "在本项目场景中，模型主要检测人员、书本、瓶子、水杯、电脑等与座位使用相关的对象。检测结果不会直接作为最终展示状态，而是先经过座位 ROI 映射和状态规则判断，"
        "再输出空座、有人使用、疑似物品占座等座位级状态。"
    )
    add_image(doc, PROJECT_ROOT / "outputs" / "seat_status" / "demo_frames" / "frame_000616_seat_status.jpg", 14.6, "图 2  YOLO26n 检测与座位区域映射示例")

    add_heading(doc, "实验方案", 1)
    add_heading(doc, "模型检测", 3)
    add_para(doc, "项目首先读取演示视频，并调用 YOLO26n 模型对视频帧进行检测。检测结果包括目标类别、置信度和目标框坐标，后续会根据目标框与座位 ROI 的关系进行归属判断。")
    add_para(doc, "检测模块位于 src/detect.py，主要封装模型加载、图片检测、视频逐帧检测和检测日志保存等功能。以下代码展示了模型加载和视频检测循环的核心逻辑。")
    add_code_block(
        doc,
        """
from ultralytics import YOLO

class YOLODetector:
    def __init__(self, model_path="models/yolo26n.pt", conf_threshold=0.5, device=None):
        self.requested_model_path = Path(model_path)
        load_path = self._resolve_model_path(self.requested_model_path)
        self.model = YOLO(str(load_path))
        self.conf_threshold = conf_threshold
        self.device = device

    def detect(self, image):
        results = self.model(image, conf=self.conf_threshold, device=self.device, verbose=False)
        return results[0]

    def detect_video(self, video_path, output_path=None, skip_frames=1, max_frames=None):
        cap = cv2.VideoCapture(str(video_path))
        frame_results = []
        read_frames = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            read_frames += 1
            result = self.detect(frame)
            detections = self.get_detections_info(result)
            frame_results.append({"frame_id": read_frames, "detections": detections})
        return {"frames": frame_results}
""",
    )
    add_image(doc, placeholders[0][0], 14.6, "图 3  目标检测模块代码截图占位")

    add_heading(doc, "座位状态判断", 3)
    add_para(doc, "座位状态判断模块读取座位 ROI 配置，将检测到的人和物品映射到具体座位。如果某座位无人但持续检测到物品，则判定为疑似物品占座；如果无人且无物品，则判定为空座。")
    add_para(doc, "B 模块的判断逻辑不是简单看单帧，而是统计多帧中的人员和物品出现情况，再结合最后一段画面的状态确定最终结果，这样可以降低瞬时误检对展示结果的影响。")
    add_code_block(
        doc,
        """
for seat_id, info in frame_status.items():
    if info["person"]:
        status = "occupied"
        seat_stats[seat_id]["person_frames"] += 1
    elif info["objects"]:
        status = "object_only"
        seat_stats[seat_id]["object_frames"] += 1
    else:
        status = "empty"
        seat_stats[seat_id]["empty_frames"] += 1

    simplified[seat_id] = {
        "status": status,
        "status_cn": STATUS_TEXT[status],
        "person_count": len(info["person"]),
        "object_count": len(info["objects"]),
        "objects": [item["class"] for item in info["objects"]],
    }
""",
    )
    add_image(doc, placeholders[1][0], 14.6, "图 4  座位状态判断代码截图占位")

    add_heading(doc, "主程序与预约展示", 3)
    add_para(doc, "C 模块使用 Streamlit 搭建展示页面，读取 B 模块输出的统一 JSON 数据，展示座位平面图、动态演示图和预约状态，并调用预约模块完成预约保存、取消预约和超时释放。")
    add_para(doc, "预约逻辑与展示页面分开实现，src/reservation.py 只负责预约数据读写和过期释放，app/app.py 负责把座位状态、预约状态和统计结果展示给用户。")
    add_code_block(
        doc,
        """
def reserve_seat(reservations, seat_id, user_name):
    now = datetime.now()
    reservations[seat_id] = {
        "reserved_by": user_name,
        "reserved_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "expires_at": (now + timedelta(seconds=30)).strftime("%Y-%m-%d %H:%M:%S"),
    }

def release_expired_reservations(reservations):
    now = datetime.now()
    expired = []
    for seat_id, reservation in list(reservations.items()):
        expires_at = _parse_time(reservation.get("expires_at"))
        if expires_at and expires_at <= now:
            expired.append(seat_id)
            reservations.pop(seat_id, None)
    return expired
""",
    )
    add_image(doc, placeholders[2][0], 14.6, "图 5  预约逻辑代码截图占位")
    add_para(doc, "展示页面主程序读取 B 模块统一 JSON 后，先释放过期预约，再生成座位图、动态图、预约面板和统计视图。")
    add_code_block(
        doc,
        """
data = load_status_data()
seats = data.get("seats", {})
reservations = st.session_state.reservations
expired = release_expired_reservations(reservations)
table = build_status_table(seats, reservations)
counts = count_statuses(table)
seat_map = ensure_seat_map(PROJECT_ROOT, seats, reservations, get_reservation_view)
status_gif = ensure_status_gif(PROJECT_ROOT)
render_metrics(counts, reservations, len(seats))
render_reservation_panel(seats, reservations)
""",
    )
    add_image(doc, placeholders[3][0], 14.6, "图 6  展示页面代码截图占位")

    add_heading(doc, "实验结果", 1)
    add_heading(doc, "实验代码目录结构", 3)
    for item in [
        "src/detect.py 为目标检测代码，负责调用 YOLO26n 模型并输出检测结果。",
        "src/seat_status.py 为座位状态判断代码，负责 ROI 映射和状态规则判断。",
        "src/reservation.py 为预约模块代码，负责预约保存、取消预约和超时释放。",
        "app/app.py 为展示页面代码，负责 Streamlit 页面与用户交互。",
        "outputs/b_status/seat_runtime_status.json 为 B 模块统一输出的座位状态数据。",
    ]:
        add_para(doc, item)

    add_heading(doc, "项目运行", 3)
    add_para(doc, "运行项目时，先进入项目目录，再使用本项目的 Python 环境启动 Streamlit 页面。启动成功后浏览器访问 http://localhost:8501 即可查看演示系统。")
    add_code_block(
        doc,
        """
cd C:\\Users\\34484\\Desktop\\seat-monitor-system
C:\\Users\\34484\\Desktop\\seat-monitor-b\\python.exe -m streamlit run app\\app.py
""",
    )
    add_heading(doc, "座位平面图", 4)
    add_para(doc, "系统运行后，页面会根据统一 JSON 结果绘制座位平面图。当前演示画面包含 A01 至 A05 五个座位，其中 A02 被判断为疑似物品占座。")
    add_image(doc, PROJECT_ROOT / "outputs" / "c_assets" / "seat_map.png", 14.6, "图 7  座位平面图运行结果")

    add_heading(doc, "动态展示", 4)
    add_para(doc, "为了让答辩展示更加直观，系统同时生成动态图素材，用于展示座位状态随视频帧变化的过程。动态图中已经对人物面部区域进行马赛克处理，便于在课堂展示中保护隐私。")
    preview = first_frame_from_gif() or (ASSET_DIR / "status_demo_preview.png")
    add_image(doc, preview, 14.6, "图 8  动态演示画面首帧")

    add_heading(doc, "运行结果", 3)
    add_para(doc, "当前演示结果如下表所示。A02 因检测到遗留物品被判定为疑似物品占座，其余座位为空座并可预约。")
    add_para(doc, "这里需要特别说明：系统判断“占座”不是因为画面里有人，而是因为后段画面中该座位区域无人，同时持续检测到瓶子、书本等遗留物品，所以最终状态显示为疑似物品占座。")
    result_table = doc.add_table(rows=1, cols=5)
    result_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    result_table.style = "Table Grid"
    headers = ["座位", "最终状态", "是否可预约", "离开时间", "主要依据"]
    for idx, header in enumerate(headers):
        set_cell_text(result_table.rows[0].cells[idx], header, bold=True)
        shade_cell(result_table.rows[0].cells[idx], "E8E8E8")
    for seat_id, seat in seats.items():
        cells = result_table.add_row().cells
        objects = seat.get("detected_objects") or {}
        evidence = "当前无物品"
        if seat.get("has_object") and objects:
            top_objects = sorted(objects.items(), key=lambda item: item[1], reverse=True)[:3]
            evidence = "，".join(f"{name}({count})" for name, count in top_objects)
        values = [
            seat_id,
            seat.get("status_cn", seat.get("status", "")),
            "是" if seat.get("can_reserve") else "否",
            f"{float(seat.get('away_seconds', 0) or 0):.2f} 秒",
            evidence,
        ]
        for idx, value in enumerate(values):
            set_cell_text(cells[idx], value)
    for row in result_table.rows:
        for cell in row.cells:
            set_cell_margins(cell)

    if summary_rows:
        add_para(doc, "从状态汇总文件可以看出，A02 的判断依据主要来自 seat_object、bottle、book 等物品类别，与演示画面中的桌面遗留物品一致。")

    add_heading(doc, "总结", 1)
    add_para(
        doc,
        "本项目完成了从自习室视频输入、YOLO26n 目标检测、座位 ROI 映射、状态规则判断到网页预约展示的完整流程。系统能够将视觉检测结果转化为可理解、可展示、可预约的座位状态信息。"
    )
    add_para(
        doc,
        "目前系统仍属于课程项目演示版本，后续可以补充更多真实自习室视频样本，进一步优化 ROI 标定、占座阈值、误检处理和多摄像头融合，并接入数据库和管理员审核功能。"
    )

    doc.save(DOCX_PATH)
    force_text_colors_black(DOCX_PATH)
    CHECKLIST_PATH.write_text(
        "\n".join(
            [
                "# 需要手动补充清单（MediaPipe 样例优化版）",
                "",
                "1. 封面中的姓名、学号、专业年级、完成时间、评卷人。",
                "2. 将文档中的 4 张代码截图占位图替换成真实代码截图。",
                "3. 如果老师要求量化结果，可补充测试视频时长、测试帧数、误检案例和准确率统计。",
                "4. 若答辩现场使用新视频，请替换座位平面图、动态图和结果表。",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(DOCX_PATH)
    print(CHECKLIST_PATH)


if __name__ == "__main__":
    build_document()
