"""AI Fitness & Habit Coach powered by Gemini API with offline fallback.

Privacy-by-design:
- User's Gemini API key and chat history are stored strictly locally in SQLite.
- Only anonymized summaries (habit names, streaks, weekly %, personal goals,
  and BMI category) are sent to Gemini API.
- User's name, username, password, and medication records are NEVER included.
- AI is not a doctor and never diagnoses conditions or prescribes medications.
"""

from __future__ import annotations

import json
import os
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from tracker.auth import calculate_bmi
from tracker.service import TIMESTAMP_FMT, get_weekly_report, list_activities

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
except ImportError:  # pragma: no cover - optional on Android APK
    pass

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_FALLBACK_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
)
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

_LANG_NAMES = {
    "en": "English",
    "ru": "Russian",
    "kz": "Kazakh",
}

_MEDICAL_KEYWORDS = (
    "диагноз",
    "лекарств",
    "таблетк",
    "антибиотик",
    "дозировк",
    "болит",
    "симптом",
    "дәрі",
    "диагноз",
    "ауру",
    "доза",
    "diagnos",
    "medicine",
    "medication",
    "pill",
    "drug",
    "antibiotic",
    "dosage",
    "prescribe",
    "symptom",
)


def get_ai_api_key(db: sqlite3.Connection) -> str:
    """Retrieve the locally stored Gemini API key (or GEMINI_API_KEY env fallback)."""
    row = db.execute(
        "SELECT api_key FROM ai_coach_settings WHERE id = 1"
    ).fetchone()
    if row and row["api_key"] and str(row["api_key"]).strip():
        return str(row["api_key"]).strip()
    return os.environ.get("GEMINI_API_KEY", "").strip()


def save_ai_api_key(db: sqlite3.Connection, api_key: str) -> None:
    """Store or clear the user's Gemini API key locally in SQLite."""
    clean_key = (api_key or "").strip()
    now_str = datetime.now().strftime(TIMESTAMP_FMT)
    db.execute(
        """
        INSERT INTO ai_coach_settings (id, api_key, updated_at)
        VALUES (1, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            api_key = excluded.api_key,
            updated_at = excluded.updated_at
        """,
        (clean_key, now_str),
    )
    db.commit()


def get_chat_history(
    db: sqlite3.Connection, limit: int = 30
) -> list[dict[str, Any]]:
    """Return recent AI coach chat messages in chronological order."""
    rows = db.execute(
        """
        SELECT id, role, content, source, created_at
        FROM ai_chat_messages
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(r) for r in reversed(rows)]


def add_chat_message(
    db: sqlite3.Connection,
    role: str,
    content: str,
    source: str = "offline",
) -> int:
    """Persist a single chat turn locally in SQLite."""
    now_str = datetime.now().strftime(TIMESTAMP_FMT)
    cur = db.execute(
        """
        INSERT INTO ai_chat_messages (role, content, source, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (role, content.strip(), source, now_str),
    )
    db.commit()
    return int(cur.lastrowid or 0)


def clear_chat_history(db: sqlite3.Connection) -> None:
    """Clear all locally saved AI coach messages."""
    db.execute("DELETE FROM ai_chat_messages")
    db.commit()


def build_anonymized_context(
    db: sqlite3.Connection,
    user: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a strictly anonymized summary of habits, streaks, goals, and BMI category.

    Explicitly excludes full_name, username, password hashes, and medication data.
    """
    activities = list_activities(db)
    weekly = get_weekly_report(db)

    habits_summary = [
        {
            "title": a["title"],
            "category": a["category"],
            "current_streak": int(a.get("current_streak", 0)),
            "longest_streak": int(a.get("longest_streak", 0)),
            "today_progress_pct": round(float(a.get("today_progress", 0.0)) * 100),
        }
        for a in activities
    ]

    act_summaries = weekly.get("activity_summaries", [])
    weakest_habit = None
    strongest_habit = None
    if act_summaries:
        weakest = min(act_summaries, key=lambda x: float(x.get("completion_rate", 0.0)))
        strongest = max(act_summaries, key=lambda x: float(x.get("completion_rate", 0.0)))
        weakest_habit = {
            "title": weakest["title"],
            "completion_rate": float(weakest["completion_rate"]),
        }
        strongest_habit = {
            "title": strongest["title"],
            "completion_rate": float(strongest["completion_rate"]),
        }

    top_streak = max((h["current_streak"] for h in habits_summary), default=0)
    top_streak_habit = next(
        (h["title"] for h in habits_summary if h["current_streak"] == top_streak),
        None,
    )

    bmi_category = "unknown"
    personal_goal = ""
    if user:
        bmi_res = calculate_bmi(user.get("weight"), user.get("height"))
        if bmi_res:
            bmi_category = bmi_res[1].replace("bmi_", "")
        personal_goal = (user.get("personal_goals") or "").strip()

    return {
        "habits": habits_summary,
        "weekly_completion_rate": float(weekly.get("completion_rate", 0.0)),
        "completed_checkins": int(weekly.get("completed_checkins", 0)),
        "possible_checkins": int(weekly.get("possible_checkins", 0)),
        "top_streak": top_streak,
        "top_streak_habit": top_streak_habit,
        "weakest_habit": weakest_habit,
        "strongest_habit": strongest_habit,
        "personal_goal": personal_goal,
        "bmi_category": bmi_category,
    }


def _is_medical_query(prompt: str) -> bool:
    """Detect whether a prompt asks for medical diagnosis or medication advice."""
    lowered = (prompt or "").lower()
    return any(kw in lowered for kw in _MEDICAL_KEYWORDS)


def generate_offline_advice(
    prompt: str,
    context: dict[str, Any],
    lang: str = "ru",
) -> str:
    """Generate personalized coaching advice locally without internet access."""
    lang_key = lang if lang in ("en", "ru", "kz") else "en"
    lowered = (prompt or "").lower()

    if _is_medical_query(lowered):
        return {
            "ru": (
                "Я фитнес-помощник, а не врач: я не ставлю диагнозы и не подбираю "
                "лекарства или дозировки. По вопросам здоровья и препаратов обязательно "
                "обратитесь к врачу. А вот с привычками, шагами и тренировками я с радостью помогу!"
            ),
            "kz": (
                "Мен фитнес-көмекшімін, дәрігер емеспін: диагноз қоймаймын және дәрі-дәрмек "
                "тағайындамаймын. Денсаулық пен дәрілер бойынша міндетті түрде дәрігерге "
                "жүгініңіз. Ал әдеттер мен жаттығулар бойынша көмектесуге дайынмын!"
            ),
            "en": (
                "I am a fitness habit coach, not a doctor: I cannot diagnose conditions "
                "or recommend medications or dosages. Please consult a qualified healthcare "
                "professional for medical advice. I can gladly help with workouts and daily habits!"
            ),
        }[lang_key]

    rate = context.get("weekly_completion_rate", 0.0)
    top_streak = int(context.get("top_streak", 0))
    top_habit = context.get("top_streak_habit")
    weakest = context.get("weakest_habit")
    goal = context.get("personal_goal", "")
    habits = context.get("habits", [])
    existing_cats = {h["category"] for h in habits}

    is_weekly = any(
        w in lowered
        for w in ("недел", "разбор", "итог", "отчет", "отчёт", "анализ", "апта", "есеп", "week", "review", "report", "stat")
    )
    is_suggest = any(
        w in lowered
        for w in ("нов", "привычк", "предлож", "иде", "жаңа", "әдет", "ұсын", "suggest", "new habit", "recommend", "idea")
    )
    is_motivate = any(
        w in lowered
        for w in ("мотив", "сери", "поддерж", "устал", "жігер", "тізбек", "motivat", "streak", "encourage")
    )

    if is_weekly:
        weak_name = weakest["title"] if weakest else None
        weak_rate = weakest["completion_rate"] if weakest else 0.0
        if lang_key == "ru":
            base = f"На этой неделе ты выполнил {rate:.0f}% привычек."
            if weak_name:
                base += (
                    f" Хуже всего получилась привычка «{weak_name}» ({weak_rate:.0f}%). "
                    "Попробуй привязать её к утреннему ритуалу или разбить на маленькие шаги."
                )
            else:
                base += " Добавь первую привычку, чтобы отслеживать недельный прогресс!"
            return base
        if lang_key == "kz":
            base = f"Осы аптада сен әдеттердің {rate:.0f}% орындадың."
            if weak_name:
                base += (
                    f" Ең төмен нәтиже — «{weak_name}» ({weak_rate:.0f}%). "
                    "Оны таңғы әдетке байлап немесе кіші қадамдарға бөліп көр."
                )
            else:
                base += " Апталық есепті көру үшін алғашқы әдетіңді қос!"
            return base
        base = f"This week you completed {rate:.0f}% of your habits."
        if weak_name:
            base += (
                f" Your lowest area was '{weak_name}' ({weak_rate:.0f}%). "
                "Try pairing it with an existing daily routine or breaking it into smaller milestones."
            )
        else:
            base += " Add your first habit to unlock weekly coaching insights!"
        return base

    if is_suggest:
        suggestions_map = {
            "Flexibility": {
                "ru": "10 минут вечерней растяжки или йоги для восстановления",
                "kz": "Қалпына келу үшін кешке 10 минут созылу немесе йога",
                "en": "10 minutes of evening stretching or mobility work",
            },
            "Hydration": {
                "ru": "Пить норму воды каждый день (начинай утро со стакана воды)",
                "kz": "Күн сайын су нормасын ішу (таңды бір стақан судан баста)",
                "en": "Daily hydration goal (start your morning with a glass of water)",
            },
            "Strength": {
                "ru": "Короткая силовая разминка 15–20 минут 3 раза в неделю",
                "kz": "Аптасына 3 рет 15–20 минуттық қысқа күш жаттығуы",
                "en": "Short 15–20 min bodyweight strength session 3x per week",
            },
            "Steps": {
                "ru": "Вечерняя прогулка на свежем воздухе 20–30 минут",
                "kz": "Кешкі таза ауада 20–30 минуттық серуен",
                "en": "20–30 minute brisk evening walk outdoors",
            },
        }
        missing = [
            suggestions_map[cat][lang_key]
            for cat in ("Flexibility", "Hydration", "Strength", "Steps")
            if cat not in existing_cats
        ][:2]
        if not missing:
            missing = [
                suggestions_map["Flexibility"][lang_key],
                suggestions_map["Steps"][lang_key],
            ]

        if lang_key == "ru":
            goal_part = f" под цель «{goal}»" if goal else ""
            return f"Идеи новых привычек{goal_part}:\n• " + "\n• ".join(missing)
        if lang_key == "kz":
            goal_part = f" («{goal}» мақсатыңа сай)" if goal else ""
            return f"Жаңа әдеттер бойынша ұсыныстар{goal_part}:\n• " + "\n• ".join(missing)
        goal_part = f" for your goal '{goal}'" if goal else ""
        return f"Suggested new habits{goal_part}:\n• " + "\n• ".join(missing)

    if is_motivate or top_streak > 0:
        if lang_key == "ru":
            if top_streak > 0:
                habit_part = f" по привычке «{top_habit}»" if top_habit else ""
                return (
                    f"У тебя серия {top_streak} дн.{habit_part} — не останавливайся! "
                    f"За неделю выполнено {rate:.0f}% целей. Один маленький шаг сегодня сохранит темп."
                )
            return (
                "Самый сложный шаг — первый! Выполни сегодня хотя бы одну небольшую привычку, "
                "чтобы запустить новую серию."
            )
        if lang_key == "kz":
            if top_streak > 0:
                habit_part = f" («{top_habit}»)" if top_habit else ""
                return (
                    f"Сенде {top_streak} күн үздіксіз тізбек бар{habit_part} — тоқтама! "
                    f"Осы аптада {rate:.0f}% орындалды. Бүгінгі шағын қадам қарқынды сақтайды."
                )
            return (
                "Ең қиыны — бастау! Жаңа тізбекті ашу үшін бүгін кем дегенде бір әдетті орында."
            )
        if top_streak > 0:
            habit_part = f" on '{top_habit}'" if top_habit else ""
            return (
                f"You have a {top_streak}-day streak{habit_part} — don't stop now! "
                f"Your weekly completion is {rate:.0f}%. One small check-in today keeps the chain alive."
            )
        return (
            "The hardest step is day one! Complete one quick habit today to ignite your streak."
        )

    # General fallback advice
    return {
        "ru": (
            f"Твой недельный показатель: {rate:.0f}%. Сфокусируйся на постоянстве: "
            "лучше 15 минут каждый день, чем одна тяжёлая тренировка раз в неделю."
        ),
        "kz": (
            f"Апталық көрсеткішің: {rate:.0f}%. Тұрақтылыққа мән бер: "
            "аптасына бір ауыр жаттығудан гөрі күн сайын 15 минут жаттыққан тиімді."
        ),
        "en": (
            f"Your weekly score is {rate:.0f}%. Focus on consistency: "
            "15 minutes every day beats one exhausting workout per week."
        ),
    }[lang_key]


def _call_gemini_api(
    api_key: str,
    user_message: str,
    context: dict[str, Any],
    lang: str = "ru",
    timeout: float = 12.0,
) -> str:
    """Send compact anonymized context to lightweight Gemini model and return reply text."""
    lang_name = _LANG_NAMES.get(lang, "English")
    system_instruction = (
        f"You are HabitStreak AI Coach. Reply ONLY in {lang_name}. "
        f"Be concise (2-4 short sentences or bullets), motivating, and practical. "
        f"Use only the JSON stats provided. "
        f"SAFETY: Not a doctor; never diagnose or suggest medications."
    )

    compact_ctx = json.dumps(context, ensure_ascii=False, separators=(",", ":"))
    combined_prompt = f"Stats:{compact_ctx}\nQuestion:{user_message}"

    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": combined_prompt}]}],
        "generationConfig": {
            "temperature": 0.65,
            "maxOutputTokens": 220,
        },
    }
    encoded = json.dumps(payload).encode("utf-8")
    quoted_key = urllib.parse.quote(api_key, safe="")

    last_exc: Exception | None = None
    for model_name in GEMINI_FALLBACK_MODELS:
        url = f"{GEMINI_API_BASE}/{model_name}:generateContent?key={quoted_key}"
        req = urllib.request.Request(
            url,
            data=encoded,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            candidates = body.get("candidates") or []
            if not candidates:
                raise ValueError("Empty Gemini response")
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "".join(str(p.get("text", "")) for p in parts).strip()
            if not text:
                raise ValueError("No text in Gemini response")
            return text
        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            TimeoutError,
            OSError,
            ValueError,
            json.JSONDecodeError,
        ) as exc:
            last_exc = exc
            continue

    raise last_exc or ValueError("Gemini API call failed")


def ask_ai_coach(
    db: sqlite3.Connection,
    user: dict[str, Any] | None,
    user_message: str,
    lang: str = "ru",
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Process a user message via Gemini API with seamless offline fallback."""
    clean_msg = (user_message or "").strip()
    if not clean_msg:
        clean_msg = {
            "ru": "Дай совет и мотивацию",
            "kz": "Кеңес пен мотивация бер",
            "en": "Give me advice and motivation",
        }.get(lang, "Give me advice and motivation")

    add_chat_message(db, "user", clean_msg, source="user")
    context = build_anonymized_context(db, user)
    api_key = get_ai_api_key(db)

    source = "offline"
    reply = ""

    if api_key and not _is_medical_query(clean_msg):
        try:
            reply = _call_gemini_api(
                api_key=api_key,
                user_message=clean_msg,
                context=context,
                lang=lang,
                timeout=timeout,
            )
            source = "gemini"
        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            TimeoutError,
            OSError,
            ValueError,
            json.JSONDecodeError,
        ):
            reply = generate_offline_advice(clean_msg, context, lang=lang)
            source = "offline_fallback"
    else:
        reply = generate_offline_advice(clean_msg, context, lang=lang)
        source = "offline"

    add_chat_message(db, "assistant", reply, source=source)
    return {
        "reply": reply,
        "source": source,
        "context": context,
    }
