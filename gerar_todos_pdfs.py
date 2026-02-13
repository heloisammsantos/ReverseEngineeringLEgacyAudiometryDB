#!/usr/bin/env python3
"""
Script para gerar PDFs de TODOS os pacientes do BancoIEAA
Local: C:/do/
"""
import os
import sys

# Importar módulos do sistema
try:
    from audiometria_generator_v3 import AudiometriaGeneratorV3
    from database_connector_sqlserver import AudiometriaDatabaseSQLServer
except ImportError as e:
    print(f"\n❌ ERRO: {e}")
    print("\n💡 Certifique-se que todos os arquivos estão em C:\\do\\:")
    print("   - audiometria_generator_v3.py")
    print("   - database_connector_sqlserver.py")
    print("   - gerar_todos_pdfs.py")
    sys.exit(1)

def gerar_todos_pdfs():
    """Gera PDFs para todos os pacientes do banco"""
    
    print("\n" + "="*80)
    print("🏥 GERADOR EM LOTE - PDFs de Audiometria")
    print("="*80)
    
    # ========== CONFIGURAÇÕES ==========
    db_config = {
        'server': 'localhost\\MSSQLSERVER03',
        'database': 'BancoIEAA',
        'trusted_connection': 'yes'
    }
    
    # Pasta de saída
    output_dir = 'C:/do/PDFs_Gerados'
    
    # ========== CRIAR PASTA DE SAÍDA ==========
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"✓ Pasta criada: {output_dir}\n")
    else:
        print(f"✓ Usando pasta: {output_dir}\n")
    
    # ========== CONECTAR AO BANCO ==========
    print("Conectando ao banco de dados...")
    db = AudiometriaDatabaseSQLServer(db_config)
    
    if not db.conectar():
        print("\n❌ ERRO: Não foi possível conectar ao banco!")
        print("\n🔍 Verifique:")
        print("   1. SQL Server está rodando?")
        print("   2. Banco BancoIEAA existe?")
        print("   3. ODBC Driver 17 instalado?")
        return
    
    print()
    
    # ========== CRIAR GERADOR DE PDF ==========
    generator = AudiometriaGeneratorV3()
    
    try:
        # ========== BUSCAR PACIENTES ==========
        print("Buscando pacientes no banco...")
        pacientes = db.listar_pacientes()
        
        total = len(pacientes)
        
        print(f"\n{'='*80}")
        print(f"📊 PACIENTES ENCONTRADOS: {total}")
        print(f"{'='*80}\n")
        
        if total == 0:
            print("⚠️  Nenhum paciente encontrado!")
            return
        
        # ========== GERAR PDFs ==========
        sucesso = []
        falhas = []
        
        for i, paciente in enumerate(pacientes, 1):
            paciente_id = paciente['id']
            nome = paciente['nome']
            cpf = paciente.get('cpf', '000.000.000-00')
            
            print(f"[{i:3d}/{total}] {nome[:45]:45s} (CPF: {cpf})...", end=' ', flush=True)
            
            try:
                # Buscar dados completos
                dados = db.buscar_paciente_por_id(paciente_id)
                
                if not dados:
                    print("❌ Sem dados")
                    falhas.append((nome, cpf, "Sem dados cadastrados"))
                    continue
                
                # Montar nome do arquivo
                nome_limpo = nome.replace(' ', '_').replace('/', '_').replace('\\', '_')
                cpf_limpo = cpf.replace('.', '').replace('-', '').replace(' ', '')
                pdf_nome = f"{nome_limpo}_{cpf_limpo}.pdf"
                pdf_path = os.path.join(output_dir, pdf_nome)
                
                # Gerar PDF
                generator.gerar_pdf(dados, pdf_path)
                
                print("✅")
                sucesso.append((nome, cpf, pdf_path))
                
            except Exception as e:
                erro_msg = str(e)[:50]
                print(f"❌ {erro_msg}")
                falhas.append((nome, cpf, str(e)))
        
        # ========== RESUMO FINAL ==========
        print(f"\n{'='*80}")
        print(f"📈 RESUMO FINAL")
        print(f"{'='*80}")
        print(f"✅ PDFs gerados com sucesso: {len(sucesso)}")
        print(f"❌ Falhas: {len(falhas)}")
        print(f"📁 Local dos PDFs: {output_dir}")
        print(f"{'='*80}\n")
        
        # Mostrar erros
        if falhas:
            print(f"⚠️  DETALHES DAS FALHAS:\n")
            for nome, cpf, erro in falhas[:10]:  # Mostrar apenas primeiros 10
                print(f"   • {nome[:40]} ({cpf})")
                print(f"     {erro[:70]}\n")
            
            if len(falhas) > 10:
                print(f"   ... e mais {len(falhas) - 10} falhas\n")
        
        print(f"{'='*80}")
        print(f"✨ Processo concluído!")
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"\n❌ ERRO CRÍTICO: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        db.desconectar()

if __name__ == "__main__":
    try:
        gerar_todos_pdfs()
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelado pelo usuário (Ctrl+C)")
    except Exception as e:
        print(f"\n❌ Erro: {e}")
