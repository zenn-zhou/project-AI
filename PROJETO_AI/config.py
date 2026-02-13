# --- CONFIGURAÇÕES DE OPERAÇÃO ---
OPEN_HOUR = 8
CLOSE_WEEKDAY = 21
CLOSE_SATURDAY = 20
CLOSE_SUNDAY = 13
CLOSE_HOLIDAY = 15

# --- FINANCEIRO ---
HOURLY_BASE = 6.50
SUN_MULT = 2.0  # Domingo (Dobro)
HOL_MULT = 3.0  # Feriado (Triplo)
MAX_EXTRA_HOURS = 2 # Limite de horas extra diárias

# --- SETORES MÍNIMOS ---
MIN_COVERAGE = {
    'Meat': 1, 'Bread': 1, 'Fish': 1, 'Cashier': 2, 'Stock': 1
}

CURRENT_MONTH_YEAR = "2026-02"
FERIADOS = [15, 25]