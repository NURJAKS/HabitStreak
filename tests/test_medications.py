"""Unit & integration tests for Medication Reminders ('Дәрі ішу керек', Idea 2)."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import flet as ft
import pytest

from tracker.db import connect
from tracker.medications import (
    add_medication,
    delete_medication,
    format_next_dose_text,
    get_due_notifications,
    get_medication_history,
    get_next_upcoming_dose,
    get_today_schedule,
    list_medications,
    mark_medication_taken,
    parse_intake_times,
)
from tracker.mobile import ActivityTrackerUI
from tracker.service import TrackerError


def test_parse_intake_times_validation() -> None:
    """Verify parsing, deduplication, sorting, and rejection of invalid times."""
    assert parse_intake_times("21:00, 9:00, 21:00") == ["09:00", "21:00"]
    assert parse_intake_times(["14:30", "08:05"]) == ["08:05", "14:30"]

    with pytest.raises(TrackerError, match="at least one intake time"):
        parse_intake_times("   ")

    with pytest.raises(TrackerError, match="Invalid time format"):
        parse_intake_times("25:00")


def test_medication_crud_schedule_missed_taken_and_history() -> None:
    """Verify full lifecycle: add, missed detection, mark taken, history, and delete."""
    db = connect(":memory:")
    now = datetime(2026, 12, 8, 17, 45)

    # Validation errors
    with pytest.raises(TrackerError, match="must not be empty"):
        add_medication(db, "", "1 tab", "09:00", "2026-12-08")

    with pytest.raises(TrackerError, match="End date cannot be earlier"):
        add_medication(db, "Vitamin D3", "1 tab", "09:00", "2026-12-10", "2026-12-08")

    med_id = add_medication(
        db,
        name="Vitamin D3",
        dosage_note="1 capsule after meal",
        intake_times="09:00, 21:00",
        start_date="2026-12-01",
        end_date="2026-12-31",
    )
    meds = list_medications(db)
    assert len(meds) == 1
    assert meds[0]["intake_times"] == ["09:00", "21:00"]

    # At 17:45 on 2026-12-08: 09:00 is missed (red), 21:00 is upcoming
    sched = get_today_schedule(db, now=now)
    assert len(sched) == 2
    assert sched[0]["scheduled_time"] == "09:00"
    assert sched[0]["status"] == "missed"
    assert sched[1]["scheduled_time"] == "21:00"
    assert sched[1]["status"] == "upcoming"

    # Nearest upcoming intake banner matches exact prompt example
    next_dose = get_next_upcoming_dose(db, now=now)
    assert next_dose is not None
    assert next_dose["scheduled_time"] == "21:00"
    assert (
        format_next_dose_text(next_dose, lang="ru", now=now)
        == "Следующий приём: сегодня, 8 декабря 2026, 21:00"
    )
    assert (
        format_next_dose_text(next_dose, lang="kz", now=now)
        == "Келесі қабылдау: бүгін, 8 желтоқсан 2026, 21:00"
    )
    assert (
        format_next_dose_text(next_dose, lang="en", now=now)
        == "Next dose: today, 8 December 2026, 21:00"
    )

    # Mark 09:00 as taken -> updates status & records history
    mark_medication_taken(db, med_id, "2026-12-08", "09:00", taken_at="2026-12-08 17:46:00")
    sched_after = get_today_schedule(db, now=now)
    assert sched_after[0]["status"] == "taken"

    history = get_medication_history(db)
    assert len(history) == 1
    assert history[0]["name"] == "Vitamin D3"
    assert history[0]["scheduled_time"] == "09:00"

    # Due notification triggers at exact scheduled minute 21:00
    due_at_21 = get_due_notifications(db, now=datetime(2026, 12, 8, 21, 0))
    assert len(due_at_21) == 1
    assert due_at_21[0]["name"] == "Vitamin D3"

    # Delete cascades logs cleanly
    delete_medication(db, med_id)
    assert list_medications(db) == []
    assert get_medication_history(db) == []


def test_ui_medication_reminder_workflow() -> None:
    """Verify floating Medication button above '+' FAB, modal, mark taken, due alerts & history."""
    fake_page = MagicMock(spec=ft.Page)
    db = connect(":memory:")
    ui = ActivityTrackerUI(fake_page, db, initial_lang="ru")
    ui._on_guest_login()

    # Floating purple medication button visible on Habits tab, hidden on Profile tab
    assert ui.med_fab_overlay.visible is True
    assert ui._build_medication_section() is None  # No empty clutter card on Habits tab!
    ui.render_tab(4)
    assert ui.med_fab_overlay.visible is False
    ui.render_tab(0)
    assert ui.med_fab_overlay.visible is True

    ui.open_med_sheet()
    assert fake_page.show_dialog.called

    ui.med_name_in.value = "Омега-3"
    ui.med_dosage_in.value = "1 капсула утром и вечером"
    ui.med_times_in.value = "08:30, 21:00"
    ui.med_start_in.value = "2026-12-01"
    ui.med_end_in.value = ""
    ui._on_add_medication()
    assert ui.last_error is False
    assert len(list_medications(db)) == 1
    assert ui._build_medication_section() is not None  # Compact next-dose card appears!

    # Trigger due alert once at 21:00
    due = ui.check_due_medication_alerts(now=datetime(2026, 12, 8, 21, 0))
    assert len(due) == 1
    assert "Омега-3" in ui.last_message
    # Second check at same minute does not duplicate alert
    assert ui.check_due_medication_alerts(now=datetime(2026, 12, 8, 21, 0)) == []

    # Mark taken & toggle history
    med_id = list_medications(db)[0]["id"]
    ui._on_mark_med_taken(med_id, "2026-12-08", "21:00", "Омега-3")
    assert ui.last_error is False
    assert len(get_medication_history(db)) == 1

    ui._on_toggle_med_history()
    assert ui.med_history_expanded is True

    ui._on_delete_medication(med_id)
    assert list_medications(db) == []
