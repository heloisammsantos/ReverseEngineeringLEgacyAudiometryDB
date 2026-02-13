#!/usr/bin/env python3
"""Mostra estrutura das tabelas de audiometria"""
import pyodbc

config = {'server': 'localhost\\MSSQLSERVER03', 'database': 'BancoIEAA'}

tabelas_interesse = ['AUDIO', 'AUDIM', 'PRONT', 'COLAB', 'EXAME', 'AUAMS', 'AUDAU']

try:
    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    for tabela in tabelas_interesse:
        print(f"\n{'='*80}")
        print(f"📋 TABELA: {tabela}")
        print(f"{'='*80}")
        
        # Estrutura
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = ?
            ORDER BY ORDINAL_POSITION
        """, tabela)
        
        colunas = cursor.fetchall()
        print(f"\n{'Coluna':<40} {'Tipo':<20} {'Nulo'}")
        print("-" * 80)
        
        for col in colunas:
            nome = col[0]
            tipo = col[1]
            tamanho = f"({col[2]})" if col[2] else ""
            nullable = "SIM" if col[3] == "YES" else "NÃO"
            print(f"{nome:<40} {tipo}{tamanho:<19} {nullable}")
        
        # Dados exemplo
        try:
            cursor.execute(f"SELECT TOP 2 * FROM [{tabela}]")
            rows = cursor.fetchall()
            
            if rows:
                print(f"\n📄 EXEMPLOS DE DADOS:")
                print("-" * 80)
                cols = [desc[0] for desc in cursor.description]
                
                for i, row in enumerate(rows, 1):
                    print(f"\nRegistro {i}:")
                    for col_name, val in zip(cols[:10], row[:10]):  # Primeiros 10 campos
                        if val is not None:
                            print(f"  {col_name}: {str(val)[:50]}")
        except:
            pass
    
    conn.close()
    
except Exception as e:
    print(f"\n❌ Erro: {e}")
