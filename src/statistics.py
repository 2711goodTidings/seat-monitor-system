from __future__ import annotations

from typing import Any

import pandas as pd

from src.reservation import get_reservation_view


STATUS_LABELS = {
    "empty": "\u7a7a\u5ea7",
    "occupied": "\u4f7f\u7528\u4e2d",
    "temporarily_away": "\u4e34\u65f6\u79bb\u5f00",
    "object_only": "\u7591\u4f3c\u5360\u5ea7",
    "suspected_long_absence": "\u957f\u671f\u5360\u5ea7",
    "reserved": "\u5df2\u9884\u7ea6",
}


def build_status_table(
    seats: dict[str, dict[str, Any]],
    reservations: dict[str, dict[str, Any]],
) -> pd.DataFrame:
    rows = []
    for seat_id, seat in seats.items():
        view = get_reservation_view(seat_id, seat, reservations)
        rows.append(
            {
                "seat_id": seat_id,
                "status": view.get("status", "empty"),
                "status_cn": STATUS_LABELS.get(view.get("status", "empty"), view.get("status_cn", "")),
                "can_reserve": bool(view.get("can_reserve", False)),
                "has_person": bool(view.get("has_person", False)),
                "has_object": bool(view.get("has_object", False)),
                "away_seconds": float(view.get("away_seconds", 0) or 0),
                "reserved_by": view.get("reserved_by"),
            }
        )
    return pd.DataFrame(rows)


def count_statuses(table: pd.DataFrame) -> dict[str, int]:
    if table.empty:
        return {}
    return table["status"].value_counts().to_dict()


def status_ratio_table(counts: dict[str, int], total: int) -> pd.DataFrame:
    rows = []
    for status, label in STATUS_LABELS.items():
        count = counts.get(status, 0)
        rows.append(
            {
                "status": status,
                "label": label,
                "count": count,
                "ratio": count / total if total else 0,
            }
        )
    return pd.DataFrame(rows)
