"""Unit & integration tests for the Privacy-First AI Coach (Idea 1)."""

from __future__ import annotations

import json
import urllib.error
from datetime import date, timedelta
from io import BytesIO
from typing import Self
from unittest.mock import MagicMock

import flet as ft
import pytest

from tracker.ai_coach import (
    ask_ai_coach,
    build_anonymized_context,
    clear_chat_history,
    generate_offline_advice,
    get_ai_api_key,
    get_chat_history,
    save_ai_api_key,
)
from tracker.auth import register_user
from tracker.db import connect
from tracker.medications import add_medication
from tracker.mobile import ActivityTrackerUI
from tracker.service import DATE_FMT, add_activity, log_progress


def test_ai_context_privacy_excludes_pii_and_medications() -> None:
    """Verify anonymized AI context NEVER leaks name, username, password, or medications."""
    db = connect(":memory:")
    user = register_user(
        db,
        username="secret_user_99",
        password="super_secret_password",
        full_name="Aigerim Private Name",
        age=26,
        weight=62.0,
        height=168.0,
        gender="female",
        personal_goals="Run 5km three times a week",
    )
    add_medication(
        db,
        name="SecretPrescriptionDrugXYZ",
        dosage_note="500mg private dose",
        intake_times="08:00, 20:00",
        start_date=date.today().strftime(DATE_FMT),
    )
    act_id = add_activity(db, "Morning Run", "Cardio", 5.0, "km")
    log_progress(db, act_id, date.today().strftime(DATE_FMT), 5.0)

    ctx = build_anonymized_context(db, user)
    serialized = json.dumps(ctx, ensure_ascii=False)

    assert "Morning Run" in serialized
    assert ctx["bmi_category"] == "normal"
    assert ctx["personal_goal"] == "Run 5km three times a week"

    # Strict privacy assertions
    assert "secret_user_99" not in serialized
    assert "Aigerim" not in serialized
    assert "super_secret_password" not in serialized
    assert "SecretPrescriptionDrugXYZ" not in serialized
    assert "500mg private dose" not in serialized


def test_offline_coach_responses_kz_ru_en_and_medical_refusal() -> None:
    """Verify built-in offline coach motivates, reviews week, suggests habits, and refuses medical queries."""
    db = connect(":memory:")
    act1 = add_activity(db, "Morning Run", "Cardio", 5.0, "km")
    act2 = add_activity(db, "Water Hydration", "Hydration", 2.5, "L")
    today = date.today()
    for offset in range(5):
        day = (today - timedelta(days=offset)).strftime(DATE_FMT)
        log_progress(db, act1, day, 5.5)
    log_progress(db, act2, today.strftime(DATE_FMT), 2.5)

    ctx = build_anonymized_context(db, {"personal_goals": "Build endurance"})

    # Motivation with 5-day streak
    ru_mot = generate_offline_advice("Мотивация", ctx, lang="ru")
    assert "5" in ru_mot
    kz_mot = generate_offline_advice("Мотивация", ctx, lang="kz")
    assert "5" in kz_mot
    en_mot = generate_offline_advice("Motivate me", ctx, lang="en")
    assert "5" in en_mot

    # Weekly review highlights weakest habit
    ru_week = generate_offline_advice("Разбор недели", ctx, lang="ru")
    assert "Water Hydration" in ru_week
    kz_week = generate_offline_advice("Апталық талдау", ctx, lang="kz")
    assert "Water Hydration" in kz_week
    en_week = generate_offline_advice("Weekly review", ctx, lang="en")
    assert "Water Hydration" in en_week

    # Suggest new habits
    en_sug = generate_offline_advice("Suggest new habits", ctx, lang="en")
    assert "•" in en_sug

    # Medical query refusal
    med_ru = generate_offline_advice("Какое лекарство выпить и какой диагноз?", ctx, lang="ru")
    assert "не врач" in med_ru
    med_kz = generate_offline_advice("Қандай дәрі ішу керек?", ctx, lang="kz")
    assert "дәрігер емеспін" in med_kz
    med_en = generate_offline_advice("What medication dosage should I take?", ctx, lang="en")
    assert "not a doctor" in med_en


def test_gemini_api_success_and_graceful_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify Gemini API happy path and automatic offline fallback on network/quota error."""
    db = connect(":memory:")
    save_ai_api_key(db, "AIzaSy-test-local-key")
    assert get_ai_api_key(db) == "AIzaSy-test-local-key"

    # 1. Mock successful Gemini response
    fake_payload = {
        "candidates": [
            {"content": {"parts": [{"text": "Great 5-day streak! Keep pushing forward!"}]}}
        ]
    }

    class _FakeResp:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return json.dumps(fake_payload).encode("utf-8")

    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=12.0: _FakeResp())

    res_ok = ask_ai_coach(db, None, "Give me motivation", lang="en")
    assert res_ok["source"] == "gemini"
    assert "Great 5-day streak" in res_ok["reply"]

    # 2. Mock HTTP 429 rate limit / offline error -> graceful fallback without exception
    def _raise_429(req: object, timeout: float = 12.0) -> object:
        raise urllib.error.HTTPError(
            url="https://example.com",
            code=429,
            msg="Too Many Requests",
            hdrs=None,  # type: ignore[arg-type]
            fp=BytesIO(b""),
        )

    monkeypatch.setattr("urllib.request.urlopen", _raise_429)

    res_fb = ask_ai_coach(db, None, "Weekly review", lang="en")
    assert res_fb["source"] == "offline_fallback"
    assert res_fb["reply"]

    history = get_chat_history(db)
    assert len(history) == 4  # 2 user + 2 assistant
    clear_chat_history(db)
    assert get_chat_history(db) == []


def test_ui_ai_coach_interactions(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify floating circular AI button, compact chat popup, key saving, and chat actions."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    fake_page = MagicMock(spec=ft.Page)
    db = connect(":memory:")
    ui = ActivityTrackerUI(fake_page, db, initial_lang="ru")
    ui._on_guest_login()

    # Hidden on Habits tab (tab 0)
    ui.render_tab(0)
    assert ui.ai_fab_overlay.visible is False
    assert ui.ai_chat_overlay.visible is False

    # Floating circular button appears on Profile tab (tab 4)
    ui.render_tab(4)
    assert ui.ai_fab_overlay.visible is True
    assert ui.ai_chat_overlay.visible is False

    # Tapping the circular button opens the compact floating chat window
    ui._on_open_ai_chat()
    assert ui.ai_chat_open is True
    assert ui.ai_fab_overlay.visible is False
    assert ui.ai_chat_overlay.visible is True
    assert ui.ai_chat_backdrop.visible is True

    ui._on_toggle_ai_key_panel()
    assert ui.ai_key_expanded is True

    ui.ai_key_in.value = ""
    ui._on_save_ai_key()
    assert ui.ai_key_expanded is False
    assert get_ai_api_key(db) == ""

    ui.ai_prompt_in.value = "Разбор недели"
    ui._on_send_ai_message()
    assert len(get_chat_history(db)) == 2

    ui._on_clear_ai_chat()
    assert len(get_chat_history(db)) == 0

    # Closing minimizes back to floating circular icon
    ui._on_close_ai_chat()
    assert ui.ai_chat_open is False
    assert ui.ai_fab_overlay.visible is True
    assert ui.ai_chat_overlay.visible is False
