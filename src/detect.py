from __future__ import annotations

import argparse
import json
import os
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Iterable

import cv2

PROJECT_ROOT = Path(__file__).resolve().parents[1]
YOLO_CONFIG_DIR = PROJECT_ROOT / ".ultralytics"
YOLO_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(YOLO_CONFIG_DIR))

from ultralytics import YOLO


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".wmv"}


class YOLODetector:
    """Small wrapper around YOLO26 for classroom seat-monitor demos."""

    def __init__(self, model_path: str = "models/yolo26n.pt", conf_threshold: float = 0.5, device: str | None = None):
        self.requested_model_path = Path(model_path)
        load_path = self._resolve_model_path(self.requested_model_path)
        self.model = YOLO(str(load_path))
        self.conf_threshold = conf_threshold
        self.device = device
        self._cache_downloaded_model(load_path)

    @staticmethod
    def _resolve_model_path(model_path: Path) -> Path:
        if model_path.exists():
            return model_path

        # Let Ultralytics auto-download known model names such as yolo26n.pt.
        if model_path.name == "yolo26n.pt":
            return Path(model_path.name)

        return model_path

    def _cache_downloaded_model(self, load_path: Path) -> None:
        if self.requested_model_path.exists():
            return
        if load_path.exists() and load_path.name == self.requested_model_path.name:
            self.requested_model_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(load_path, self.requested_model_path)

    def detect(self, image):
        results = self.model(image, conf=self.conf_threshold, device=self.device, verbose=False)
        return results[0]

    def detect_image(self, image_path: Path, output_path: Path | None = None) -> dict:
        result = self.detect(str(image_path))
        detections = self.get_detections_info(result)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(output_path), result.plot())

        return {
            "source": str(image_path),
            "type": "image",
            "model": str(self.requested_model_path),
            "output": str(output_path) if output_path else None,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "detections": detections,
        }

    def detect_video(
        self,
        video_path: Path,
        output_path: Path | None = None,
        skip_frames: int = 1,
        max_frames: int | None = None,
        progress_interval: int = 30,
    ) -> dict:
        if video_path.stat().st_size == 0:
            return self._skipped_video(video_path, "empty file")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return self._skipped_video(video_path, "cannot open video")

        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = float(cap.get(cv2.CAP_PROP_FPS)) or 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        writer = None
        if output_path and frame_width > 0 and frame_height > 0:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            output_fps = max(fps / max(skip_frames, 1), 1.0)
            writer = cv2.VideoWriter(str(output_path), fourcc, output_fps, (frame_width, frame_height))

        started_at = time.perf_counter()
        frame_results = []
        read_frames = 0
        processed_frames = 0
        skip_frames = max(skip_frames, 1)

        while True:
            ok, frame = cap.read()
            if not ok:
                break

            read_frames += 1
            if read_frames % skip_frames != 0:
                continue

            result = self.detect(frame)
            detections = self.get_detections_info(result)
            processed_frames += 1

            frame_results.append(
                {
                    "frame_id": read_frames,
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "detections": detections,
                }
            )

            if writer:
                writer.write(result.plot())

            if processed_frames % progress_interval == 0:
                print(f"{video_path.name}: processed {processed_frames} frames ({read_frames}/{total_frames})")

            if max_frames and processed_frames >= max_frames:
                break

        cap.release()
        if writer:
            writer.release()

        elapsed = max(time.perf_counter() - started_at, 0.001)
        return {
            "source": str(video_path),
            "type": "video",
            "model": str(self.requested_model_path),
            "output": str(output_path) if output_path else None,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "status": "ok",
            "video": {
                "width": frame_width,
                "height": frame_height,
                "fps": fps,
                "total_frames": total_frames,
                "read_frames": read_frames,
                "processed_frames": processed_frames,
                "skip_frames": skip_frames,
                "elapsed_seconds": round(elapsed, 3),
                "processed_fps": round(processed_frames / elapsed, 2),
            },
            "frames": frame_results,
        }

    @staticmethod
    def _skipped_video(video_path: Path, reason: str) -> dict:
        print(f"Skipping {video_path}: {reason}")
        return {
            "source": str(video_path),
            "type": "video",
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "status": "skipped",
            "reason": reason,
            "frames": [],
        }

    @staticmethod
    def get_detections_info(result) -> list[dict]:
        detections = []
        if result.boxes is None:
            return detections

        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            conf = float(box.conf[0].cpu().item())
            cls = int(box.cls[0].cpu().item())
            class_name = result.names[cls]

            detections.append(
                {
                    "class": class_name,
                    "confidence": round(conf, 4),
                    "bbox": [round(float(x1), 2), round(float(y1), 2), round(float(x2), 2), round(float(y2), 2)],
                    "center": [round((float(x1) + float(x2)) / 2, 2), round((float(y1) + float(y2)) / 2, 2)],
                }
            )

        return detections


def iter_sources(source: Path) -> Iterable[Path]:
    if source.is_file():
        if source.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
            yield source
        return

    if not source.exists():
        return

    for path in sorted(source.iterdir()):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
            yield path


def save_json(result: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def build_output_path(source: Path, output_dir: Path) -> Path:
    if source.suffix.lower() in VIDEO_EXTENSIONS:
        return output_dir / "videos" / f"{source.stem}_detected.mp4"
    return output_dir / "frames" / f"{source.stem}_detected.jpg"


def build_log_path(source: Path, output_dir: Path) -> Path:
    return output_dir / "logs" / f"{source.stem}_detections.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run YOLO26 detection on classroom images or videos.")
    parser.add_argument("--source", default="data/videos", help="Image/video file or a directory containing demo media.")
    parser.add_argument("--model", default="models/yolo26n.pt", help="YOLO model path. Missing yolo26n.pt is downloaded.")
    parser.add_argument("--conf", type=float, default=0.5, help="Confidence threshold.")
    parser.add_argument("--skip-frames", type=int, default=1, help="Process every Nth video frame.")
    parser.add_argument("--max-frames", type=int, default=None, help="Stop after N processed frames per video.")
    parser.add_argument("--output-dir", default="outputs", help="Directory for annotated media and JSON logs.")
    parser.add_argument("--device", default=None, help="Ultralytics device, for example cpu, 0, or cuda:0.")
    parser.add_argument("--no-json", action="store_true", help="Do not write detection JSON logs.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    detector = YOLODetector(model_path=args.model, conf_threshold=args.conf, device=args.device)

    source = Path(args.source)
    output_dir = Path(args.output_dir)
    sources = list(iter_sources(source))
    if not sources:
        print(f"No supported images/videos found at {source}")
        return

    summaries = []
    for media_path in sources:
        output_path = build_output_path(media_path, output_dir)
        if media_path.suffix.lower() in VIDEO_EXTENSIONS:
            print(f"Processing video: {media_path}")
            result = detector.detect_video(
                media_path,
                output_path=output_path,
                skip_frames=args.skip_frames,
                max_frames=args.max_frames,
            )
        else:
            print(f"Processing image: {media_path}")
            result = detector.detect_image(media_path, output_path=output_path)

        if not args.no_json:
            save_json(result, build_log_path(media_path, output_dir))

        summaries.append(result)

    ok_count = sum(1 for item in summaries if item.get("status", "ok") == "ok")
    skipped_count = sum(1 for item in summaries if item.get("status") == "skipped")
    print(f"Done. Processed: {ok_count}, skipped: {skipped_count}. Outputs are in {output_dir}.")


if __name__ == "__main__":
    main()
