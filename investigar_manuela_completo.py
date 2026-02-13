#!/usr/bin/env python3
"""Investiga TODAS as tabelas com dados da Manuela"""
import pyodbc

config = {'server': 'localhost\\MSSQLSERVER03', 'database': 'BancoIEAA'}

try:
    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("🔍 INVESTIGAÇÃO COMPLETA - MANUELA ANDRADE FERNANDES")
    print("="*80 + "\n")
    
    # 1. ENCONTRAR MANUELA
    cursor.execute("SELECT TOP 1 CD_COLAB, DS_NOMEC FROM COLAB WHERE DS_NOMEC LIKE '%MANUELA%ANDRADE%'")
    row = cursor.fetchone()
    
    if not row:
        print("❌ Manuela não encontrada!")
        exit()
    
    cd_colab = row[0]
    nome = row[1]
    
    print(f"✅ PACIENTE ENCONTRADA:")
    print(f"   ID: {cd_colab}")
    print(f"   Nome: {nome}\n")
    
    # 2. BUSCAR CD_AUDIO
    cursor.execute("SELECT CD_AUDIO, DT_AUDIO FROM AUDIO WHERE CD_COLAB = ?", cd_colab)
    audio_rows = cursor.fetchall()
    
    if not audio_rows:
        print("❌ Nenhum exame em AUDIO")
        exit()
    
    print(f"{'='*80}")
    print(f"📋 EXAMES EM AUDIO:")
    print(f"{'='*80}")
    for a in audio_rows:
        print(f"   CD_AUDIO: {a[0]}, Data: {a[1]}")
    
    cd_audio = audio_rows[0][0]
    print(f"\n➡️  Usando CD_AUDIO: {cd_audio}\n")
    
    # 3. VERIFICAR DADOS EM CADA TABELA DE AUDIO
    tabelas_audio = [
        'AUAMS',  # Audiometria Tonal
        'AUDAU',  # Audiometria (dados do audiômetro)
        'AUCIA',  # ?
        'AUCIP',  # ?
        'AUCML',  # ?
        'AULDL',  # ?
        'AUIMI',  # Imitância?
        'AUIMG',  # Imitância Gradiente?
        'AUIMF',  # Imitância Frequência?
        'AUOTO',  # Otoacústica?
        'AUOMS',  # ?
        'AUOOT',  # ?
        'AUOCP',  # ?
        'AUORD',  # ?
        'AURAS',  # ?
        'AURDI',  # Reflexos?
        'AURPT',  # Reflexos?
        'AUTIL',  # ?
        'AUTIM',  # Timpanometria?
    ]
    
    print(f"{'='*80}")
    print(f"🔎 BUSCANDO DADOS NAS TABELAS:")
    print(f"{'='*80}\n")
    
    for tabela in tabelas_audio:
        try:
            # Buscar por CD_AUDIO
            cursor.execute(f"SELECT COUNT(*) FROM [{tabela}] WHERE CD_AUDIO = ?", cd_audio)
            count_audio = cursor.fetchone()[0]
            
            # Buscar por CD_COLAB
            cursor.execute(f"SELECT COUNT(*) FROM [{tabela}] WHERE CD_COLAB = ?", cd_colab)
            count_colab = cursor.fetchone()[0]
            
            if count_audio > 0 or count_colab > 0:
                print(f"✅ {tabela}:")
                if count_audio > 0:
                    print(f"   - {count_audio} registro(s) com CD_AUDIO={cd_audio}")
                if count_colab > 0:
                    print(f"   - {count_colab} registro(s) com CD_COLAB={cd_colab}")
                
                # Mostrar primeiros campos
                cursor.execute(f"SELECT TOP 1 * FROM [{tabela}] WHERE CD_AUDIO = ? OR CD_COLAB = ?", cd_audio, cd_colab)
                dados = cursor.fetchone()
                
                if dados:
                    cols = [desc[0] for desc in cursor.description]
                    print(f"   📄 Colunas disponíveis ({len(cols)} total):")
                    # Mostrar apenas colunas com dados
                    for i, (col, val) in enumerate(zip(cols[:30], dados[:30])):
                        if val is not None and str(val).strip() not in ['', '0']:
                            print(f"      {col}: {val}")
                print()
                    
        except Exception as e:
            print(f"⚠️  {tabela}: {e}\n")
    
    print(f"{'='*80}")
    print(f"✨ INVESTIGAÇÃO CONCLUÍDA")
    print(f"{'='*80}\n")
    
    conn.close()
    
except Exception as e:
    print(f"\n❌ Erro: {e}")
    import traceback
    traceback.print_exc()
