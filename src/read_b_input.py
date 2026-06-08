import argparse
import json
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_INPUT = PROJECT_ROOT / "outputs" / "seat_status" / "demo_seat_status.json"
FALLBACK_INPUT = PROJECT_ROOT / "outputs_seat_status_demo_seat_status.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs" / "b_status" / "seat_runtime_status.json"

STATUS_CN = {
    "empty": "空座",
    "occupied": "有人使用",
    "temporarily_away": "临时离开",
    "object_only": "疑似物品占座",
    "suspected_long_absence": "疑似长期占座",
}


def load_json(path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def resolve_input(path_text):
    if path_text:
        path = Path(path_text)
        return path if path.is_absolute() else PROJECT_ROOT / path

    if DEFAULT_INPUT.exists():
        return DEFAULT_INPUT
    return FALLBACK_INPUT


def get_status(raw_status, away_seconds, away_threshold, long_absence_threshold):
    if raw_status == "occupied":
        return "occupied"

    if raw_status == "empty":
        return "empty"

    if raw_status == "object_only":
        if away_seconds >= long_absence_threshold:
            return "suspected_long_absence"
        if away_seconds >= away_threshold:
            return "object_only"
        return "temporarily_away"

    return raw_status


def build_b_output(a_data, fps, away_threshold, long_absence_threshold):
    summary = a_data["summary"]
    frames = a_data["frames"]
    seat_ids = list(summary.keys())

    object_streak = {seat_id: 0 for seat_id in seat_ids}
    away_start_frame = {seat_id: None for seat_id in seat_ids}

    b_frames = []

    for frame in frames:
        frame_result = {
            "frame_id": frame.get("frame_id"),
            "timestamp": frame.get("timestamp"),
            "seats": {},
        }

        for seat_id in seat_ids:
            raw_info = frame["seats"].get(seat_id, {})
            raw_status = raw_info.get("status", "empty")

            if raw_status == "object_only":
                object_streak[seat_id] += 1
                if away_start_frame[seat_id] is None:
                    away_start_frame[seat_id] = frame.get("frame_id")
            else:
                object_streak[seat_id] = 0
                away_start_frame[seat_id] = None

            away_seconds = round(object_streak[seat_id] / fps, 2)
            status = get_status(
                raw_status,
                away_seconds,
                away_threshold,
                long_absence_threshold,
            )

            frame_result["seats"][seat_id] = {
                "status": status,
                "status_cn": STATUS_CN[status],
                "raw_status": raw_status,
                "has_person": raw_info.get("person_count", 0) > 0,
                "has_object": raw_info.get("object_count", 0) > 0,
                "can_reserve": status == "empty",
                "away_seconds": away_seconds,
                "away_start_frame_id": away_start_frame[seat_id],
                "objects": raw_info.get("objects", []),
            }

        b_frames.append(frame_result)

    final_frame = b_frames[-1]
    seats = {}

    for seat_id in seat_ids:
        final_info = final_frame["seats"][seat_id]
        source_info = summary[seat_id]

        seats[seat_id] = {
            "status": final_info["status"],
            "status_cn": final_info["status_cn"],
            "raw_final_status": source_info["final_status"],
            "has_person": final_info["has_person"],
            "has_object": final_info["has_object"],
            "can_reserve": final_info["can_reserve"],
            "away_seconds": final_info["away_seconds"],
            "away_start_frame_id": final_info["away_start_frame_id"],
            "detected_objects": source_info.get("detected_objects", {}),
        }

    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "mode": "demo",
        "model": a_data.get("model", "unknown"),
        "source_log": a_data.get("source_log"),
        "source_video": a_data.get("source_video"),
        "rules": {
            "away_threshold_seconds": away_threshold,
            "long_absence_threshold_seconds": long_absence_threshold,
            "real_system_suggestion": "真实应用可设置为 15-30 分钟",
        },
        "seats": seats,
        "frames": b_frames,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=None)
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--fps", type=float, default=15.0)
    parser.add_argument("--away-threshold-seconds", type=float, default=5.0)
    parser.add_argument("--long-absence-threshold-seconds", type=float, default=1800.0)
    args = parser.parse_args()

    input_path = resolve_input(args.input)
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = PROJECT_ROOT / output_path

    a_data = load_json(input_path)

    result = build_b_output(
        a_data=a_data,
        fps=args.fps,
        away_threshold=args.away_threshold_seconds,
        long_absence_threshold=args.long_absence_threshold_seconds,
    )

    result["source"] = str(input_path)
    save_json(result, output_path)

    print(f"B 输出已生成: {output_path}")
    for seat_id, seat in result["seats"].items():
        print(seat_id, seat["status"], seat["status_cn"], "can_reserve=", seat["can_reserve"])


if __name__ == "__main__":
    main()
