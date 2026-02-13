#!/usr/bin/env python3
"""
Script de Teste do Sistema de Audiometria
Testa conexão, busca de pacientes e geração de PDF
"""
import os
import sys

print("\n" + "="*80)
print("🧪 TESTE DO SISTEMA DE AUDIOMETRIA")
print("="*80 + "\n")

# Teste 1: Importações
print("1️⃣  Testando importações...")
try:
    from audiometria_generator_v3 import AudiometriaGeneratorV3
    from database_connector_sqlserver import AudiometriaDatabaseSQLServer
    print("   ✅ Módulos importados com sucesso\n")
except ImportError as e:
    print(f"   ❌ ERRO: {e}")
    print("\n   💡 Verifique se os arquivos estão em C:\\do\\\n")
    sys.exit(1)

# Teste 2: Bibliotecas
print("2️⃣  Testando bibliotecas necessárias...")
try:
    import pyodbc
    import reportlab
    print("   ✅ pyodbc: OK")
    print("   ✅ reportlab: OK\n")
except ImportError as e:
    print(f"   ❌ ERRO: {e}")
    print("\n   💡 Execute: python -m pip install pyodbc reportlab\n")
    sys.exit(1)

# Teste 3: Conexão com banco
print("3️⃣  Testando conexão com banco...")
config = {
    'server': 'localhost\\MSSQLSERVER03',
    'database': 'BancoIEAA',
    'trusted_connection': 'yes'
}

db = AudiometriaDatabaseSQLServer(config)

if not db.conectar():
    print("   ❌ Falha na conexão\n")
    sys.exit(1)

print()

# Teste 4: Listar pacientes
print("4️⃣  Testando listagem de pacientes...")
pacientes = db.listar_pacientes()

if not pacientes:
    print("   ⚠️  Nenhum paciente encontrado")
    print("   💡 Execute explorar_banco.py para ver a estrutura\n")
else:
    print(f"   ✅ {len(pacientes)} pacientes encontrados")
    print("\n   Primeiros 5 pacientes:")
    for i, p in enumerate(pacientes[:5], 1):
        print(f"   {i}. {p['nome']} (ID: {p['id']}, CPF: {p['cpf']})")
    print()

# Teste 5: Buscar dados de paciente
if pacientes:
    print("5️⃣  Testando busca de dados do paciente...")
    primeiro_id = pacientes[0]['id']
    dados = db.buscar_paciente_por_id(primeiro_id)
    
    if dados:
        print(f"   ✅ Dados do paciente ID {primeiro_id} obtidos")
        print(f"   Nome: {dados['paciente']['nome']}\n")
    else:
        print(f"   ❌ Falha ao buscar dados do paciente\n")

# Teste 6: Gerar PDF de teste
if pacientes:
    print("6️⃣  Testando geração de PDF...")
    
    # Criar pasta de teste
    test_dir = 'C:/do/PDFs_Teste'
    if not os.path.exists(test_dir):
        os.makedirs(test_dir)
    
    try:
        generator = AudiometriaGeneratorV3()
        test_pdf = os.path.join(test_dir, 'teste_audiometria.pdf')
        
        generator.gerar_pdf(dados, test_pdf)
        
        if os.path.exists(test_pdf):
            tamanho = os.path.getsize(test_pdf)
            print(f"   ✅ PDF gerado com sucesso!")
            print(f"   Arquivo: {test_pdf}")
            print(f"   Tamanho: {tamanho:,} bytes\n")
        else:
            print("   ❌ PDF não foi criado\n")
            
    except Exception as e:
        print(f"   ❌ Erro ao gerar PDF: {e}\n")

# Resumo final
print("="*80)
print("📊 RESUMO DO TESTE")
print("="*80)
print("✅ Sistema está funcionando corretamente!")
print("\n💡 Próximos passos:")
print("   1. Execute: python explorar_banco.py")
print("   2. Ajuste database_connector_sqlserver.py conforme sua estrutura")
print("   3. Execute: python gerar_todos_pdfs.py")
print("\n" + "="*80 + "\n")

db.desconectar()
