#!/usr/bin/env python3
"""
GERADOR V10 - EXTRAÇÃO DE DADOS REAIS
Focado em corrigir: OE vazio, Vocal vazio e Imitanciometria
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
PASTA_SAIDA = "PDFs_V10_Final"

class ExtratorV10:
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
        
        # 1. Descobrir colunas da COLAB (Nome/Nasc)
        col_nome, col_nasc = self.analisar_colab()
        if not col_nome: return

        print("\n🚀 Iniciando extração de dados...")
        if not os.path.exists(PASTA_SAIDA): os.makedirs(PASTA_SAIDA)

        # 2. Buscar Exames (JOIN entre COLAB e AUDAU)
        sql = f"""
            SELECT TOP 50 
                C.CD_COLAB, C.{col_nome}, C.{col_nasc},
                A.CD_AUDIO, A.DT_UCALI
            FROM COLAB C
            INNER JOIN AUDAU A ON C.CD_COLAB = A.CD_COLAB
            ORDER BY A.CD_AUDIO DESC
        """
        # Nota: TOP 50 para teste rápido. Remova "TOP 50" para pegar tudo.
        
        try:
            self.cursor.execute(sql)
            exames = self.cursor.fetchall()
            print(f"   Encontrados {len(exames)} exames recentes.")

            for i, row in enumerate(exames):
                p_id, p_nome, p_nasc, id_audio, dt_exame = row
                print(f"   Processando: {p_nome.strip()} (Audio: {id_audio})...", end='\r')

                try:
                    # 3. EXTRAÇÃO DETALHADA
                    dados = {
                        'paciente': {
                            'nome': p_nome,
                            'data': dt_exame.strftime('%d/%m/%Y') if dt_exame else datetime.now().strftime('%d/%m/%Y'),
                            'idade': self._calc_idade(p_nasc),
                        },
                        'tonal': self.extrair_tonal(id_audio),
                        'vocal': self.extrair_vocal(id_audio),
                        'imitancia': self.extrair_imitancia(id_audio)
                    }

                    # 4. GERAÇÃO DO PDF
                    nome_arq = f"{PASTA_SAIDA}/{str(p_nome).strip().replace(' ','_')}_{id_audio}.pdf"
                    self.gerar_pdf(dados, nome_arq)

                except Exception as e:
                    print(f"\n   [ERRO] {p_nome}: {e}")

            print(f"\n\n✅ Sucesso! Verifique a pasta '{PASTA_SAIDA}'")

        except Exception as e:
            print(f"Erro no loop principal: {e}")

    def analisar_colab(self):
        # Descobre nome correto das colunas
        self.cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'COLAB'")
        cols = [c[0].upper() for c in self.cursor.fetchall()]
        
        nome = next((c for c in ['DS_NOMEC', 'DS_NOME', 'NOME', 'NM_COLAB'] if c in cols), None)
        nasc = next((c for c in ['DT_NASCIMENTO', 'DT_NASC', 'DATA_NASC'] if c in cols), None)
        return nome, nasc

    def extrair_tonal(self, id_audio):
        """
        Extrai Audiometria Tonal.
        OD = NR_A...
        OE = NR_A1... (O padrão '1' indica esquerda neste banco)
        """
        self.cursor.execute(f"SELECT * FROM AUDAU WHERE CD_AUDIO = ?", id_audio)
        row = self.cursor.fetchone()
        if not row: return {'od':{'va':{}, 'vo':{}}, 'oe':{'va':{}, 'vo':{}}}
        
        # Mapeia colunas pelo nome
        cols = [c[0].upper() for c in self.cursor.description]
        vals = dict(zip(cols, row))
        
        res = {'od': {'va':{}, 'vo':{}}, 'oe': {'va':{}, 'vo':{}}}
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]

        for f in freqs:
            # --- OD (Direita) ---
            res['od']['va'][f] = self._limpar(vals.get(f"NR_A{f}")) # Ex: NR_A250
            res['od']['vo'][f] = self._limpar(vals.get(f"NR_O{f}")) # Ex: NR_O500

            # --- OE (Esquerda) ---
            # Tenta NR_A1xxx (Padrão mais provável) ou NR_Bxxx
            val_ae = vals.get(f"NR_A1{f}") 
            if val_ae is None: val_ae = vals.get(f"NR_B{f}")
            res['oe']['va'][f] = self._limpar(val_ae)

            val_oe = vals.get(f"NR_O1{f}")
            if val_oe is None: val_oe = vals.get(f"NR_P{f}")
            res['oe']['vo'][f] = self._limpar(val_oe)

        return res

    def extrair_vocal(self, id_audio):
        """Extrai Vocal da AUDAU (LRF/SRT e IPRF/IRF)"""
        self.cursor.execute(f"SELECT * FROM AUDAU WHERE CD_AUDIO = ?", id_audio)
        row = self.cursor.fetchone()
        vocal = {'od': {'lrf':'-', 'iprf':'-'}, 'oe': {'lrf':'-', 'iprf':'-'}}
        
        if row:
            cols = [c[0].upper() for c in self.cursor.description]
            vals = dict(zip(cols, row))
            
            # OD
            lrf_od = vals.get('NR_SRT') or vals.get('NR_LRF')
            iprf_od = vals.get('NR_IPRF') or vals.get('NR_IRF') or vals.get('NR_DISC')
            
            # OE (Procura sufixo 1 ou E)
            lrf_oe = vals.get('NR_SRT1') or vals.get('NR_LRF1') or vals.get('NR_SRTE')
            iprf_oe = vals.get('NR_IPRF1') or vals.get('NR_IRF1') or vals.get('NR_DISCE')

            vocal['od']['lrf'] = self._limpar(lrf_od) or '-'
            vocal['od']['iprf'] = self._limpar(iprf_od) or '-'
            vocal['oe']['lrf'] = self._limpar(lrf_oe) or '-'
            vocal['oe']['iprf'] = self._limpar(iprf_oe) or '-'
            
        return vocal

    def extrair_imitancia(self, id_audio):
        """Busca na tabela separada AUIMI"""
        imit = {'od': {'vol': '-', 'tipo': '-'}, 'oe': {'vol': '-', 'tipo': '-'}}
        try:
            # Busca na tabela de Imitância
            # FL_ORELH: D ou E
            # NR_LEITU: Volume (ml)
            # NR_PRESS: Pressão (daN) -> Usado para definir Tipo A, C, etc.
            self.cursor.execute("SELECT FL_ORELH, NR_LEITU, NR_PRESS FROM AUIMI WHERE CD_AUDIO = ?", id_audio)
            rows = self.cursor.fetchall()
            
            for r in rows:
                lado = 'od' if r[0] == 'D' else 'oe'
                vol = self._limpar(r[1])
                press = self._limpar(r[2])
                
                imit[lado]['vol'] = str(vol) if vol else '-'
                
                # Lógica básica de Tipo Curva baseada na pressão (se não houver coluna de texto)
                tipo = '-'
                if press is not None:
                    try:
                        p = float(press)
                        if -100 <= p <= 50: tipo = 'A'
                        elif p < -100: tipo = 'C'
                        elif p > 50: tipo = 'Ad'
                        else: tipo = 'As'
                    except: tipo = str(press)
                imit[lado]['tipo'] = tipo
                
        except: pass
        return imit

    def _limpar(self, val):
        """Remove caracteres estranhos como ******"""
        if val is None: return None
        s = str(val).strip()
        if s in ['', '***', '******', 'None', 'NULL']: return None
        try:
            # Se for número, retorna como número
            return int(float(s))
        except:
            return s

    def _calc_idade(self, nasc):
        if not nasc: return ""
        try: return f"{datetime.now().year - nasc.year}"
        except: return ""

    # --- GERADOR DE PDF ---
    def gerar_pdf(self, d, path):
        c = canvas.Canvas(path, pagesize=A4)
        
        # Cabeçalho
        c.setFillColor(HexColor('#2C3E50'))
        c.rect(0, 265*mm, 210*mm, 32*mm, fill=True, stroke=False)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(15*mm, 285*mm, "LAUDO DE AUDIOMETRIA")
        c.setFont("Helvetica", 11)
        c.drawString(15*mm, 275*mm, f"PACIENTE: {d['paciente']['nome']}")
        c.drawString(15*mm, 270*mm, f"DATA: {d['paciente']['data']}  |  IDADE: {d['paciente']['idade']} anos")

        # Gráficos
        y_g = 180*mm
        self.draw_graph(c, 15*mm, y_g, "Orelha Direita (OD)", d['tonal']['od'], HexColor('#FF0000'), 'O')
        self.draw_graph(c, 110*mm, y_g, "Orelha Esquerda (OE)", d['tonal']['oe'], HexColor('#0000FF'), 'X')
        
        # Tabela Vocal
        y_v = 135*mm
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(15*mm, y_v, "AUDIOMETRIA VOCAL")
        
        data_voc = [
            ['Exame', 'OD', 'OE'],
            ['LRF / SRT (dB)', str(d['vocal']['od']['lrf']), str(d['vocal']['oe']['lrf'])],
            ['IPRF / IRF (%)', str(d['vocal']['od']['iprf']), str(d['vocal']['oe']['iprf'])]
        ]
        self.draw_table(c, data_voc, 15*mm, y_v - 25*mm)

        # Tabela Imitância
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
        
        # Eixos
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
        step_x = 80*mm / len(freqs)
        step_y = 60*mm / 13
        
        c.setLineWidth(0.2)
        c.setFont("Helvetica", 8)
        for i, f in enumerate(freqs):
            px = x + i*step_x + step_x/2
            c.line(px, y, px, y+60*mm)
            c.drawCentredString(px, y-4*mm, str(f))
            
        for i in range(14):
            val = -10 + i*10
            py = y + 60*mm - i*step_y
            c.line(x, py, x+80*mm, py)
            c.drawRightString(x-2, py-2, str(val))

        # Pontos
        c.setFillColor(cor)
        c.setStrokeColor(cor)
        pts = []
        for i, f in enumerate(freqs):
            val = dados['va'].get(f)
            if val is not None:
                py = y + 60*mm - ((val+10)/10 * step_y)
                px = x + i*step_x + step_x/2
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(px, py-3, simb)
                pts.append((px, py))
        
        if len(pts) > 1:
            c.setLineWidth(1.5)
            p = c.beginPath()
            p.moveTo(pts[0][0], pts[0][1])
            for pt in pts[1:]: p.lineTo(pt[0], pt[1])
            c.drawPath(p)

    def draw_table(self, c, data, x, y):
        tbl = Table(data, colWidths=[60*mm, 40*mm, 40*mm])
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), lightgrey),
            ('GRID', (0,0), (-1,-1), 0.5, black),
            ('ALIGN', (1,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        tbl.wrapOn(c, x, y)
        tbl.drawOn(c, x, y)

if __name__ == "__main__":
    app = ExtratorV10(CONFIG_DB)
    app.executar()