#!/usr/bin/env python3
"""Investiga TODOS os dados da Gabriela Pitol Devides"""
import pyodbc

config = {'server': 'localhost\\MSSQLSERVER03', 'database': 'BancoIEAA'}

try:
    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("🔍 INVESTIGAÇÃO COMPLETA - GABRIELA PITOL DEVIDES")
    print("="*80 + "\n")
    
    # 1. ENCONTRAR GABRIELA
    cursor.execute("SELECT TOP 1 CD_COLAB, DS_NOMEC FROM COLAB WHERE DS_NOMEC LIKE '%GABRIELA%PITOL%'")
    row = cursor.fetchone()
    
    if not row:
        print("❌ Gabriela não encontrada!")
        exit()
    
    cd_colab = row[0]
    nome = row[1]
    
    print(f"✅ PACIENTE: {nome}")
    print(f"   ID: {cd_colab}\n")
    
    # 2. BUSCAR CD_AUDIO
    cursor.execute("SELECT CD_AUDIO, DT_AUDIO FROM AUDIO WHERE CD_COLAB = ? ORDER BY DT_AUDIO DESC", cd_colab)
    audio_rows = cursor.fetchall()
    
    if not audio_rows:
        print("❌ Sem exames")
        exit()
    
    cd_audio = audio_rows[0][0]
    print(f"📋 CD_AUDIO: {cd_audio}\n")
    
    # 3. VERIFICAR TODAS AS TABELAS
    tabelas = [
        'AUDIO', 'AUDAU', 'AUAMS', 'AUCIA', 'AUCML', 'AULDL',
        'AUIMI', 'AUIMG', 'AUIMF', 'AUOMS', 'AUOOT', 
        'AURAS', 'AURDI', 'AUTIL', 'AUTIM'
    ]
    
    print("="*80)
    print("🔎 BUSCANDO DADOS EM TODAS AS TABELAS:")
    print("="*80 + "\n")
    
    for tabela in tabelas:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM [{tabela}] WHERE CD_AUDIO = ?", cd_audio)
            count = cursor.fetchone()[0]
            
            if count > 0:
                print(f"✅ {tabela}: {count} registro(s)")
                
                # Mostrar dados
                cursor.execute(f"SELECT TOP 1 * FROM [{tabela}] WHERE CD_AUDIO = ?", cd_audio)
                dados = cursor.fetchone()
                
                if dados:
                    cols = [desc[0] for desc in cursor.description]
                    
                    print(f"\n   📄 Colunas com DADOS:\n")
                    count_dados = 0
                    for col, val in zip(cols, dados):
                        if val is not None and str(val).strip() not in ['', '0', 'N', 'NULL']:
                            print(f"      {col:<35} = {str(val)[:50]}")
                            count_dados += 1
                            if count_dados >= 50:  # Limitar output
                                print(f"      ... (mais {len(cols) - count_dados} colunas)")
                                break
                    print()
                    
        except Exception as e:
            print(f"⚠️  {tabela}: {e}\n")
    
    print("="*80)
    print("✨ INVESTIGAÇÃO CONCLUÍDA")
    print("="*80 + "\n")
    
    conn.close()
    
except Exception as e:
    print(f"\n❌ Erro: {e}")
    import traceback
    traceback.print_exc()
