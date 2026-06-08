from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


STATUS_COLORS = {
    "empty": (34, 139, 86),
    "occupied": (37, 99, 235),
    "temporarily_away": (181, 118, 20),
    "object_only": (203, 64, 62),
    "suspected_long_absence": (160, 45, 45),
    "reserved": (109, 91, 208),
}

STATUS_LABELS = {
    "empty": "\u7a7a\u5ea7",
    "occupied": "\u4f7f\u7528\u4e2d",
    "temporarily_away": "\u4e34\u65f6\u79bb\u5f00",
    "object_only": "\u7591\u4f3c\u5360\u5ea7",
    "suspected_long_absence": "\u957f\u671f\u5360\u5ea7",
    "reserved": "\u5df2\u9884\u7ea6",
}


def ensure_seat_map(
    project_root: Path,
    seats: dict[str, dict[str, Any]],
    reservations: dict[str, dict[str, Any]],
    get_view,
) -> Path:
    output_path = project_root / "outputs" / "c_assets" / "seat_map.png"
    final_frame_path = project_root / "data" / "frames" / "demo" / "frame_34_93s.jpg"
    reference_path = final_frame_path if final_frame_path.exists() else project_root / "data" / "frames" / "demo" / "roi_reference.jpg"
    seats_path = project_root / "data" / "seats.json"
    if not reference_path.exists() or not seats_path.exists():
        return output_path

    image = Image.open(reference_path).convert("RGBA")
    overlay = Image.new("RGBA", image.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)
    roi_config = json.loads(seats_path.read_text(encoding="utf-8"))
    font = _load_font(34)
    small_font = _load_font(22)

    for seat_id, seat_info in roi_config.items():
        view = get_view(seat_id, seats.get(seat_id, {}), reservations)
        status = view.get("status", "empty")
        color = STATUS_COLORS.get(status, STATUS_COLORS["empty"])
        points = [tuple(point) for point in seat_info["points"]]
        draw.polygon(points, fill=(*color, 78), outline=(*color, 245))
        _draw_polyline(draw, points, (*color, 245), width=7)

        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        center = (int(sum(xs) / len(xs)), int(sum(ys) / len(ys)))
        _label(draw, center, f"{seat_id} {STATUS_LABELS.get(status, status)}", font, color)

        seconds = view.get("release_in_seconds")
        if status == "reserved" and seconds is not None:
            _label(draw, (center[0], center[1] + 42), f"{seconds}s", small_font, color)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    Image.alpha_composite(image, overlay).convert("RGB").save(output_path, quality=92)
    return output_path


def ensure_status_gif(project_root: Path) -> Path | None:
    output_path = project_root / "outputs" / "c_assets" / "status_demo.gif"
    video_path = project_root / "data" / "videos" / "demo.mp4"
    detection_path = project_root / "outputs" / "logs" / "demo_detections.json"
    seats_path = project_root / "data" / "seats.json"
    status_path = project_root / "outputs" / "b_status" / "seat_runtime_status.json"
    if not video_path.exists() or not detection_path.exists() or not seats_path.exists() or not status_path.exists():
        return _fallback_status_gif(project_root, output_path)

    detection_log = json.loads(detection_path.read_text(encoding="utf-8"))
    status_log = json.loads(status_path.read_text(encoding="utf-8"))
    seats = json.loads(seats_path.read_text(encoding="utf-8"))
    detection_by_frame = {item["frame_id"]: item for item in detection_log.get("frames", []) if item.get("frame_id") is not None}
    status_by_frame = {item["frame_id"]: item for item in status_log.get("frames", []) if item.get("frame_id") is not None}
    frame_ids = sorted(set(detection_by_frame) & set(status_by_frame))
    if not frame_ids:
        return _fallback_status_gif(project_root, output_path)

    sample_ids = _sample_ids(frame_ids, count=8)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return _fallback_status_gif(project_root, output_path)

    frames = []
    for frame_id in sample_ids:
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(frame_id - 1, 0))
        ok, frame = cap.read()
        if not ok:
            continue
        _pixelate_faces(frame, detection_by_frame.get(frame_id, {}).get("detections", []))
        _draw_status_overlay_cv(frame, seats, status_by_frame.get(frame_id, {}).get("seats", {}))
        image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        image.thumbnail((960, 540), Image.LANCZOS)
        canvas = Image.new("RGB", (960, 540), (246, 242, 234))
        canvas.paste(image, ((960 - image.width) // 2, (540 - image.height) // 2))
        frames.append(canvas)
    cap.release()

    if not frames:
        return _fallback_status_gif(project_root, output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        output_path,
        save_all=True,
        append_images=frames[1:],
        duration=650,
        loop=0,
        optimize=True,
    )
    return output_path


def _fallback_status_gif(project_root: Path, output_path: Path) -> Path | None:
    frames_dir = project_root / "outputs" / "seat_status" / "demo_frames"
    if not frames_dir.exists():
        return None
    frame_paths = sorted(frames_dir.glob("*_seat_status.jpg"))
    if not frame_paths:
        return None
    frames = []
    for path in frame_paths[:8]:
        image = Image.open(path).convert("RGB")
        image.thumbnail((960, 540), Image.LANCZOS)
        canvas = Image.new("RGB", (960, 540), (246, 242, 234))
        canvas.paste(image, ((960 - image.width) // 2, (540 - image.height) // 2))
        frames.append(canvas)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(output_path, save_all=True, append_images=frames[1:], duration=650, loop=0, optimize=True)
    return output_path


def video_codec_summary(video_path: Path) -> str:
    if not video_path.exists():
        return "\u672a\u627e\u5230\u89c6\u9891\u6587\u4ef6"
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return "\u89c6\u9891\u65e0\u6cd5\u6253\u5f00"
    fps = cap.get(cv2.CAP_PROP_FPS) or 0
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    cap.release()
    return f"{width}x{height}, {frames} frames, {fps:.1f} FPS"


def _draw_polyline(draw: ImageDraw.ImageDraw, points, color, width: int) -> None:
    for index, start in enumerate(points):
        draw.line([start, points[(index + 1) % len(points)]], fill=color, width=width)


def _label(draw: ImageDraw.ImageDraw, center, text: str, font, color) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = int(center[0] - text_w / 2)
    y = int(center[1] - text_h / 2)
    draw.rounded_rectangle(
        [x - 12, y - 8, x + text_w + 12, y + text_h + 8],
        radius=10,
        fill=(*color, 230),
    )
    draw.text((x, y - 2), text, fill=(255, 255, 255, 255), font=font)


def _load_font(size: int):
    candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def _sample_ids(frame_ids: list[int], count: int) -> list[int]:
    if len(frame_ids) <= count:
        return frame_ids
    indexes = [round(i * (len(frame_ids) - 1) / (count - 1)) for i in range(count)]
    return [frame_ids[index] for index in indexes]


def _pixelate_faces(frame, detections: list[dict[str, Any]]) -> None:
    height, width = frame.shape[:2]
    for detection in detections:
        if detection.get("class") != "person":
            continue
        x1, y1, x2, y2 = [int(v) for v in detection.get("bbox", [0, 0, 0, 0])]
        box_w = max(x2 - x1, 1)
        box_h = max(y2 - y1, 1)
        face_x1 = max(x1 + int(box_w * 0.18), 0)
        face_x2 = min(x2 - int(box_w * 0.18), width)
        face_y1 = max(y1, 0)
        face_y2 = min(y1 + int(box_h * 0.34), height)
        if face_x2 <= face_x1 or face_y2 <= face_y1:
            continue
        roi = frame[face_y1:face_y2, face_x1:face_x2]
        if roi.size == 0:
            continue
        small_w = max(6, roi.shape[1] // 12)
        small_h = max(6, roi.shape[0] // 12)
        small = cv2.resize(roi, (small_w, small_h), interpolation=cv2.INTER_LINEAR)
        mosaic = cv2.resize(small, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_NEAREST)
        frame[face_y1:face_y2, face_x1:face_x2] = mosaic


def _draw_status_overlay_cv(frame, seats: dict[str, Any], seat_status: dict[str, Any]) -> None:
    overlay = frame.copy()
    labels = []
    for seat_id, seat in seats.items():
        status = seat_status.get(seat_id, {}).get("status", "empty")
        color = STATUS_COLORS.get(status, STATUS_COLORS["empty"])
        bgr = (color[2], color[1], color[0])
        poly = np.array(seat["points"], dtype=np.int32)
        cv2.fillPoly(overlay, [poly], bgr)
        cv2.polylines(frame, [poly], True, bgr, 4)
        x, y = poly[:, 0].min(), poly[:, 1].min()
        labels.append((int(x), max(int(y) - 42, 4), f"{seat_id} {STATUS_LABELS.get(status, status)}", color))
    cv2.addWeighted(overlay, 0.18, frame, 0.82, 0, frame)
    _draw_chinese_labels(frame, labels)


def _draw_chinese_labels(frame, labels: list[tuple[int, int, str, tuple[int, int, int]]]) -> None:
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
    draw = ImageDraw.Draw(image)
    font = _load_font(28)
    for x, y, text, color in labels:
        bbox = draw.textbbox((0, 0), text, font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        draw.rounded_rectangle(
            [x, y, x + w + 22, y + h + 16],
            radius=8,
            fill=(*color, 230),
        )
        draw.text((x + 11, y + 6), text, fill=(255, 255, 255, 255), font=font)
    frame[:] = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)
