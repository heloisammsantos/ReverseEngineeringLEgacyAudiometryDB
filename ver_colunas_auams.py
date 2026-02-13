#!/usr/bin/env python3
"""Mostra TODAS as colunas da tabela AUAMS"""
import pyodbc

config = {'server': 'localhost\\MSSQLSERVER03', 'database': 'BancoIEAA'}

try:
    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("📋 ESTRUTURA DA TABELA AUAMS")
    print("="*80 + "\n")
    
    # Listar TODAS as colunas
    cursor.execute("""
        SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_NAME = 'AUAMS'
        ORDER BY ORDINAL_POSITION
    """)
    
    colunas = cursor.fetchall()
    
    print(f"Total: {len(colunas)} colunas\n")
    print(f"{'#':<5} {'Nome da Coluna':<40} {'Tipo':<15}")
    print("-" * 80)
    
    for i, (nome, tipo, tamanho) in enumerate(colunas, 1):
        tipo_completo = f"{tipo}({tamanho})" if tamanho else tipo
        print(f"{i:<5} {nome:<40} {tipo_completo:<15}")
    
    # Buscar dados de exemplo (Manuela)
    print(f"\n{'='*80}")
    print(f"📄 DADOS DE EXEMPLO (CD_AUDIO=4419):")
    print(f"{'='*80}\n")
    
    cursor.execute("SELECT TOP 1 * FROM AUAMS WHERE CD_AUDIO = 4419")
    row = cursor.fetchone()
    
    if row:
        cols_desc = [desc[0] for desc in cursor.description]
        
        print("Colunas com DADOS (não vazias):\n")
        for col_name, val in zip(cols_desc, row):
            if val is not None and str(val).strip() not in ['', '0']:
                print(f"   {col_name:<40} = {val}")
    else:
        print("Nenhum dado encontrado")
    
    print(f"\n{'='*80}\n")
    
    conn.close()
    
except Exception as e:
    print(f"\n❌ Erro: {e}")
    import traceback
    traceback.print_exc()