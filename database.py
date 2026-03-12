import sqlite3

def init_db():
    conn = sqlite3.connect('supermarket.db')
    cursor = conn.cursor()
    # Tabela de Staff
    cursor.execute('''CREATE TABLE IF NOT EXISTS staff (
                        Nome TEXT PRIMARY KEY, 
                        Status TEXT, 
                        Tipo TEXT, 
                        Skills TEXT, 
                        End_Date TEXT, 
                        Ferias TEXT)''')
    
    # Nova Tabela: Dias com horários especiais (Ex: Vésperas de Natal, Inventários)
    cursor.execute('''CREATE TABLE IF NOT EXISTS exceptions (
                        data TEXT PRIMARY KEY, 
                        hora_fecho INTEGER)''')
    conn.commit()
    conn.close()