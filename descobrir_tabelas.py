#!/usr/bin/env python3
import pyodbc

# Configuração
server = r'localhost\MSSQLSERVER03'
database = 'BancoIEAA'
conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes;'

try:
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    print(f"conectado ao {database}")
    print("-" * 50)
    print("TABELAS ENCONTRADAS:")
    print("-" * 50)
    
    # Lista todas as tabelas base
    cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE' ORDER BY TABLE_NAME")
    tabelas = [row[0] for row in cursor.fetchall()]
    
    for t in tabelas:
        print(f"📄 {t}")
        
        # Se achar alguma tabela suspeita de ser paciente, mostra as colunas
        if any(x in t.upper() for x in ['PAC', 'CLI', 'PES', 'USR', 'GPRO', 'CAD', 'FUNC']):
            print(f"   🔎 Colunas de {t}:")
            cursor.execute(f"SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{t}'")
            cols = [c[0] for c in cursor.fetchall()]
            print(f"      {cols[:10]}...") # Mostra as 10 primeiras colunas

    conn.close()
    
except Exception as e:
    print(f"Erro: {e}")