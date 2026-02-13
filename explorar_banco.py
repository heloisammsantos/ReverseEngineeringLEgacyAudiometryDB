#!/usr/bin/env python3
"""
Explorador de Banco de Dados BancoIEAA
Mostra estrutura completa das tabelas, colunas e dados de exemplo
"""
import pyodbc

def explorar_banco():
    """Explora e exibe a estrutura completa do banco BancoIEAA"""
    
    print("\n" + "="*80)
    print("🔍 EXPLORADOR DO BANCO BancoIEAA")
    print("="*80)
    
    # Configuração de conexão
    config = {
        'server': 'localhost\\MSSQLSERVER03',
        'database': 'BancoIEAA',
    }
    
    try:
        # Conectar ao SQL Server
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={config['server']};"
            f"DATABASE={config['database']};"
            f"Trusted_Connection=yes;"
        )
        
        print(f"\n📡 Conectando ao servidor: {config['server']}")
        print(f"📊 Banco de dados: {config['database']}")
        print("\nAguarde...")
        
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        print("✅ Conectado com sucesso!\n")
        
        # ========== LISTAR TABELAS ==========
        print("="*80)
        print("📋 TABELAS NO BANCO")
        print("="*80)
        
        cursor.execute("""
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """)
        
        tabelas = [row[0] for row in cursor.fetchall()]
        
        if not tabelas:
            print("  ⚠️  Nenhuma tabela encontrada!")
            return
        
        print(f"\nTotal de tabelas: {len(tabelas)}\n")
        for i, tabela in enumerate(tabelas, 1):
            print(f"  {i:2d}. {tabela}")
        
        # ========== ESTRUTURA DAS TABELAS ==========
        print("\n" + "="*80)
        print("🏗️  ESTRUTURA DAS TABELAS")
        print("="*80)
        
        for tabela in tabelas:
            print(f"\n📌 Tabela: {tabela}")
            print("-" * 80)
            
            cursor.execute("""
                SELECT 
                    COLUMN_NAME, 
                    DATA_TYPE, 
                    CHARACTER_MAXIMUM_LENGTH,
                    IS_NULLABLE
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_NAME = ?
                ORDER BY ORDINAL_POSITION
            """, tabela)
            
            colunas = cursor.fetchall()
            
            print(f"{'Coluna':<40} {'Tipo':<20} {'Nulo':<10}")
            print("-" * 80)
            
            for coluna in colunas:
                nome_coluna = coluna[0]
                tipo = coluna[1]
                tamanho = f"({coluna[2]})" if coluna[2] else ""
                nullable = "SIM" if coluna[3] == "YES" else "NÃO"
                
                print(f"{nome_coluna:<40} {tipo}{tamanho:<20} {nullable:<10}")
        
        # ========== QUANTIDADE DE REGISTROS ==========
        print("\n" + "="*80)
        print("📊 QUANTIDADE DE REGISTROS")
        print("="*80)
        print(f"\n{'Tabela':<40} {'Registros':>15}")
        print("-" * 80)
        
        total_geral = 0
        for tabela in tabelas:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM [{tabela}]")
                count = cursor.fetchone()[0]
                print(f"{tabela:<40} {count:>15,}")
                total_geral += count
            except Exception as e:
                print(f"{tabela:<40} {'ERRO':>15}")
        
        print("-" * 80)
        print(f"{'TOTAL GERAL':<40} {total_geral:>15,}")
        
        # ========== EXEMPLOS DE DADOS ==========
        print("\n" + "="*80)
        print("📄 EXEMPLOS DE DADOS (Primeiros 5 registros de cada tabela)")
        print("="*80)
        
        for tabela in tabelas:
            try:
                cursor.execute(f"SELECT TOP 5 * FROM [{tabela}]")
                rows = cursor.fetchall()
                
                if rows:
                    print(f"\n🔹 {tabela}:")
                    print("-" * 80)
                    
                    # Cabeçalho
                    columns = [desc[0] for desc in cursor.description]
                    header = " | ".join([f"{col[:18]:18}" for col in columns[:5]])
                    print(header)
                    print("-" * 80)
                    
                    # Dados
                    for i, row in enumerate(rows, 1):
                        valores = []
                        for v in row[:5]:
                            if v is None:
                                valores.append("NULL".ljust(18))
                            else:
                                valores.append(str(v)[:18].ljust(18))
                        print(" | ".join(valores))
                else:
                    print(f"\n🔹 {tabela}: (vazia)")
                    
            except Exception as e:
                print(f"\n🔹 {tabela}: ERRO ao buscar dados - {e}")
        
        # ========== RESUMO FINAL ==========
        print("\n" + "="*80)
        print("✅ EXPLORAÇÃO CONCLUÍDA!")
        print("="*80)
        print(f"\n📊 Resumo:")
        print(f"  • Total de tabelas: {len(tabelas)}")
        print(f"  • Total de registros: {total_geral:,}")
        print(f"  • Servidor: {config['server']}")
        print(f"  • Banco: {config['database']}")
        
        # Sugestões
        print(f"\n💡 Próximos passos:")
        print(f"  1. Anote os nomes das tabelas de pacientes e exames")
        print(f"  2. Verifique se há tabelas de audiometria_tonal, audiometria_vocal, etc.")
        print(f"  3. Use essas informações para ajustar o database_connector_sqlserver.py")
        
        print("\n" + "="*80 + "\n")
        
        conn.close()
        
    except pyodbc.Error as e:
        print(f"\n❌ ERRO DE CONEXÃO SQL SERVER:")
        print(f"   {e}")
        print(f"\n💡 SOLUÇÕES:")
        print(f"   1. Verifique se o SQL Server está rodando")
        print(f"   2. Confirme o nome da instância: {config['server']}")
        print(f"   3. Verifique se o banco {config['database']} existe")
        print(f"   4. Instale o ODBC Driver 17: https://aka.ms/downloadmsodbcsql")
        
    except Exception as e:
        print(f"\n❌ ERRO INESPERADO: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    try:
        explorar_banco()
    except KeyboardInterrupt:
        print("\n\n⚠️  Exploração cancelada pelo usuário (Ctrl+C)")
    except Exception as e:
        print(f"\n❌ Erro: {e}")
