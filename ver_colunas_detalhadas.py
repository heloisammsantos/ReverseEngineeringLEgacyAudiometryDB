#!/usr/bin/env python3
"""Mostra TODAS as colunas das tabelas com dados da Manuela"""
import pyodbc

config = {'server': 'localhost\\MSSQLSERVER03', 'database': 'BancoIEAA'}

try:
    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    cd_audio = 4419
    cd_colab = 4465
    
    # Tabelas com dados da Manuela
    tabelas = ['AUDAU', 'AUIMI', 'AUCIA', 'AUCML', 'AULDL', 'AUOMS']
    
    for tabela in tabelas:
        print(f"\n{'='*80}")
        print(f"📋 TABELA: {tabela}")
        print(f"{'='*80}\n")
        
        # Listar TODAS as colunas
        cursor.execute(f"""
            SELECT COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = '{tabela}'
            ORDER BY ORDINAL_POSITION
        """)
        
        colunas = cursor.fetchall()
        print(f"Total de colunas: {len(colunas)}\n")
        
        # Buscar dados
        cursor.execute(f"SELECT TOP 1 * FROM [{tabela}] WHERE CD_AUDIO = ?", cd_audio)
        dados = cursor.fetchone()
        
        if dados:
            cols_desc = [desc[0] for desc in cursor.description]
            
            print("🔍 COLUNAS COM DADOS (valores não-vazios):\n")
            for col_name, val in zip(cols_desc, dados):
                if val is not None and str(val).strip() not in ['', '0', 'N']:
                    tipo = next((c[1] for c in colunas if c[0] == col_name), 'unknown')
                    print(f"   {col_name:<40} = {str(val):<30} ({tipo})")
        
        print()
    
    conn.close()
    
except Exception as e:
    print(f"\n❌ Erro: {e}")
    import traceback
    traceback.print_exc()
