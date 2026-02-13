#!/usr/bin/env python3
"""
GERADOR COMPLETO FINAL - Todos os Dados de Todos os Pacientes
Busca OD, OE, Vocal, Imitância e gera PDFs completos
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
PASTA_SAIDA = "PDFs_Completos_Final"

class GeradorCompleto:
    def __init__(self, config):
        self.conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={config['server']};DATABASE={config['database']};Trusted_Connection=yes;"
        self.conn = None
        self.cursor = None

    def conectar(self):
        try:
            self.conn = pyodbc.connect(self.conn_str)
            self.cursor = self.conn.cursor()
            print("✓ Conectado ao SQL Server")
            return True
        except Exception as e:
            print(f"✗ Erro: {e}")
            return False

    def executar(self):
        if not self.conectar(): 
            return
        
        print("\n🚀 Iniciando geração de PDFs completos...")
        if not os.path.exists(PASTA_SAIDA): 
            os.makedirs(PASTA_SAIDA)

        # Query principal - busca pacientes com exames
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
            
            print(f"✓ Encontrados {total} exames")
            print(f"\n{'='*70}")
            
            sucesso = 0
            falhas = 0
            
            for i, row in enumerate(exames, 1):
                try:
                    p_id, p_nome, p_nasc, id_audio, dt_exame = row
                    
                    nome_limpo = str(p_nome).strip()
                    print(f"[{i:3d}/{total}] {nome_limpo[:45]:45s}...", end=' ', flush=True)
                    
                    # Extrair TODOS os dados
                    dados = {
                        'paciente': {
                            'nome': nome_limpo,
                            'data': dt_exame.strftime('%d/%m/%Y') if dt_exame else datetime.now().strftime('%d/%m/%Y'),
                            'idade': self._calcular_idade(p_nasc),
                        },
                        'tonal': self.extrair_tonal_completo(id_audio),
                        'vocal': self.extrair_vocal(id_audio),
                        'imitancia': self.extrair_imitancia(id_audio)
                    }
                    
                    # Gerar PDF
                    nome_arquivo = f"{PASTA_SAIDA}/{nome_limpo.replace(' ','_')}_{id_audio}.pdf"
                    self.gerar_pdf(dados, nome_arquivo)
                    
                    print("✅")
                    sucesso += 1
                    
                except Exception as e:
                    print(f"❌ {str(e)[:30]}")
                    falhas += 1
            
            print(f"\n{'='*70}")
            print(f"✅ PDFs gerados: {sucesso}")
            print(f"❌ Falhas: {falhas}")
            print(f"📁 Local: {PASTA_SAIDA}")
            print(f"{'='*70}\n")
            
        except Exception as e:
            print(f"\n✗ Erro SQL: {e}")

    def extrair_tonal_completo(self, id_audio):
        """Extrai audiometria tonal completa - OD e OE"""
        
        # 1. BUSCAR DADOS DE AUAMS (tem OD e OE separados)
        self.cursor.execute("""
            SELECT 
                KAD_00250, KAD_00500, KAD_00750, KAD_01000, 
                KAD_01500, KAD_02000, KAD_03000, KAD_04000, 
                KAD_06000, KAD_08000,
                KAE_00250, KAE_00500, KAE_00750, KAE_01000, 
                KAE_01500, KAE_02000, KAE_03000, KAE_04000, 
                KAE_06000, KAE_08000,
                KOD_00500, KOD_01000, KOD_02000, KOD_03000, KOD_04000,
                KOE_00500, KOE_01000, KOE_02000, KOE_03000, KOE_04000
            FROM AUAMS 
            WHERE CD_AUDIO = ?
        """, id_audio)
        
        row_auams = self.cursor.fetchone()
        
        # 2. BUSCAR DADOS DE AUDAU (backup caso AUAMS esteja vazio)
        self.cursor.execute("""
            SELECT 
                NR_A250, NR_A500, NR_A1000, NR_A2000, 
                NR_A3000, NR_A4000, NR_A6000, NR_A8000,
                NR_O500, NR_O1000, NR_O2000, NR_O3000, NR_O4000
            FROM AUDAU 
            WHERE CD_AUDIO = ?
        """, id_audio)
        
        row_audau = self.cursor.fetchone()
        
        # Estrutura de retorno
        dados = {
            'od': {'va': {}, 'vo': {}},
            'oe': {'va': {}, 'vo': {}}
        }
        
        if row_auams:
            # Via Aérea OD
            dados['od']['va'] = {
                250: self._limpar(row_auams[0]),
                500: self._limpar(row_auams[1]),
                750: self._limpar(row_auams[2]),
                1000: self._limpar(row_auams[3]),
                1500: self._limpar(row_auams[4]),
                2000: self._limpar(row_auams[5]),
                3000: self._limpar(row_auams[6]),
                4000: self._limpar(row_auams[7]),
                6000: self._limpar(row_auams[8]),
                8000: self._limpar(row_auams[9]),
            }
            
            # Via Aérea OE
            dados['oe']['va'] = {
                250: self._limpar(row_auams[10]),
                500: self._limpar(row_auams[11]),
                750: self._limpar(row_auams[12]),
                1000: self._limpar(row_auams[13]),
                1500: self._limpar(row_auams[14]),
                2000: self._limpar(row_auams[15]),
                3000: self._limpar(row_auams[16]),
                4000: self._limpar(row_auams[17]),
                6000: self._limpar(row_auams[18]),
                8000: self._limpar(row_auams[19]),
            }
            
            # Via Óssea OD
            dados['od']['vo'] = {
                500: self._limpar(row_auams[20]),
                1000: self._limpar(row_auams[21]),
                2000: self._limpar(row_auams[22]),
                3000: self._limpar(row_auams[23]),
                4000: self._limpar(row_auams[24]),
            }
            
            # Via Óssea OE
            dados['oe']['vo'] = {
                500: self._limpar(row_auams[25]),
                1000: self._limpar(row_auams[26]),
                2000: self._limpar(row_auams[27]),
                3000: self._limpar(row_auams[28]),
                4000: self._limpar(row_auams[29]),
            }
            
        elif row_audau:
            # AUDAU só tem OD (backup)
            dados['od']['va'] = {
                250: self._limpar(row_audau[0]),
                500: self._limpar(row_audau[1]),
                1000: self._limpar(row_audau[2]),
                2000: self._limpar(row_audau[3]),
                3000: self._limpar(row_audau[4]),
                4000: self._limpar(row_audau[5]),
                6000: self._limpar(row_audau[6]),
                8000: self._limpar(row_audau[7]),
            }
            
            dados['od']['vo'] = {
                500: self._limpar(row_audau[8]),
                1000: self._limpar(row_audau[9]),
                2000: self._limpar(row_audau[10]),
                3000: self._limpar(row_audau[11]),
                4000: self._limpar(row_audau[12]),
            }
        
        return dados

    def extrair_vocal(self, id_audio):
        """Extrai audiometria vocal - LRF e IPRF"""
        vocal = {
            'od': {'lrf': '-', 'iprf': '-'},
            'oe': {'lrf': '-', 'iprf': '-'}
        }
        
        # Não há dados de vocal nas tabelas atuais
        # Deixar em branco até encontrar onde estão
        
        return vocal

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
        """Limpa e converte valores"""
        if val is None: 
            return None
        
        s = str(val).strip()
        
        if s in ['', '***', '******', 'None', 'NULL', '0']:
            return None
        
        try:
            return int(float(s))
        except:
            return None

    def _calcular_idade(self, nasc):
        """Calcula idade"""
        if not nasc: 
            return ""
        try:
            return f"{datetime.now().year - nasc.year}"
        except:
            return ""

    # ===== GERADOR PDF =====
    
    def gerar_pdf(self, d, path):
        """Gera PDF completo"""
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
        
        # Audiometria Vocal
        y_v = 135*mm
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(15*mm, y_v, "AUDIOMETRIA VOCAL")
        data_voc = [
            ['Exame', 'OD', 'OE'],
            ['LRF / SRT', str(d['vocal']['od']['lrf']), str(d['vocal']['oe']['lrf'])],
            ['IPRF / IRF', str(d['vocal']['od']['iprf']), str(d['vocal']['oe']['iprf'])]
        ]
        self.draw_table(c, data_voc, 15*mm, y_v - 25*mm)

        # Imitanciometria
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
        """Desenha gráfico audiométrico"""
        c.setStrokeColor(black)
        c.rect(x, y, 80*mm, 60*mm)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(x+40*mm, y+62*mm, titulo)
        
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
        step_x = 80*mm / len(freqs)
        step_y = 60*mm / 13
        
        # Grid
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
        
        # Plotar pontos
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
        
        # Conectar pontos
        if len(pontos) > 1:
            c.setLineWidth(1.5)
            path = c.beginPath()
            path.moveTo(pontos[0][0], pontos[0][1])
            for pt in pontos[1:]:
                path.lineTo(pt[0], pt[1])
            c.drawPath(path)

    def draw_table(self, c, data, x, y):
        """Desenha tabela"""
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
    print("🏥 GERADOR COMPLETO DE PDFs - BancoIEAA")
    print("="*70)
    
    app = GeradorCompleto(CONFIG_DB)
    app.executar()
