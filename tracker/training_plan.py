"""Age- and gender-based training plan & hydration norm calculator.

Supports Kazakh (kz), Russian (ru), and English (en) localization.
"""

from __future__ import annotations

from typing import Any

VALID_GENDERS = ("male", "female")

# (age_group) -> (ml_per_kg, daily_steps)
_AGE_PARAMS: dict[str, tuple[float, int]] = {
    "18_39": (35.0, 10000),
    "40_64": (30.0, 8500),
    "65_plus": (27.5, 7000),
}

# (age_group, gender) -> (min_liters, max_liters)
_WATER_RANGES: dict[str, dict[str, tuple[float, float]]] = {
    "18_39": {
        "male": (2.5, 3.0),
        "female": (2.0, 2.5),
    },
    "40_64": {
        "male": (2.2, 2.7),
        "female": (1.8, 2.2),
    },
    "65_plus": {
        "male": (2.0, 2.5),
        "female": (1.6, 2.0),
    },
}


def normalize_gender(gender: str | None) -> str | None:
    """Normalize gender string to 'male', 'female', or None."""
    if gender is None:
        return None
    clean = str(gender).strip().lower()
    if clean in ("male", "m", "мужской", "ер"):
        return "male"
    if clean in ("female", "f", "женский", "әйел"):
        return "female"
    return None


def get_age_group(age: int) -> str:
    """Map numeric age to one of three recommendation cohorts."""
    if age <= 39:
        return "18_39"
    if age <= 64:
        return "40_64"
    return "65_plus"


def calculate_water_norm(
    age: int,
    weight: float,
    gender: str | None = None,
) -> float:
    """Calculate recommended daily water intake in liters.

    Formula:
      1. Multiply weight (kg) by age coefficient:
         - <= 39 years: 35 ml/kg
         - 40–64 years: 30 ml/kg
         - 65+ years: 27.5 ml/kg
      2. Clamp to the gender & age-group range. If gender is unspecified,
         clamp to the average of male and female range bounds.
      3. Round to 1 decimal place.
    """
    group = get_age_group(int(age))
    coeff, _ = _AGE_PARAMS[group]
    raw_liters = (float(weight) * coeff) / 1000.0

    norm_gender = normalize_gender(gender)
    ranges = _WATER_RANGES[group]
    if norm_gender in ranges:
        min_l, max_l = ranges[norm_gender]
    else:
        male_min, male_max = ranges["male"]
        female_min, female_max = ranges["female"]
        min_l = (male_min + female_min) / 2.0
        max_l = (male_max + female_max) / 2.0

    clamped = max(min_l, min(max_l, raw_liters))
    return round(clamped, 1)


def calculate_daily_steps(age: int) -> int:
    """Return recommended daily step goal for the user's age group."""
    group = get_age_group(int(age))
    _, steps = _AGE_PARAMS[group]
    return steps


def format_liters(liters: float, lang: str = "en") -> str:
    """Format liter value using comma for RU/KZ and dot for EN."""
    formatted = f"{liters:.1f}"
    if lang in ("ru", "kz"):
        return formatted.replace(".", ",")
    return formatted


def calculate_heart_rate_zones(age: int, lang: str = "en") -> dict[str, Any]:
    """Calculate target heart rate zones based on HR_max = 220 - age."""
    max_hr = max(120, 220 - int(age))
    group = get_age_group(int(age))

    zone_labels: dict[str, list[tuple[str, float, float, str]]] = {
        "en": [
            ("Warm-up & Recovery", 0.50, 0.60, "sky"),
            ("Fat Burn / Endurance", 0.60, 0.70, "mint"),
            ("Aerobic Cardio", 0.70, 0.80, "amber"),
            ("High Intensity", 0.80, 0.90, "flame"),
        ],
        "ru": [
            ("Разминка и восстановление", 0.50, 0.60, "sky"),
            ("Жиросжигание / выносливость", 0.60, 0.70, "mint"),
            ("Аэробное кардио", 0.70, 0.80, "amber"),
            ("Интенсивная нагрузка", 0.80, 0.90, "flame"),
        ],
        "kz": [
            ("Қыздырыну және қалпына келу", 0.50, 0.60, "sky"),
            ("Май жағу / төзімділік", 0.60, 0.70, "mint"),
            ("Аэробты кардио", 0.70, 0.80, "amber"),
            ("Жоғары қарқындылық", 0.80, 0.90, "flame"),
        ],
    }
    bpm_unit = {"en": "bpm", "ru": "уд/мин", "kz": "соқ/мин"}.get(lang, "bpm")
    selected = zone_labels.get(lang, zone_labels["en"])
    # For 65+, emphasize safe zones up to 80% max HR
    if group == "65_plus":
        selected = selected[:3]

    zones: list[dict[str, Any]] = []
    for name, lo, hi, color_key in selected:
        lo_bpm = round(max_hr * lo)
        hi_bpm = round(max_hr * hi)
        zones.append({
            "name": name,
            "pct": f"{int(lo * 100)}–{int(hi * 100)}%",
            "bpm_range": f"{lo_bpm}–{hi_bpm} {bpm_unit}",
            "color_key": color_key,
        })

    return {
        "max_hr": max_hr,
        "bpm_unit": bpm_unit,
        "zones": zones,
    }


_DAYS_SHORT: dict[str, list[str]] = {
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    "ru": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"],
    "kz": ["Дс", "Сс", "Ср", "Бс", "Жм", "Сн", "Жс"],
}


def _build_weekly_schedule(
    age_group: str,
    gender: str | None,
    lang: str,
) -> list[dict[str, str]]:
    """Build a localized 7-day workout schedule adapted to age group and gender."""
    is_female = gender == "female"

    templates: dict[str, dict[str, list[tuple[str, str, str]]]] = {
        "18_39": {
            "ru": [
                (
                    "Силовая: ноги и ягодицы + кор"
                    if is_female
                    else "Силовая: верх тела и кор",
                    "45 мин",
                    "strength",
                ),
                ("Кардио: бег / велосипед", "35 мин", "cardio"),
                (
                    "Силовая: всё тело (круговая)"
                    if is_female
                    else "Силовая: ноги и спина",
                    "45 мин",
                    "strength",
                ),
                ("Активное восстановление: йога и растяжка", "30 мин", "flexibility"),
                (
                    "Силовая: верх тела + осанка"
                    if is_female
                    else "Силовая: фулбоди + пресс",
                    "45 мин",
                    "strength",
                ),
                ("Кардио: интервалы или плавание", "40 мин", "cardio"),
                ("Прогулка на свежем воздухе и отдых", "40 мин", "recovery"),
            ],
            "en": [
                (
                    "Strength: Lower Body & Core"
                    if is_female
                    else "Strength: Upper Body & Core",
                    "45 min",
                    "strength",
                ),
                ("Cardio: Running / Cycling", "35 min", "cardio"),
                (
                    "Strength: Full-Body Circuit"
                    if is_female
                    else "Strength: Legs & Back",
                    "45 min",
                    "strength",
                ),
                ("Active Recovery: Yoga & Stretching", "30 min", "flexibility"),
                (
                    "Strength: Upper Body & Posture"
                    if is_female
                    else "Strength: Full Body & Abs",
                    "45 min",
                    "strength",
                ),
                ("Cardio: Intervals or Swimming", "40 min", "cardio"),
                ("Outdoor Walk & Rest", "40 min", "recovery"),
            ],
            "kz": [
                (
                    "Күш жаттығуы: аяқ пен кор"
                    if is_female
                    else "Күш жаттығуы: дененің жоғарғы бөлігі",
                    "45 мин",
                    "strength",
                ),
                ("Кардио: жүгіру / велосипед", "35 мин", "cardio"),
                (
                    "Күш жаттығуы: бүкіл денеге"
                    if is_female
                    else "Күш жаттығуы: аяқ пен арқа",
                    "45 мин",
                    "strength",
                ),
                ("Белсенді демалыс: йога және созылу", "30 мин", "flexibility"),
                (
                    "Күш жаттығуы: арқа және сымбат"
                    if is_female
                    else "Күш жаттығуы: фулбоди + пресс",
                    "45 мин",
                    "strength",
                ),
                ("Кардио: интервалды немесе жүзу", "40 мин", "cardio"),
                ("Таза ауада серуендеу және демалыс", "40 мин", "recovery"),
            ],
        },
        "40_64": {
            "ru": [
                (
                    "Силовая (умеренная): тонус и суставы"
                    if is_female
                    else "Силовая (умеренная): базовые упражнения",
                    "40 мин",
                    "strength",
                ),
                ("Кардио: быстрая ходьба / эллипс", "35 мин", "cardio"),
                ("Пилатес / растяжка и спина", "30 мин", "flexibility"),
                (
                    "Силовая: ноги, спина и баланс"
                    if is_female
                    else "Силовая: корпус, руки и ноги",
                    "40 мин",
                    "strength",
                ),
                ("Кардио: плавание или велосипед", "35 мин", "cardio"),
                ("Лёгкое кардио + суставная гимнастика", "30 мин", "cardio"),
                ("Спокойная прогулка и восстановление", "35 мин", "recovery"),
            ],
            "en": [
                (
                    "Moderate Strength: Tone & Joint Support"
                    if is_female
                    else "Moderate Strength: Compound Basics",
                    "40 min",
                    "strength",
                ),
                ("Cardio: Brisk Walking / Elliptical", "35 min", "cardio"),
                ("Pilates / Back Mobility & Stretching", "30 min", "flexibility"),
                (
                    "Strength: Legs, Back & Balance"
                    if is_female
                    else "Strength: Core, Arms & Legs",
                    "40 min",
                    "strength",
                ),
                ("Cardio: Swimming or Cycling", "35 min", "cardio"),
                ("Light Cardio + Joint Mobility", "30 min", "cardio"),
                ("Relaxed Walk & Recovery", "35 min", "recovery"),
            ],
            "kz": [
                (
                    "Орташа күш: тонус және буын қолдау"
                    if is_female
                    else "Орташа күш: базалық жаттығулар",
                    "40 мин",
                    "strength",
                ),
                ("Кардио: жылдам жүріс / эллипс", "35 мин", "cardio"),
                ("Пилатес / арқа және созылу", "30 мин", "flexibility"),
                (
                    "Күш: аяқ, арқа және тепе-теңдік"
                    if is_female
                    else "Күш: кор, қол және аяқ",
                    "40 мин",
                    "strength",
                ),
                ("Кардио: жүзу немесе велосипед", "35 мин", "cardio"),
                ("Жеңіл кардио + буын гимнастикасы", "30 мин", "cardio"),
                ("Баяу серуендеу және қалпына келу", "35 мин", "recovery"),
            ],
        },
        "65_plus": {
            "ru": [
                ("Скандинавская ходьба / спокойное кардио", "30 мин", "cardio"),
                (
                    "Лёгкая силовая (эспандер) + осанка"
                    if is_female
                    else "Лёгкая силовая (резинка/гантели)",
                    "25 мин",
                    "strength",
                ),
                ("Гимнастика на баланс и гибкость", "25 мин", "flexibility"),
                ("Ходьба в комфортном темпе", "30 мин", "cardio"),
                (
                    "Лёгкая силовая + укрепление суставов"
                    if is_female
                    else "Лёгкая силовая + стабильность кора",
                    "25 мин",
                    "strength",
                ),
                ("Плавание или прогулка в парке", "30 мин", "cardio"),
                ("Отдых, дыхание и мягкая растяжка", "20 мин", "recovery"),
            ],
            "en": [
                ("Nordic Walking / Gentle Cardio", "30 min", "cardio"),
                (
                    "Light Resistance Bands + Posture"
                    if is_female
                    else "Light Resistance Bands / Dumbbells",
                    "25 min",
                    "strength",
                ),
                ("Balance & Flexibility Routine", "25 min", "flexibility"),
                ("Comfortable-Pace Walking", "30 min", "cardio"),
                (
                    "Light Strength + Joint Stability"
                    if is_female
                    else "Light Strength + Core Stability",
                    "25 min",
                    "strength",
                ),
                ("Swimming or Park Walk", "30 min", "cardio"),
                ("Rest, Breathing & Gentle Stretch", "20 min", "recovery"),
            ],
            "kz": [
                ("Скандинавиялық жүріс / жеңіл кардио", "30 мин", "cardio"),
                (
                    "Жеңіл күш (эспандер) + сымбат"
                    if is_female
                    else "Жеңіл күш (эспандер/гантель)",
                    "25 мин",
                    "strength",
                ),
                ("Тепе-теңдік және икемділік гимнастикасы", "25 мин", "flexibility"),
                ("Ыңғайлы қарқынмен жаяу жүру", "30 мин", "cardio"),
                (
                    "Жеңіл күш + буындарды нығайту"
                    if is_female
                    else "Жеңіл күш + кор тұрақтылығы",
                    "25 мин",
                    "strength",
                ),
                ("Жүзу немесе саябақта серуендеу", "30 мин", "cardio"),
                ("Демалыс, тыныс алу және жұмсақ созылу", "20 мин", "recovery"),
            ],
        },
    }

    lang_key = lang if lang in ("en", "ru", "kz") else "en"
    days_short = _DAYS_SHORT[lang_key]
    raw_days = templates[age_group][lang_key]
    return [
        {
            "day": days_short[idx],
            "activity": act,
            "duration": dur,
            "type": kind,
        }
        for idx, (act, dur, kind) in enumerate(raw_days)
    ]


def build_training_plan(
    age: int,
    weight: float,
    gender: str | None = None,
    lang: str = "ru",
) -> dict[str, Any]:
    """Generate a complete localized training plan based on age, weight, and gender."""
    lang_key = lang if lang in ("en", "ru", "kz") else "en"
    clean_age = int(age)
    clean_weight = float(weight)
    norm_gender = normalize_gender(gender)
    group = get_age_group(clean_age)

    water_liters = calculate_water_norm(clean_age, clean_weight, norm_gender)
    daily_steps = calculate_daily_steps(clean_age)
    hr_info = calculate_heart_rate_zones(clean_age, lang=lang_key)

    cardio_map = {
        "18_39": {
            "en": "150–300 min / week",
            "ru": "150–300 мин / нед",
            "kz": "аптасына 150–300 мин",
        },
        "40_64": {
            "en": "150–210 min / week",
            "ru": "150–210 мин / нед",
            "kz": "аптасына 150–210 мин",
        },
        "65_plus": {
            "en": "150 min / week (gentle)",
            "ru": "150 мин / нед (щадящее)",
            "kz": "аптасына 150 мин (жеңіл)",
        },
    }

    strength_map = {
        "18_39": {
            "en": "3 days / week",
            "ru": "3 дня / нед",
            "kz": "аптасына 3 күн",
        },
        "40_64": {
            "en": "2–3 days / week",
            "ru": "2–3 дня / нед",
            "kz": "аптасына 2–3 күн",
        },
        "65_plus": {
            "en": "2 days / week + balance",
            "ru": "2 дня / нед + баланс",
            "kz": "аптасына 2 күн + баланс",
        },
    }

    age_group_labels = {
        "18_39": {"en": "18–39 yrs", "ru": "18–39 лет", "kz": "18–39 жас"},
        "40_64": {"en": "40–64 yrs", "ru": "40–64 года", "kz": "40–64 жас"},
        "65_plus": {"en": "65+ yrs", "ru": "65+ лет", "kz": "65+ жас"},
    }

    gender_focus = {
        "male": {
            "en": "Focus: strength progression, aerobic endurance & hydration",
            "ru": "Акцент: силовая выносливость, кардио и водный баланс",
            "kz": "Басымдық: күш төзімділігі, кардио және су балансы",
        },
        "female": {
            "en": "Focus: functional tone, core stability, bone health & mobility",
            "ru": "Акцент: функциональный тонус, кор, осанка и подвижность",
            "kz": "Басымдық: функционалды тонус, кор, сымбат және икемділік",
        },
        "none": {
            "en": "Focus: balanced cardio, strength & daily activity",
            "ru": "Акцент: сбалансированное кардио, силовые и активность",
            "kz": "Басымдық: теңдестірілген кардио, күш және белсенділік",
        },
    }

    return {
        "age": clean_age,
        "weight": clean_weight,
        "gender": norm_gender,
        "age_group": group,
        "age_group_label": age_group_labels[group][lang_key],
        "water_liters": water_liters,
        "water_display": format_liters(water_liters, lang_key),
        "daily_steps": daily_steps,
        "cardio_weekly": cardio_map[group][lang_key],
        "strength_days": strength_map[group][lang_key],
        "focus_note": gender_focus[norm_gender or "none"][lang_key],
        "max_hr": hr_info["max_hr"],
        "bpm_unit": hr_info["bpm_unit"],
        "hr_zones": hr_info["zones"],
        "schedule": _build_weekly_schedule(group, norm_gender, lang_key),
    }
