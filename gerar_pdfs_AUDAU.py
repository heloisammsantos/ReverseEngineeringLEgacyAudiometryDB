#!/usr/bin/env python3
"""
GERADOR FINAL - USA AUDAU (dados reais)
AUDAU tem apenas OD, OE fica vazio
"""
import pyodbc
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, white, lightgrey
from reportlab.platypus import Table, TableStyle

CONFIG_DB = {
    'server': r'localhost\MSSQLSERVER03',
    'database': 'BancoIEAA'
}
PASTA_SAIDA = "PDFs_AUDAU_Final"

class GeradorAUDAU:
    def __init__(self, config):
        self.conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
        self.conn = None
        self.cursor = None

    def conectar(self):
        try:
            self.conn = pyodbc.connect(self.conn_str)
            self.cursor = self.conn.cursor()
            print("✓ Conectado")
            return True
        except Exception as e:
            print(f"✗ Erro: {e}")
            return False

    def executar(self):
        if not self.conectar(): 
            return
        
        print("\n🚀 Gerando PDFs de TODOS os pacientes...")
        if not os.path.exists(PASTA_SAIDA): 
            os.makedirs(PASTA_SAIDA)

        sql = """
            SELECT TOP 500
                C.CD_COLAB, 
                C.DS_NOMEC, 
                C.DT_NASCI,
                A.CD_AUDIO, 
                A.DT_UCALI
            FROM COLAB C
            INNER JOIN AUDAU A ON C.CD_COLAB = A.CD_COLAB
            WHERE C.DS_NOMEC IS NOT NULL
            ORDER BY A.DT_UCALI DESC
        """
        
        try:
            self.cursor.execute(sql)
            exames = self.cursor.fetchall()
            total = len(exames)
            
            print(f"✓ {total} exames encontrados\n")
            print("="*70)
            
            sucesso = 0
            falhas = 0
            
            for i, row in enumerate(exames, 1):
                try:
                    p_id, p_nome, p_nasc, id_audio, dt_exame = row
                    
                    nome_limpo = str(p_nome).strip()
                    print(f"[{i:3d}/{total}] {nome_limpo[:45]:45s}...", end=' ', flush=True)
                    
                    dados = {
                        'paciente': {
                            'nome': nome_limpo,
                            'data': dt_exame.strftime('%d/%m/%Y') if dt_exame else datetime.now().strftime('%d/%m/%Y'),
                            'idade': self._calcular_idade(p_nasc),
                        },
                        'tonal': self.extrair_tonal(id_audio),
                        'vocal': {'od': {'lrf': '-', 'iprf': '-'}, 'oe': {'lrf': '-', 'iprf': '-'}},
                        'imitancia': self.extrair_imitancia(id_audio)
                    }
                    
                    nome_arquivo = f"{PASTA_SAIDA}/{nome_limpo.replace(' ','_')}_{id_audio}.pdf"
                    self.gerar_pdf(dados, nome_arquivo)
                    
                    print("✅")
                    sucesso += 1
                    
                except Exception as e:
                    print(f"❌ {str(e)[:20]}")
                    falhas += 1
            
            print("="*70)
            print(f"\n✅ Sucesso: {sucesso}")
            print(f"❌ Falhas: {falhas}")
            print(f"📁 Pasta: {PASTA_SAIDA}\n")
            
        except Exception as e:
            print(f"\n✗ Erro SQL: {e}")

    def extrair_tonal(self, id_audio):
        """Extrai audiometria tonal de AUDAU"""
        
        self.cursor.execute("""
            SELECT 
                NR_A250, NR_A500, NR_A750, NR_A1000, 
                NR_A1500, NR_A2000, NR_A3000, NR_A4000, 
                NR_A6000, NR_A8000,
                NR_O500, NR_O1000, NR_O2000, NR_O3000, NR_O4000
            FROM AUDAU 
            WHERE CD_AUDIO = ?
        """, id_audio)
        
        row = self.cursor.fetchone()
        
        dados = {
            'od': {'va': {}, 'vo': {}},
            'oe': {'va': {}, 'vo': {}}
        }
        
        if row:
            # Via Aérea OD
            dados['od']['va'] = {
                250: self._limpar(row[0]),
                500: self._limpar(row[1]),
                750: self._limpar(row[2]),
                1000: self._limpar(row[3]),
                1500: self._limpar(row[4]),
                2000: self._limpar(row[5]),
                3000: self._limpar(row[6]),
                4000: self._limpar(row[7]),
                6000: self._limpar(row[8]),
                8000: self._limpar(row[9]),
            }
            
            # Via Óssea OD
            dados['od']['vo'] = {
                500: self._limpar(row[10]),
                1000: self._limpar(row[11]),
                2000: self._limpar(row[12]),
                3000: self._limpar(row[13]),
                4000: self._limpar(row[14]),
            }
        
        return dados

    def extrair_imitancia(self, id_audio):
        """Extrai imitanciometria"""
        imit = {
            'od': {'vol': '-', 'tipo': '-'},
            'oe': {'vol': '-', 'tipo': '-'}
        }
        
        try:
            self.cursor.execute("""
                SELECT FL_ORELH, NR_LEITU, NR_PRESS 
                FROM AUIMI 
                WHERE CD_AUDIO = ?
            """, id_audio)
            
            rows = self.cursor.fetchall()
            
            for r in rows:
                orelha = r[0]
                volume = r[1]
                pressao = r[2]
                
                lado = 'od' if orelha == 'D' else 'oe'
                
                if volume is not None:
                    imit[lado]['vol'] = f"{volume:.2f}"
                
                if pressao is not None:
                    if -100 <= pressao <= 50:
                        imit[lado]['tipo'] = 'A'
                    elif pressao < -100:
                        imit[lado]['tipo'] = 'C'
                    else:
                        imit[lado]['tipo'] = 'Ad/As'
        except:
            pass
        
        return imit

    def _limpar(self, val):
        if val is None: 
            return None
        s = str(val).strip()
        if s in ['', '***', '0']:
            return None
        try:
            return int(float(s))
        except:
            return None

    def _calcular_idade(self, nasc):
        if not nasc: 
            return ""
        try:
            return f"{datetime.now().year - nasc.year}"
        except:
            return ""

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
        self.draw_graph(c, 110*mm, y_g, "Orelha Esquerda (OE) - SEM DADOS", d['tonal']['oe'], HexColor('#0000FF'), 'X')
        
        # Vocal
        y_v = 135*mm
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(15*mm, y_v, "AUDIOMETRIA VOCAL")
        data_voc = [
            ['Exame', 'OD', 'OE'],
            ['LRF / SRT', '-', '-'],
            ['IPRF / IRF', '-', '-']
        ]
        self.draw_table(c, data_voc, 15*mm, y_v - 25*mm)

        # Imitância
        y_i = y_v - 45*mm
        c.drawString(15*mm, y_i, "IMITANCIOMETRIA")
        data_imi = [
            ['Parâmetro', 'OD', 'OE'],
            ['Volume (ml)', str(d['imitancia']['od']['vol']), str(d['imitancia']['oe']['vol'])],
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
        step_x = 80*mm / len(freqs)
        step_y = 60*mm / 13
        
        c.setLineWidth(0.2)
        c.setFont("Helvetica", 8)
        
        for i, f in enumerate(freqs):
            px = x + i*step_x + step_x/2
            c.line(x + i*step_x, y, x + i*step_x, y+60*mm)
            c.drawCentredString(px, y-4*mm, str(f))
        
        for i in range(14):
            val = -10 + i*10
            py = y + 60*mm - i*step_y
            c.line(x, py, x+80*mm, py)
            c.drawRightString(x-2*mm, py-2*mm, str(val))
        
        c.setFillColor(cor)
        c.setStrokeColor(cor)
        pontos = []
        
        for i, f in enumerate(freqs):
            val = dados['va'].get(f)
            if val is not None:
                py = y + 60*mm - ((val+10)/10 * step_y)
                px = x + i*step_x + step_x/2
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(px, py-3, simb)
                pontos.append((px, py))
        
        if len(pontos) > 1:
            c.setLineWidth(1.5)
            path = c.beginPath()
            path.moveTo(pontos[0][0], pontos[0][1])
            for pt in pontos[1:]:
                path.lineTo(pt[0], pt[1])
            c.drawPath(path)

    def draw_table(self, c, data, x, y):
        tbl = Table(data, colWidths=[60*mm, 40*mm, 40*mm])
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), lightgrey),
            ('GRID', (0,0), (-1,-1), 0.5, black),
            ('ALIGN', (1,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        tbl.wrapOn(c, x, y)
        tbl.drawOn(c, x, y)

if __name__ == "__main__":
    print("\n" + "="*70)
    print("🏥 GERADOR DE PDFs - AUDAU (Apenas OD)")
    print("="*70)
    
    app = GeradorAUDAU(CONFIG_DB)
    app.executar()
