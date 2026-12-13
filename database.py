import sqlite3
import pandas as pd

DB_NAME = "pt_rio_resultados.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sorteios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            dia_semana TEXT NOT NULL,
            horario TEXT NOT NULL,
            premio INTEGER NOT NULL,
            milhar TEXT NOT NULL,
            centena TEXT NOT NULL,
            dezena TEXT NOT NULL,
            grupo INTEGER NOT NULL,
            bicho TEXT NOT NULL,
            UNIQUE(data, horario, premio)
        )
    ''')
    conn.commit()
    conn.close()

def get_ultima_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(data) FROM sorteios")
    res = cursor.fetchone()[0]
    conn.close()
    return res

def salvar_resultados(registros):
    if not registros:
        return
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.executemany('''
        INSERT OR IGNORE INTO sorteios 
        (data, dia_semana, horario, premio, milhar, centena, dezena, grupo, bicho)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', registros)
    conn.commit()
    conn.close()

def carregar_dados(data_inicio, data_fim):
    conn = sqlite3.connect(DB_NAME)
    query = '''
        SELECT * FROM sorteios 
        WHERE data BETWEEN ? AND ?
        ORDER BY data DESC, horario ASC, premio ASC
    '''
    df = pd.read_sql_query(query, conn, params=(data_inicio, data_fim))
    conn.close()
    return df
