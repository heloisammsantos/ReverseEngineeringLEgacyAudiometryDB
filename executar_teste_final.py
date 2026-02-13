#!/usr/bin/env python3
"""Script de teste final - Manuela"""
from database_connector_final import AudiometriaDatabaseBancoIEAA
from audiometria_generator_final import AudiometriaGeneratorV3

config = {
    'server': r'localhost\MSSQLSERVER03',
    'database': 'BancoIEAA'
}

def main():
    print("="*70)
    print("🚀 TESTE FINAL - MANUELA ANDRADE FERNANDES")
    print("="*70)
    
    db = AudiometriaDatabaseBancoIEAA(config)
    if not db.conectar():
        return
    
    dados = db.buscar_paciente_manuela()
    
    if dados:
        print("\n✅ Dados recuperados com sucesso!")
        print(f"   Nome: {dados['paciente']['nome']}")
        print(f"   Data: {dados['paciente']['data_exame']}")
        print(f"   Idade: {dados['paciente']['idade']}")
        
        # Gerar PDF
        nome_pdf = "Manuela_Andrade_Fernandes_Completo.pdf"
        gerador = AudiometriaGeneratorV3()
        gerador.gerar_pdf(dados, nome_pdf)
        
        print(f"\n✨ SUCESSO! PDF: {nome_pdf}")
    else:
        print("\n❌ Dados não encontrados")
    
    db.desconectar()

if __name__ == "__main__":
    main()
