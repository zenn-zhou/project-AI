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
    
    # Tabela de Configurações (key-value)
    cursor.execute('''CREATE TABLE IF NOT EXISTS settings
                      (key TEXT PRIMARY KEY, value TEXT)''')
    
    # Criar um administrador padrão se não existir
    cursor.execute("INSERT OR IGNORE INTO users VALUES ('admin', 'admin123', 'Manager')")
    conn.commit()
    conn.close()

def authenticate(username, password):
    """Verifica credenciais contra a tabela users. Retorna o role ou None."""
    conn = sqlite3.connect('supermarket.db')
    cursor = conn.cursor()
    cursor.execute("SELECT role FROM users WHERE username = ? AND password = ?", (username, password))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def save_settings(settings_dict):
    """Grava configurações na tabela settings (key-value)."""
    conn = sqlite3.connect('supermarket.db')
    cursor = conn.cursor()
    for key, value in settings_dict.items():
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def load_settings():
    """Carrega configurações da tabela settings. Retorna dict ou {} se vazio."""
    conn = sqlite3.connect('supermarket.db')
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    rows = cursor.fetchall()
    conn.close()
    return {key: value for key, value in rows}

def save_schedule_to_db(df):
    conn = sqlite3.connect('supermarket.db')
    df.to_sql('monthly_schedules', conn, if_exists='append', index=False)
    conn.close()