from __future__ import annotations

import json
import sys
import base64
from pathlib import Path

import streamlit as st
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.reservation import cancel_reservation, get_reservation_view, reserve_seat
from src.reservation import load_reservations, release_expired_reservations, save_reservations
from src.statistics import build_status_table, count_statuses, status_ratio_table
from src.visual_assets import ensure_seat_map, ensure_status_gif, video_codec_summary


DATA_PATH = PROJECT_ROOT / "outputs" / "b_status" / "seat_runtime_status.json"
VIDEO_PATH = PROJECT_ROOT / "outputs" / "seat_status" / "demo_seat_status.mp4"
RESERVATION_PATH = PROJECT_ROOT / "outputs" / "c_reservations" / "reservations.json"

TEXT = {
    "title": "\u81ea\u4e60\u5ba4\u5ea7\u4f4d\u76d1\u6d4b\u4e0e\u667a\u80fd\u9884\u7ea6\u7cfb\u7edf",
    "subtitle": "",
    "available": "\u53ef\u9884\u7ea6\u7a7a\u5ea7",
    "occupied": "\u4f7f\u7528\u4e2d",
    "risky": "\u7591\u4f3c\u5360\u5ea7",
    "reserved": "\u5f53\u524d\u9884\u7ea6",
    "seat_map": "\u6700\u7ec8\u5ea7\u4f4d\u72b6\u6001\u56fe",
    "seat_map_note": "\u7ea2\u8272\u8868\u793a B \u6a21\u5757\u6839\u636e\u540e\u6bb5\u65e0\u4eba\u4f46\u6709\u7269\u54c1\u7684\u6301\u7eed\u72b6\u6001\u5224\u5b9a",
    "gif_title": "\u72b6\u6001\u53d8\u5316\u52a8\u6001\u56fe",
    "gif_note": "",
    "video_title": "\u539f\u59cb\u72b6\u6001\u89c6\u9891",
    "video_note": "\u82e5\u6d4f\u89c8\u5668\u4e0d\u64ad\u653e\uff0c\u4ee5\u4e0a\u65b9 GIF \u4e3a\u51c6",
    "reservation_panel": "\u9884\u7ea6\u64cd\u4f5c\u53f0",
    "reservation_note": "\u53ea\u6709 can_reserve=true \u7684\u5ea7\u4f4d\u53ef\u9884\u7ea6",
    "detail": "\u5ea7\u4f4d\u660e\u7ec6",
    "detail_note": "\u6765\u81ea B \u63a5\u53e3",
    "analytics": "\u7edf\u8ba1\u89c6\u56fe",
    "analytics_note": "\u7b54\u8fa9\u65f6\u7528\u6765\u8bf4\u660e\u7cfb\u7edf\u6548\u679c",
    "reserve": "\u9884\u7ea6",
    "cancel": "\u53d6\u6d88\u9884\u7ea6",
    "locked": "\u4e0d\u53ef\u9884\u7ea6",
    "reserved_wait": "\u5df2\u9884\u7ea6\uff0c{seconds}\u79d2\u540e\u91ca\u653e",
    "usage": "\u5ea7\u4f4d\u5360\u7528\u7387 {rate}%",
}

STATUS_META = {
    "empty": {"label": "\u7a7a\u5ea7", "tone": "green", "description": "\u53ef\u9884\u7ea6"},
    "occupied": {"label": "\u4f7f\u7528\u4e2d", "tone": "blue", "description": "\u6709\u4eba\u5728\u5ea7"},
    "temporarily_away": {"label": "\u4e34\u65f6\u79bb\u5f00", "tone": "amber", "description": "\u65e0\u4eba\u4f46\u6709\u7269\u54c1"},
    "object_only": {"label": "\u7591\u4f3c\u5360\u5ea7", "tone": "red", "description": "\u9700\u8981\u590d\u6838"},
    "suspected_long_absence": {"label": "\u957f\u671f\u5360\u5ea7", "tone": "red", "description": "\u7ba1\u7406\u5458\u5904\u7406"},
    "reserved": {"label": "\u5df2\u9884\u7ea6", "tone": "violet", "description": "\u7b49\u5f85\u5165\u5ea7"},
}


def load_status_data() -> dict:
    if not DATA_PATH.exists():
        st.error(f"\u672a\u627e\u5230 B \u8f93\u51fa\u6587\u4ef6\uff1a{DATA_PATH}")
        st.stop()
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def inject_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #15202b;
            --muted: #657080;
            --panel: rgba(255, 255, 255, 0.82);
            --green: #16865a;
            --blue: #2563eb;
            --amber: #b7791f;
            --red: #c2413f;
            --violet: #6d5bd0;
        }
        .stApp {
            background:
                linear-gradient(90deg, rgba(21, 32, 43, 0.05) 1px, transparent 1px) 0 0 / 28px 28px,
                linear-gradient(rgba(21, 32, 43, 0.045) 1px, transparent 1px) 0 0 / 28px 28px,
                #f6f2ea;
            color: var(--ink);
        }
        .block-container { max-width: 1340px; padding-top: 1.4rem; }
        [data-testid="stHeader"] { background: rgba(246, 242, 234, .82); }
        .hero { border-bottom: 1px solid rgba(21,32,43,.2); padding: 8px 0 18px; margin-bottom: 18px; }
        .eyebrow { color: var(--red); font-size: .78rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
        .hero h1 { font-size: clamp(2rem, 4vw, 4.2rem); line-height: 1.04; margin: 8px 0 10px; letter-spacing: 0; }
        .hero p { color: var(--muted); font-size: 1.03rem; max-width: 820px; margin: 0; }
        .metric-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 18px 0; }
        .metric-card { background: var(--panel); border: 1px solid rgba(21,32,43,.16); border-radius: 8px; padding: 14px 16px; min-height: 96px; box-shadow: 0 18px 32px rgba(21,32,43,.06); }
        .metric-card .label { color: var(--muted); font-size: .84rem; font-weight: 700; }
        .metric-card .value { font-size: 2.1rem; font-weight: 800; margin-top: 6px; }
        .section-title { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; border-bottom: 1px solid rgba(21,32,43,.18); margin: 10px 0 14px; padding-bottom: 8px; }
        .section-title strong { font-size: 1.15rem; }
        .section-title span { color: var(--muted); font-size: .86rem; }
        .seat-strip { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; margin: 14px 0 0; }
        .seat-mini { border: 2px solid currentColor; background: white; border-radius: 8px; padding: 12px; min-height: 110px; }
        .green { color: var(--green); } .blue { color: var(--blue); } .amber { color: var(--amber); } .red { color: var(--red); } .violet { color: var(--violet); }
        .seat-id { color: var(--ink); font-weight: 900; font-size: 1.12rem; }
        .pill { display: inline-block; color: white; background: currentColor; border-radius: 999px; padding: 3px 9px; margin-top: 8px; font-size: .78rem; font-weight: 800; }
        .seat-note { color: var(--muted); font-size: .82rem; margin-top: 9px; line-height: 1.32; }
        .notice { border-left: 4px solid var(--red); background: rgba(194,65,63,.08); padding: 10px 12px; border-radius: 6px; margin: 12px 0; }
        .stButton > button { border-radius: 8px; border: 1px solid rgba(21,32,43,.24); font-weight: 800; min-height: 42px; }
        @media (max-width: 900px) {
            .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            .seat-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def section(title: str, note: str) -> None:
    st.markdown(
        f'<div class="section-title"><strong>{title}</strong><span>{note}</span></div>',
        unsafe_allow_html=True,
    )


def render_hero(data: dict) -> None:
    subtitle_html = f'<p>{TEXT["subtitle"]}</p>' if TEXT["subtitle"] else ""
    st.markdown(
        f"""
        <div class="hero">
          <div class="eyebrow">YOLO26n + Seat State Machine + Reservation Demo</div>
          <h1>{TEXT["title"]}</h1>
          {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
    left, right = st.columns([1.2, 1])
    left.caption(f"\u6570\u636e\u65f6\u95f4\uff1a{data.get('timestamp', 'unknown')}")
    threshold = data.get("rules", {}).get("away_threshold_seconds", "-")
    right.caption(f"\u4e34\u65f6\u79bb\u5f00\u9608\u503c\uff1a{threshold}\u79d2")


def render_metrics(status_counts: dict, reservations: dict, total: int) -> None:
    available = status_counts.get("empty", 0)
    reserved = len(reservations)
    risky = status_counts.get("object_only", 0) + status_counts.get("suspected_long_absence", 0)
    occupied = status_counts.get("occupied", 0)
    usage_rate = round(((total - available) / total) * 100, 1) if total else 0
    st.markdown(
        f"""
        <div class="metric-grid">
          <div class="metric-card"><div class="label">{TEXT["available"]}</div><div class="value">{available}</div></div>
          <div class="metric-card"><div class="label">{TEXT["occupied"]}</div><div class="value">{occupied}</div></div>
          <div class="metric-card"><div class="label">{TEXT["risky"]}</div><div class="value">{risky}</div></div>
          <div class="metric-card"><div class="label">{TEXT["reserved"]}</div><div class="value">{reserved}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress(min(usage_rate / 100, 1.0), text=TEXT["usage"].format(rate=usage_rate))


def render_seat_strip(seats: dict, reservations: dict) -> None:
    columns = st.columns(len(seats) or 1)
    for column, (seat_id, seat) in zip(columns, seats.items()):
        view = get_reservation_view(seat_id, seat, reservations)
        meta = STATUS_META.get(view["status"], STATUS_META["empty"])
        objects = seat.get("detected_objects", {}) if view.get("has_object") else {}
        object_text = "\u3001".join(objects.keys()) if objects else "\u5f53\u524d\u65e0\u7269\u54c1"
        with column:
            st.markdown("---")
            st.markdown(f"### {seat_id}")
            st.markdown(f"**{meta['label']}**")
            st.caption(meta["description"])
            st.write(f"\u7269\u54c1\uff1a{object_text}")
            st.write(f"\u79bb\u5f00\uff1a{seat.get('away_seconds', 0)}\u79d2")


def render_reservation_panel(seats: dict, reservations: dict) -> None:
    section(TEXT["reservation_panel"], TEXT["reservation_note"])
    for seat_id, seat in seats.items():
        view = get_reservation_view(seat_id, seat, reservations)
        cols = st.columns([0.8, 1.35, 1.25])
        cols[0].markdown(f"**{seat_id}**")
        cols[1].write(STATUS_META.get(view["status"], STATUS_META["empty"])["label"])
        if view["status"] == "reserved":
            release_in = view.get("release_in_seconds")
            cols[1].caption(TEXT["reserved_wait"].format(seconds=release_in) if release_in is not None else STATUS_META["reserved"]["label"])
            if cols[2].button(TEXT["cancel"], key=f"cancel-{seat_id}", use_container_width=True):
                cancel_reservation(reservations, seat_id)
                save_reservations(RESERVATION_PATH, reservations)
                st.rerun()
        elif view["can_reserve"]:
            if cols[2].button(TEXT["reserve"], key=f"reserve-{seat_id}", use_container_width=True):
                reserve_seat(reservations, seat_id, user_name="\u6f14\u793a\u7528\u6237")
                save_reservations(RESERVATION_PATH, reservations)
                st.rerun()
        else:
            cols[2].button(TEXT["locked"], key=f"locked-{seat_id}", disabled=True, use_container_width=True)


def render_analytics(table, ratio) -> None:
    section(TEXT["analytics"], TEXT["analytics_note"])
    for item in ratio.to_dict("records"):
        cols = st.columns([1.2, 0.8, 2.4])
        cols[0].write(item["label"])
        cols[1].write(f"{item['count']}\u4e2a")
        cols[2].progress(float(item["ratio"]), text=f"{float(item['ratio']) * 100:.1f}%")


def render_detail_rows(table) -> None:
    header = st.columns([0.8, 1.0, 1.0, 1.0, 1.2])
    header[0].markdown("**\u5ea7\u4f4d**")
    header[1].markdown("**\u72b6\u6001**")
    header[2].markdown("**\u53ef\u9884\u7ea6**")
    header[3].markdown("**\u6709\u7269\u54c1**")
    header[4].markdown("**\u79bb\u5f00\u65f6\u95f4**")
    st.markdown("---")
    for row in table.to_dict("records"):
        cols = st.columns([0.8, 1.0, 1.0, 1.0, 1.2])
        cols[0].write(row["seat_id"])
        cols[1].write(row["status_cn"])
        cols[2].write("\u662f" if row["can_reserve"] else "\u5426")
        cols[3].write("\u662f" if row["has_object"] else "\u5426")
        cols[4].write(f"{row['away_seconds']:.1f}\u79d2")


def render_gif(path: Path) -> None:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    st.markdown(
        f'<img src="data:image/gif;base64,{encoded}" style="width:100%; border-radius:8px;" />',
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title=TEXT["title"], page_icon="", layout="wide", initial_sidebar_state="collapsed")
    inject_css()
    if "reservations" not in st.session_state:
        st.session_state.reservations = load_reservations(RESERVATION_PATH)
    data = load_status_data()
    seats = data.get("seats", {})
    reservations = st.session_state.reservations
    expired = release_expired_reservations(reservations)
    if expired:
        save_reservations(RESERVATION_PATH, reservations)
        st.toast(f"\u9884\u7ea6\u8d85\u65f6\u91ca\u653e\uff1a{', '.join(expired)}")
    table = build_status_table(seats, reservations)
    counts = count_statuses(table)
    ratios = status_ratio_table(counts, len(seats))
    seat_map = ensure_seat_map(PROJECT_ROOT, seats, reservations, get_reservation_view)
    status_gif = ensure_status_gif(PROJECT_ROOT)

    render_hero(data)
    if expired:
        st.markdown(
            f'<div class="notice">\u9884\u7ea6\u8d85\u65f6\u91ca\u653e\uff1a{", ".join(expired)}\u3002\u8fd9\u662f C \u6a21\u5757\u7684\u6f14\u793a\u7248\u8d85\u65f6\u91ca\u653e\u903b\u8f91\u3002</div>',
            unsafe_allow_html=True,
        )
    render_metrics(counts, reservations, len(seats))
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        section(TEXT["seat_map"], TEXT["seat_map_note"])
        if seat_map.exists():
            st.image(Image.open(seat_map), use_column_width=True)
        render_seat_strip(seats, reservations)
        section(TEXT["gif_title"], TEXT["gif_note"])
        if status_gif and status_gif.exists():
            render_gif(status_gif)
        else:
            st.info("\u6682\u672a\u751f\u6210 GIF\uff0c\u53ef\u67e5\u770b\u4e0b\u65b9\u89c6\u9891\u6216 demo_frames\u3002")
        if VIDEO_PATH.exists():
            st.caption(f"{TEXT['video_note']} | {video_codec_summary(VIDEO_PATH)}")
            with VIDEO_PATH.open("rb") as video_file:
                st.download_button(
                    "\u4e0b\u8f7d\u539f MP4 \u6f14\u793a\u89c6\u9891",
                    data=video_file,
                    file_name=VIDEO_PATH.name,
                    mime="video/mp4",
                    use_container_width=True,
                )
    with right:
        render_reservation_panel(seats, reservations)
        section(TEXT["detail"], TEXT["detail_note"])
        render_detail_rows(table)
    render_analytics(table, ratios)
    with st.expander("\u7b54\u8fa9\u8bb2\u89e3\u63d0\u793a"):
        st.write(
            "A \u6a21\u5757\u8d1f\u8d23\u76ee\u6807\u68c0\u6d4b\u548c\u5ea7\u4f4d ROI \u6620\u5c04\uff1b"
            "B \u6a21\u5757\u628a\u9010\u5e27\u72b6\u6001\u8f6c\u4e3a\u4e1a\u52a1\u72b6\u6001\u673a\uff1b"
            "C \u6a21\u5757\u8bfb\u53d6\u7edf\u4e00 JSON\uff0c\u5b8c\u6210\u72b6\u6001\u5c55\u793a\u3001\u9884\u7ea6\u64cd\u4f5c\u300130 \u79d2\u8d85\u65f6\u91ca\u653e\u548c\u7edf\u8ba1\u5206\u6790\u3002"
        )
        st.code(str(DATA_PATH), language="text")
        st.code(str(RESERVATION_PATH), language="text")


if __name__ == "__main__":
    main()
