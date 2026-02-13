import hashlib
import sqlite3

def _hash_password(password):
    """Gera hash SHA-256 da password."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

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
    
    # Criar um administrador padrão se não existir (password com hash)
    hashed_default = _hash_password('admin123')
    cursor.execute("INSERT OR IGNORE INTO users VALUES ('admin', ?, 'Manager')", (hashed_default,))
    
    # Migração: converter passwords plaintext para hash (detecta se o valor não é hex de 64 chars)
    cursor.execute("SELECT username, password FROM users")
    for username, pwd in cursor.fetchall():
        if len(pwd) != 64 or not all(c in '0123456789abcdef' for c in pwd):
            cursor.execute("UPDATE users SET password = ? WHERE username = ?", (_hash_password(pwd), username))
    
    conn.commit()
    conn.close()

def authenticate(username, password):
    """Verifica credenciais contra a tabela users (password com hash). Retorna o role ou None."""
    conn = sqlite3.connect('supermarket.db')
    cursor = conn.cursor()
    hashed = _hash_password(password)
    cursor.execute("SELECT role FROM users WHERE username = ? AND password = ?", (username, hashed))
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
