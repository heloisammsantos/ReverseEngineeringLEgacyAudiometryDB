#!/usr/bin/env python3
"""
GERADOR COMPLETO V9 - Extração de OD, OE, Vocal e Imitância
Focado em preencher os dados faltantes dos pacientes.
"""
import pyodbc
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, white, lightgrey
from reportlab.platypus import Table, TableStyle

# --- CONFIGURAÇÃO ---
CONFIG_DB = {
    'server': r'localhost\MSSQLSERVER03',
    'database': 'BancoIEAA'
}
PASTA_SAIDA = "PDFs_Completos_V9"

class ExtratorV9:
    def __init__(self, config):
        self.conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
        self.conn = None
        self.cursor = None

    def conectar(self):
        try:
            self.conn = pyodbc.connect(self.conn_str)
            self.cursor = self.conn.cursor()
            print("✓ Conectado ao SQL Server.")
            return True
        except Exception as e:
            print(f"❌ Erro de Conexão: {e}")
            return False

    def executar(self):
        if not self.conectar(): return
        
        # 1. Descobrir colunas da tabela de pacientes (COLAB)
        col_nome, col_nasc = self.descobrir_colunas_colab()
        if not col_nome: return

        print("\n🚀 Iniciando extração completa...")
        if not os.path.exists(PASTA_SAIDA): os.makedirs(PASTA_SAIDA)

        # 2. Buscar todos os exames
        # Traz ID, Nome, Nasc, ID_Audio, Data_Exame
        sql = f"""
            SELECT DISTINCT 
                C.CD_COLAB, C.{col_nome}, C.{col_nasc},
                A.CD_AUDIO, A.DT_UCALI
            FROM COLAB C
            INNER JOIN AUDAU A ON C.CD_COLAB = A.CD_COLAB
            ORDER BY C.{col_nome}
        """
        
        try:
            self.cursor.execute(sql)
            exames = self.cursor.fetchall()
            print(f"   Total de exames encontrados: {len(exames)}")

            for i, row in enumerate(exames):
                try:
                    p_id, p_nome, p_nasc, id_audio, dt_exame = row
                    print(f"   [{i+1}/{len(exames)}] Processando: {p_nome}...", end='\r')

                    # 3. EXTRAIR DADOS DETALHADOS
                    dados_pdf = {
                        'paciente': {
                            'nome': p_nome,
                            'data': dt_exame.strftime('%d/%m/%Y') if dt_exame else datetime.now().strftime('%d/%m/%Y'),
                            'idade': self._calc_idade(p_nasc),
                            'rg': ''
                        },
                        'tonal': self.extrair_tonal(id_audio),
                        'vocal': self.extrair_vocal(id_audio),
                        'imitancia': self.extrair_imitancia(id_audio)
                    }

                    # 4. GERAR PDF
                    nome_arq = f"{PASTA_SAIDA}/{str(p_nome).strip().replace(' ','_')}_{id_audio}.pdf"
                    self.gerar_pdf(dados_pdf, nome_arq)

                except Exception as e:
                    print(f"\n   [ERRO] {p_nome}: {e}")

            print(f"\n\n✅ Sucesso! Arquivos salvos em '{PASTA_SAIDA}'")
        
        except Exception as e:
            print(f"Erro fatal: {e}")

    def descobrir_colunas_colab(self):
        # Tenta achar DS_NOMEC ou similar
        self.cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'COLAB'")
        cols = [c[0].upper() for c in self.cursor.fetchall()]
        
        nome = next((c for c in ['DS_NOMEC', 'DS_NOME', 'NOME', 'NM_PACIENTE'] if c in cols), None)
        nasc = next((c for c in ['DT_NASCIMENTO', 'DT_NASC', 'DATA_NASC'] if c in cols), None)
        
        if not nome:
            print("❌ Não achei coluna de nome na tabela COLAB.")
            return None, None
        return nome, nasc

    def extrair_tonal(self, id_audio):
        """Busca Tonal na AUDAU usando padrão NR_A (OD) e NR_A1 (OE)"""
        # Estratégia: Buscar TODAS as colunas e filtrar no Python
        self.cursor.execute(f"SELECT * FROM AUDAU WHERE CD_AUDIO = ?", id_audio)
        row = self.cursor.fetchone()
        if not row: return {'od':{}, 'oe':{}}
        
        cols = [c[0].upper() for c in self.cursor.description]
        vals = dict(zip(cols, row))
        
        res = {'od': {'va':{}, 'vo':{}}, 'oe': {'va':{}, 'vo':{}}}
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]

        for f in freqs:
            # OD (Aérea = NR_A..., Óssea = NR_O...)
            res['od']['va'][f] = vals.get(f"NR_A{f}")
            res['od']['vo'][f] = vals.get(f"NR_O{f}")

            # OE (Aérea = NR_A1... ou NR_B..., Óssea = NR_O1... ou NR_P...)
            # Tenta NR_A1xxx primeiro (padrão mais provável detectado)
            res['oe']['va'][f] = vals.get(f"NR_A1{f}") or vals.get(f"NR_B{f}")
            res['oe']['vo'][f] = vals.get(f"NR_O1{f}") or vals.get(f"NR_P{f}")

        return res

    def extrair_vocal(self, id_audio):
        """Tenta encontrar SRT/LRF/IPRF na AUDAU"""
        self.cursor.execute(f"SELECT * FROM AUDAU WHERE CD_AUDIO = ?", id_audio)
        row = self.cursor.fetchone()
        if not row: return {'od':{}, 'oe':{}}

        cols = [c[0].upper() for c in self.cursor.description]
        vals = dict(zip(cols, row))
        
        vocal = {'od': {}, 'oe': {}}
        
        # Tenta mapear colunas comuns de vocal
        # Padrões: NR_SRT / NR_SRT1 ou NR_LRF / NR_LRF1
        vocal['od']['lrf'] = vals.get('NR_SRT') or vals.get('NR_LRF') or vals.get('NR_A_SRT')
        vocal['oe']['lrf'] = vals.get('NR_SRT1') or vals.get('NR_LRF1') or vals.get('NR_B_SRT')
        
        vocal['od']['iprf'] = vals.get('NR_IPRF') or vals.get('NR_IRF') or vals.get('NR_DISC')
        vocal['oe']['iprf'] = vals.get('NR_IPRF1') or vals.get('NR_IRF1') or vals.get('NR_DISC1')

        return vocal

    def extrair_imitancia(self, id_audio):
        """Busca na tabela AUIMI"""
        imit = {'od': {'vol': '-', 'tipo': '-'}, 'oe': {'vol': '-', 'tipo': '-'}}
        
        try:
            # Assume colunas: FL_ORELH (D/E), NR_PRESS, NR_LEITU (Volume), DS_TIMPA (Tipo)
            # Ajuste conforme as colunas reais da AUIMI
            self.cursor.execute("SELECT FL_ORELH, NR_LEITU, NR_PRESS FROM AUIMI WHERE CD_AUDIO = ?", id_audio)
            rows = self.cursor.fetchall()
            
            for r in rows:
                lado = 'od' if r[0] == 'D' else 'oe'
                imit[lado]['vol'] = str(r[1]) if r[1] is not None else '-'
                # Tipo (Curva A, B, C) geralmente é deduzido ou está em outra coluna. 
                # Vou colocar um placeholder ou Pressão se não tiver Tipo explicito.
                imit[lado]['tipo'] = f"Pressão: {r[2]}" if r[2] else '-'
                
        except:
            pass # Se a tabela não existir ou der erro, retorna vazio
            
        return imit

    def _calc_idade(self, nasc):
        if not nasc: return ""
        try:
            hj = datetime.now()
            return f"{hj.year - nasc.year}"
        except: return ""

    # --- GERADOR DE PDF ---
    def gerar_pdf(self, d, path):
        c = canvas.Canvas(path, pagesize=A4)
        
        # Cabeçalho
        c.setFillColor(HexColor('#2C3E50'))
        c.rect(0, 265*mm, 210*mm, 32*mm, fill=True, stroke=False)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(15*mm, 285*mm, "LAUDO AUDIOLÓGICO")
        c.setFont("Helvetica", 11)
        c.drawString(15*mm, 275*mm, f"PACIENTE: {d['paciente']['nome']}")
        c.drawString(15*mm, 270*mm, f"DATA: {d['paciente']['data']}  |  IDADE: {d['paciente']['idade']} anos")

        # Layout dos Gráficos (Lado a Lado)
        y_g = 180*mm
        self.draw_audiograma(c, 15*mm, y_g, "Orelha Direita (OD)", d['tonal']['od'], HexColor('#FF0000'), 'O')
        self.draw_audiograma(c, 110*mm, y_g, "Orelha Esquerda (OE)", d['tonal']['oe'], HexColor('#0000FF'), 'X')

        # Tabelas (Vocal e Imitância)
        y_t = 130*mm
        c.setFillColor(black)
        
        # Vocal
        c.setFont("Helvetica-Bold", 12)
        c.drawString(15*mm, y_t, "AUDIOMETRIA VOCAL")
        
        data_vocal = [
            ['Exame', 'OD', 'OE'],
            ['LRF / SRT', str(d['vocal']['od'].get('lrf') or '-'), str(d['vocal']['oe'].get('lrf') or '-')],
            ['IPRF / IRF', str(d['vocal']['od'].get('iprf') or '-'), str(d['vocal']['oe'].get('iprf') or '-')]
        ]
        tbl_v = Table(data_vocal, colWidths=[60*mm, 40*mm, 40*mm])
        tbl_v.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), lightgrey),
            ('GRID', (0,0), (-1,-1), 0.5, black),
            ('ALIGN', (1,0), (-1,-1), 'CENTER')
        ]))
        tbl_v.wrapOn(c, 15*mm, y_t-30*mm)
        tbl_v.drawOn(c, 15*mm, y_t-30*mm)

        # Imitância
        y_i = y_t - 50*mm
        c.drawString(15*mm, y_i, "IMITANCIOMETRIA")
        
        data_imi = [
            ['Parâmetro', 'OD', 'OE'],
            ['Volume (ml)', d['imitancia']['od']['vol'], d['imitancia']['oe']['vol']],
            ['Pressão/Tipo', d['imitancia']['od']['tipo'], d['imitancia']['oe']['tipo']]
        ]
        tbl_i = Table(data_imi, colWidths=[60*mm, 40*mm, 40*mm])
        tbl_i.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), lightgrey),
            ('GRID', (0,0), (-1,-1), 0.5, black),
            ('ALIGN', (1,0), (-1,-1), 'CENTER')
        ]))
        tbl_i.wrapOn(c, 15*mm, y_i-30*mm)
        tbl_i.drawOn(c, 15*mm, y_i-30*mm)

        c.save()

    def draw_audiograma(self, c, x, y, titulo, dados, cor, simb):
        # Caixa e Titulo
        c.setStrokeColor(black)
        c.rect(x, y, 80*mm, 60*mm)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(x+40*mm, y+62*mm, titulo)

        # Eixos
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
        step_x = 80*mm / len(freqs)
        step_y = 60*mm / 13 # Range -10 a 120
        
        c.setFont("Helvetica", 8)
        # Verticais
        for i, f in enumerate(freqs):
            px = x + i*step_x + step_x/2
            c.setLineWidth(0.2)
            c.line(px, y, px, y+60*mm)
            c.drawCentredString(px, y-4*mm, str(f))
        
        # Horizontais
        for i in range(14):
            val = -10 + i*10
            py = y + 60*mm - i*step_y
            c.line(x, py, x+80*mm, py)
            c.drawRightString(x-2, py-2, str(val))

        # Plotar Pontos
        c.setFillColor(cor)
        pts = []
        for i, f in enumerate(freqs):
            # Tenta pegar valor inteiro
            val = dados['va'].get(f)
            if val is not None:
                try:
                    v = int(val)
                    if -10 <= v <= 120:
                        py = y + 60*mm - ((v+10)/10 * step_y)
                        px = x + i*step_x + step_x/2
                        
                        c.setFont("Helvetica-Bold", 12)
                        c.drawCentredString(px, py-3, simb)
                        pts.append((px, py))
                except: pass
        
        # Linha
        if len(pts) > 1:
            c.setStrokeColor(cor)
            c.setLineWidth(1.5)
            p = c.beginPath()
            p.moveTo(pts[0][0], pts[0][1])
            for pt in pts[1:]: p.lineTo(pt[0], pt[1])
            c.drawPath(p)

if __name__ == "__main__":
    app = ExtratorV9(CONFIG_DB)
    app.executar()