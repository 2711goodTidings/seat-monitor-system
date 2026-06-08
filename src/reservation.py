from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

RESERVATION_TIMEOUT_SECONDS = 30


def reserve_seat(reservations: dict[str, dict[str, Any]], seat_id: str, user_name: str) -> None:
    now = datetime.now()
    reservations[seat_id] = {
        "reserved_by": user_name,
        "reserved_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "expires_at": (now + timedelta(seconds=RESERVATION_TIMEOUT_SECONDS)).strftime("%Y-%m-%d %H:%M:%S"),
    }


def cancel_reservation(reservations: dict[str, dict[str, Any]], seat_id: str) -> None:
    reservations.pop(seat_id, None)


def load_reservations(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("reservations", {})


def save_reservations(path: Path, reservations: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "timeout_seconds": RESERVATION_TIMEOUT_SECONDS,
                "reservations": reservations,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )


def release_expired_reservations(reservations: dict[str, dict[str, Any]]) -> list[str]:
    now = datetime.now()
    expired = []
    for seat_id, reservation in list(reservations.items()):
        expires_at = _parse_time(reservation.get("expires_at"))
        if expires_at and expires_at <= now:
            expired.append(seat_id)
            reservations.pop(seat_id, None)
    return expired


def seconds_until_release(reservation: dict[str, Any] | None) -> int | None:
    if not reservation:
        return None
    expires_at = _parse_time(reservation.get("expires_at"))
    if not expires_at:
        return None
    return max(int((expires_at - datetime.now()).total_seconds()), 0)


def get_reservation_view(
    seat_id: str,
    seat: dict[str, Any],
    reservations: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    if seat_id not in reservations:
        return {
            **seat,
            "status": seat.get("status", "empty"),
            "can_reserve": bool(seat.get("can_reserve", False)),
            "reserved_by": None,
            "reserved_at": None,
            "expires_at": None,
            "release_in_seconds": None,
        }

    reservation = reservations[seat_id]
    return {
        **seat,
        "status": "reserved",
        "status_cn": "\u5df2\u9884\u7ea6",
        "can_reserve": False,
        "reserved_by": reservation["reserved_by"],
        "reserved_at": reservation["reserved_at"],
        "expires_at": reservation.get("expires_at"),
        "release_in_seconds": seconds_until_release(reservation),
    }


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
