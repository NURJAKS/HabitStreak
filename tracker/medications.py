"""Offline-first Medication Reminder module ('Дәрі ішу керек').

Reminder utility only — does not provide medical advice or suggest dosages.
All medication records and intake history stay strictly in local SQLite and are
never shared with AI services.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from typing import Any

from tracker.service import DATE_FMT, TIMESTAMP_FMT, TrackerError, parse_date

_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")

_MONTHS_RU = (
    "",
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)

_MONTHS_KZ = (
    "",
    "қаңтар",
    "ақпан",
    "наурыз",
    "сәуір",
    "мамыр",
    "маусым",
    "шілде",
    "тамыз",
    "қыркүйек",
    "қазан",
    "қараша",
    "желтоқсан",
)

_MONTHS_EN = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def parse_intake_times(raw_times: str | list[str]) -> list[str]:
    """Parse and normalize one or more HH:MM intake times, sorted chronologically."""
    if isinstance(raw_times, str):
        tokens = [
            tok.strip()
            for tok in re.split(r"[,;\s]+", raw_times.strip())
            if tok.strip()
        ]
    elif isinstance(raw_times, list):
        tokens = [str(tok).strip() for tok in raw_times if str(tok).strip()]
    else:
        raise TrackerError("Intake times must be a string or list of HH:MM values")

    if not tokens:
        raise TrackerError("Please provide at least one intake time (HH:MM)")

    normalized: set[str] = set()
    for tok in tokens:
        match = _TIME_RE.match(tok)
        if not match:
            raise TrackerError(
                f"Invalid time format '{tok}'. Use HH:MM (e.g., 09:00, 21:00)"
            )
        hour = int(match.group(1))
        minute = int(match.group(2))
        normalized.add(f"{hour:02d}:{minute:02d}")

    return sorted(normalized)


def add_medication(
    db: sqlite3.Connection,
    name: str,
    dosage_note: str,
    intake_times: str | list[str],
    start_date: str,
    end_date: str | None = None,
) -> int:
    """Create a new medication reminder schedule and return its ID."""
    clean_name = (name or "").strip()
    if not clean_name:
        raise TrackerError("Medication name must not be empty")
    if len(clean_name) > 100:
        raise TrackerError("Medication name must not exceed 100 characters")

    clean_dosage = (dosage_note or "").strip()
    times_list = parse_intake_times(intake_times)
    start_dt = parse_date(start_date)

    clean_end: str | None = None
    if end_date is not None and str(end_date).strip():
        end_dt = parse_date(str(end_date).strip())
        if end_dt < start_dt:
            raise TrackerError("End date cannot be earlier than start date")
        clean_end = end_dt.strftime(DATE_FMT)

    now_str = datetime.now().strftime(TIMESTAMP_FMT)
    cur = db.execute(
        """
        INSERT INTO medications (
            name, dosage_note, intake_times, start_date, end_date, is_active, created_at
        ) VALUES (?, ?, ?, ?, ?, 1, ?)
        """,
        (
            clean_name,
            clean_dosage,
            json.dumps(times_list),
            start_dt.strftime(DATE_FMT),
            clean_end,
            now_str,
        ),
    )
    db.commit()
    return int(cur.lastrowid or 0)


def list_medications(
    db: sqlite3.Connection, active_only: bool = True
) -> list[dict[str, Any]]:
    """Return configured medications with parsed intake_times lists."""
    sql = (
        "SELECT id, name, dosage_note, intake_times, start_date, end_date, is_active, created_at "
        "FROM medications"
    )
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY id ASC"
    rows = db.execute(sql).fetchall()
    result: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        try:
            item["intake_times"] = json.loads(item["intake_times"])
        except (TypeError, json.JSONDecodeError):
            item["intake_times"] = []
        result.append(item)
    return result


def delete_medication(db: sqlite3.Connection, medication_id: int) -> None:
    """Delete a medication reminder and its intake history."""
    cur = db.execute("DELETE FROM medications WHERE id = ?", (medication_id,))
    db.commit()
    if cur.rowcount == 0:
        raise TrackerError("Medication not found")


def mark_medication_taken(
    db: sqlite3.Connection,
    medication_id: int,
    scheduled_date: str,
    scheduled_time: str,
    taken_at: str | None = None,
) -> int:
    """Mark a specific scheduled medication dose as taken and save to history."""
    row = db.execute(
        "SELECT id FROM medications WHERE id = ?", (medication_id,)
    ).fetchone()
    if not row:
        raise TrackerError("Medication not found")

    clean_date = parse_date(scheduled_date).strftime(DATE_FMT)
    clean_time = parse_intake_times(scheduled_time)[0]
    ts = taken_at or datetime.now().strftime(TIMESTAMP_FMT)

    cur = db.execute(
        """
        INSERT INTO medication_logs (medication_id, scheduled_date, scheduled_time, taken_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(medication_id, scheduled_date, scheduled_time) DO UPDATE SET
            taken_at = excluded.taken_at
        """,
        (medication_id, clean_date, clean_time, ts),
    )
    db.commit()
    return int(cur.lastrowid or 0)


def get_medication_history(
    db: sqlite3.Connection, limit: int = 30
) -> list[dict[str, Any]]:
    """Return recent medication intake history ordered by taken timestamp descending."""
    rows = db.execute(
        """
        SELECT l.id, l.medication_id, m.name, m.dosage_note,
               l.scheduled_date, l.scheduled_time, l.taken_at
        FROM medication_logs l
        JOIN medications m ON m.id = l.medication_id
        ORDER BY l.taken_at DESC, l.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def _is_active_on_date(med: dict[str, Any], day: date) -> bool:
    """Return True if a medication schedule covers the given calendar day."""
    start_dt = parse_date(med["start_date"])
    if day < start_dt:
        return False
    if med.get("end_date"):
        end_dt = parse_date(med["end_date"])
        if day > end_dt:
            return False
    return True


def _get_taken_map(
    db: sqlite3.Connection, start_date: str, end_date: str
) -> dict[tuple[int, str, str], str]:
    """Return map of (medication_id, scheduled_date, scheduled_time) -> taken_at."""
    rows = db.execute(
        """
        SELECT medication_id, scheduled_date, scheduled_time, taken_at
        FROM medication_logs
        WHERE scheduled_date >= ? AND scheduled_date <= ?
        """,
        (start_date, end_date),
    ).fetchall()
    return {
        (int(r["medication_id"]), str(r["scheduled_date"]), str(r["scheduled_time"])): str(
            r["taken_at"]
        )
        for r in rows
    }


def get_today_schedule(
    db: sqlite3.Connection,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Build today's medication schedule with status ('taken', 'missed', 'upcoming')."""
    current_dt = now or datetime.now()
    today = current_dt.date()
    today_str = today.strftime(DATE_FMT)

    meds = list_medications(db, active_only=True)
    taken_map = _get_taken_map(db, today_str, today_str)

    schedule: list[dict[str, Any]] = []
    for med in meds:
        if not _is_active_on_date(med, today):
            continue
        for time_str in med["intake_times"]:
            hour, minute = (int(p) for p in time_str.split(":"))
            sched_dt = datetime(today.year, today.month, today.day, hour, minute)
            key = (int(med["id"]), today_str, time_str)
            taken_at = taken_map.get(key)

            if taken_at:
                status = "taken"
            elif sched_dt < current_dt:
                status = "missed"
            else:
                status = "upcoming"

            schedule.append({
                "medication_id": int(med["id"]),
                "name": med["name"],
                "dosage_note": med["dosage_note"],
                "scheduled_date": today_str,
                "scheduled_time": time_str,
                "status": status,
                "taken_at": taken_at,
            })

    schedule.sort(key=lambda item: (item["scheduled_time"], item["medication_id"]))
    return schedule


def get_next_upcoming_dose(
    db: sqlite3.Connection,
    now: datetime | None = None,
    horizon_days: int = 30,
) -> dict[str, Any] | None:
    """Find the earliest untaken scheduled dose at or after `now`."""
    current_dt = now or datetime.now()
    today = current_dt.date()
    end_horizon = today + timedelta(days=horizon_days)

    meds = list_medications(db, active_only=True)
    if not meds:
        return None

    taken_map = _get_taken_map(
        db, today.strftime(DATE_FMT), end_horizon.strftime(DATE_FMT)
    )

    best_dt: datetime | None = None
    best_item: dict[str, Any] | None = None

    for offset in range(horizon_days + 1):
        day = today + timedelta(days=offset)
        day_str = day.strftime(DATE_FMT)
        for med in meds:
            if not _is_active_on_date(med, day):
                continue
            for time_str in med["intake_times"]:
                hour, minute = (int(p) for p in time_str.split(":"))
                sched_dt = datetime(day.year, day.month, day.day, hour, minute)
                if sched_dt < current_dt:
                    continue
                if (int(med["id"]), day_str, time_str) in taken_map:
                    continue
                if best_dt is None or sched_dt < best_dt:
                    best_dt = sched_dt
                    best_item = {
                        "medication_id": int(med["id"]),
                        "name": med["name"],
                        "dosage_note": med["dosage_note"],
                        "scheduled_date": day_str,
                        "scheduled_time": time_str,
                        "scheduled_dt": sched_dt,
                        "is_today": day == today,
                        "is_tomorrow": day == today + timedelta(days=1),
                    }
        if best_item is not None:
            break

    return best_item


def format_next_dose_text(
    next_dose: dict[str, Any] | None,
    lang: str = "ru",
    now: datetime | None = None,
) -> str:
    """Format the next upcoming intake banner in KZ, RU, or EN.

    Example (RU): 'Следующий приём: сегодня, 8 декабря 2026, 21:00'
    """
    lang_key = lang if lang in ("en", "ru", "kz") else "en"
    if not next_dose:
        return {
            "ru": "Нет запланированных приёмов",
            "kz": "Жоспарланған қабылдаулар жоқ",
            "en": "No upcoming doses scheduled",
        }[lang_key]

    current_dt = now or datetime.now()
    today = current_dt.date()
    sched_date = parse_date(next_dose["scheduled_date"])
    time_str = next_dose["scheduled_time"]

    is_today = sched_date == today
    is_tomorrow = sched_date == today + timedelta(days=1)

    if lang_key == "ru":
        date_part = f"{sched_date.day} {_MONTHS_RU[sched_date.month]} {sched_date.year}"
        if is_today:
            return f"Следующий приём: сегодня, {date_part}, {time_str}"
        if is_tomorrow:
            return f"Следующий приём: завтра, {date_part}, {time_str}"
        return f"Следующий приём: {date_part}, {time_str}"

    if lang_key == "kz":
        date_part = f"{sched_date.day} {_MONTHS_KZ[sched_date.month]} {sched_date.year}"
        if is_today:
            return f"Келесі қабылдау: бүгін, {date_part}, {time_str}"
        if is_tomorrow:
            return f"Келесі қабылдау: ертең, {date_part}, {time_str}"
        return f"Келесі қабылдау: {date_part}, {time_str}"

    date_part = f"{sched_date.day} {_MONTHS_EN[sched_date.month]} {sched_date.year}"
    if is_today:
        return f"Next dose: today, {date_part}, {time_str}"
    if is_tomorrow:
        return f"Next dose: tomorrow, {date_part}, {time_str}"
    return f"Next dose: {date_part}, {time_str}"


def get_due_notifications(
    db: sqlite3.Connection,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Return untaken doses scheduled for the exact current minute (HH:MM)."""
    current_dt = now or datetime.now()
    current_hm = current_dt.strftime("%H:%M")
    schedule = get_today_schedule(db, now=current_dt)
    return [
        item
        for item in schedule
        if item["scheduled_time"] == current_hm and item["status"] != "taken"
    ]
