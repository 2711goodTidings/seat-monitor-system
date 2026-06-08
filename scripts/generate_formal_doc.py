from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont
import zipfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DELIVERABLE_DIR = PROJECT_ROOT / "deliverables"
ASSET_DIR = DELIVERABLE_DIR / "assets"

TITLE = "基于 YOLO26 的高校自习室座位监测与预约系统"
DOCX_PATH = DELIVERABLE_DIR / "基于YOLO26的高校自习室座位监测与预约系统_课程报告_宋体仿格式版.docx"
CHECKLIST_PATH = DELIVERABLE_DIR / "需要手动补充清单_仿格式版.md"
FONT = "宋体"


def set_font(run, size: float | None = None, bold: bool | None = None) -> None:
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run._element.rPr.rFonts.set(qn("w:ascii"), FONT)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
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
    if bold is not None:
        style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)


def add_paragraph(
    doc: Document,
    text: str = "",
    *,
    size: float = 10.5,
    bold: bool = False,
    align: WD_ALIGN_PARAGRAPH | None = None,
    first_line: bool = False,
    before: float = 0,
    after: float = 0,
) -> Any:
    paragraph = doc.add_paragraph()
    if align is not None:
        paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.5
    if first_line:
        paragraph.paragraph_format.first_line_indent = Pt(21)
    run = paragraph.add_run(text)
    set_font(run, size=size, bold=bold)
    return paragraph


def add_heading(doc: Document, text: str, level: int) -> None:
    paragraph = doc.add_heading(text, level=level)
    paragraph.paragraph_format.line_spacing = 1.5
    for run in paragraph.runs:
        set_font(run, size={1: 22, 2: 16, 3: 14}.get(level, 10.5), bold=True)


def set_cell_text(cell, text: str, *, size: float = 10.5, bold: bool = False) -> None:
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.line_spacing = 1.2
    run = paragraph.add_run(text)
    set_font(run, size=size, bold=bold)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top: int = 120, start: int = 120, bottom: int = 120, end: int = 120) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin_name, value in {"top": top, "start": start, "bottom": bottom, "end": end}.items():
        node = tc_mar.find(qn(f"w:{margin_name}"))
        if node is None:
            node = OxmlElement(f"w:{margin_name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def load_status() -> dict[str, Any]:
    path = PROJECT_ROOT / "outputs" / "b_status" / "seat_runtime_status.json"
    if not path.exists():
        return {"model": "【需手动补充：模型文件】", "seats": {}, "rules": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def load_summary_rows() -> list[dict[str, str]]:
    path = PROJECT_ROOT / "outputs" / "seat_status" / "demo_seat_summary.csv"
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def first_frame_from_gif() -> Path | None:
    gif_path = PROJECT_ROOT / "outputs" / "c_assets" / "status_demo.gif"
    if not gif_path.exists():
        return None
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    preview = ASSET_DIR / "status_demo_preview_formal.png"
    with Image.open(gif_path) as img:
        img.seek(0)
        img.convert("RGB").save(preview)
    return preview


def load_placeholder_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/simhei.ttf" if bold else "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def draw_wrapped(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont, width: int, fill: tuple[int, int, int]) -> int:
    x, y = xy
    line = ""
    for char in text:
        test = line + char
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= width or not line:
            line = test
        else:
            draw.text((x, y), line, font=font, fill=fill)
            y += 42
            line = char
    if line:
        draw.text((x, y), line, font=font, fill=fill)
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
    title_font = load_placeholder_font(42, bold=True)
    body_font = load_placeholder_font(28)
    mono_font = load_placeholder_font(24)
    output: list[tuple[Path, str]] = []
    for filename, title, instruction in items:
        path = ASSET_DIR / filename
        image = Image.new("RGB", (1400, 820), (250, 250, 250))
        draw = ImageDraw.Draw(image)
        draw.rectangle((34, 34, 1366, 786), outline=(38, 38, 38), width=4)
        draw.rectangle((64, 78, 1336, 190), fill=(235, 235, 235), outline=(160, 160, 160), width=2)
        draw.text((95, 112), title, font=title_font, fill=(0, 0, 0))
        y = draw_wrapped(draw, (94, 230), instruction, body_font, 1200, (30, 30, 30))
        y += 22
        draw.text((94, y), "后续操作：用真实代码截图替换本占位图", font=body_font, fill=(0, 0, 0))
        y += 70
        code_lines = [
            "01  # code screenshot placeholder",
            "02  def main():",
            "03      load_input_data()",
            "04      run_project_logic()",
            "05      save_or_render_result()",
        ]
        draw.rectangle((94, y, 1306, y + 210), fill=(255, 255, 255), outline=(180, 180, 180), width=2)
        for index, code in enumerate(code_lines):
            draw.text((124, y + 26 + index * 34), code, font=mono_font, fill=(80, 80, 80))
        image.save(path, quality=95)
        output.append((path, title))
    return output


def add_image_if_exists(doc: Document, path: Path, width_cm: float, caption: str) -> None:
    if not path.exists():
        add_paragraph(doc, f"{caption}：【需手动补充：图片文件 {path.name}】", first_line=True)
        return
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    add_paragraph(doc, caption, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)


def force_docx_text_colors_black(path: Path) -> None:
    temp_path = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path, "r") as source, zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename.startswith("word/") and item.filename.endswith(".xml"):
                text = data.decode("utf-8", errors="ignore")
                text = __import__("re").sub(r'(w:color\s+w:val=")([^"]+)(")', r"\g<1>000000\3", text)
                data = text.encode("utf-8")
            target.writestr(item, data)
    temp_path.replace(path)


def build_document() -> None:
    DELIVERABLE_DIR.mkdir(parents=True, exist_ok=True)
    data = load_status()
    seats = data.get("seats", {})
    summary_rows = load_summary_rows()

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.175)
    section.right_margin = Cm(3.175)

    set_style_font(doc.styles["Normal"], 10.5)
    set_style_font(doc.styles["Heading 1"], 22, True)
    set_style_font(doc.styles["Heading 2"], 16, True)
    set_style_font(doc.styles["Heading 3"], 14, True)

    for _ in range(4):
        doc.add_paragraph()
    add_paragraph(doc, "中 南 财 经 政 法 大 学", size=26, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
    add_paragraph(doc, "（课程项目设计）", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
    add_paragraph(doc, f"项目名称      {TITLE}", size=14, after=4)
    add_paragraph(doc, "课程名称      计算机视觉与模式识别", size=14, after=4)
    add_paragraph(doc, "完成时间      【需手动补充：完成时间】", size=14, after=4)
    add_paragraph(doc, "专业年级      【需手动补充：专业、年级、班级】", size=14, after=18)

    table = doc.add_table(rows=2, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    cover_rows = [
        ["姓  名", "【A同学】", "【B同学】", "【C同学】", "成  绩", ""],
        ["学  号", "【学号】", "【学号】", "【学号】", "评卷人", ""],
    ]
    for row_data, row in zip(cover_rows, table.rows):
        for text, cell in zip(row_data, row.cells):
            set_cell_text(cell, text, size=10.5)
            set_cell_margins(cell)

    doc.add_page_break()

    add_heading(doc, "项目介绍", 1)
    add_heading(doc, "背景", 2)
    add_paragraph(
        doc,
        "随着高校自习室使用频率不断提高，座位资源紧张和物品占座现象较为常见。传统管理方式主要依赖人工巡查，存在实时性不足、统计不方便、提醒不及时等问题。"
        "本项目以自习室固定机位视频为输入，结合目标检测、座位区域映射、状态规则判断和预约展示界面，实现对座位使用情况的自动监测与可视化管理。",
        first_line=True,
    )
    add_heading(doc, "系统功能概述", 2)
    add_paragraph(
        doc,
        "系统围绕“检测、判断、展示、预约”四个环节展开：A 模块负责视频目标检测和座位区域配置；B 模块负责将检测结果转换为统一 JSON 状态数据；"
        "C 模块负责读取状态数据，在 Streamlit 页面中展示座位平面图、动态图、统计信息，并提供预约、取消预约和超时释放等功能。",
        first_line=True,
    )
    add_heading(doc, "模型概述", 2)
    add_paragraph(
        doc,
        "本项目采用 YOLO26n 作为演示检测模型。YOLO 系列模型属于单阶段目标检测方法，能够在一张图像中同时完成目标类别判断和目标位置回归。"
        "在本项目场景中，模型主要用于检测人、书本、水杯、瓶子、电脑等与座位占用相关的目标，再结合预先标定的座位 ROI 区域，将检测框映射到 A01 至 A05 等具体座位。",
        first_line=True,
    )
    add_heading(doc, "主要工具库说明", 2)
    tool_lines = [
        "ultralytics：用于加载 YOLO26n 权重并完成视频帧目标检测。",
        "OpenCV：用于读取视频、抽帧、绘制检测框和生成演示视频。",
        "Pandas/JSON：用于保存座位状态汇总表和模块间统一数据文件。",
        "Streamlit：用于实现答辩展示页面和座位预约交互。",
        "python-docx / PowerPoint 生成工具：用于整理课程报告和答辩演示稿。",
    ]
    for line in tool_lines:
        add_paragraph(doc, line, first_line=True)

    add_heading(doc, "实验方案", 1)
    plan_paragraphs = [
        (
            "数据采集和预处理：项目使用固定视角下的自习室演示视频作为输入。首先根据视频画面标定每个座位的 ROI 区域，"
            "并将座位编号与区域坐标写入配置文件，使后续检测结果能够准确对应到具体座位。"
        ),
        (
            "目标检测：程序逐帧读取视频画面，调用 YOLO26n 对画面中的人和随身物品进行检测。检测结果包含类别、置信度和目标框坐标，"
            "系统会根据目标框中心点或与 ROI 的重叠情况，将目标归属到某一个座位区域。"
        ),
        (
            "状态判断：系统将座位状态分为空座、有人使用、临时离开、疑似物品占座等类型。若某座位没有检测到人但持续检测到书本、瓶子等物品，"
            "则会进入疑似占座状态；若已预约座位超过设定时间未继续使用，则由预约模块自动释放。"
        ),
        (
            "展示与预约：C 模块读取 B 模块输出的 JSON 文件，在网页中展示座位平面图、当前状态、可预约情况和统计数据。"
            "用户可以选择空座进行预约，也可以取消预约，系统会根据规则实时更新状态。"
        ),
        (
            "模型评估和优化：本项目主要面向课程展示，因此重点验证从检测结果到座位状态再到预约页面的完整流程。"
            "后续可通过补充更多真实自习室视频、提高 ROI 标定精度、调整占座阈值等方式进一步优化系统稳定性。"
        ),
    ]
    for paragraph in plan_paragraphs:
        add_paragraph(doc, paragraph, first_line=True)

    add_heading(doc, "程序实现", 1)
    implementation = [
        "src/detect.py：负责调用 YOLO26n 模型处理视频，输出目标检测结果。",
        "src/seat_status.py：负责根据座位 ROI 和检测对象生成座位状态。",
        "src/read_b_input.py：负责读取 B 模块统一 JSON 数据，供 C 模块展示使用。",
        "src/reservation.py：负责保存预约记录、取消预约和释放超时预约。",
        "app/app.py：负责 Streamlit 页面展示，包括座位平面图、动态图、统计卡片和预约操作。",
    ]
    for line in implementation:
        add_paragraph(doc, line, first_line=True)
    add_paragraph(
        doc,
        "以下位置用于放置关键代码截图。提交前请将占位图替换为对应文件中的真实代码截图，便于老师查看核心实现。",
        first_line=True,
    )
    for image_path, title in create_code_placeholder_images():
        add_image_if_exists(doc, image_path, 13.8, f"图  代码截图占位：{title}")

    add_heading(doc, "实验结果", 1)
    add_heading(doc, "输入图像", 3)
    add_paragraph(
        doc,
        "实验输入为固定机位拍摄的自习室视频，画面中包含前排 5 个座位。系统对 A01 至 A05 分别进行 ROI 标定，"
        "并在演示视频中持续分析每个座位是否有人、是否有遗留物品以及是否可以预约。",
        first_line=True,
    )
    add_image_if_exists(doc, PROJECT_ROOT / "outputs" / "c_assets" / "seat_map.png", 14.2, "图 1  座位区域识别与状态展示")
    add_heading(doc, "输出结果", 3)
    add_paragraph(
        doc,
        f"当前演示模型文件为 {data.get('model', '【需手动补充】')}。在当前演示结果中，A02 被判断为疑似物品占座，其余座位为空座并可预约。"
        "该结果说明系统能够将视频检测结果转化为面向管理和预约的座位状态信息。",
        first_line=True,
    )

    result_table = doc.add_table(rows=1, cols=5)
    result_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    result_table.style = "Table Grid"
    headers = ["座位", "最终状态", "是否可预约", "离开时间", "主要依据"]
    for idx, header in enumerate(headers):
        set_cell_text(result_table.rows[0].cells[idx], header, bold=True)
        shade_cell(result_table.rows[0].cells[idx], "D9EAD3")
    for seat_id, seat in seats.items():
        cells = result_table.add_row().cells
        objects = seat.get("detected_objects") or {}
        if objects:
            top_objects = sorted(objects.items(), key=lambda item: item[1], reverse=True)[:3]
            evidence = "，".join(f"{name}({count})" for name, count in top_objects)
        else:
            evidence = "当前无物品"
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

    preview = first_frame_from_gif() or (ASSET_DIR / "status_demo_preview.png")
    add_image_if_exists(doc, preview, 13.8, "图 2  动态演示画面首帧")

    if summary_rows:
        add_paragraph(
            doc,
            "从汇总文件可以看到，A02 的检测依据主要包括 seat_object、bottle、book 等物品类别；这与画面中桌面遗留物品的现象一致。",
            first_line=True,
        )

    add_heading(doc, "总结", 1)
    add_paragraph(
        doc,
        "本项目完成了从自习室视频输入、YOLO26n 目标检测、座位 ROI 映射、状态规则判断到网页预约展示的完整流程。"
        "系统能够较直观地呈现空座、疑似占座和可预约状态，适合作为高校自习室座位管理的课程设计原型。",
        first_line=True,
    )
    add_paragraph(
        doc,
        "目前系统仍属于演示版本，后续可在真实场景中补充更多视频样本，并进一步优化光照变化、遮挡、人脸隐私保护、占座时长阈值和多摄像头部署等问题。",
        first_line=True,
    )

    doc.save(DOCX_PATH)
    force_docx_text_colors_black(DOCX_PATH)

    CHECKLIST_PATH.write_text(
        "\n".join(
            [
                "# 需要手动补充清单（仿格式版）",
                "",
                "1. 封面中的 A/B/C 同学姓名、学号、专业年级、完成时间。",
                "2. 如果老师要求，补充课程名称、任课教师、评卷人信息。",
                "3. 如果答辩现场有新的测试视频，替换实验结果中的截图和识别结果。",
                "4. 如果老师要求量化指标，可补充准确率、误检案例、测试视频时长等统计。",
                "",
            ]
        ),
        encoding="utf-8",
    )

    print(DOCX_PATH)
    print(CHECKLIST_PATH)


if __name__ == "__main__":
    build_document()
