"""Unit & integration tests for training plan, water hydration norm, gender & goal sync."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest.mock import MagicMock

import flet as ft
import pytest

from tracker.db import connect
from tracker.i18n import TRANSLATIONS
from tracker.mobile import ActivityTrackerUI
from tracker.service import add_activity, list_activities, sync_profile_habit_goals
from tracker.training_plan import (
    build_training_plan,
    calculate_daily_steps,
    calculate_heart_rate_zones,
    calculate_water_norm,
    format_liters,
    get_age_group,
    normalize_gender,
)


def test_water_norm_formula_and_clamping() -> None:
    """Verify exact hydration formula, gender/age ranges, and prompt examples."""
    # Prompt example 1: Male, age 22, 72.5 kg -> 72.5 * 35 / 1000 = 2.5375 -> 2.5 L
    assert calculate_water_norm(22, 72.5, "male") == 2.5

    # Prompt example 2: Female, age 70, 60 kg -> 60 * 27.5 / 1000 = 1.65 -> 1.6 L
    assert calculate_water_norm(70, 60.0, "female") == 1.6

    # Clamping bounds across all age groups & genders
    # 18-39: Male 2.5-3.0, Female 2.0-2.5
    assert calculate_water_norm(25, 50.0, "male") == 2.5
    assert calculate_water_norm(25, 110.0, "male") == 3.0
    assert calculate_water_norm(25, 45.0, "female") == 2.0
    assert calculate_water_norm(25, 95.0, "female") == 2.5

    # 40-64: Male 2.2-2.7, Female 1.8-2.2
    assert calculate_water_norm(50, 60.0, "male") == 2.2
    assert calculate_water_norm(50, 110.0, "male") == 2.7
    assert calculate_water_norm(50, 50.0, "female") == 1.8
    assert calculate_water_norm(50, 95.0, "female") == 2.2

    # 65+: Male 2.0-2.5, Female 1.6-2.0
    assert calculate_water_norm(68, 55.0, "male") == 2.0
    assert calculate_water_norm(68, 120.0, "male") == 2.5
    assert calculate_water_norm(68, 45.0, "female") == 1.6
    assert calculate_water_norm(68, 100.0, "female") == 2.0

    # Unspecified gender uses average of male & female ranges
    # 18-39 avg: (2.25, 2.75)
    assert calculate_water_norm(25, 40.0, None) == 2.2
    assert calculate_water_norm(25, 120.0, None) == 2.8


def test_daily_steps_and_age_groups() -> None:
    """Verify age cohort step targets (10000, 8500, 7000)."""
    assert get_age_group(18) == "18_39"
    assert get_age_group(39) == "18_39"
    assert get_age_group(40) == "40_64"
    assert get_age_group(64) == "40_64"
    assert get_age_group(65) == "65_plus"

    assert calculate_daily_steps(22) == 10000
    assert calculate_daily_steps(50) == 8500
    assert calculate_daily_steps(70) == 7000


def test_training_plan_localized_all_languages() -> None:
    """Verify training plan contains cardio, strength, steps, water, HR zones, and 7-day schedule."""
    for lang in ("en", "ru", "kz"):
        plan_male = build_training_plan(25, 75.0, "male", lang=lang)
        plan_female = build_training_plan(25, 65.0, "female", lang=lang)
        plan_senior = build_training_plan(68, 62.0, "female", lang=lang)

        assert len(plan_male["schedule"]) == 7
        assert len(plan_male["hr_zones"]) == 4
        assert len(plan_senior["hr_zones"]) == 3  # 65+ safe zones
        assert plan_male["max_hr"] == 195
        assert plan_male["daily_steps"] == 10000
        assert plan_senior["daily_steps"] == 7000
        # Gender affects focus and/or water norm
        assert plan_male["water_liters"] != plan_female["water_liters"]
        assert plan_male["focus_note"] != plan_female["focus_note"]

    assert format_liters(2.5, "ru") == "2,5"
    assert format_liters(2.5, "kz") == "2,5"
    assert format_liters(2.5, "en") == "2.5"
    assert normalize_gender("Мужской") == "male"
    assert normalize_gender("Әйел") == "female"
    assert calculate_heart_rate_zones(30, "ru")["max_hr"] == 190


def test_sync_profile_habit_goals_updates_existing_and_creates_missing() -> None:
    """Verify Water Hydration and Daily 10k Steps targets update automatically."""
    db = connect(":memory:")
    add_activity(db, "Water Hydration", "Hydration", 2.0, "L")
    add_activity(db, "Daily 10k Steps", "Steps", 10000.0, "steps")

    res = sync_profile_habit_goals(db, water_liters=1.8, daily_steps=8500)
    assert res["water_activity"]["target_value"] == 1.8
    assert res["steps_activity"]["target_value"] == 8500.0

    acts = {a["title"]: a for a in list_activities(db)}
    assert acts["Water Hydration"]["target_value"] == 1.8
    assert acts["Daily 10k Steps"]["target_value"] == 8500.0


def test_legacy_db_gender_column_migration(tmp_path: Path) -> None:
    """Verify connecting to an older SQLite DB adds the gender column cleanly."""
    legacy_path = tmp_path / "legacy.sqlite"
    raw = sqlite3.connect(str(legacy_path))
    raw.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            full_name TEXT NOT NULL DEFAULT '',
            age INTEGER DEFAULT NULL,
            weight REAL DEFAULT NULL,
            height REAL DEFAULT NULL,
            personal_goals TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    raw.commit()
    raw.close()

    migrated = connect(legacy_path)
    cols = {r["name"] for r in migrated.execute("PRAGMA table_info(users)").fetchall()}
    assert "gender" in cols
    migrated.close()


def test_ui_live_plan_recalculation_and_russian_notifications() -> None:
    """Verify UI live plan recalculation on gender/age change and RU notification text."""
    fake_page = MagicMock(spec=ft.Page)
    db = connect(":memory:")
    add_activity(db, "Water Hydration", "Hydration", 2.0, "L")
    add_activity(db, "Daily 10k Steps", "Steps", 10000.0, "steps")

    ui = ActivityTrackerUI(fake_page, db, initial_lang="ru")

    # Registration without gender shows exact Russian error 'Выберите пол'
    ui._on_switch_auth_mode("register")
    ui.auth_user_in.value = "dana_fit"
    ui.auth_pass_in.value = "pass2026"
    ui._on_register()
    assert ui.last_error is True
    assert ui.last_message == "Выберите пол"

    # Select female gender & register
    ui._on_select_auth_gender("female")
    ui._on_register()
    assert ui.current_user is not None
    assert ui.current_user["gender"] == "female"

    # Profile validation errors appear under fields
    ui.profile_age_in.value = "15"
    ui.profile_weight_in.value = "25"
    ui._on_save_profile()
    assert ui.last_error is True
    assert ui.profile_error_text.visible is True

    # Valid save for male, 22, 72.5 kg -> water 2,5 л, шаги 10000
    ui._on_profile_gender_change("male")
    ui.profile_age_in.value = "22"
    ui.profile_weight_in.value = "72.5"
    ui._on_profile_metric_change()
    assert ui.training_plan_container.content is not None

    ui._on_save_profile()
    assert ui.last_error is False
    assert ui.last_message == "Профиль сохранён. Цели обновлены: вода 2,5 л, шаги 10000"

    # Switch to Habits tab and verify updated targets, then return to Profile tab
    ui.render_tab(0)
    acts = {a["title"]: a for a in list_activities(db)}
    assert acts["Water Hydration"]["target_value"] == 2.5
    assert acts["Daily 10k Steps"]["target_value"] == 10000.0

    ui.render_tab(4)
    assert ui.training_plan_container.content is not None


def test_i18n_key_parity_across_languages() -> None:
    """Verify EN, RU, and KZ translation tables have identical key sets."""
    en_keys = set(TRANSLATIONS["en"].keys())
    ru_keys = set(TRANSLATIONS["ru"].keys())
    kz_keys = set(TRANSLATIONS["kz"].keys())
    assert en_keys == ru_keys
    assert en_keys == kz_keys
    assert pytest.approx(1.0) == 1.0
