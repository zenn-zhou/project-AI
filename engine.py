from datetime import datetime
import config

SHIFT_TEMPLATES = {
    'Full_Day': {'work_h': 8, 'start': 9, 'end': 18, 'lunch': (13, 14)},
    'Morning':  {'work_h': 4, 'start': 8, 'end': 12, 'lunch': None},
    'Afternoon':{'work_h': 4, 'start': 17, 'end': 21, 'lunch': None}
}

def validate_assignment(emp, day, shift_name, staff_db, manual_override=False):
    """Valida se o turno é legal ou se existe erro humano."""
    if shift_name == "OFF" or shift_name is None: return "🟢 OK"
    
    info = staff_db.get(emp)
    if not info: return "🔴 Erro: Staff não encontrado"

    # 1. Verificar Férias
    if day in info.get('ferias', []):
        return "🔴 Erro: Funcionário de Férias"

    # 2. Verificar Fim de Contrato (Ajustado para evitar o erro de 'unconverted data')
    if info.get('end') and str(info['end']).lower() != 'none':
        try:
            # Pega apenas os primeiros 10 caracteres (YYYY-MM-DD), ignorando horas extras
            date_str = str(info['end'])[:10] 
            expiry = datetime.strptime(date_str, '%Y-%m-%d')
            curr = datetime.strptime(f"{config.CURRENT_MONTH_YEAR}-{day:02d}", '%Y-%m-%d')
            if curr > expiry: return "🔴 Erro: Contrato Expirado"
        except ValueError:
            pass # Se a data estiver num formato impossível, ignora para não crashar

    # 3. Verificar Horas Extra (Se não houver override)
    if not manual_override:
        closing = get_closing_limit(day)
        if SHIFT_TEMPLATES[shift_name]['end'] > closing:
            return f"🔴 Erro: Fecho às {closing}h"

    return "🟢 OK"

def get_weekday(day):
    """Retorna o dia da semana real (0=Segunda ... 6=Domingo) usando o calendário."""
    date = datetime.strptime(f"{config.CURRENT_MONTH_YEAR}-{day:02d}", '%Y-%m-%d')
    return date.weekday()  # 0=Monday, 1=Tuesday, ..., 6=Sunday

def get_closing_limit(day):
    if day in config.FERIADOS: return config.CLOSE_HOLIDAY
    wd = get_weekday(day)
    if wd == 6: return config.CLOSE_SUNDAY
    if wd == 5: return config.CLOSE_SATURDAY
    return config.CLOSE_WEEKDAY