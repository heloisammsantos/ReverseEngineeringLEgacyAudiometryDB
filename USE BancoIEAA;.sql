USE BancoIEAA;
GO

-- Seleciona os primeiros 20 registros da tabela de Clientes
-- ATENÇÃO: Se o nome da sua tabela for diferente de 'Clientes', mude abaixo!
SELECT TOP 20 * FROM Clientes;
#!/usr/bin/env python3
from database_connector_bancoieaa import AudiometriaDatabaseBancoIEAA
from audiometria_generator_v3 import AudiometriaGeneratorV3

# Configuração do banco
config = {
    'server': r'localhost\MSSQLSERVER03',  # Verifique se este é o nome correto da sua instância
    'database': 'BancoIEAA'
}

def main():
    print("="*60)
    print("🚀 INICIANDO GERAÇÃO DE TESTE - PACIENTE MANUELA")
    print("="*60)
    
    # 1. Conectar
    db = AudiometriaDatabaseBancoIEAA(config)
    if not db.conectar():
        return
    
    # 2. Buscar Manuela
    dados_completos = db.buscar_paciente_manuela()
    
    if dados_completos:
        print("\n✅ Dados da Manuela recuperados com sucesso!")
        print(f"   Nome: {dados_completos['paciente']['nome']}")
        print(f"   Data Exame: {dados_completos['paciente']['data_exame']}")
        print(f"   LRF OD: {dados_completos['audiometria_vocal']['od']['lrf']}")
        print(f"   Reflexo OD 1k: {dados_completos['reflexos']['od'][1000]}")
        
        # 3. Gerar PDF
        nome_arquivo = "Teste_Manuela_Andrade_Completo.pdf"
        gerador = AudiometriaGeneratorV3()
        gerador.gerar_pdf(dados_completos, nome_arquivo)
        
        print(f"\n✨ SUCESSO! Arquivo gerado: {nome_arquivo}")
        print("   Verifique a pasta onde rodou o script.")
    else:
        print("\n❌ Não foi possível recuperar os dados da Manuela.")
    
    db.desconectar()

if __name__ == "__main__":
    main()