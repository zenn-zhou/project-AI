# AI Supermarket Pro - Sistema de Gestao Comercial

A supermarket staff scheduling and management system built with Python and Streamlit. It generates monthly employee work schedules, calculates payroll, and exports reports to Excel. The system accounts for Portuguese labor rules including holiday pay multipliers, contract validity, vacation periods, and store operating hours.

## Features

- **Login-protected dashboard** for store managers
- **Staff data import** from Excel files into a local SQLite database
- **Automated monthly schedule generation** with shift assignment across employees
- **Payroll calculation** with configurable base rates, Sunday (2x) and holiday (3x) multipliers
- **Attendance sheet generation** with clock-in/out times and signature fields
- **Excel report export** containing schedule, payroll, and attendance sheets
- **Configurable store parameters** (closing hours, pay rates, holiday multipliers)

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

- Python 3.11 or higher

### Installation

```bash
git clone https://github.com/zenn-zhou/project-AI.git
cd project-AI
pip install streamlit pandas openpyxl
```

> **Note:** Do not run `pip install -r requirements.txt` directly as it lists `sqlite3`, which is a Python standard library module and cannot be installed via pip.

### Running the Application

```bash
streamlit run app.py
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
├── requirements.txt      # Python dependencies
├── supermarket.db        # SQLite database file (created on first run)
└── output/               # Generated Excel reports
    └── Gestao_Supermercado_Real.xlsx
```

## File Descriptions

### `app.py` — Web Application (Entry Point)

The Streamlit dashboard and main entry point. Provides three tabs:

1. **Gerar Horarios (Generate Schedules):** Runs the scheduling engine and offers the resulting Excel file for download. Includes a toggle to authorize overtime (bypasses closing-hour restrictions).
2. **Gestao de Staff (Staff Management):** Upload an Excel file with employee data to import into the database. Displays the current staff table.
3. **Configuracoes de Loja (Store Configuration):** Sliders and inputs to adjust closing hours, hourly rates, and pay multipliers at runtime.

### `config.py` — Configuration Constants

Centralizes all operational parameters:

- **Store hours:** Opening time (8:00) and closing times by day type (weekdays 21:00, Saturdays 20:00, Sundays 13:00, holidays 15:00)
- **Pay rates:** Base hourly wage (EUR 6.50), Sunday multiplier (2x), holiday multiplier (3x), max extra hours per day (2)
- **Sector coverage:** Minimum staff requirements per department (Meat, Bread, Fish, Cashier, Stock)
- **Calendar:** Target month/year and public holiday dates

### `database.py` — Database Initialization

Creates and manages the SQLite database (`supermarket.db`) with two tables:

- **`users`** — Authentication records (username, password, role). Seeds a default admin account on first run.
- **`staff`** — Employee records (name, status, skills, contract end date, vacation days). Populated via Excel import from the dashboard.

### `engine.py` — Scheduling Rules Engine

Defines shift templates and validates employee-shift assignments:

- **Shift templates:** `Full_Day` (9:00-18:00, 8h), `Morning` (8:00-12:00, 4h), `Afternoon` (17:00-21:00, 4h)
- **`validate_assignment()`** checks three rules before allowing an assignment:
  1. Employee is not on vacation that day
  2. Employee's contract has not expired
  3. Shift end time does not exceed the store's closing hour for that day type (unless overtime is authorized)
- **`get_closing_limit()`** determines the store closing hour based on day of week, accounting for holidays, Sundays, and Saturdays

### `main.py` — Core Scheduler

The heart of the system. `run_scheduler()` generates the full monthly schedule:

1. Reads all staff records from the SQLite database
2. For each of the 28 days and each active employee, determines valid shifts based on closing time and randomly selects one (including "OFF" as an option)
3. Validates each assignment through the rules engine
4. Calculates daily pay with applicable multipliers
5. Aggregates per-employee payroll totals (hours worked, monthly salary)
6. Exports a multi-sheet Excel workbook to `output/`:
   - **Horario** — Daily schedule (day, type, employee, shift, validation status, hours, pay)
   - **Folha_Pagamentos** — Monthly payroll summary per employee
   - **Folha_Assinaturas** — Attendance sheet with entry/exit times and signature fields

### `create_template.py` — Template Generator

A standalone utility that creates `modelo_staff.xlsx` — a sample Excel file showing the expected format for staff data import. Contains 4 example employees with all required columns (Nome, Status, Skills, End_Date, Ferias).

```bash
python create_template.py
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
              │     Upload Excel ──►  SQLite  Modify config.py
              │              │         values at runtime
              │              │
    ┌─────────▼──────────────▼─────┐
    │      run_scheduler()         │  main.py
    │  Reads staff from SQLite     │
    │  Applies rules from engine   │
    │  Uses rates from config      │
    │  Assigns shifts randomly     │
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

- **Schedule generation is random**, not optimized. Shifts are assigned via `random.choice()` — there is no constraint solver or optimization algorithm.
- **Minimum sector coverage** (`MIN_COVERAGE` in config) is defined but not enforced during scheduling.
- **Month length is hardcoded to 28 days** (February only).
- **Weekday calculation** assumes the month starts on a Monday, which is rarely accurate.
- **Configuration changes** made through the UI are not persisted to disk — they reset when the app restarts.
- **Login is hardcoded** in `app.py` and does not query the `users` database table.
- **Passwords are stored in plaintext** in the SQLite database.

## License

This project does not currently specify a license.
