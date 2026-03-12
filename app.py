import streamlit as st
import pandas as pd
import sqlite3
import config
from main import run_scheduler
from database import init_db

init_db()
st.set_page_config(page_title="AI Supermarket Pro", layout="wide")

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if not st.session_state['logged_in']:
    st.title("🔐 Login de Gestão")
    with st.form("login"):
        user = st.text_input("Utilizador")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Entrar"):
            if user == "admin" and pw == "admin123":
                st.session_state['logged_in'] = True
                st.rerun()
else:
    st.title("🛒 Dashboard AI Supermarket Pro")
    tabs = st.tabs(["📅 Gerar Horários", "👥 Staff", "⚙️ Configurações & Exceções"])

    with tabs[0]:
        st.header("Otimização de Escalas")
        manual_override = st.toggle("🚀 Autorizar Horas Extra (Override)")
        if st.button("EXECUTAR INTELIGÊNCIA ARTIFICIAL"):
            with st.spinner('A calcular cobertura e exceções...'):
                output_path = run_scheduler(manual_override=manual_override)
                if output_path:
                    with open(output_path, "rb") as f:
                        st.download_button("📥 Baixar Escala Final (Excel)", f, file_name="Escala_Supermercado.xlsx")

    with tabs[1]:
        st.header("Importar Equipa")
        uploaded_file = st.file_uploader("Excel de Staff (Colunas: Nome, Status, Tipo, Skills, End_Date, Ferias)", type="xlsx")
        if uploaded_file:
            df_import = pd.read_excel(uploaded_file)
            if st.button("Confirmar Importação"):
                conn = sqlite3.connect('supermarket.db')
                df_import.to_sql('staff', conn, if_exists='replace', index=False)
                conn.close()
                st.success("Staff atualizado!")
        
        st.divider()
        conn = sqlite3.connect('supermarket.db')
        st.write("Lista Atual:")
        st.dataframe(pd.read_sql_query("SELECT * FROM staff", conn))
        conn.close()

    with tabs[2]:
        st.header("Configurações de Loja")
        st.subheader("🗓️ Agenda de Dias Especiais (Exceções)")
        c1, c2, c3 = st.columns(3)
        with c1: data_exc = st.date_input("Data do Evento")
        with c2: hora_exc = st.number_input("Fecha às (Hora)", 0, 23, 18)
        with c3: 
            if st.button("Gravar Dia Especial"):
                conn = sqlite3.connect('supermarket.db')
                conn.execute("INSERT OR REPLACE INTO exceptions VALUES (?, ?)", (str(data_exc), hora_exc))
                conn.commit()
                conn.close()
                st.success("Registado!")

        conn = sqlite3.connect('supermarket.db')
        df_ex = pd.read_sql_query("SELECT * FROM exceptions", conn)
        st.table(df_ex)
        if st.button("Limpar todas as exceções"):
            conn.execute("DELETE FROM exceptions")
            conn.commit()
            st.rerun()
        conn.close()