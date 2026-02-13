#!/usr/bin/env python3
"""
Conector de Banco de Dados SQL Server para Sistema de Audiometria
Compatível com BancoIEAA no SQL Server
"""
import pyodbc
from datetime import datetime

class AudiometriaDatabaseSQLServer:
    """Classe para conexão e consultas ao SQL Server BancoIEAA"""
    
    def __init__(self, config):
        """
        Inicializa configuração do banco
        
        config = {
            'server': 'localhost\\MSSQLSERVER03',
            'database': 'BancoIEAA',
            'trusted_connection': 'yes'  # Autenticação Windows
        }
        """
        self.config = config
        self.conn = None
        self.cursor = None
        self.estrutura_tabelas = {}
    
    def conectar(self):
        """Conecta ao SQL Server"""
        try:
            # String de conexão
            conn_str = (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={self.config['server']};"
                f"DATABASE={self.config['database']};"
            )
            
            # Autenticação Windows ou SQL Server
            if self.config.get('trusted_connection') == 'yes':
                conn_str += "Trusted_Connection=yes;"
            else:
                conn_str += (
                    f"UID={self.config.get('user', 'sa')};"
                    f"PWD={self.config.get('password', '')};"
                )
            
            self.conn = pyodbc.connect(conn_str)
            self.cursor = self.conn.cursor()
            
            print(f"✓ Conectado ao banco {self.config['database']} com sucesso!")
            
            # Detectar estrutura das tabelas
            self._detectar_estrutura()
            
            return True
            
        except pyodbc.Error as e:
            print(f"✗ Erro ao conectar ao SQL Server: {e}")
            print("\n💡 Soluções:")
            print("   1. Verifique se o SQL Server está rodando")
            print("   2. Confirme o nome da instância")
            print("   3. Instale o ODBC Driver 17: https://aka.ms/downloadmsodbcsql")
            return False
        except Exception as e:
            print(f"✗ Erro inesperado: {e}")
            return False
    
    def _detectar_estrutura(self):
        """Detecta automaticamente a estrutura das tabelas"""
        try:
            # Listar tabelas
            self.cursor.execute("""
                SELECT TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE'
            """)
            
            tabelas = [row[0] for row in self.cursor.fetchall()]
            
            # Guardar estrutura de cada tabela
            for tabela in tabelas:
                self.cursor.execute(f"""
                    SELECT COLUMN_NAME 
                    FROM INFORMATION_SCHEMA.COLUMNS 
                    WHERE TABLE_NAME = ?
                    ORDER BY ORDINAL_POSITION
                """, tabela)
                
                colunas = [row[0] for row in self.cursor.fetchall()]
                self.estrutura_tabelas[tabela] = colunas
            
            print(f"✓ Detectadas {len(tabelas)} tabelas no banco")
            
        except Exception as e:
            print(f"⚠ Aviso: Não foi possível detectar estrutura: {e}")
    
    def desconectar(self):
        """Desconecta do banco"""
        try:
            if self.cursor:
                self.cursor.close()
            if self.conn:
                self.conn.close()
            print("✓ Desconectado do banco")
        except:
            pass
    
    def listar_pacientes(self):
        """
        Lista todos os pacientes do banco
        Tenta detectar automaticamente a tabela e colunas corretas
        """
        # Possíveis nomes de tabela
        possiveis_tabelas = ['Pacientes', 'pacientes', 'PACIENTES', 'Paciente', 
                            'tbl_pacientes', 'tb_pacientes']
        
        tabela_encontrada = None
        for nome in possiveis_tabelas:
            if nome in self.estrutura_tabelas:
                tabela_encontrada = nome
                break
        
        if not tabela_encontrada:
            # Pegar primeira tabela disponível
            if self.estrutura_tabelas:
                tabela_encontrada = list(self.estrutura_tabelas.keys())[0]
                print(f"⚠ Usando tabela: {tabela_encontrada}")
        
        # Possíveis nomes de colunas
        colunas_tabela = self.estrutura_tabelas.get(tabela_encontrada, [])
        
        # Detectar coluna de ID
        col_id = next((c for c in colunas_tabela if c.lower() in ['id', 'pacienteid', 'cod', 'codigo']), 
                     colunas_tabela[0] if colunas_tabela else 'Id')
        
        # Detectar coluna de Nome
        col_nome = next((c for c in colunas_tabela if 'nome' in c.lower()), 'Nome')
        
        # Detectar coluna de CPF
        col_cpf = next((c for c in colunas_tabela if 'cpf' in c.lower()), None)
        
        try:
            if col_cpf:
                query = f"SELECT [{col_id}], [{col_nome}], [{col_cpf}] FROM [{tabela_encontrada}] ORDER BY [{col_nome}]"
            else:
                query = f"SELECT [{col_id}], [{col_nome}] FROM [{tabela_encontrada}] ORDER BY [{col_nome}]"
            
            self.cursor.execute(query)
            pacientes = []
            
            for row in self.cursor.fetchall():
                paciente = {
                    'id': row[0],
                    'nome': row[1],
                    'cpf': row[2] if col_cpf and len(row) > 2 else 'N/A'
                }
                pacientes.append(paciente)
            
            return pacientes
            
        except Exception as e:
            print(f"✗ Erro ao listar pacientes: {e}")
            print(f"  Tabela usada: {tabela_encontrada}")
            print(f"  Colunas detectadas: {colunas_tabela}")
            return []
    
    def buscar_paciente_por_id(self, paciente_id):
        """
        Busca dados completos de um paciente por ID
        Retorna estrutura formatada para o gerador de PDF
        """
        # ESTE MÉTODO PRECISA SER CUSTOMIZADO
        # após explorar a estrutura real do banco
        
        print(f"\n⚠ ATENÇÃO: Método buscar_paciente_por_id precisa ser customizado!")
        print(f"  Execute explorar_banco.py para ver a estrutura das tabelas")
        print(f"  Depois ajuste este método conforme necessário\n")
        
        # Retornar estrutura de exemplo por enquanto
        return {
            'paciente': {
                'nome': 'EXEMPLO - CONFIGURE O BANCO',
                'cpf': '000.000.000-00',
                'sexo': 'N/A',
                'idade': 'N/A',
                'data_exame': datetime.now().strftime('%d.%m.%Y'),
                'solicitante': 'Dr. Exemplo',
                'examinador': 'Fga. Exemplo / CRFa 0-0000',
                'audiometro': 'AC40',
                'imitanciometro': 'AZ 26',
            },
            'audiometria_tonal_od': {
                250: 20, 500: 25, 750: 25, 1000: 30,
                1500: 35, 2000: 40, 3000: 45, 4000: 50,
                6000: 55, 8000: 60
            },
            'audiometria_tonal_oe': {
                250: 20, 500: 25, 750: 25, 1000: 30,
                1500: 35, 2000: 40, 3000: 45, 4000: 50,
                6000: 55, 8000: 60
            },
            'audiometria_vocal': {
                'ldf_od': '******', 'ldf_oe': '******', 'ldf_ff': '******',
                'lrf_od': '5 dB', 'lrf_oe': '5 dB', 'lrf_ff': '******',
                'ucl_od': '******', 'ucl_oe': '******', 'ucl_ff': '******',
                'iprf_od': '45 dB NA', 'iprf_oe': '45 dB NA', 'iprf_ff': '******',
                'mono_od': '100%', 'mono_oe': '100%', 'mono_ff': '******',
                'diss_od': '******', 'diss_oe': '******', 'diss_ff': '******',
            },
            'imitancia': {
                'pressao_od': '0 da Pa', 'pressao_oe': '0 da Pa',
                'volume_v_od': '0,00 ml', 'volume_v_oe': '0,00 ml',
                'volume_c_od': '0,40 ml', 'volume_c_oe': '0,50 ml',
                'gradiente_od': '0,00', 'gradiente_oe': '0,00',
            },
            'reflexos': {
                'ad_la_0.5': '10', 'ad_contra_0.5': '90', 'ad_ipsi_0.5': '90', 'ad_td_0.5': '80',
                'ae_la_0.5': '5', 'ae_contra_0.5': '95', 'ae_ipsi_0.5': '95', 'ae_td_0.5': '90',
                'ad_la_1k': '5', 'ad_contra_1k': '90', 'ad_ipsi_1k': '90', 'ad_td_1k': '85',
                'ae_la_1k': '0', 'ae_contra_1k': '95', 'ae_ipsi_1k': '95', 'ae_td_1k': '95',
                'ad_la_2k': '0', 'ad_contra_2k': '95', 'ad_ipsi_2k': '90', 'ad_td_2k': '95',
                'ae_la_2k': '5', 'ae_contra_2k': '90', 'ae_ipsi_2k': '95', 'ae_td_2k': '85',
                'ad_la_4k': '0', 'ad_contra_4k': '90', 'ad_ipsi_4k': '90', 'ad_td_4k': '90',
                'ae_la_4k': '0', 'ae_contra_4k': '95', 'ae_ipsi_4k': '90', 'ae_td_4k': '95',
                'ad_la_WN': '*****', 'ad_contra_WN': '*****', 'ad_ipsi_WN': '*****', 'ad_td_WN': '*****',
                'ae_la_WN': '*****', 'ae_contra_WN': '*****', 'ae_ipsi_WN': '*****', 'ae_td_WN': '*****',
            }
        }
    
    def buscar_paciente_por_cpf(self, cpf):
        """Busca paciente por CPF"""
        # Implementar após conhecer estrutura
        pacientes = self.listar_pacientes()
        
        cpf_limpo = cpf.replace('.', '').replace('-', '').replace(' ', '')
        
        for p in pacientes:
            cpf_p = str(p.get('cpf', '')).replace('.', '').replace('-', '').replace(' ', '')
            if cpf_limpo == cpf_p:
                return self.buscar_paciente_por_id(p['id'])
        
        return None
    
    def _calcular_idade(self, data_nascimento):
        """Calcula idade a partir da data de nascimento"""
        if not data_nascimento:
            return "N/A"
        
        try:
            if isinstance(data_nascimento, str):
                data_nascimento = datetime.strptime(data_nascimento, '%Y-%m-%d')
            
            hoje = datetime.now()
            anos = hoje.year - data_nascimento.year
            meses = hoje.month - data_nascimento.month
            
            if meses < 0:
                anos -= 1
                meses += 12
            
            return f"{anos} Anos {meses} Meses"
        except:
            return "N/A"

# Manter compatibilidade com código antigo
AudiometriaDatabase = AudiometriaDatabaseSQLServer

if __name__ == "__main__":
    # Teste de conexão
    config = {
        'server': 'localhost\\MSSQLSERVER03',
        'database': 'BancoIEAA',
        'trusted_connection': 'yes'
    }
    
    db = AudiometriaDatabaseSQLServer(config)
    
    if db.conectar():
        print("\n✅ Conexão testada com sucesso!")
        
        print("\n📊 Tabelas detectadas:")
        for tabela, colunas in db.estrutura_tabelas.items():
            print(f"  • {tabela} ({len(colunas)} colunas)")
        
        print("\n👥 Listando pacientes:")
        pacientes = db.listar_pacientes()
        print(f"  Total: {len(pacientes)} pacientes")
        
        for i, p in enumerate(pacientes[:5], 1):
            print(f"  {i}. {p['nome']} (ID: {p['id']}, CPF: {p['cpf']})")
        
        if len(pacientes) > 5:
            print(f"  ... e mais {len(pacientes) - 5} pacientes")
        
        db.desconectar()
    else:
        print("\n❌ Falha na conexão!")
