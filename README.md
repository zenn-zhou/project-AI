# AI Supermarket Pro - Sistema de Gestao Comercial

A supermarket staff scheduling and management system built with Python and Streamlit. It generates monthly employee work schedules, calculates payroll, and exports reports to Excel. The system accounts for Portuguese labor rules including holiday pay multipliers, contract validity, vacation periods, and store operating hours.

## Features

- **Login-protected dashboard** for store managers
- **Staff data import** from Excel files into a local SQLite database
- **Constraint-based schedule generation** with sector coverage enforcement, consecutive day limits, and fair hour distribution
- **Payroll calculation** with configurable base rates, Sunday (2x) and holiday (3x) multipliers
- **Attendance sheet generation** with clock-in/out times and signature fields
- **Excel report export** containing schedule, payroll, and attendance sheets
- **Persistent store configuration** (closing hours, pay rates, holiday multipliers — saved to database)
- **Hashed password authentication** against the database (SHA-256)

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Core language |
| Streamlit | Web-based dashboard / GUI |
| Pandas | Data manipulation and Excel I/O |
| openpyxl | Excel `.xlsx` writing engine |
| SQLite3 | Local database for users and staff |

## Getting Started

### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (Python package and project manager)

### Installation

```bash
git clone https://github.com/zenn-zhou/project-AI.git
cd project-AI
uv sync
```

### Running the Application

```bash
uv run streamlit run app.py
```

The app will open in your browser. Log in with the default credentials:

- **Username:** `admin`
- **Password:** `admin123`

## Project Structure

```
project-AI/
├── app.py                # Streamlit web application (entry point)
├── config.py             # Configuration constants (hours, rates, holidays)
├── database.py           # SQLite database initialization and helpers
├── engine.py             # Scheduling rules and shift validation engine
├── main.py               # Core scheduler / schedule generation logic
├── create_template.py    # Utility to generate a sample staff Excel template
├── pyproject.toml        # Project metadata and dependencies (uv)
├── uv.lock               # Locked dependency versions
├── supermarket.db        # SQLite database file (created on first run)
└── output/               # Generated Excel reports
    └── Gestao_Supermercado_Real.xlsx
```

## File Descriptions

### `app.py` — Web Application (Entry Point)

The Streamlit dashboard and main entry point. Provides three tabs:

1. **Gerar Horarios (Generate Schedules):** Runs the scheduling engine and offers the resulting Excel file for download. Includes a toggle to authorize overtime (bypasses closing-hour restrictions). Displays real total payroll cost from the last generated report.
2. **Gestao de Staff (Staff Management):** Upload an Excel file with employee data to import into the database. Displays the current staff table.
3. **Configuracoes de Loja (Store Configuration):** Sliders and inputs to adjust closing hours, hourly rates, and pay multipliers. Changes are persisted to the database and survive restarts.

Authentication is handled via the `users` database table with SHA-256 hashed passwords.

### `config.py` — Configuration Constants

Centralizes all operational parameters:

- **Store hours:** Opening time (8:00) and closing times by day type (weekdays 21:00, Saturdays 20:00, Sundays 13:00, holidays 15:00)
- **Pay rates:** Base hourly wage (EUR 6.50), Sunday multiplier (2x), holiday multiplier (3x), max extra hours per day (2)
- **Sector coverage:** Minimum staff requirements per department (Meat, Bread, Fish, Cashier, Stock)
- **Calendar:** Target month/year and public holiday dates

### `database.py` — Database Initialization and Authentication

Creates and manages the SQLite database (`supermarket.db`) with three tables:

- **`users`** — Authentication records (username, hashed password, role). Seeds a default admin account on first run. Passwords are stored as SHA-256 hashes, with automatic migration of any legacy plaintext passwords.
- **`staff`** — Employee records (Nome, Status, Skills, End_Date, Ferias). Populated via Excel import from the dashboard.
- **`settings`** — Persistent key-value store for configuration overrides (closing hours, pay rates, multipliers).

Also provides `authenticate()`, `save_settings()`, and `load_settings()` helper functions.

### `engine.py` — Scheduling Rules Engine

Defines shift templates and validates employee-shift assignments:

- **Shift templates:** `Full_Day` (9:00-18:00, 8h), `Morning` (8:00-12:00, 4h), `Afternoon` (17:00-21:00, 4h)
- **`validate_assignment()`** checks three rules before allowing an assignment:
  1. Employee is not on vacation that day
  2. Employee's contract has not expired
  3. Shift end time does not exceed the store's closing hour for that day type (unless overtime is authorized)
- **`get_weekday()`** computes the real day of the week using `datetime` and `config.CURRENT_MONTH_YEAR`
- **`get_closing_limit()`** determines the store closing hour based on the actual day of the week, accounting for holidays, Sundays, and Saturdays

### `main.py` — Core Scheduler

The heart of the system. `run_scheduler()` generates the full monthly schedule using a two-phase constraint-based approach:

1. Reads all staff records from the SQLite database
2. Dynamically determines the number of days in the month from `config.CURRENT_MONTH_YEAR` using `calendar.monthrange()`
3. For each day, determines available employees (checking vacation, contract validity, and a 6-consecutive-day work limit)
4. **Phase 1 — Coverage:** Assigns shifts to employees with matching skills to satisfy `MIN_COVERAGE` per sector, prioritizing those with the fewest accumulated hours
5. **Phase 2 — Distribution:** Distributes remaining shifts fairly across available employees to balance workload
6. Calculates daily pay with applicable multipliers (Sunday 2x, Holiday 3x)
7. Aggregates per-employee payroll totals (hours worked, monthly salary)
8. Exports a multi-sheet Excel workbook to `output/`:
   - **Horario** — Daily schedule (day, type, employee, shift, validation status, hours, pay)
   - **Folha_Pagamentos** — Monthly payroll summary per employee
   - **Folha_Assinaturas** — Attendance sheet with entry/exit times and signature fields

### `create_template.py` — Template Generator

A standalone utility that creates `modelo_staff.xlsx` — a sample Excel file showing the expected format for staff data import. Contains 4 example employees with all required columns (Nome, Status, Skills, End_Date, Ferias).

```bash
uv run create_template.py
```

## How It Works

```
                  ┌─────────────────────┐
                  │   streamlit run app.py  │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │  init_db()          │  database.py creates tables
                  │  Login screen       │  if they don't exist
                  └──────────┬──────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
    ┌─────────▼───┐  ┌──────▼──────┐  ┌───▼──────────┐
    │ Tab 1       │  │ Tab 2       │  │ Tab 3        │
    │ Generate    │  │ Staff Mgmt  │  │ Store Config │
    │ Schedule    │  │             │  │              │
    └─────────┬───┘  └──────┬──────┘  └───┬──────────┘
              │              │              │
              │     Upload Excel ──►  SQLite  Save config
              │              │         to DB (settings)
              │              │
    ┌─────────▼──────────────▼─────┐
    │      run_scheduler()         │  main.py
    │  Reads staff from SQLite     │
    │  Applies rules from engine   │
    │  Enforces MIN_COVERAGE       │
    │  Limits consecutive days     │
    │  Balances hours fairly       │
    │  Calculates payroll          │
    └─────────────┬────────────────┘
                  │
    ┌─────────────▼────────────────┐
    │  Excel Export (3 sheets)     │
    │  output/Gestao_Supermercado  │
    │  _Real.xlsx                  │
    └─────────────┬────────────────┘
                  │
                  ▼
         Download via browser
```

## Known Limitations

- **Coverage gaps on constrained days.** When mandatory rest days coincide with limited staff for a sector, some `MIN_COVERAGE` requirements may not be fully met (e.g., Saturdays with few Fish or Bread specialists available).
- **No multi-month or annual planning.** The scheduler operates on a single month at a time. There is no carry-over of hours or rest day tracking across months.
- **Single-user design.** The application uses a local SQLite database and is designed for a single manager. There is no multi-user concurrency or role-based access control beyond the single admin login.
- **SHA-256 password hashing.** While an improvement over plaintext, SHA-256 without salting is not considered production-grade for password storage. A production system should use bcrypt or argon2.

## License

This project does not currently specify a license.
