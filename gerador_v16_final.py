#!/usr/bin/env python3
"""
GERADOR V16 - FORÇA BRUTA (SELECT * E FILTRO PYTHON)
Elimina erro de 'Coluna None' e força leitura da Orelha Esquerda.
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
PASTA_SAIDA = "PDFs_V16_Bruta"

class ExtratorV16:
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
        
        print("\n🚀 Iniciando extração V16 (Modo Força Bruta)...")
        if not os.path.exists(PASTA_SAIDA): os.makedirs(PASTA_SAIDA)

        # 1. PEGAR TODOS OS DADOS DE PACIENTES (SEM FILTRAR COLUNA NO SQL)
        # Isso evita o erro "Nome de coluna None inválido"
        try:
            print("   Baixando lista de pacientes (pode levar alguns segundos)...")
            self.cursor.execute("SELECT * FROM COLAB")
            
            # Mapeia onde está o nome e o ID nas colunas retornadas
            colunas_colab = [c[0].upper() for c in self.cursor.description]
            idx_id = -1
            idx_nome = -1
            idx_nasc = -1

            # Procura os índices das colunas
            for i, col in enumerate(colunas_colab):
                if col == 'CD_COLAB': idx_id = i
                if col in ['DS_NOMEC', 'DS_NOME', 'NOME', 'NM_COLAB']: idx_nome = i
                if col in ['DT_NASCIMENTO', 'DT_NASC', 'DATA_NASC']: idx_nasc = i

            if idx_id == -1 or idx_nome == -1:
                print(f"❌ Erro: Não achei ID ou NOME nas colunas: {colunas_colab}")
                return

            # Pega todos os pacientes
            pacientes_raw = self.cursor.fetchall()
            print(f"   {len(pacientes_raw)} pacientes cadastrados.")

            # 2. ITERAR E BUSCAR EXAMES
            # Para não demorar uma eternidade, vamos processar os primeiros 50 que tenham exame
            contador_pdf = 0
            
            for row in pacientes_raw:
                p_id = row[idx_id]
                p_nome = row[idx_nome]
                p_nasc = row[idx_nasc] if idx_nasc != -1 else None
                
                # Busca se tem exame na AUDAU
                self.cursor.execute("SELECT CD_AUDIO, DT_UCALI FROM AUDAU WHERE CD_COLAB = ? ORDER BY CD_AUDIO DESC", p_id)
                exames = self.cursor.fetchall()
                
                if not exames: continue # Pula se não tem exame

                for ex in exames:
                    id_audio = ex[0]
                    dt_exame = ex[1]
                    
                    print(f"   Processando: {str(p_nome).strip()} (Audio {id_audio})...", end='\r')
                    
                    dados = {
                        'paciente': {
                            'nome': str(p_nome).strip(),
                            'data': dt_exame.strftime('%d/%m/%Y') if dt_exame else datetime.now().strftime('%d/%m/%Y'),
                            'idade': self._calc_idade(p_nasc),
                        },
                        'tonal': self.extrair_tonal_manual(id_audio),
                        'imitancia': self.extrair_imitancia(id_audio),
                        'vocal': self.extrair_vocal(id_audio)
                    }
                    
                    nome_arq = f"{PASTA_SAIDA}/{str(p_nome).strip().replace(' ','_')}_{id_audio}.pdf"
                    self.gerar_pdf(dados, nome_arq)
                    
                    contador_pdf += 1
                    if contador_pdf >= 50: break # Limite para teste
                
                if contador_pdf >= 50: break

            print(f"\n\n✅ SUCESSO! {contador_pdf} PDFs gerados em '{PASTA_SAIDA}'")

        except Exception as e:
            print(f"\n❌ Erro fatal: {e}")

    def extrair_tonal_manual(self, id_audio):
        """Mapeamento MANUAL baseado na lista que você extraiu"""
        self.cursor.execute(f"SELECT * FROM AUDAU WHERE CD_AUDIO = ?", id_audio)
        row = self.cursor.fetchone()
        if not row: return {'od':{'va':{}, 'vo':{}}, 'oe':{'va':{}, 'vo':{}}}
        
        cols = [c[0].upper() for c in self.cursor.description]
        vals = dict(zip(cols, row))
        
        res = {'od': {'va':{}, 'vo':{}}, 'oe': {'va':{}, 'vo':{}}}
        
        # MAPEAMENTO EXPLÍCITO (Sem algoritmos, nomes exatos)
        # OD
        res['od']['va'][250]  = self._limpar(vals.get('NR_A250'))
        res['od']['va'][500]  = self._limpar(vals.get('NR_A500'))
        res['od']['va'][1000] = self._limpar(vals.get('NR_A1000'))
        res['od']['va'][2000] = self._limpar(vals.get('NR_A2000'))
        res['od']['va'][3000] = self._limpar(vals.get('NR_A3000'))
        res['od']['va'][4000] = self._limpar(vals.get('NR_A4000'))
        res['od']['va'][6000] = self._limpar(vals.get('NR_A6000'))
        res['od']['va'][8000] = self._limpar(vals.get('NR_A8000'))

        res['od']['vo'][500]  = self._limpar(vals.get('NR_O500'))
        res['od']['vo'][1000] = self._limpar(vals.get('NR_O1000'))
        res['od']['vo'][2000] = self._limpar(vals.get('NR_O2000'))
        res['od']['vo'][3000] = self._limpar(vals.get('NR_O3000'))
        res['od']['vo'][4000] = self._limpar(vals.get('NR_O4000'))

        # OE (Padrão NR_A1...)
        res['oe']['va'][250]  = self._limpar(vals.get('NR_A1250'))
        res['oe']['va'][500]  = self._limpar(vals.get('NR_A1500'))
        res['oe']['va'][1000] = self._limpar(vals.get('NR_A11000')) # Note o 11000
        res['oe']['va'][2000] = self._limpar(vals.get('NR_A12000'))
        res['oe']['va'][3000] = self._limpar(vals.get('NR_A13000'))
        res['oe']['va'][4000] = self._limpar(vals.get('NR_A14000'))
        res['oe']['va'][6000] = self._limpar(vals.get('NR_A16000'))
        res['oe']['va'][8000] = self._limpar(vals.get('NR_A18000'))

        # OE Óssea (Padrão NR_O1...)
        res['oe']['vo'][500]  = self._limpar(vals.get('NR_O1500'))
        res['oe']['vo'][1000] = self._limpar(vals.get('NR_O11000'))
        res['oe']['vo'][2000] = self._limpar(vals.get('NR_O12000'))
        res['oe']['vo'][3000] = self._limpar(vals.get('NR_O13000'))
        res['oe']['vo'][4000] = self._limpar(vals.get('NR_O14000'))

        return res

    def extrair_imitancia(self, id_audio):
        imit = {'od': {'vol': '-', 'tipo': '-'}, 'oe': {'vol': '-', 'tipo': '-'}}
        try:
            self.cursor.execute("SELECT * FROM AUIMI WHERE CD_AUDIO = ?", id_audio)
            rows = self.cursor.fetchall()
            cols = [c[0].upper() for c in self.cursor.description] if rows else []
            
            for r in rows:
                r_dict = dict(zip(cols, r))
                lado_raw = str(r_dict.get('FL_ORELH', '')).upper().strip()
                lado = 'od' if lado_raw in ['D', 'R'] else ('oe' if lado_raw in ['E', 'L'] else None)
                
                if lado:
                    vol = self._limpar(r_dict.get('NR_LEITU'))
                    imit[lado]['vol'] = f"{vol} ml" if vol else '-'
                    
                    # Tenta pegar tipo explicito ou pela pressao
                    press = self._limpar(r_dict.get('NR_PRESS'))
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

    def extrair_vocal(self, id_audio):
        # Tenta pegar vocal da AUDAU (se existir)
        self.cursor.execute("SELECT * FROM AUDAU WHERE CD_AUDIO = ?", id_audio)
        row = self.cursor.fetchone()
        vocal = {'od': {'lrf':'-', 'iprf':'-'}, 'oe': {'lrf':'-', 'iprf':'-'}}
        
        if row:
            cols = [c[0].upper() for c in self.cursor.description]
            vals = dict(zip(cols, row))
            # Ajuste os nomes aqui se descobrir os exatos
            vocal['od']['lrf'] = self._limpar(vals.get('NR_SRT')) or '-'
            vocal['oe']['lrf'] = self._limpar(vals.get('NR_SRT1')) or '-'
        return vocal

    def _limpar(self, val):
        if val is None: return None
        s = str(val).strip()
        if s in ['', '***', '******', 'None', 'NULL']: return None
        try: return int(float(s))
        except: return s

    def _calc_idade(self, nasc):
        if not nasc: return ""
        try: return f"{datetime.now().year - nasc.year}"
        except: return ""

    # --- GERADOR PDF (Mesmo Layout) ---
    def gerar_pdf(self, d, path):
        c = canvas.Canvas(path, pagesize=A4)
        c.setFillColor(HexColor('#2C3E50'))
        c.rect(0, 265*mm, 210*mm, 32*mm, fill=True, stroke=False)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(15*mm, 285*mm, "LAUDO AUDIOLÓGICO")
        c.setFont("Helvetica", 11)
        c.drawString(15*mm, 275*mm, f"PACIENTE: {d['paciente']['nome']}")
        c.drawString(15*mm, 270*mm, f"DATA: {d['paciente']['data']}  |  IDADE: {d['paciente']['idade']} anos")

        y_g = 180*mm
        self.draw_graph(c, 15*mm, y_g, "Orelha Direita (OD)", d['tonal']['od'], HexColor('#FF0000'), 'O')
        self.draw_graph(c, 110*mm, y_g, "Orelha Esquerda (OE)", d['tonal']['oe'], HexColor('#0000FF'), 'X')
        
        y_i = 135*mm
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(15*mm, y_i, "IMITANCIOMETRIA")
        data_imi = [['Parâmetro', 'OD', 'OE'], ['Volume', d['imitancia']['od']['vol'], d['imitancia']['oe']['vol']], ['Tipo Curva', d['imitancia']['od']['tipo'], d['imitancia']['oe']['tipo']]]
        self.draw_table(c, data_imi, 15*mm, y_i - 25*mm)
        c.save()

    def draw_graph(self, c, x, y, titulo, dados, cor, simb):
        c.setStrokeColor(black); c.rect(x, y, 80*mm, 60*mm)
        c.setFillColor(black); c.setFont("Helvetica-Bold", 10); c.drawCentredString(x+40*mm, y+62*mm, titulo)
        freqs = [250, 500, 1000, 2000, 3000, 4000, 6000, 8000]
        step_x = 80*mm / len(freqs); step_y = 60*mm / 13
        c.setLineWidth(0.2); c.setFont("Helvetica", 8)
        for i, f in enumerate(freqs):
            px = x + i*step_x + step_x/2
            c.line(px, y, px, y+60*mm); c.drawCentredString(px, y-4*mm, str(f))
        for i in range(14):
            val = -10 + i*10
            py = y + 60*mm - i*step_y
            c.line(x, py, x+80*mm, py); c.drawRightString(x-2, py-2, str(val))
        c.setFillColor(cor); c.setStrokeColor(cor); pts = []
        for i, f in enumerate(freqs):
            val = dados['va'].get(f)
            if val is not None:
                py = y + 60*mm - ((val+10)/10 * step_y)
                px = x + i*step_x + step_x/2
                c.setFont("Helvetica-Bold", 12); c.drawCentredString(px, py-3, simb); pts.append((px, py))
        if len(pts) > 1:
            c.setLineWidth(1.5); p = c.beginPath(); p.moveTo(pts[0][0], pts[0][1])
            for pt in pts[1:]: p.lineTo(pt[0], pt[1])
            c.drawPath(p)

    def draw_table(self, c, data, x, y):
        tbl = Table(data, colWidths=[60*mm, 40*mm, 40*mm])
        tbl.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), lightgrey), ('GRID', (0,0), (-1,-1), 0.5, black), ('ALIGN', (1,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
        tbl.wrapOn(c, x, y); tbl.drawOn(c, x, y)

if __name__ == "__main__":
    app = ExtratorV16(CONFIG_DB)
    app.executar()