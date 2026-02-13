#!/usr/bin/env python3
"""
GERADOR V12 - EXTRAÇÃO CORRIGIDA (PADRÃO NR_A1...)
Resolve o problema da Orelha Esquerda vazia e integra Imitanciometria.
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
PASTA_SAIDA = "PDFs_V12_Sucesso"

class ExtratorV12:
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
        
        # 1. Identificar colunas da COLAB
        col_nome, col_nasc = self.analisar_colab()
        if not col_nome: return

        print("\n🚀 Gerando PDFs com dados da Esquerda (OE) corrigidos...")
        if not os.path.exists(PASTA_SAIDA): os.makedirs(PASTA_SAIDA)

        # 2. Query Principal
        # Traz os 100 exames mais recentes (remova TOP 100 para pegar todos)
        sql = f"""
            SELECT TOP 100
                C.CD_COLAB, C.{col_nome}, C.{col_nasc},
                A.CD_AUDIO, A.DT_UCALI
            FROM COLAB C
            INNER JOIN AUDAU A ON C.CD_COLAB = A.CD_COLAB
            ORDER BY A.CD_AUDIO DESC
        """
        
        try:
            self.cursor.execute(sql)
            exames = self.cursor.fetchall()
            print(f"   Processando {len(exames)} exames...")

            for i, row in enumerate(exames):
                try:
                    p_id, p_nome, p_nasc, id_audio, dt_exame = row
                    p_nome_str = str(p_nome).strip()
                    print(f"   [{i+1}] {p_nome_str}...", end='\r')

                    dados = {
                        'paciente': {
                            'nome': p_nome_str,
                            'data': dt_exame.strftime('%d/%m/%Y') if dt_exame else datetime.now().strftime('%d/%m/%Y'),
                            'idade': self._calc_idade(p_nasc),
                        },
                        'tonal': self.extrair_tonal_correto(id_audio),
                        'imitancia': self.extrair_imitancia(id_audio),
                        # Vocal desativado temporariamente pois não está na AUDAU
                        'vocal': {'od': {'lrf':'-', 'iprf':'-'}, 'oe': {'lrf':'-', 'iprf':'-'}} 
                    }

                    nome_arq = f"{PASTA_SAIDA}/{p_nome_str.replace(' ','_')}_{id_audio}.pdf"
                    self.gerar_pdf(dados, nome_arq)

                except Exception as e:
                    print(f"\n   [ERRO] {p_nome}: {e}")

            print(f"\n\n✅ SUCESSO! Verifique a pasta '{PASTA_SAIDA}'")

        except Exception as e:
            print(f"Erro SQL: {e}")

    def analisar_colab(self):
        try:
            self.cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'COLAB'")
            cols = [c[0].upper() for c in self.cursor.fetchall()]
            nome = next((c for c in ['DS_NOMEC', 'DS_NOME', 'NOME', 'NM_COLAB'] if c in cols), None)
            nasc = next((c for c in ['DT_NASCIMENTO', 'DT_NASC', 'DATA_NASC'] if c in cols), None)
            return nome, nasc
        except: return None, None

    def extrair_tonal_correto(self, id_audio):
        """
        Extrai Tonal usando a lógica descoberta:
        OE = 'NR_A' + '1' + Frequencia (ex: NR_A1250)
        """
        self.cursor.execute(f"SELECT * FROM AUDAU WHERE CD_AUDIO = ?", id_audio)
        row = self.cursor.fetchone()
        if not row: return {'od':{'va':{}, 'vo':{}}, 'oe':{'va':{}, 'vo':{}}}
        
        cols = [c[0].upper() for c in self.cursor.description]
        vals = dict(zip(cols, row))
        
        res = {'od': {'va':{}, 'vo':{}}, 'oe': {'va':{}, 'vo':{}}}
        
        # Frequências padrão
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]

        for f in freqs:
            # --- OD (Direita) ---
            # Padrão simples: NR_A + Freq
            col_od = f"NR_A{f}"
            res['od']['va'][f] = self._limpar(vals.get(col_od))
            
            # --- OE (Esquerda) ---
            # Padrão descoberto: NR_A + 1 + Freq
            col_oe = f"NR_A1{f}"
            res['oe']['va'][f] = self._limpar(vals.get(col_oe))

            # --- Óssea --- (Tentativa baseada nos nomes disponíveis)
            col_vo_od = f"NR_O{f}"
            res['od']['vo'][f] = self._limpar(vals.get(col_vo_od))
            
            # Óssea Esquerda (Geralmente NR_O1... se seguir a lógica da aérea)
            col_vo_oe = f"NR_O1{f}"
            res['oe']['vo'][f] = self._limpar(vals.get(col_vo_oe))

        return res

    def extrair_imitancia(self, id_audio):
        """Busca Timpanometria na tabela AUIMI"""
        imit = {'od': {'vol': '-', 'tipo': '-'}, 'oe': {'vol': '-', 'tipo': '-'}}
        try:
            # Seleciona Lado, Volume (NR_LEITU) e Pressão (NR_PRESS)
            self.cursor.execute("SELECT FL_ORELH, NR_LEITU, NR_PRESS FROM AUIMI WHERE CD_AUDIO = ?", id_audio)
            rows = self.cursor.fetchall()
            
            for r in rows:
                lado = 'od' if r[0] == 'D' else 'oe'
                
                # Volume
                vol = self._limpar(r[1])
                imit[lado]['vol'] = f"{vol} ml" if vol else '-'
                
                # Tipo (Deduzido da Pressão se não houver coluna de texto)
                press = self._limpar(r[2])
                if press is not None:
                    try:
                        p = float(press)
                        if -100 <= p <= 50: imit[lado]['tipo'] = 'A'
                        elif p < -100: imit[lado]['tipo'] = 'C'
                        elif p > 50: imit[lado]['tipo'] = 'Ad'
                        else: imit[lado]['tipo'] = 'As'
                    except: 
                        imit[lado]['tipo'] = str(press)
                
        except: pass
        return imit

    def _limpar(self, val):
        if val is None: return None
        s = str(val).strip()
        if s in ['', '***', '******', 'None']: return None
        try: return int(float(s))
        except: return s

    def _calc_idade(self, nasc):
        if not nasc: return ""
        try: return f"{datetime.now().year - nasc.year}"
        except: return ""

    # --- GERADOR PDF ---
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

        # Gráficos
        y_g = 180*mm
        self.draw_graph(c, 15*mm, y_g, "Orelha Direita (OD)", d['tonal']['od'], HexColor('#FF0000'), 'O')
        self.draw_graph(c, 110*mm, y_g, "Orelha Esquerda (OE)", d['tonal']['oe'], HexColor('#0000FF'), 'X')
        
        # Tabela Imitância (Prioridade sobre Vocal que está vazia)
        y_i = 135*mm
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(15*mm, y_i, "IMITANCIOMETRIA")
        
        data_imi = [
            ['Parâmetro', 'OD', 'OE'],
            ['Volume', str(d['imitancia']['od']['vol']), str(d['imitancia']['oe']['vol'])],
            ['Tipo Curva', str(d['imitancia']['od']['tipo']), str(d['imitancia']['oe']['tipo'])]
        ]
        self.draw_table(c, data_imi, 15*mm, y_i - 25*mm)

        c.save()

    def draw_graph(self, c, x, y, titulo, dados, cor, simb):
        c.setStrokeColor(black)
        c.rect(x, y, 80*mm, 60*mm)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(x+40*mm, y+62*mm, titulo)
        
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
        step_x = 80*mm / len(freqs); step_y = 60*mm / 13
        
        c.setLineWidth(0.2); c.setFont("Helvetica", 8)
        for i, f in enumerate(freqs):
            px = x + i*step_x + step_x/2
            c.line(px, y, px, y+60*mm)
            c.drawCentredString(px, y-4*mm, str(f))
        for i in range(14):
            val = -10 + i*10
            py = y + 60*mm - i*step_y
            c.line(x, py, x+80*mm, py)
            c.drawRightString(x-2, py-2, str(val))
            
        c.setFillColor(cor); c.setStrokeColor(cor); pts = []
        for i, f in enumerate(freqs):
            val = dados['va'].get(f)
            if val is not None:
                py = y + 60*mm - ((val+10)/10 * step_y)
                px = x + i*step_x + step_x/2
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(px, py-3, simb)
                pts.append((px, py))
        if len(pts) > 1:
            c.setLineWidth(1.5); p = c.beginPath(); p.moveTo(pts[0][0], pts[0][1])
            for pt in pts[1:]: p.lineTo(pt[0], pt[1])
            c.drawPath(p)

    def draw_table(self, c, data, x, y):
        tbl = Table(data, colWidths=[60*mm, 40*mm, 40*mm])
        tbl.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), lightgrey), ('GRID', (0,0), (-1,-1), 0.5, black), ('ALIGN', (1,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
        tbl.wrapOn(c, x, y); tbl.drawOn(c, x, y)

if __name__ == "__main__":
    app = ExtratorV12(CONFIG_DB)
    app.executar()