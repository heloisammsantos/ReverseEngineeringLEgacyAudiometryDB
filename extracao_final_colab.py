#!/usr/bin/env python3
"""
EXTRAÇÃO FINAL - BASEADA NA TABELA 'COLAB'
"""
import pyodbc
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, white, lightgrey
from reportlab.platypus import Table, TableStyle

# CONFIGURAÇÃO
CONFIG_DB = {
    'server': r'localhost\MSSQLSERVER03',
    'database': 'BancoIEAA'
}
PASTA_SAIDA = "PDFs_Finais_COLAB"

class ExtratorColab:
    def __init__(self, config):
        self.conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
        self.conn = None
        self.cursor = None
        
        # Metadados que vamos descobrir
        self.col_nome = None    # Ex: DS_NOMEC
        self.col_nasc = None    # Ex: DT_NASCIMENTO
        self.col_rg = None      # Ex: NR_RG
        self.mapa_audio = {}

    def conectar(self):
        try:
            self.conn = pyodbc.connect(self.conn_str)
            self.cursor = self.conn.cursor()
            print("✓ Conectado ao BancoIEAA.")
            return True
        except Exception as e:
            print(f"✗ Erro Conexão: {e}")
            return False

    def analisar_tabela_colab(self):
        """Descobre os nomes das colunas na tabela COLAB"""
        print("\n🔍 Analisando tabela COLAB...")
        try:
            self.cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'COLAB'")
            colunas = [r[0].upper() for r in self.cursor.fetchall()]
            
            # Tenta identificar coluna de Nome
            possiveis_nomes = ['DS_NOMEC', 'DS_NOME', 'NM_COLAB', 'NOME']
            self.col_nome = next((c for c in possiveis_nomes if c in colunas), None)
            
            # Tenta identificar coluna de Nascimento
            possiveis_nasc = ['DT_NASCIMENTO', 'DT_NASC', 'DATA_NASC']
            self.col_nasc = next((c for c in possiveis_nasc if c in colunas), None)

            # Tenta identificar RG
            possiveis_rg = ['NR_RG', 'RG', 'DS_RG']
            self.col_rg = next((c for c in possiveis_rg if c in colunas), None)

            if self.col_nome:
                print(f"   -> Coluna de Nome: {self.col_nome}")
                print(f"   -> Coluna de Nascimento: {self.col_nasc}")
                return True
            else:
                print("✗ Não encontrei a coluna de NOME na tabela COLAB.")
                print(f"   Colunas disponíveis: {colunas}")
                return False
        except Exception as e:
            print(f"Erro ao analisar COLAB: {e}")
            return False

    def mapear_audau(self):
        """Mapeia as colunas de frequencia na AUDAU"""
        print("\n🔍 Mapeando AUDAU...")
        try:
            self.cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'AUDAU'")
            cols = [r[0].upper() for r in self.cursor.fetchall()]
            
            # Padrão identificado: OD = NR_A / OE = NR_A1
            mapa = {'VA_OD':{}, 'VA_OE':{}, 'VO_OD':{}, 'VO_OE':{}, 'VOCAL':{'od':{}, 'oe':{}}}
            freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]

            # Aérea
            # Tenta achar o prefixo da esquerda. Se tem NR_A1250 ou NR_A1..., usa NR_A1. Senão NR_B.
            pref_oe_va = 'NR_A1' if any('NR_A1' in c for c in cols) else 'NR_B'
            
            for f in freqs:
                # OD
                if f"NR_A{f}" in cols: mapa['VA_OD'][f] = f"NR_A{f}"
                if f"NR_O{f}" in cols: mapa['VO_OD'][f] = f"NR_O{f}"
                # OE
                if f"{pref_oe_va}{f}" in cols: mapa['VA_OE'][f] = f"{pref_oe_va}{f}"
                # Óssea OE (Geralmente NR_O1... ou NR_P...)
                if f"NR_O1{f}" in cols: mapa['VO_OE'][f] = f"NR_O1{f}"
                elif f"NR_P{f}" in cols: mapa['VO_OE'][f] = f"NR_P{f}"

            # Vocal (Busca simples por LRF/SRT)
            # Adaptar conforme o que acharmos.
            for c in cols:
                if 'SRT' in c or 'LRF' in c:
                    if '1' in c or 'OE' in c: mapa['VOCAL']['oe']['lrf'] = c
                    else: mapa['VOCAL']['od']['lrf'] = c

            self.mapa_audio = mapa
            return True
        except Exception as e:
            print(f"Erro AUDAU: {e}")
            return False

    def executar(self):
        if not self.conectar(): return
        if not self.analisar_tabela_colab(): return
        if not self.mapear_audau(): return
        
        # Query Principal
        cols_select = [f"c.{self.col_nome}"]
        if self.col_nasc: cols_select.append(f"c.{self.col_nasc}")
        else: cols_select.append("NULL")
        
        if self.col_rg: cols_select.append(f"c.{self.col_rg}")
        else: cols_select.append("''")

        sql = f"""
            SELECT DISTINCT 
                c.CD_COLAB, 
                {', '.join(cols_select)},
                a.CD_AUDIO,
                a.DT_UCALI
            FROM COLAB c
            INNER JOIN AUDAU a ON c.CD_COLAB = a.CD_COLAB
            ORDER BY c.{self.col_nome}
        """
        
        print("\n🚀 Buscando exames...")
        try:
            self.cursor.execute(sql)
            pacientes = self.cursor.fetchall()
            print(f"   Encontrados {len(pacientes)} registros. Gerando PDFs...")
            
            if not os.path.exists(PASTA_SAIDA): os.makedirs(PASTA_SAIDA)

            count = 0
            for p in pacientes:
                try:
                    p_id, p_nome, p_nasc, p_rg, audio_id, data_exame = p
                    
                    # Extrai dados do exame
                    dados_exame = self.extrair_dados_audio(audio_id)
                    
                    if dados_exame:
                        # Gera PDF
                        arquivo = f"{PASTA_SAIDA}/{p_nome.strip().replace(' ','_')}_{audio_id}.pdf"
                        
                        # Estrutura para o gerador
                        dados_pdf = {
                            'paciente': {
                                'nome': p_nome,
                                'data_exame': data_exame.strftime('%d/%m/%Y') if data_exame else '',
                                'idade': self._calc_idade(p_nasc),
                                'rg': p_rg or ''
                            },
                            'audiometria_tonal_od': {'va': dados_exame['VA_OD'], 'vo': dados_exame['VO_OD']},
                            'audiometria_tonal_oe': {'va': dados_exame['VA_OE'], 'vo': dados_exame['VO_OE']},
                            'audiometria_vocal': dados_exame['VOCAL'],
                            'imitanciometria': {'od': {'tipo':'', 'vol':''}, 'oe': {'tipo':'', 'vol':''}},
                            'reflexos': {'od':{}, 'oe':{}}
                        }
                        
                        self.gerar_pdf(dados_pdf, arquivo)
                        count += 1
                        print(f"   [OK] {p_nome}", end='\r')
                except Exception as e:
                    print(f"   [ERRO] {p_nome}: {e}")

            print(f"\n\n✅ Concluído! {count} PDFs gerados na pasta '{PASTA_SAIDA}'.")
            
        except Exception as e:
            print(f"Erro na execução: {e}")

    def extrair_dados_audio(self, audio_id):
        # Monta query dinâmica
        cols = []
        keys = []
        
        for tipo in ['VA_OD', 'VA_OE', 'VO_OD', 'VO_OE']:
            for freq, col in self.mapa_audio[tipo].items():
                cols.append(col)
                keys.append((tipo, freq))
        
        # Vocal
        for lado in ['od', 'oe']:
            for k, col in self.mapa_audio['VOCAL'][lado].items():
                cols.append(col)
                keys.append(('VOCAL', lado, k))

        if not cols: return None
        
        sql = f"SELECT {', '.join(cols)} FROM AUDAU WHERE CD_AUDIO = ?"
        self.cursor.execute(sql, audio_id)
        row = self.cursor.fetchone()
        
        if not row: return None
        
        res = {'VA_OD':{}, 'VA_OE':{}, 'VO_OD':{}, 'VO_OE':{}, 'VOCAL':{'od':{}, 'oe':{}}}
        for i, val in enumerate(row):
            if val is not None:
                meta = keys[i]
                if meta[0] == 'VOCAL': res['VOCAL'][meta[1]][meta[2]] = val
                else: res[meta[0]][meta[1]] = val
        return res

    def _calc_idade(self, nasc):
        if not nasc: return ""
        try:
            hj = datetime.now()
            return f"{hj.year - nasc.year} anos"
        except: return ""

    def gerar_pdf(self, dados, path):
        c = canvas.Canvas(path, pagesize=A4)
        
        # Cabeçalho
        c.setFillColor(HexColor('#2C3E50'))
        c.rect(0, 270*mm, 210*mm, 27*mm, fill=True, stroke=False)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(15*mm, 285*mm, "LAUDO DE AUDIOMETRIA")
        c.setFont("Helvetica", 10)
        c.drawString(15*mm, 278*mm, f"PACIENTE: {dados['paciente']['nome']}")
        c.drawString(15*mm, 273*mm, f"DATA: {dados['paciente']['data_exame']} | IDADE: {dados['paciente']['idade']}")

        # Gráficos
        y_g = 190*mm
        self.desenhar_grafico(c, 15*mm, y_g, "OD (Direita)", dados['audiometria_tonal_od'], HexColor('#FF0000'), 'O')
        self.desenhar_grafico(c, 110*mm, y_g, "OE (Esquerda)", dados['audiometria_tonal_oe'], HexColor('#0000FF'), 'X')
        
        # Tabela Vocal (Simplificada)
        y_v = 150*mm
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(15*mm, y_v, "LOGOAUDIOMETRIA")
        # (Aqui você pode adicionar a tabela completa se quiser, por ora mostraremos os dados extraídos)
        c.setFont("Helvetica", 10)
        lrf_od = dados['audiometria_vocal']['od'].get('lrf', '-')
        lrf_oe = dados['audiometria_vocal']['oe'].get('lrf', '-')
        c.drawString(15*mm, y_v-10*mm, f"LRF OD: {lrf_od} dB")
        c.drawString(15*mm, y_v-15*mm, f"LRF OE: {lrf_oe} dB")

        c.save()

    def desenhar_grafico(self, c, x, y, titulo, dados, cor, simbolo):
        c.setStrokeColor(black)
        c.rect(x, y, 80*mm, 60*mm)
        c.setFillColor(black)
        c.drawString(x+30*mm, y+62*mm, titulo)
        
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
        step_x = 80*mm / len(freqs)
        step_y = 60*mm / 13
        
        # Grid
        c.setLineWidth(0.2)
        for i in range(len(freqs)):
            px = x + i*step_x + step_x/2
            c.line(px, y, px, y+60*mm)
            c.drawCentredString(px, y-4*mm, str(freqs[i]))
        
        for i in range(14):
            py = y + i*step_y
            c.line(x, py, x+80*mm, py)
        
        # Plotagem
        c.setFillColor(cor)
        pts = []
        for i, f in enumerate(freqs):
            if f in dados['va']:
                val = dados['va'][f]
                try:
                    v = int(val)
                    if -10 <= v <= 12: