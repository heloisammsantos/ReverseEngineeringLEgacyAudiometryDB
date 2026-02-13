#!/usr/bin/env python3
"""Testa busca de dados AUAMS"""
import pyodbc

config = {'server': 'localhost\\MSSQLSERVER03', 'database': 'BancoIEAA'}

try:
    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    # Testar paciente ABEL JOAQUIM FERNANDES (ID 360)
    paciente_id = 360
    
    print(f"\n{'='*80}")
    print(f"🔍 TESTANDO PACIENTE ID: {paciente_id}")
    print(f"{'='*80}\n")
    
    # 1. Verificar dados em COLAB
    print("1️⃣  DADOS EM COLAB:")
    cursor.execute("SELECT CD_COLAB, DS_NOMEC FROM COLAB WHERE CD_COLAB = ?", paciente_id)
    row = cursor.fetchone()
    if row:
        print(f"   ✅ ID: {row[0]}, Nome: {row[1]}")
    else:
        print(f"   ❌ Paciente não encontrado em COLAB")
    
    # 2. Verificar dados em AUDIO
    print("\n2️⃣  DADOS EM AUDIO:")
    cursor.execute("SELECT CD_AUDIO, CD_COLAB, DT_AUDIO FROM AUDIO WHERE CD_COLAB = ?", paciente_id)
    audios = cursor.fetchall()
    if audios:
        print(f"   ✅ {len(audios)} exame(s) encontrado(s):")
        for a in audios:
            print(f"      CD_AUDIO: {a[0]}, CD_COLAB: {a[1]}, Data: {a[2]}")
    else:
        print(f"   ❌ Nenhum exame em AUDIO")
    
    # 3. Verificar dados em AUAMS
    print("\n3️⃣  DADOS EM AUAMS:")
    cursor.execute("SELECT CD_AUDIO, CD_COLAB FROM AUAMS WHERE CD_COLAB = ?", paciente_id)
    auams = cursor.fetchall()
    if auams:
        print(f"   ✅ {len(auams)} registro(s) em AUAMS:")
        for a in auams:
            print(f"      CD_AUDIO: {a[0]}, CD_COLAB: {a[1]}")
    else:
        print(f"   ❌ Nenhum dado em AUAMS")
    
    # 4. Buscar dados tonais de AUAMS
    print("\n4️⃣  DADOS TONAIS EM AUAMS:")
    cursor.execute("""
        SELECT TOP 1
            KAD_00250, KAD_00500, KAD_00750, KAD_01000, 
            KAD_01500, KAD_02000, KAD_03000, KAD_04000, 
            KAD_06000, KAD_08000,
            KAE_00250, KAE_00500, KAE_00750, KAE_01000, 
            KAE_01500, KAE_02000, KAE_03000, KAE_04000, 
            KAE_06000, KAE_08000
        FROM AUAMS
        WHERE CD_COLAB = ?
    """, paciente_id)
    
    tonal = cursor.fetchone()
    if tonal:
        print(f"   ✅ Dados encontrados:")
        print(f"   OD 250Hz: {tonal[0]}")
        print(f"   OD 500Hz: {tonal[1]}")
        print(f"   OD 1000Hz: {tonal[3]}")
        print(f"   OE 250Hz: {tonal[10]}")
        print(f"   OE 500Hz: {tonal[11]}")
        print(f"   OE 1000Hz: {tonal[13]}")
    else:
        print(f"   ❌ Nenhum dado tonal encontrado")
    
    # 5. Verificar se AUAMS usa CD_AUDIO ao invés de CD_COLAB
    print("\n5️⃣  VERIFICANDO ESTRUTURA DA RELAÇÃO:")
    if audios and len(audios) > 0:
        cd_audio = audios[0][0]
        cursor.execute("SELECT COUNT(*) FROM AUAMS WHERE CD_AUDIO = ?", cd_audio)
        count = cursor.fetchone()[0]
        print(f"   Registros em AUAMS com CD_AUDIO={cd_audio}: {count}")
    
    print(f"\n{'='*80}\n")
    
    conn.close()
    
except Exception as e:
    print(f"\n❌ Erro: {e}")
    import traceback
    traceback.print_exc()
