<div align="center">

<img src="assets/icon.png" alt="HabitStreak App Icon" width="120" style="border-radius: 24px;" />

# 🔥 HabitStreak — Kinetic Fitness & Habit Chain Tracker

**A gamified, offline-first cross-platform mobile activity & habit tracker built with Python, Flet (Flutter), and SQLite.**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flet 1.1.2](https://img.shields.io/badge/Flet-1.1.2-4F46E5?style=for-the-badge&logo=flutter&logoColor=white)](https://flet.dev/)
[![SQLite 3](https://img.shields.io/badge/SQLite-3-0284C7?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org/)
[![Languages](https://img.shields.io/badge/Languages-KZ%20%7C%20RU%20%7C%20EN-FF5722?style=for-the-badge)](#-key-features)
[![Tests](https://img.shields.io/badge/Tests-62%20Passing-10B981?style=for-the-badge)](#-testing--code-quality)
[![Coverage](https://img.shields.io/badge/Coverage-91%25-10B981?style=for-the-badge)](#-testing--code-quality)

</div>

---

## ✨ Overview

**HabitStreak** transforms daily workouts, hydration, step counts, and mobility habits into rewarding, trackable chains. Designed with a custom **Athletic Flat 2.0 3D Tactile UI** (**Kinetic Indigo `#4F46E5`** + **Radiant Flame `#FF5722`**), it delivers instant responsiveness on Android and Desktop with zero cloud lock-in — your workouts, streaks, and body metrics remain 100% private inside local SQLite storage with atomic JSON backup & restore.

### 🚀 Key Features

- **⚡ Custom Athletic Flat 2.0 Design System**: Tactile 3D beveled cards and buttons with zero-blur crisp shadows and category-coded sport iconography (`Cardio`, `Steps`, `Strength`, `Hydration`, `Flexibility`, `Sport`).
- **🌍 Instant Trilingual Support (`KZ` / `RU` / `EN`)**: Switch effortlessly between **Kazakh (Қазақша)**, **Russian (Русский)**, and **English** at any time via the header pill switcher — every label, dialog, alert, and BMI category updates live.
- **🌓 Athletic Studio (Light) & Obsidian Arena (Dark) Themes**: Toggle between a razor-sharp slate-white canvas and a deep obsidian night mode from the top navigation bar.
- **🔐 Local Authentication & Persistent Sessions**: Sign up, log in with **SHA-256 salted password hashing**, or enter immediately via **Continue as Guest**.
- **🏃 Athlete Profile, Gender & Real-Time Training Plan**: Select Male/Female gender on registration or in Profile, validate body metrics (`18+` age, `30–300 kg` weight), compute **BMI**, and immediately recalculate a personalized **My Training Plan** (weekly cardio, strength days, age-grouped daily steps `10,000 / 8,500 / 7,000`, clamped hydration norm, heart rate zones, and a 7-day schedule in `KZ / RU / EN`). Saving automatically syncs **Water Hydration** and **Daily 10k Steps** habit goals.
- **🤖 Privacy-First AI Coach (`ИИ-помощник`)**: Built into the Profile tab with optional user-supplied free **Gemini API** key stored strictly locally on device and a smart built-in offline fallback coach. Motivates streaks, runs weekly reviews, and suggests habits in `KZ / RU / EN` using only anonymized habit/streak/BMI summaries (never names, passwords, or medications). Includes clear non-medical disclaimers.
- **💊 Medication Reminders (`Дәрі ішу керек`)**: Offline-first reminder card on the Habits tab supporting medication name, free-text dosage notes, multiple daily intake times, start/end dates, nearest upcoming dose countdown, live due-time alerts, **"Taken ✓"** history tracking, and red **"Missed"** highlights. Stored strictly locally on device and never sent to AI.
- **👟 Hybrid Google Health Connect & Hardware Pedometer**: Built-in custom Flet Flutter extension (`flet_health_steps`) combining Android **Google Health Connect** (`health`) for 7-day history + Google Fit / smartwatch sync with a **Hardware Step Sensor** (`pedometer` / `TYPE_STEP_COUNTER`) fallback that counts steps immediately even without Google Fit configured (plus an interactive demo simulator on Web/Desktop).
- **🔥 Real-Time Streak Engine**: Automatically calculates both **Current Streak** (supporting grace if today hasn't been logged yet, and broken-chain detection) and **Longest Best Streak** per habit.
- **🎯 Interactive Daily Check-In Studio**: Features a circular completion ring, smooth slider control, instant `+25%`, `+50%`, and `100% Goal` boost buttons, plus optional workout notes.
- **🏆 7-Day League Analytics**: Rolling 7-day consistency bars, overall weekly completion percentage, and per-habit volume breakdown.
- **🛡️ Safe Vault (Atomic JSON Backup & Audit Log)**: Export all habits, daily logs, and streaks to portable `.json` files and restore them transactionally with automatic pre-restore audit trail logging.

---

## 📱 Mobile UI Screenshots

### Core User Flow (Light Mode — Athletic Studio)

| Auth & Guest Access | Habits Dashboard | Daily Check-In Studio |
| :---: | :---: | :---: |
| <img src="docs/screenshots/tab_auth.png" alt="Authentication Screen" width="260" /> | <img src="docs/screenshots/tab1_habits.png" alt="Habits Dashboard" width="260" /> | <img src="docs/screenshots/tab2_checkin.png" alt="Daily Check-In Ring" width="260" /> |
| *Salted SHA-256 Auth & Guest Mode* | *Kinetic Indigo & Flame Streak Cards* | *Circular Progress Ring & Quick Boosts* |

### Analytics, Profile, Safe Vault & Dark Kazakh UI

| 7-Day Weekly League | Athlete Profile & BMI | Safe Vault Backup | Obsidian Dark Mode (`KZ`) |
| :---: | :---: | :---: | :---: |
| <img src="docs/screenshots/tab3_weekly.png" alt="7-Day League Analytics" width="210" /> | <img src="docs/screenshots/tab5_profile.png" alt="Athlete Profile & BMI" width="210" /> | <img src="docs/screenshots/tab4_backup.png" alt="Safe Vault JSON Backup" width="210" /> | <img src="docs/screenshots/tab_dark_kz.png" alt="Obsidian Dark Mode in Kazakh" width="210" /> |
| *Rolling 7-Day Consistency Bars* | *Age, Weight, Height, BMI & Goals* | *Atomic Export/Restore + Audit* | *Obsidian Arena Theme in Kazakh* |

---

## 🎨 Visual Identity & Color System

HabitStreak avoids generic flat green checklists in favor of high-energy athletic tokens engineered for readability in both daylight outdoor training and late-night logging:

| Role | Token | Light (`Athletic Studio`) | Dark (`Obsidian Arena`) |
| :--- | :--- | :---: | :---: |
| **Brand Primary** | `BRAND_PRIMARY` | `#4F46E5` (Kinetic Indigo) | `#4F46E5` (Kinetic Indigo) |
| **Flame Accent / Streak** | `COLOR_FLAME` | `#FF5722` (Radiant Flame) | `#FF5722` (Radiant Flame) |
| **App Canvas** | `bg` | `#F8FAFC` (Slate 50) | `#0B0F19` (Deep Obsidian) |
| **Surface Card** | `card_bg` | `#FFFFFF` (Pure White) | `#131B2E` (Indigo-Slate) |
| **Completion & Health** | `COLOR_MINT` | `#10B981` (Athletic Mint) | `#10B981` (Athletic Mint) |
| **League Trophy** | `COLOR_AMBER` | `#F59E0B` (Sunburst Amber) | `#F59E0B` (Sunburst Amber) |

---

## 🏗️ Architecture & Project Structure

The codebase follows a **clean 5-tier modular architecture** that decouples UI rendering (`tracker/mobile.py`) completely from SQLite persistence (`tracker/db.py`), domain/streak calculations (`tracker/service.py`), authentication & BMI metrics (`tracker/auth.py`), and localization dictionaries (`tracker/i18n.py`):

```text
HabitStreak/
├── main.py                      # Root Flet entrypoint (flet run / flet build apk)
├── seed_demo.py                 # Realistic 10-day sample athlete dataset generator
├── pyproject.toml               # Flet app & Android Health Connect manifest/SDK config
├── requirements.txt             # Runtime dependency (flet==1.1.2)
├── requirements-dev.txt         # Test & lint dependencies (pytest, pytest-cov, ruff)
├── packages/
│   └── flet_health_steps/       # Custom Flet Flutter extension (health + pedometer + permission_handler)
├── assets/
│   ├── icon.png                 # App launcher icon & mascot badge
│   └── favicon.png
├── docs/
│   ├── screenshots/             # High-resolution mobile UI screenshots
│   └── 01..10_*.md              # Architecture specs, test plan, manual & explanatory note
├── tracker/
│   ├── __init__.py
│   ├── db.py                    # SQLite connection, PRAGMA foreign_keys & schema DDL
│   ├── service.py               # CRUD, streak calculation, 7-day reports, atomic JSON backup
│   ├── auth.py                  # Salted SHA-256 auth, session table, profile & BMI calculator
│   ├── health_connect.py        # Hybrid Health Connect + hardware sensor sync & demo provider
│   ├── i18n.py                  # Aligned KZ / RU / EN dictionary (100+ UI keys)
│   └── mobile.py                # 5-tab Flet Athletic Flat 2.0 UI controller & theming
└── tests/
    ├── test_service.py          # 25 unit tests for habits, logs, streaks, reports & backup
    ├── test_auth.py             # 4 unit tests for registration, auth, sessions, profile & BMI
    ├── test_health_connect.py   # 14 integration tests for hybrid Health Connect, sensor & event dispatch
    └── test_mobile.py           # 5 UI controller tests for i18n, theme switch, auth & navigation
```

---

## ⚡ Step-by-Step Installation & Launch

### 1. Prerequisites
- **Python 3.12+** and **Git** (required for Desktop, Web, and tests)
- **Android Build Only (optional):** Flutter SDK (`3.47+`), Android SDK (API 26–36), and Java JDK 17 (Flet downloads/configures JDK & Android SDK tools automatically during `flet build apk` if missing)

### 2. Clone & Install Dependencies

```bash
git clone https://github.com/NURJAKS/HabitStreak.git
cd HabitStreak

python3 -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt
pip install --no-deps -e packages/flet_health_steps
```

### 3. *(Optional)* Seed Sample Data

Populate local SQLite (`activity_tracker.sqlite`) with 4 sample habits (`Morning Run`, `Daily 10k Steps`, `Pushup Session`, `Water Hydration`), 7-day logs, and demo user `alex` / `streak2026`:

```bash
python seed_demo.py
```

### 4. Choose How to Run HabitStreak

#### 🌐 Option A — Web Application (Browser / Mobile Browser on Wi-Fi)
```bash
# Open locally in your browser
flet run --web main.py

# Or expose on your local network so your phone can open http://<YOUR_PC_IP>:8550
flet run --web --host 0.0.0.0 --port 8550 main.py
```

#### 🖥️ Option B — Desktop Mobile Preview Window
```bash
flet run main.py
```

#### 📱 Option C — Standalone Android APK (No PC / No Server Needed)
See [Building & Installing the Android APK Locally](#-building--installing-the-android-apk-locally) below.

---

## 👟 Pedometer Setup & Verification (Hybrid Health Connect + Sensor)

HabitStreak supports **both** real on-device step tracking on Android and an interactive demo simulator on Web/Desktop:

### On a Physical Android Phone (`HabitStreak.apk`)
1. **Install & Open:** Install the APK and sign in (or tap **Continue as Guest**).
2. **Connect Pedometer:** On the **`🔥 Habits`** tab, tap **`CONNECT GOOGLE HEALTH`** inside the **Google Health Connect** card.
3. **Grant Permissions:**
   - Tap **Allow** on *"Allow HabitStreak to access your physical activity?"* (`ACTIVITY_RECOGNITION`).
   - Grant **Steps (Read)** permission on the **Health Connect** screen (if Health Connect is enabled on your phone; Android 14+ has it built into **Settings → Security & privacy → Health Connect**, Android 9–13 uses the Play Store *Health Connect* app).
4. *(Optional — For Background & 7-Day History)* **Sync Google Fit / Samsung Health:**
   - Open **Google Fit → Profile → Settings → Sync Fit with Health Connect → ON** (allow writing **Steps**).
5. **Verify Live Real Step Counting:**
   - On a fresh install, the counter starts at **`0 / 10,000 steps`** (no mock data). Android's hardware `TYPE_STEP_COUNTER` records your current post-boot count as today's baseline.
   - Hold your phone or put it in your pocket and **walk 20–30 steady steps** *(Android filters out shakes and flushes steps in batches after ~5–10 continuous steps)*.
   - Check the green diagnostic line under the progress bar (`Source: Hardware Pedometer` or `Google Health Connect • Sensor: <raw> • HC: <count> • walking`) — both `Sensor:` and your daily step counter will increase with your real movement.
   - Tap **`SYNC STEPS`** at any time (or switch back to the app) to merge Health Connect history and update your streak.

### On Web / Desktop Preview (Demo Simulator)
1. Open the **`🔥 Habits`** tab and tap **`CONNECT GOOGLE HEALTH`**.
2. Tap **`+1,000 Steps Demo`** (`7,450` → `8,450` → `9,450` → `10,450`) to simulate walking, hit the `10,000`-step goal, turn the bar **Radiant Flame (`#FF5722`)**, and verify automatic **Day Streak** + **`📊 Weekly`** analytics updates.
3. Open **`👤 Profile`** to toggle **`Auto-sync steps on launch`** or **`DISCONNECT`**.

---

## 🧪 Testing & Code Quality

Install development dependencies (`pytest`, `pytest-cov`, `ruff`) and run the full automated verification suite:

```bash
pip install -r requirements-dev.txt

# Run all 48 unit & UI tests with line-by-line coverage report
pytest --cov=tracker --cov-report=term-missing

# Verify clean code formatting & static lint rules
ruff check .
```

| Module | Statements | Coverage | Verification Scope |
| :--- | :---: | :---: | :--- |
| `tracker/db.py` | 11 | **100%** | Schema initialization, FK enforcement |
| `tracker/i18n.py` | 11 | **100%** | Complete `kz`/`ru`/`en` lookup & interpolation |
| `tracker/service.py` | 297 | **96%** | Streak grace periods, 7-day reports, sensor deltas, atomic backup |
| `tracker/auth.py` | 144 | **94%** | Salted SHA-256 hashing, persistent session, profile updates, BMI |
| `tracker/health_connect.py` | 194 | **89%** | Hybrid Health Connect + hardware pedometer sync & simulation |
| `tracker/mobile.py` | 643 | **89%** | 5-tab UI, pedometer card, dark/light switch, trilingual switching |
| **Total Suite** | **1,301** | **91%** | **48 / 48 tests passing · 0 Ruff lint errors** |

---

## 📱 Building & Installing the Android APK Locally

You can compile a standalone, offline Android `.apk` package directly from source (with `packages/flet_health_steps` and Health Connect permissions declared in [`pyproject.toml`](pyproject.toml)):

```bash
flet build apk --project "HabitStreak" --description "Physical Activity Tracker with Habit Streaks"
```

The signed release APK will be output to `build/apk/HabitStreak.apk` (or `build/apk/app-release.apk`).

### Install Locally on Your Android Phone

- **Option A — Direct USB / ADB Install** *(Developer USB Debugging enabled)*:
  ```bash
  adb install -r build/apk/HabitStreak.apk
  ```
- **Option B — Transfer APK File**:
  Copy `build/apk/HabitStreak.apk` to your phone via USB cable, Telegram Saved Messages, or local Wi-Fi transfer, tap the `.apk` in your phone's File Manager, and allow **Install from unknown sources**.

---

## 📚 Documentation

Comprehensive engineering documentation is included in [`docs/`](docs/):

- [`01_analogs_analysis.md`](docs/01_analogs_analysis.md) — Competitive market analysis
- [`02_technical_specification.md`](docs/02_technical_specification.md) — Functional & non-functional requirements
- [`03_architecture_description.md`](docs/03_architecture_description.md) — 5-tier system & schema architecture
- [`04_interface_wireframes.md`](docs/04_interface_wireframes.md) — Mobile screen layouts & flows
- [`06_test_plan_and_report.md`](docs/06_test_plan_and_report.md) — Verification matrix & coverage report
- [`07_user_manual.md`](docs/07_user_manual.md) — Step-by-step end-user handbook
- [`08_build_and_install_guide.md`](docs/08_build_and_install_guide.md) — Local Android APK compilation & sideloading guide
- [`09_explanatory_note.md`](docs/09_explanatory_note.md) — Full project technical report
