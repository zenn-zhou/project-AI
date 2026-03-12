import pandas as pd
import random
import os
import sqlite3
import calendar
from datetime import datetime
from config import *
from engine import SHIFT_TEMPLATES, validate_assignment

def get_closing_limit_with_db(day, year, month):
    """Verifica se existe uma exceção de horário na base de dados para o dia específico."""
    data_str = f"{year}-{month:02d}-{day:02d}"
    try:
        conn = sqlite3.connect('supermarket.db')
        cursor = conn.cursor()
        cursor.execute("SELECT hora_fecho FROM exceptions WHERE data = ?", (data_str,))
        res = cursor.fetchone()
        conn.close()
        if res: 
            return int(res[0]) # Retorna a hora de fecho da exceção
    except: 
        pass
    
    # Se não houver exceção, aplica as regras padrão do config.py
    if day in FERIADOS: 
        return int(CLOSE_HOLIDAY)
    wd = calendar.weekday(year, month, day)
    if wd == 6: 
        return int(CLOSE_SUNDAY)
    return int(CLOSE_WEEKDAY)

def run_scheduler(manual_override=False):
    if not os.path.exists('output'): 
        os.makedirs('output')
    
    # --- AUTOMATIZAÇÃO DO CALENDÁRIO ---
    # Deteta automaticamente o mês e ano atuais
    hoje = datetime.now()
    year = hoje.year
    month = hoje.month 
    # -----------------------------------

    conn = sqlite3.connect('supermarket.db')
    df_staff = pd.read_sql_query("SELECT * FROM staff", conn)
    conn.close()

    staff_db = {}
    for _, row in df_staff.iterrows():
        f_raw = str(row['Ferias']).lower()
        f_list = [int(d.strip()) for d in f_raw.split(',') if d.strip().isdigit()] if f_raw != 'none' else []
        staff_db[row['Nome']] = {
            'status': row['Status'], 
            'tipo': str(row.get('Tipo', 'FT')).upper(), # FT ou PT
            'end': str(row['End_Date']), 
            'ferias': f_list
        }

    active_staff = [e for e, info in staff_db.items() if info['status'] == 'Active']
    num_days = calendar.monthrange(year, month)[1]
    
    report_data = []
    lunch_rot = ['Full_Day_A', 'Full_Day_B', 'Full_Day_C'] # Rotação de almoços

    for d in range(1, num_days + 1):
        # Obtém o limite de fecho real (considerando a agenda de exceções)
        closing = int(get_closing_limit_with_db(d, year, month))
        random.shuffle(active_staff)
        
        for idx, e in enumerate(active_staff):
            emp_info = staff_db[e]
            
            # 1. Atribuição inicial baseada no contrato (FT faz 8h, PT faz 4h)
            if emp_info['tipo'] == 'FT':
                shift_choice = lunch_rot[idx % len(lunch_rot)]
            else:
                shift_choice = "Morning" if idx % 2 == 0 else "Afternoon"

            # 2. BLOQUEIO DE SEGURANÇA: Se o turno ultrapassa o fecho especial, reajusta
            while shift_choice != "OFF" and SHIFT_TEMPLATES[shift_choice]['end'] > closing and not manual_override:
                if shift_choice in lunch_rot:
                    shift_choice = "Morning" # Tenta encurtar para turno da manhã
                else:
                    shift_choice = "OFF" # Se nem a manhã couber, dá folga

            # Probabilidade de folga aleatória
            if random.random() < 0.15: 
                shift_choice = "OFF"
            
            # 3. Validação final
            status = validate_assignment(e, d, shift_choice, staff_db, closing, manual_override)
            t = SHIFT_TEMPLATES.get(shift_choice, {'start':0, 'end':0, 'lunch':None, 'work_h':0})
            
            # 4. Formatação da célula (Horário + Pausa de 1h)
            if shift_choice == "OFF":
                celula = "FOLGA"
            else:
                p_text = f"Pausa: {t['lunch'][0]}h-{t['lunch'][1]}h" if t['lunch'] else "Sem Pausa"
                celula = f"{t['start']}:00 - {t['end']}:00\n({p_text})"

            report_data.append({
                "Dia": d, 
                "Data": f"{d:02d}/{month:02d}",
                "Func": f"{e} ({emp_info['tipo']})", 
                "Info": celula,
                "H": t['work_h']
            })

    # --- EXPORTAÇÃO COM FORMATAÇÃO ESPAÇADA ---
    df_main = pd.DataFrame(report_data)
    out = 'output/Escala_Supermercado_Final.xlsx'
    
    with pd.ExcelWriter(out, engine='openpyxl') as writer:
        sem = 1
        dias_acum = []
        for d in range(1, num_days + 1):
            dias_acum.append(d)
            # Corta a semana no Domingo ou no fim do mês
            if calendar.weekday(year, month, d) == 6 or d == num_days:
                df_sem = df_main[df_main['Dia'].isin(dias_acum)]
                tab = df_sem.pivot(index='Func', columns='Data', values='Info')
                tab.to_excel(writer, sheet_name=f"Semana_{sem}")
                
                # Ajuste visual: colunas largas e linhas altas
                ws = writer.sheets[f"Semana_{sem}"]
                for col in ws.columns: 
                    ws.column_dimensions[col[0].column_letter].width = 25
                for row in range(2, ws.max_row + 1): 
                    ws.row_dimensions[row].height = 50
                
                dias_acum, sem = [], sem + 1
                
        # Resumo de horas mensal
        df_main.groupby('Func')['H'].sum().to_excel(writer, sheet_name="Resumo_Mensal")

    return out