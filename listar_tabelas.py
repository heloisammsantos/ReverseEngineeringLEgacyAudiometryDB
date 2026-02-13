#!/usr/bin/env python3
"""Lista TODAS as tabelas do BancoIEAA"""
import pyodbc

config = {
    'server': 'localhost\\MSSQLSERVER03',
    'database': 'BancoIEAA',
}

try:
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={config['server']};"
        f"DATABASE={config['database']};"
        f"Trusted_Connection=yes;"
    )
    
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("📋 TODAS AS TABELAS DO BancoIEAA")
    print("="*80 + "\n")
    
    cursor.execute("""
        SELECT TABLE_NAME, 
               (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = t.TABLE_NAME) as NumColunas
        FROM INFORMATION_SCHEMA.TABLES t
        WHERE TABLE_TYPE = 'BASE TABLE'
        ORDER BY TABLE_NAME
    """)
    
    tabelas = cursor.fetchall()
    
    print(f"Total: {len(tabelas)} tabelas\n")
    print(f"{'#':<5} {'Nome da Tabela':<40} {'Colunas':>10}")
    print("-" * 80)
    
    for i, (nome, colunas) in enumerate(tabelas, 1):
        print(f"{i:<5} {nome:<40} {colunas:>10}")
    
    print("\n" + "="*80 + "\n")
    
    conn.close()
    
except Exception as e:
    print(f"\n❌ Erro: {e}")
