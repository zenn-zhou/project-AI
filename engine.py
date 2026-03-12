from datetime import datetime
import config

SHIFT_TEMPLATES = {
    'Full_Day_A': {'work_h': 8, 'start': 9, 'end': 18, 'lunch': (12, 13)},
    'Full_Day_B': {'work_h': 8, 'start': 9, 'end': 18, 'lunch': (13, 14)},
    'Full_Day_C': {'work_h': 8, 'start': 10, 'end': 19, 'lunch': (14, 15)},
    'Morning':  {'work_h': 4, 'start': 8, 'end': 12, 'lunch': None},
    'Afternoon':{'work_h': 4, 'start': 14, 'end': 18, 'lunch': None}
}

def validate_assignment(emp, day, shift_name, staff_db, closing_limit, manual_override=False):
    if shift_name == "OFF" or shift_name is None: return "🟢 OK"
    
    info = staff_db.get(emp)
    # Converter closing_limit para inteiro por segurança
    closing_limit = int(closing_limit)

    # 1. Bloqueio de Contrato
    if "Full_Day" in shift_name and info.get('tipo') == 'PT':
        return "🔴 Erro: Contrato PT"

    # 2. Verificar Férias
    if day in info.get('ferias', []):
        return "🔴 Erro: Férias"

    # 3. VERIFICAÇÃO DE FECHO (Comparação direta de números)
    if not manual_override:
        if SHIFT_TEMPLATES[shift_name]['end'] > closing_limit:
            return f"🔴 Erro: Fecho {closing_limit}h"

    return "🟢 OK"