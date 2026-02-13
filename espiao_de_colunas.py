import pyodbc

# Configuração do Banco
conn_str = r'DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\MSSQLSERVER03;DATABASE=BancoIEAA;Trusted_Connection=yes;'

try:
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    print("="*60)
    print("🕵️  ESPIÃO DE COLUNAS - TABELA AUDAU")
    print("="*60)
    
    # Busca todas as colunas da tabela de audiometria
    cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'AUDAU' ORDER BY COLUMN_NAME")
    colunas = [row[0] for row in cursor.fetchall()]
    
    print(f"Total de colunas encontradas: {len(colunas)}\n")
    
    # Imprime todas para a gente achar a Orelha Esquerda
    for i, col in enumerate(colunas):
        print(f"{i+1:03d}: {col}")

    print("\n" + "="*60)
    print("🕵️  ESPIÃO DE COLUNAS - TABELA AUIMI (Imitanciometria)")
    print("="*60)
    
    cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'AUIMI' ORDER BY COLUMN_NAME")
    colunas_imi = [row[0] for row in cursor.fetchall()]
    for i, col in enumerate(colunas_imi):
        print(f"{i+1:03d}: {col}")
        
    conn.close()
    input("\nPressione ENTER para sair...")

except Exception as e:
    print(f"Erro: {e}")