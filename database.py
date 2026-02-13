import sqlite3
import pandas as pd

def init_db():
    conn = sqlite3.connect('supermarket.db')
    cursor = conn.cursor()
    # Tabela de Utilizadores (Login)
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (username TEXT PRIMARY KEY, password TEXT, role TEXT)''')
    # Tabela de Staff (colunas alinhadas com o template Excel e main.py)
    cursor.execute('''CREATE TABLE IF NOT EXISTS staff 
                      (Nome TEXT PRIMARY KEY, Status TEXT, Skills TEXT, End_Date TEXT, Ferias TEXT)''')
    
    # Criar um administrador padrão se não existir
    cursor.execute("INSERT OR IGNORE INTO users VALUES ('admin', 'admin123', 'Manager')")
    conn.commit()
    conn.close()

def save_schedule_to_db(df):
    conn = sqlite3.connect('supermarket.db')
    df.to_sql('monthly_schedules', conn, if_exists='append', index=False)
    conn.close()