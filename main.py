import calendar
import pandas as pd
import random
import os
import sqlite3
import config
from engine import SHIFT_TEMPLATES, validate_assignment, get_closing_limit, get_weekday

def run_scheduler(manual_override=False):
    """
    Motor principal que lê da Base de Dados, otimiza e exporta.
    """
    print("🤖 AI Supermarket Pro: A ler Base de Dados...")
    
    # 1. Garantir que a pasta de saída existe
    if not os.path.exists('output'):
        os.makedirs('output')

    # 2. Carregar Staff Real da Base de Dados (supermarket.db)
    try:
        conn = sqlite3.connect('supermarket.db')
        # Lê a tabela 'staff' que foi criada/importada no app.py
        df_staff = pd.read_sql_query("SELECT * FROM staff", conn)
        conn.close()
    except Exception as e:
        print(f"Erro ao ler Base de Dados: {e}")
        return None

    if df_staff.empty:
        print("⚠️ Erro: A Base de Dados de staff está vazia!")
        return None

    # 3. Converter DataFrame para o formato que a IA processa
    staff_db = {}
    for _, row in df_staff.iterrows():
        # Tratar a coluna de Férias (converter string "2,3" em lista [2, 3])
        ferias_raw = str(row['Ferias']).lower()
        if ferias_raw == 'none' or not ferias_raw.strip():
            ferias_list = []
        else:
            # Remove espaços e limpa caracteres estranhos
            ferias_list = [int(d.strip()) for d in ferias_raw.split(',') if d.strip().isdigit()]

        staff_db[row['Nome']] = {
            'status': row['Status'],
            'end': None if str(row['End_Date']).lower() == 'none' else str(row['End_Date']),
            'skills': [s.strip() for s in str(row['Skills']).split(',')],
            'ferias': ferias_list
        }

    active_staff = [e for e, info in staff_db.items() if info['status'] == 'Active']
    
    report_data = []
    payroll_summary = []
    attendance_data = []

    # Estado para controlo de dias consecutivos e horas acumuladas
    consecutive_days = {e: 0 for e in active_staff}
    total_hours = {e: 0 for e in active_staff}
    MAX_CONSECUTIVE_DAYS = 6

    # 4. Geração do Horário (Processamento com restrições)
    year, month = map(int, config.CURRENT_MONTH_YEAR.split('-'))
    _, num_days = calendar.monthrange(year, month)

    for d in range(1, num_days + 1):
        closing = get_closing_limit(d)

        # Turnos válidos para este dia (respeitando hora de fecho)
        if manual_override:
            valid_shifts = list(SHIFT_TEMPLATES.keys())
        else:
            valid_shifts = [s for s, t in SHIFT_TEMPLATES.items() if t['end'] <= closing]

        # Tipo de dia e multiplicador
        multiplier = 1.0
        day_type = "Util"
        if d in config.FERIADOS:
            multiplier = config.HOL_MULT
            day_type = "Feriado"
        elif get_weekday(d) == 6:
            multiplier = config.SUN_MULT
            day_type = "Domingo"

        # Determinar quem está disponível
        available = []
        unavailable_reasons = {}
        for e in active_staff:
            status = validate_assignment(e, d, valid_shifts[0] if valid_shifts else "OFF", staff_db, manual_override)
            if "OK" in status and consecutive_days[e] < MAX_CONSECUTIVE_DAYS:
                available.append(e)
            else:
                if consecutive_days[e] >= MAX_CONSECUTIVE_DAYS:
                    unavailable_reasons[e] = "OK - Folga obrigatória"
                else:
                    unavailable_reasons[e] = status.replace("🟢", "OK").replace("🔴", "ERRO")

        # Atribuição por cobertura mínima de setores
        day_assignments = {}  # employee -> shift_name

        if valid_shifts:
            # Fase 1: Garantir MIN_COVERAGE por setor
            for sector, min_count in config.MIN_COVERAGE.items():
                # Funcionários disponíveis com esta skill, ordenados por menos horas
                qualified = [e for e in available if sector in staff_db[e]['skills'] and e not in day_assignments]
                qualified.sort(key=lambda e: total_hours[e])

                assigned_count = 0
                for e in qualified:
                    if assigned_count >= min_count:
                        break
                    # Preferir Full_Day se disponível, senão o turno mais longo
                    shift = 'Full_Day' if 'Full_Day' in valid_shifts else valid_shifts[0]
                    day_assignments[e] = shift
                    assigned_count += 1

            # Fase 2: Distribuir turnos restantes (equidade de horas)
            unassigned = [e for e in available if e not in day_assignments]
            unassigned.sort(key=lambda e: total_hours[e])

            for e in unassigned:
                # Quem tem menos horas recebe turno; os restantes recebem OFF
                # Atribuir turno a ~60% dos restantes para garantir folgas
                if random.random() < 0.6:
                    shift = random.choice(valid_shifts)
                    day_assignments[e] = shift

        # Registar os resultados do dia
        for e in active_staff:
            shift_name = day_assignments.get(e, "OFF")
            if e in unavailable_reasons:
                status_symbol = unavailable_reasons[e]
            else:
                status_symbol = "OK"

            h_count = SHIFT_TEMPLATES[shift_name]['work_h'] if shift_name != "OFF" else 0
            daily_pay = h_count * config.HOURLY_BASE * multiplier

            # Atualizar estado
            if shift_name != "OFF" and "OK" in status_symbol:
                consecutive_days[e] += 1
                total_hours[e] += h_count
            else:
                consecutive_days[e] = 0

            report_data.append({
                "Dia": d,
                "Tipo": day_type,
                "Funcionário": e,
                "Turno": shift_name,
                "Validação": status_symbol,
                "Horas": h_count,
                "Paga_Diaria_EUR": round(daily_pay, 2)
            })

            if shift_name != "OFF" and "OK" in status_symbol:
                t = SHIFT_TEMPLATES[shift_name]
                attendance_data.append({
                    "Data": f"{config.CURRENT_MONTH_YEAR}-{d:02d}",
                    "Nome": e,
                    "Entrada": f"{t['start']}:00",
                    "Saída": f"{t['end']}:00",
                    "Assinatura": "____________________"
                })

    # 5. Exportação Final
    df_main = pd.DataFrame(report_data)
    for e in active_staff:
        emp_df = df_main[df_main['Funcionário'] == e]
        payroll_summary.append({
            "Funcionário": e,
            "Total_Horas": emp_df['Horas'].sum(),
            "Vencimento_Mes_EUR": round(emp_df['Paga_Diaria_EUR'].sum(), 2),
            "Competências": ", ".join(staff_db[e]['skills'])
        })

    output_path = 'output/Gestao_Supermercado_Real.xlsx'
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df_main.to_excel(writer, sheet_name="Horario", index=False)
        pd.DataFrame(payroll_summary).to_excel(writer, sheet_name="Folha_Pagamentos", index=False)
        pd.DataFrame(attendance_data).to_excel(writer, sheet_name="Folha_Assinaturas", index=False)

    return output_path