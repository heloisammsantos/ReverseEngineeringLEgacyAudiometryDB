#!/usr/bin/env python3
"""
Gera PDFs de TODOS os pacientes do BancoIEAA
"""
import os
import sys

try:
    from audiometria_generator_v3 import AudiometriaGeneratorV3
    from database_connector_bancoieaa import AudiometriaDatabaseBancoIEAA
except ImportError as e:
    print(f"\n❌ ERRO: {e}")
    print("\nCertifique-se que os arquivos estão em C:\\do\\")
    sys.exit(1)

def gerar_todos_pdfs():
    """Gera PDFs para todos os pacientes"""
    
    print("\n" + "="*80)
    print("🏥 GERADOR EM LOTE - BancoIEAA")
    print("="*80)
    
    # Configuração
    db_config = {
        'server': 'localhost\\MSSQLSERVER03',
        'database': 'BancoIEAA',
    }
    
    output_dir = 'C:/do/PDFs_Gerados'
    
    # Criar pasta
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"✓ Pasta criada: {output_dir}\n")
    else:
        print(f"✓ Usando pasta: {output_dir}\n")
    
    # Conectar
    print("Conectando ao BancoIEAA...")
    db = AudiometriaDatabaseBancoIEAA(db_config)
    
    if not db.conectar():
        print("\n❌ Falha na conexão!")
        return
    
    print()
    
    # Criar gerador
    generator = AudiometriaGeneratorV3()
    
    try:
        # Buscar pacientes
        print("Buscando pacientes...")
        pacientes = db.listar_pacientes()
        
        total = len(pacientes)
        
        print(f"\n{'='*80}")
        print(f"📊 PACIENTES ENCONTRADOS: {total}")
        print(f"{'='*80}\n")
        
        if total == 0:
            print("⚠️  Nenhum paciente encontrado!")
            return
        
        # Gerar PDFs
        sucesso = []
        falhas = []
        
        for i, paciente in enumerate(pacientes, 1):
            paciente_id = paciente['id']
            nome = paciente['nome']
            cpf = paciente.get('cpf', 'N/A')
            
            print(f"[{i:3d}/{total}] {nome[:50]:50s}...", end=' ', flush=True)
            
            try:
                dados = db.buscar_paciente_por_id(paciente_id)
                
                if not dados:
                    print("❌ Sem dados")
                    falhas.append((nome, cpf, "Sem dados"))
                    continue
                
                # Nome do arquivo
                nome_limpo = nome.replace(' ', '_').replace('/', '_').replace('\\', '_')
                pdf_nome = f"{nome_limpo}_{paciente_id}.pdf"
                pdf_path = os.path.join(output_dir, pdf_nome)
                
                # Gerar PDF
                generator.gerar_pdf(dados, pdf_path)
                
                print("✅")
                sucesso.append((nome, cpf, pdf_path))
                
            except Exception as e:
                erro = str(e)[:50]
                print(f"❌ {erro}")
                falhas.append((nome, cpf, str(e)))
        
        # Resumo
        print(f"\n{'='*80}")
        print(f"📈 RESUMO FINAL")
        print(f"{'='*80}")
        print(f"✅ PDFs gerados: {len(sucesso)}")
        print(f"❌ Falhas: {len(falhas)}")
        print(f"📁 Local: {output_dir}")
        print(f"{'='*80}\n")
        
        if falhas and len(falhas) <= 10:
            print(f"⚠️  FALHAS:\n")
            for nome, cpf, erro in falhas:
                print(f"   • {nome[:40]}")
                print(f"     {erro[:70]}\n")
        
        print(f"{'='*80}")
        print(f"✨ Concluído!")
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"\n❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        db.desconectar()

if __name__ == "__main__":
    try:
        gerar_todos_pdfs()
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelado (Ctrl+C)")
    except Exception as e:
        print(f"\n❌ Erro: {e}")
