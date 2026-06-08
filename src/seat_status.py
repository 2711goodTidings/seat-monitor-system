from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OBJECT_CLASSES = {"backpack", "handbag", "book", "laptop", "cell phone", "cup", "bottle"}
STATUS_TEXT = {
    "occupied": "有人使用",
    "object_only": "疑似物品占座",
    "empty": "空座",
}
STATUS_COLOR = {
    "occupied": (0, 0, 255),
    "object_only": (0, 165, 255),
    "empty": (0, 180, 0),
}


def resolve_path(path_text: str) -> Path:
    path = Path(path_text)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)


def save_json(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def point_in_polygon(point: tuple[float, float], polygon: list[list[float]]) -> bool:
    x, y = point
    inside = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        crosses = (yi > y) != (yj > y)
        if crosses:
            x_on_edge = (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi
            if x < x_on_edge:
                inside = not inside
        j = i
    return inside


def polygon_bbox(polygon: list[list[float]]) -> tuple[float, float, float, float]:
    xs = [point[0] for point in polygon]
    ys = [point[1] for point in polygon]
    return min(xs), min(ys), max(xs), max(ys)


def polygon_center(polygon: list[list[float]]) -> tuple[float, float]:
    return (
        sum(point[0] for point in polygon) / len(polygon),
        sum(point[1] for point in polygon) / len(polygon),
    )


def shrink_polygon(polygon: list[list[float]], ratio: float) -> list[list[float]]:
    cx, cy = polygon_center(polygon)
    return [
        [cx + (point[0] - cx) * ratio, cy + (point[1] - cy) * ratio]
        for point in polygon
    ]


def bbox_intersection_ratio(bbox: list[float], polygon: list[list[float]]) -> float:
    px1, py1, px2, py2 = polygon_bbox(polygon)
    x1, y1, x2, y2 = bbox
    ix1 = max(x1, px1)
    iy1 = max(y1, py1)
    ix2 = min(x2, px2)
    iy2 = min(y2, py2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    roi_area = max((px2 - px1) * (py2 - py1), 1.0)
    return ((ix2 - ix1) * (iy2 - iy1)) / roi_area


def find_seat_by_point(point: tuple[float, float], seats: dict[str, Any]) -> str | None:
    for seat_id, seat_info in seats.items():
        if point_in_polygon(point, seat_info["points"]):
            return seat_id
    return None


def find_person_seat(detection: dict[str, Any], seats: dict[str, Any]) -> str | None:
    x1, y1, x2, y2 = detection["bbox"]
    x_center = (x1 + x2) / 2
    candidate_points = [
        (x_center, y2),
        (x_center, y1 + (y2 - y1) * 0.75),
        tuple(detection["center"]),
    ]
    for point in candidate_points:
        seat_id = find_seat_by_point(point, seats)
        if seat_id:
            return seat_id

    best_seat = None
    best_ratio = 0.0
    for seat_id, seat_info in seats.items():
        ratio = bbox_intersection_ratio(detection["bbox"], seat_info["points"])
        if ratio > best_ratio:
            best_ratio = ratio
            best_seat = seat_id
    return best_seat if best_ratio >= 0.12 else None


def object_is_in_other_seat_core(
    point: tuple[float, float],
    direct_seat: str | None,
    occupied_seats: set[str],
    seats: dict[str, Any],
) -> bool:
    if not direct_seat or direct_seat in occupied_seats:
        return False
    core_polygon = shrink_polygon(seats[direct_seat]["points"], 0.52)
    return point_in_polygon(point, core_polygon)


def find_nearby_occupied_seat(
    point: tuple[float, float],
    occupied_seats: set[str],
    seats: dict[str, Any],
) -> str | None:
    nearest_seat = None
    nearest_distance = float("inf")

    for seat_id in occupied_seats:
        polygon = seats[seat_id]["points"]
        cx, cy = polygon_center(polygon)
        x1, y1, x2, y2 = polygon_bbox(polygon)
        width = max(x2 - x1, 1.0)
        height = max(y2 - y1, 1.0)
        distance = math.hypot(point[0] - cx, point[1] - cy)
        max_distance = max(width * 0.95, height * 0.85)
        if distance <= max_distance and distance < nearest_distance:
            nearest_distance = distance
            nearest_seat = seat_id

    return nearest_seat


def resolve_object_seat(
    detection: dict[str, Any],
    direct_seat: str | None,
    frame_status: dict[str, Any],
    seats: dict[str, Any],
) -> str | None:
    point = tuple(detection["center"])
    occupied_seats = {
        seat_id
        for seat_id, info in frame_status.items()
        if info["person"]
    }

    if not occupied_seats:
        return direct_seat
    if direct_seat in occupied_seats:
        return direct_seat
    if object_is_in_other_seat_core(point, direct_seat, occupied_seats, seats):
        return direct_seat

    nearby_occupied_seat = find_nearby_occupied_seat(point, occupied_seats, seats)
    return nearby_occupied_seat or direct_seat


def read_video_frame(video_path: Path, frame_id: int) -> np.ndarray | None:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return None
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(frame_id - 1, 0))
    ok, frame = cap.read()
    cap.release()
    return frame if ok else None


def table_region_mask(shape: tuple[int, int], polygon: list[list[float]], table_ratio: float = 0.52) -> np.ndarray:
    height, width = shape
    mask = np.zeros((height, width), dtype=np.uint8)
    points = np.array(polygon, dtype=np.int32)
    cv2.fillPoly(mask, [points], 255)

    _, y1, _, y2 = polygon_bbox(polygon)
    table_top = int(y1 + (y2 - y1) * table_ratio)
    table_mask = np.zeros((height, width), dtype=np.uint8)
    table_mask[table_top: int(y2) + 1, :] = 255
    return cv2.bitwise_and(mask, table_mask)


def detect_static_objects(
    video_path: Path,
    detections_log: dict[str, Any],
    seats: dict[str, Any],
    eligible_seats: set[str] | None = None,
    min_area: int = 850,
    diff_threshold: int = 28,
) -> dict[int, list[dict[str, Any]]]:
    frames = detections_log.get("frames", [])
    if not frames:
        return {}

    reference_frame_id = frames[0].get("frame_id", 1)
    reference = read_video_frame(video_path, reference_frame_id)
    if reference is None:
        return {}

    reference_blur = cv2.GaussianBlur(reference, (5, 5), 0)
    static_objects_by_frame: dict[int, list[dict[str, Any]]] = {}

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {}

    frame_ids = sorted(item.get("frame_id") for item in frames if item.get("frame_id") is not None)
    for frame_id in frame_ids:
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(frame_id - 1, 0))
        ok, frame = cap.read()
        if not ok:
            continue

        frame_blur = cv2.GaussianBlur(frame, (5, 5), 0)
        diff = cv2.absdiff(reference_blur, frame_blur)
        gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, diff_threshold, 255, cv2.THRESH_BINARY)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

        static_detections: list[dict[str, Any]] = []
        for seat_id, seat_info in seats.items():
            if eligible_seats is not None and seat_id not in eligible_seats:
                continue

            mask = table_region_mask(gray.shape, seat_info["points"])
            seat_diff = cv2.bitwise_and(binary, mask)
            contours, _ = cv2.findContours(seat_diff, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                continue

            contour = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(contour)
            if area < min_area:
                continue

            x, y, w, h = cv2.boundingRect(contour)
            static_detections.append(
                {
                    "class": "seat_object",
                    "confidence": round(min(area / 5000.0, 0.99), 4),
                    "bbox": [float(x), float(y), float(x + w), float(y + h)],
                    "center": [round(x + w / 2, 2), round(y + h / 2, 2)],
                    "seat_id": seat_id,
                    "source": "static_roi_diff",
                }
            )

        if static_detections:
            static_objects_by_frame[frame_id] = static_detections

    cap.release()
    return static_objects_by_frame


def count_person_frames_by_seat(detections_log: dict[str, Any], seats: dict[str, Any]) -> dict[str, int]:
    counts = {seat_id: 0 for seat_id in seats}
    for frame in detections_log.get("frames", []):
        frame_seats = set()
        for detection in frame.get("detections", []):
            if detection.get("class") != "person":
                continue
            seat_id = find_person_seat(detection, seats)
            if seat_id:
                frame_seats.add(seat_id)

        for seat_id in frame_seats:
            counts[seat_id] += 1

    return counts


def summarize_tail_status(
    frame_results: list[dict[str, Any]],
    seat_id: str,
    final_window_frames: int,
) -> tuple[str, dict[str, int]]:
    tail = frame_results[-final_window_frames:] if final_window_frames > 0 else frame_results
    counts = {"occupied": 0, "object_only": 0, "empty": 0}
    for frame in tail:
        status = frame["seats"][seat_id]["status"]
        counts[status] = counts.get(status, 0) + 1

    if counts["occupied"] > 0:
        return "occupied", counts
    if counts["object_only"] > 0:
        return "object_only", counts
    return "empty", counts


def classify_frames(
    detections_log: dict[str, Any],
    seats: dict[str, Any],
    object_classes: set[str],
    occupied_threshold: int,
    object_threshold: int,
    occupied_min_ratio: float,
    object_min_ratio: float,
    static_objects_by_frame: dict[int, list[dict[str, Any]]] | None = None,
    final_window_frames: int = 45,
) -> dict[str, Any]:
    seat_stats = {
        seat_id: {
            "person_frames": 0,
            "object_frames": 0,
            "empty_frames": 0,
            "object_presence_frames": 0,
            "detected_objects": {},
        }
        for seat_id in seats
    }
    frame_results = []

    for frame in detections_log.get("frames", []):
        frame_status = {
            seat_id: {"status": "empty", "person": [], "objects": []}
            for seat_id in seats
        }

        object_detections = []

        for detection in frame.get("detections", []):
            class_name = detection.get("class", "")
            if class_name == "person":
                seat_id = find_person_seat(detection, seats)
                if seat_id:
                    frame_status[seat_id]["person"].append(detection)
            elif class_name in object_classes:
                object_detections.append(detection)

        frame_id = frame.get("frame_id")
        object_detections.extend((static_objects_by_frame or {}).get(frame_id, []))

        for detection in object_detections:
            direct_seat = detection.get("seat_id") or find_seat_by_point(tuple(detection["center"]), seats)
            seat_id = resolve_object_seat(detection, direct_seat, frame_status, seats)
            if seat_id:
                frame_status[seat_id]["objects"].append(detection)

        simplified = {}
        for seat_id, info in frame_status.items():
            if info["objects"]:
                seat_stats[seat_id]["object_presence_frames"] += 1
                for detected_object in info["objects"]:
                    object_name = detected_object["class"]
                    object_counts = seat_stats[seat_id]["detected_objects"]
                    object_counts[object_name] = object_counts.get(object_name, 0) + 1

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
                "object_sources": [item.get("source", "yolo") for item in info["objects"]],
            }

        frame_results.append(
            {
                "frame_id": frame.get("frame_id"),
                "timestamp": frame.get("timestamp"),
                "seats": simplified,
            }
        )

    processed_frames = len(frame_results)
    effective_occupied_threshold = max(occupied_threshold, math.ceil(processed_frames * occupied_min_ratio))
    effective_object_threshold = max(object_threshold, math.ceil(processed_frames * object_min_ratio))

    summary = {}
    for seat_id, stats in seat_stats.items():
        final_status, tail_status_counts = summarize_tail_status(frame_results, seat_id, final_window_frames)

        summary[seat_id] = {
            **stats,
            "final_status": final_status,
            "final_status_cn": STATUS_TEXT[final_status],
            "tail_status_counts": tail_status_counts,
        }

    return {
        "processed_frames": processed_frames,
        "thresholds": {
            "occupied_frames": effective_occupied_threshold,
            "object_frames": effective_object_threshold,
            "occupied_min_ratio": occupied_min_ratio,
            "object_min_ratio": object_min_ratio,
            "final_window_frames": final_window_frames,
        },
        "summary": summary,
        "frames": frame_results,
    }


def draw_status_overlay(frame: np.ndarray, seats: dict[str, Any], seat_status: dict[str, Any]) -> np.ndarray:
    overlay = frame.copy()
    output = frame.copy()

    for seat_id, seat_info in seats.items():
        status = seat_status.get(seat_id, {}).get("status", "empty")
        color = STATUS_COLOR[status]
        polygon = np.array(seat_info["points"], dtype=np.int32)

        cv2.fillPoly(overlay, [polygon], color)
        cv2.polylines(output, [polygon], True, color, 3)

        x1, y1, _, _ = polygon_bbox(seat_info["points"])
        label = f"{seat_id} {status}"
        text_origin = (int(x1), max(int(y1) - 8, 22))
        (text_w, text_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.62, 2)
        cv2.rectangle(
            output,
            (text_origin[0], text_origin[1] - text_h - 8),
            (text_origin[0] + text_w + 8, text_origin[1] + 4),
            color,
            -1,
        )
        cv2.putText(
            output,
            label,
            (text_origin[0] + 4, text_origin[1] - 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.62,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

    cv2.addWeighted(overlay, 0.18, output, 0.82, 0, output)
    return output


def render_video(
    video_path: Path,
    detections_log: dict[str, Any],
    status_result: dict[str, Any],
    seats: dict[str, Any],
    output_path: Path,
    frames_dir: Path,
    sample_count: int,
) -> None:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 25.0
    skip_frames = int(detections_log.get("video", {}).get("skip_frames", 1)) or 1
    output_fps = max(fps / skip_frames, 1.0)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old_frame in frames_dir.glob("*_seat_status.jpg"):
        old_frame.unlink()

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        output_fps,
        (width, height),
    )

    status_by_frame = {
        item["frame_id"]: item["seats"]
        for item in status_result["frames"]
        if item.get("frame_id") is not None
    }
    frame_ids = list(status_by_frame)
    sample_ids = choose_sample_frame_ids(frame_ids, status_result, sample_count)

    read_frame_id = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break

        read_frame_id += 1
        if read_frame_id not in status_by_frame:
            continue

        drawn = draw_status_overlay(frame, seats, status_by_frame[read_frame_id])
        writer.write(drawn)
        if read_frame_id in sample_ids:
            cv2.imwrite(str(frames_dir / f"frame_{read_frame_id:06d}_seat_status.jpg"), drawn)

    cap.release()
    writer.release()


def choose_sample_frame_ids(frame_ids: list[int], status_result: dict[str, Any], sample_count: int) -> set[int]:
    if sample_count <= 0 or not frame_ids:
        return set()

    final_occupied_seats = {
        seat_id
        for seat_id, item in status_result.get("summary", {}).items()
        if item.get("final_status") == "occupied"
    }
    occupied_ids = []
    for frame in status_result["frames"]:
        seats = frame.get("seats", {})
        if final_occupied_seats and any(
            seat_id in final_occupied_seats and item.get("status") == "occupied"
            for seat_id, item in seats.items()
        ):
            occupied_ids.append(frame["frame_id"])

    candidates = occupied_ids or frame_ids
    if len(candidates) <= sample_count:
        return set(candidates)

    indexes = np.linspace(0, len(candidates) - 1, sample_count, dtype=int)
    return {candidates[index] for index in indexes}


def write_summary_csv(summary: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "seat_id",
                "final_status",
                "final_status_cn",
                "person_frames",
                "object_only_frames",
                "object_presence_frames",
                "detected_objects",
                "empty_frames",
            ]
        )
        for seat_id, item in summary.items():
            writer.writerow(
                [
                    seat_id,
                    item["final_status"],
                    item["final_status_cn"],
                    item["person_frames"],
                    item["object_frames"],
                    item["object_presence_frames"],
                    json.dumps(item["detected_objects"], ensure_ascii=False),
                    item["empty_frames"],
                ]
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Map YOLO detections to seat states and render a demo video.")
    parser.add_argument("--detections", default="outputs/logs/demo_detections.json", help="Detection JSON from detect.py.")
    parser.add_argument("--video", default="data/videos/demo.mov", help="Original video for rendering seat status overlays.")
    parser.add_argument("--seats", default="data/seats.json", help="Seat ROI config JSON.")
    parser.add_argument("--output-dir", default="outputs/seat_status", help="Directory for seat status outputs.")
    parser.add_argument("--occupied-threshold", type=int, default=2, help="Absolute minimum person frames for final occupied status.")
    parser.add_argument("--object-threshold", type=int, default=2, help="Absolute minimum object frames for final object-only status.")
    parser.add_argument("--occupied-min-ratio", type=float, default=0.15, help="Minimum ratio of processed frames with a person for final occupied status.")
    parser.add_argument("--object-min-ratio", type=float, default=0.08, help="Minimum ratio of processed frames with objects for final object-only status.")
    parser.add_argument("--final-window-frames", type=int, default=45, help="Use the last N processed frames to decide final status.")
    parser.add_argument("--no-static-object", action="store_true", help="Disable fixed-camera static object detection.")
    parser.add_argument("--static-min-area", type=int, default=850, help="Minimum changed table-region area for static seat objects.")
    parser.add_argument("--static-diff-threshold", type=int, default=28, help="Pixel difference threshold for static seat objects.")
    parser.add_argument("--static-eligible-person-frames", type=int, default=60, help="Only seats with at least this many person frames use static object detection.")
    parser.add_argument("--sample-count", type=int, default=5, help="Number of status screenshots to save.")
    parser.add_argument("--no-video", action="store_true", help="Only write JSON and CSV outputs.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    detections_path = resolve_path(args.detections)
    video_path = resolve_path(args.video)
    seats_path = resolve_path(args.seats)
    output_dir = resolve_path(args.output_dir)

    detections_log = load_json(detections_path)
    seats = load_json(seats_path)
    stem = detections_path.stem.replace("_detections", "")
    static_objects_by_frame = {}
    eligible_static_seats: set[str] = set()
    if not args.no_static_object:
        person_frame_counts = count_person_frames_by_seat(detections_log, seats)
        eligible_static_seats = {
            seat_id
            for seat_id, count in person_frame_counts.items()
            if count >= args.static_eligible_person_frames
        }
        static_objects_by_frame = detect_static_objects(
            video_path=video_path,
            detections_log=detections_log,
            seats=seats,
            eligible_seats=eligible_static_seats,
            min_area=args.static_min_area,
            diff_threshold=args.static_diff_threshold,
        )

    status_result = classify_frames(
        detections_log=detections_log,
        seats=seats,
        object_classes=DEFAULT_OBJECT_CLASSES,
        occupied_threshold=args.occupied_threshold,
        object_threshold=args.object_threshold,
        occupied_min_ratio=args.occupied_min_ratio,
        object_min_ratio=args.object_min_ratio,
        static_objects_by_frame=static_objects_by_frame,
        final_window_frames=args.final_window_frames,
    )
    status_result.update(
        {
            "model": detections_log.get("model", "unknown"),
            "source_log": str(detections_path),
            "source_video": str(video_path),
            "seats_config": str(seats_path),
            "rule": "YOLO detections are mapped to seat ROI; fixed-camera static object detection supplements flat books left on desks; final_status is decided by the last processed frames.",
            "static_object_detection": {
                "enabled": not args.no_static_object,
                "detected_frame_count": len(static_objects_by_frame),
                "eligible_seats": sorted(eligible_static_seats),
                "min_area": args.static_min_area,
                "diff_threshold": args.static_diff_threshold,
            },
        }
    )

    json_path = output_dir / f"{stem}_seat_status.json"
    csv_path = output_dir / f"{stem}_seat_summary.csv"
    save_json(status_result, json_path)
    write_summary_csv(status_result["summary"], csv_path)

    if not args.no_video:
        render_video(
            video_path=video_path,
            detections_log=detections_log,
            status_result=status_result,
            seats=seats,
            output_path=output_dir / f"{stem}_seat_status.mp4",
            frames_dir=output_dir / f"{stem}_frames",
            sample_count=args.sample_count,
        )

    print(f"Seat status JSON: {json_path}")
    print(f"Seat summary CSV: {csv_path}")
    if not args.no_video:
        print(f"Seat status video: {output_dir / f'{stem}_seat_status.mp4'}")
    print(
        "Effective thresholds: "
        f"occupied_frames>={status_result['thresholds']['occupied_frames']}, "
        f"object_frames>={status_result['thresholds']['object_frames']}"
    )
    for seat_id, item in status_result["summary"].items():
        print(
            f"{seat_id}: {item['final_status']} "
            f"(person_frames={item['person_frames']}, object_frames={item['object_frames']})"
        )


if __name__ == "__main__":
    main()
