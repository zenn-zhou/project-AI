import streamlit as st
import pandas as pd
import sqlite3
import os
import config
from main import run_scheduler
from database import init_db, authenticate, save_settings, load_settings

# Inicializar a Base de Dados ao abrir
init_db()

# Carregar configurações persistidas da base de dados
saved = load_settings()
if saved:
    config.CLOSE_WEEKDAY = int(saved.get('CLOSE_WEEKDAY', config.CLOSE_WEEKDAY))
    config.CLOSE_SUNDAY = int(saved.get('CLOSE_SUNDAY', config.CLOSE_SUNDAY))
    config.CLOSE_HOLIDAY = int(saved.get('CLOSE_HOLIDAY', config.CLOSE_HOLIDAY))
    config.HOURLY_BASE = float(saved.get('HOURLY_BASE', config.HOURLY_BASE))
    config.SUN_MULT = float(saved.get('SUN_MULT', config.SUN_MULT))
    config.HOL_MULT = float(saved.get('HOL_MULT', config.HOL_MULT))

# Configuração da Página
st.set_page_config(page_title="AI Supermarket Pro - Gestão", layout="wide")

# --- SISTEMA DE LOGIN ---
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if not st.session_state['logged_in']:
    st.container()
    st.title("🔐 Login de Gestão Comercial")
    with st.form("login_form"):
        user = st.text_input("Utilizador Admin")
        pw = st.text_input("Palavra-passe", type="password")
        submit = st.form_submit_button("Entrar no Sistema")
        
        if submit:
            role = authenticate(user, pw)
            if role:
                st.session_state['logged_in'] = True
                st.session_state['role'] = role
                st.rerun()
            else:
                st.error("Credenciais incorretas. Tente novamente.")
else:
    # --- DASHBOARD PRINCIPAL ---
    st.title("🛒 Dashboard AI Supermarket Pro")
    st.sidebar.success(f"Ligado como: {st.session_state.get('role', 'Admin')}")
    
    if st.sidebar.button("Sair / Logout"):
        st.session_state['logged_in'] = False
        st.rerun()

    tabs = st.tabs(["📅 Gerar Horários", "👥 Gestão de Staff", "⚙️ Configurações de Loja"])

    # --- ABA 1: GERAÇÃO DE HORÁRIOS ---
    with tabs[0]:
        st.header("Otimização de Escalas")
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.info("O algoritmo irá calcular turnos, pausas de almoço e cobertura de setores.")
            manual_override = st.toggle("🚀 Autorizar Horas Extra (Override)", help="Ative para permitir que funcionários fiquem após o fecho da loja sem gerar erros.")
        
        with col2:
            st.write("📈 **Custo Mensal**")
            report_path = 'output/Gestao_Supermercado_Real.xlsx'
            if os.path.exists(report_path):
                try:
                    df_payroll = pd.read_excel(report_path, sheet_name="Folha_Pagamentos")
                    total_cost = df_payroll['Vencimento_Mes_EUR'].sum()
                    st.metric("Custo Total", f"€{total_cost:,.2f}")
                except Exception:
                    st.metric("Custo Total", "N/A")
            else:
                st.metric("Custo Total", "N/A", help="Execute o algoritmo para calcular")

        if st.button("EXECUTAR INTELIGÊNCIA ARTIFICIAL"):
            with st.spinner('A processar leis de Portugal e cobertura de setores...'):
                output_path = run_scheduler(manual_override=manual_override)
                
                if output_path is None:
                    st.error("Erro: A base de dados de staff está vazia. Importe funcionários no separador 'Gestão de Staff'.")
                else:
                    st.success("Horário e Payroll gerados com sucesso!")
                    with open(output_path, "rb") as file:
                        st.download_button(
                            label="📥 Baixar Relatório Gestão (Excel)",
                            data=file,
                            file_name="Relatorio_Supermercado_Final.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )

    # --- ABA 2: GESTÃO DE STAFF & IMPORTAÇÃO ---
    with tabs[1]:
        st.header("Gestão de Equipa")
        
        # Secção de Importação
        st.subheader("📥 Importar Staff via Excel")
        st.write("Colunas necessárias: Nome, Status, Skills, End_Date, Ferias")
        
        uploaded_file = st.file_uploader("Escolha o ficheiro Excel dos funcionários", type="xlsx")
        
        if uploaded_file:
            try:
                df_import = pd.read_excel(uploaded_file)
                st.dataframe(df_import)
                
                if st.button("Confirmar Importação de Dados"):
                    conn = sqlite3.connect('supermarket.db')
                    # Grava na base de dados (substitui a lista antiga)
                    df_import.to_sql('staff', conn, if_exists='replace', index=False)
                    conn.close()
                    st.success(f"Foram importados {len(df_import)} funcionários com sucesso!")
            except Exception as e:
                st.error(f"Erro ao ler o ficheiro: {e}")

        st.divider()
        st.subheader("Lista Atual na Base de Dados")
        try:
            conn = sqlite3.connect('supermarket.db')
            current_staff = pd.read_sql_query("SELECT * FROM staff", conn)
            st.table(current_staff)
            conn.close()
        except Exception:
            st.warning("A base de dados de staff está vazia. Importe um ficheiro Excel.")

    # --- ABA 3: CONFIGURAÇÕES DE LOJA ---
    with tabs[2]:
        st.header("Parâmetros de Operação")
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Horários de Fecho")
            config.CLOSE_WEEKDAY = st.slider("Fecho Dias Úteis", 18, 23, config.CLOSE_WEEKDAY)
            config.CLOSE_SUNDAY = st.slider("Fecho Domingo", 12, 22, config.CLOSE_SUNDAY)
            config.CLOSE_HOLIDAY = st.slider("Fecho Feriados", 12, 22, config.CLOSE_HOLIDAY)
        
        with col_b:
            st.subheader("Taxas Salariais (€)")
            config.HOURLY_BASE = st.number_input("Base Horária", value=config.HOURLY_BASE)
            config.SUN_MULT = st.number_input("Multiplicador Domingo", value=config.SUN_MULT)
            config.HOL_MULT = st.number_input("Multiplicador Feriado", value=config.HOL_MULT)

        if st.button("Gravar Alterações"):
            save_settings({
                'CLOSE_WEEKDAY': config.CLOSE_WEEKDAY,
                'CLOSE_SUNDAY': config.CLOSE_SUNDAY,
                'CLOSE_HOLIDAY': config.CLOSE_HOLIDAY,
                'HOURLY_BASE': config.HOURLY_BASE,
                'SUN_MULT': config.SUN_MULT,
                'HOL_MULT': config.HOL_MULT,
            })
            st.success("Configurações gravadas na base de dados!")

st.markdown("---")
st.caption("AI Supermarket Pro - Sistema de Gestão Comercial v2.0")