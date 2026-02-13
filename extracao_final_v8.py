#!/usr/bin/env python3
"""
EXTRAÇÃO MASSIVA DE AUDIOMETRIAS - BANCOIEAA (V8 FINAL)
Corrige erro de tabela COLABORADORES -> COLAB e mapeia colunas automaticamente.
"""
import pyodbc
import os
import re
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, white, lightgrey
from reportlab.platypus import Table, TableStyle

# --- CONFIGURAÇÕES ---
CONFIG_DB = {
    'server': r'localhost\MSSQLSERVER03',
    'database': 'BancoIEAA'
}
PASTA_SAIDA = "PDFs_Finais_V8"

class ExtratorAudiometriaV8:
    def __init__(self, config):
        self.conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
        self.conn = None
        self.cursor = None
        
        # Metadados do Banco
        self.tb_paciente = 'COLAB'
        self.col_id_pac = 'CD_COLAB'
        self.col_nome_pac = None
        self.col_nasc_pac = None
        
        # Mapa de Colunas de Áudio (será preenchido automaticamente)
        self.mapa_audio = {
            'VA_OD': {}, 'VA_OE': {},
            'VO_OD': {}, 'VO_OE': {},
            'VOCAL': {'od': {'lrf': None, 'iprf': None}, 'oe': {'lrf': None, 'iprf': None}}
        }

    def conectar(self):
        try:
            self.conn = pyodbc.connect(self.conn_str)
            self.cursor = self.conn.cursor()
            print("✓ Conectado ao SQL Server.")
            return True
        except Exception as e:
            print(f"❌ Erro de Conexão: {e}")
            return False

    def descobrir_colunas_paciente(self):
        """Descobre o nome da coluna de NOME e NASCIMENTO na tabela COLAB"""
        print(f"\n🔍 Analisando tabela {self.tb_paciente}...")
        try:
            self.cursor.execute(f"SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{self.tb_paciente}'")
            cols = [c[0].upper() for c in self.cursor.fetchall()]
            
            # Tenta adivinhar o nome da coluna de Nome
            candidatos_nome = ['DS_NOMEC', 'DS_NOME', 'NM_COLAB', 'NOME', 'NOMEC', 'DS_COLABORADOR']
            self.col_nome_pac = next((c for c in candidatos_nome if c in cols), None)
            
            # Tenta adivinhar o nome da coluna de Nascimento
            candidatos_nasc = ['DT_NASCIMENTO', 'DT_NASC', 'DATA_NASC', 'NASCIMENTO']
            self.col_nasc_pac = next((c for c in candidatos_nasc if c in cols), None)
            
            if not self.col_nome_pac:
                raise Exception(f"Coluna de NOME não encontrada em {self.tb_paciente}. Colunas disponíveis: {cols}")
                
            print(f"   -> Nome: {self.col_nome_pac} | Nascimento: {self.col_nasc_pac}")
            return True
        except Exception as e:
            print(f"❌ Erro na tabela de pacientes: {e}")
            return False

    def mapear_tabela_audio(self):
        """Varre AUDAU para encontrar colunas de frequência OD/OE"""
        print("\n🔍 Mapeando colunas da tabela AUDAU...")
        try:
            self.cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'AUDAU'")
            cols = [c[0].upper() for c in self.cursor.fetchall()]
            
            # 1. Identificar prefixos de frequência (ex: NR_A250, NR_B250)
            freqs_teste = ['250', '500', '1000']
            prefixos = set()
            
            for c in cols:
                for f in freqs_teste:
                    if c.endswith(f) and c.startswith('NR_') and len(c) < 10:
                        prefixo = c.replace(f, '')
                        prefixos.add(prefixo)
            
            print(f"   Prefixos encontrados: {list(prefixos)}")
            
            # Heurística para decidir qual é OD e qual é OE
            # Geralmente NR_A é OD, NR_B ou NR_A1 é OE.
            pref_a_od = 'NR_A' if 'NR_A' in prefixos else sorted(list(prefixos))[0]
            
            # Tenta achar o OE (diferente do OD)
            pref_a_oe = next((p for p in prefixos if p != pref_a_od and 'O' not in p), None)
            # Se não achou, tenta ver se tem NR_A1 (comum em alguns bancos)
            if not pref_a_oe and 'NR_A1' in prefixos: pref_a_oe = 'NR_A1'
            if not pref_a_oe: pref_a_oe = 'NR_B' # Chute final

            # Prefixos Ósseos (Geralmente tem 'O' no nome, ex: NR_O)
            pref_o_od = next((p for p in prefixos if 'O' in p and p != pref_a_od), 'NR_O')
            pref_o_oe = next((p for p in prefixos if 'O' in p and p != pref_o_od), 'NR_P')

            print(f"   -> Definido: OD (Aérea)={pref_a_od}, OE (Aérea)={pref_a_oe}")

            # Mapeia frequências
            freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
            for f in freqs:
                if f"{pref_a_od}{f}" in cols: self.mapa_audio['VA_OD'][f] = f"{pref_a_od}{f}"
                if f"{pref_a_oe}{f}" in cols: self.mapa_audio['VA_OE'][f] = f"{pref_a_oe}{f}"
                if f"{pref_o_od}{f}" in cols: self.mapa_audio['VO_OD'][f] = f"{pref_o_od}{f}"
                if f"{pref_o_oe}{f}" in cols: self.mapa_audio['VO_OE'][f] = f"{pref_o_oe}{f}"

            # Mapeia Vocal (Procura LRF/SRT e IPRF/IRF)
            for c in cols:
                if 'SRT' in c or 'LRF' in c:
                    if '1' in c or 'OE' in c or 'ESQ' in c: self.mapa_audio['VOCAL']['oe']['lrf'] = c
                    else: self.mapa_audio['VOCAL']['od']['lrf'] = c
                if 'IRF' in c or 'IPRF' in c:
                    if 'MONO' in c or 'DISC' in c:
                        if '1' in c or 'OE' in c: self.mapa_audio['VOCAL']['oe']['iprf'] = c
                        else: self.mapa_audio['VOCAL']['od']['iprf'] = c
            
            return True
        except Exception as e:
            print(f"❌ Erro ao mapear áudio: {e}")
            return False

    def processar_pacientes(self):
        if not self.descobrir_colunas_paciente(): return
        if not self.mapear_tabela_audio(): return

        print("\n🚀 Buscando exames no banco...")
        
        # Query principal
        cols_select = f"P.{self.col_id_pac}, P.{self.col_nome_pac}"
        if self.col_nasc_pac: cols_select += f", P.{self.col_nasc_pac}"
        else: cols_select += ", NULL"
        
        sql = f"""
            SELECT DISTINCT 
                {cols_select},
                A.CD_AUDIO, A.DT_UCALI
            FROM {self.tb_paciente} P
            INNER JOIN AUDAU A ON P.{self.col_id_pac} = A.CD_COLAB
            ORDER BY P.{self.col_nome_pac}
        """
        
        try:
            self.cursor.execute(sql)
            pacientes = self.cursor.fetchall()
            print(f"   Encontrados {len(pacientes)} exames. Iniciando geração de PDFs...")
            
            if not os.path.exists(PASTA_SAIDA): os.makedirs(PASTA_SAIDA)
            
            sucessos = 0
            for row in pacientes:
                try:
                    p_id = row[0]
                    p_nome = row[1]
                    p_nasc = row[2]
                    id_audio = row[3]
                    dt_exame = row[4]
                    
                    print(f"   Processando: {p_nome}...", end='\r')
                    
                    dados = self.extrair_dados_completos(id_audio)
                    if dados:
                        # Prepara dados para PDF
                        dados_pdf = {
                            'paciente': {
                                'nome': p_nome,
                                'data_exame': dt_exame.strftime('%d/%m/%Y') if dt_exame else datetime.now().strftime('%d/%m/%Y'),
                                'idade': self._calcular_idade(p_nasc),
                                'rg': ''
                            },
                            'audiometria_tonal_od': {'va': dados['VA_OD'], 'vo': dados['VO_OD']},
                            'audiometria_tonal_oe': {'va': dados['VA_OE'], 'vo': dados['VO_OE']},
                            'audiometria_vocal': dados['VOCAL'],
                            'imitanciometria': {'od': {'tipo': 'A', 'vol': '1.0'}, 'oe': {'tipo': 'A', 'vol': '1.0'}}, # Placeholder se não achar
                            'reflexos': {'od': {}, 'oe': {}}
                        }
                        
                        # Gera PDF
                        nome_arquivo = f"{PASTA_SAIDA}/{str(p_nome).strip().replace(' ','_')}_{id_audio}.pdf"
                        self.gerar_pdf(dados_pdf, nome_arquivo)
                        sucessos += 1
                        
                except Exception as e:
                    print(f"\n   [ERRO] Paciente {p_nome}: {e}")
            
            print(f"\n\n✅ PROCESSO CONCLUÍDO! {sucessos} PDFs gerados em '{PASTA_SAIDA}'.")
            
        except Exception as e:
            print(f"❌ Erro fatal na busca: {e}")

    def extrair_dados_completos(self, id_audio):
        # Monta query dinâmica baseada no mapa
        cols = []
        keys = []
        
        # Tonal
        for tipo in ['VA_OD', 'VA_OE', 'VO_OD', 'VO_OE']:
            for freq, col in self.mapa_audio[tipo].items():
                cols.append(col)
                keys.append((tipo, freq))
        
        # Vocal
        for lado in ['od', 'oe']:
            for k, col in self.mapa_audio['VOCAL'][lado].items():
                if col:
                    cols.append(col)
                    keys.append(('VOCAL', lado, k))
        
        if not cols: return None
        
        sql = f"SELECT {', '.join(cols)} FROM AUDAU WHERE CD_AUDIO = ?"
        self.cursor.execute(sql, id_audio)
        row = self.cursor.fetchone()
        
        if not row: return None
        
        res = {'VA_OD':{}, 'VA_OE':{}, 'VO_OD':{}, 'VO_OE':{}, 'VOCAL':{'od':{}, 'oe':{}}}
        
        for i, val in enumerate(row):
            if val is not None and str(val).strip() not in ['', '***', '******']:
                meta = keys[i]
                if meta[0] == 'VOCAL':
                    res['VOCAL'][meta[1]][meta[2]] = val
                else:
                    try: res[meta[0]][meta[1]] = int(val)
                    except: pass
        return res

    def _calcular_idade(self, nasc):
        if not nasc: return ""
        try:
            hj = datetime.now()
            return f"{hj.year - nasc.year} anos"
        except: return ""

    # --- GERADOR DE PDF SIMPLIFICADO INTEGRADO ---
    def gerar_pdf(self, dados, output_path):
        c = canvas.Canvas(output_path, pagesize=A4)
        
        # Cabeçalho
        c.setFillColor(HexColor('#2C3E50'))
        c.rect(0, 260*mm, 210*mm, 37*mm, fill=True, stroke=False)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(15*mm, 280*mm, "RELATÓRIO DE AUDIOMETRIA")
        c.setFont("Helvetica", 11)
        c.drawString(15*mm, 272*mm, f"PACIENTE: {dados['paciente']['nome']}")
        c.drawString(15*mm, 265*mm, f"DATA: {dados['paciente']['data_exame']} | IDADE: {dados['paciente']['idade']}")

        # Gráficos
        y_graph = 180*mm
        self.desenhar_grafico(c, 15*mm, y_graph, "Orelha Direita (OD)", dados['audiometria_tonal_od'], HexColor('#FF0000'), 'O')
        self.desenhar_grafico(c, 110*mm, y_graph, "Orelha Esquerda (OE)", dados['audiometria_tonal_oe'], HexColor('#0000FF'), 'X')
        
        # Tabelas
        y_tbl = 140*mm
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(15*mm, y_tbl, "LOGOAUDIOMETRIA & IMITANCIOMETRIA")
        
        # Dados Textuais
        c.setFont("Helvetica", 10)
        y_txt = y_tbl - 10*mm
        vocal = dados['audiometria_vocal']
        c.drawString(15*mm, y_txt, f"LRF OD: {vocal['od'].get('lrf', '-')} dB")
        c.drawString(60*mm, y_txt, f"LRF OE: {vocal['oe'].get('lrf', '-')} dB")
        c.drawString(15*mm, y_txt-10*mm, f"IPRF OD: {vocal['od'].get('iprf', '-')} %")
        c.drawString(60*mm, y_txt-10*mm, f"IPRF OE: {vocal['oe'].get('iprf', '-')} %")
        
        c.save()

    def desenhar_grafico(self, c, x, y, titulo, dados, cor, simbolo):
        # Fundo e Borda
        c.setStrokeColor(black)
        c.rect(x, y, 80*mm, 60*mm)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(x + 40*mm, y + 62*mm, titulo)
        
        # Grid
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
        step_x = 80*mm / len(freqs)
        step_y = 60*mm / 13 # 13 linhas de -10 a 120
        
        c.setLineWidth(0.2)
        c.setFont("Helvetica", 8)
        
        # Linhas Verticais
        for i, f in enumerate(freqs):
            px = x + i*step_x + step_x/2
            c.line(px, y, px, y+60*mm)
            c.drawCentredString(px, y-4*mm, str(f))
            
        # Linhas Horizontais
        for i in range(14): # -10 a 120
            val_db = -10 + (i*10)
            py = y + 60*mm - (i*step_y)
            c.line(x, py, x+80*mm, py)
            c.drawRightString(x-2, py-2, str(val_db))

        # Pontos
        c.setFillColor(cor)
        c.setStrokeColor(cor)
        pts = []
        
        for i, f in enumerate(freqs):
            if f in dados['va']:
                val = dados['va'][f]
                if val is not None:
                    # Converte dB para Y
                    # Topo (y+60mm) = -10dB. Base (y) = 120dB.
                    # Formula: Y = Base + Height - ((dB + 10)/10 * StepY)
                    idx = (val + 10) / 10
                    py = y + 60*mm - (idx * step_y)
                    px = x + i*step_x + step_x/2
                    
                    c.setFont("Helvetica-Bold", 12)
                    c.drawCentredString(px, py-3, simbolo)
                    pts.append((px, py))
        
        # Conectar
        if len(pts) > 1:
            c.setLineWidth(1.5)
            p = c.beginPath()
            p.moveTo(pts[0][0], pts[0][1])
            for pt in pts[1:]: p.lineTo(pt[0], pt[1])
            c.drawPath(p)

if __name__ == "__main__":
    app = ExtratorAudiometriaV8(CONFIG_DB)
    if app.conectar():
        app.processar_pacientes()