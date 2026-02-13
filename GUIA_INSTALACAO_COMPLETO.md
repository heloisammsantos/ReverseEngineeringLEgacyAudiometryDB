# 🎯 SISTEMA COMPLETO DE AUDIOMETRIA - SQL SERVER
# Guia de Instalação para C:\do\

## 📂 ESTRUTURA FINAL:
```
C:\do\
├── BancoIEAA (SQL Server Database) ✅ JÁ EXISTE
├── audiometria_generator_v3.py
├── database_connector_sqlserver.py
├── main_app_sqlserver.py
├── gerar_todos_pdfs.py
├── explorar_banco.py
├── testar_sistema.py
├── README.md
└── PDFs_Gerados\ (pasta criada automaticamente)
```

## ✅ PASSO 1: COPIAR ARQUIVOS

Você tem 2 opções:

### OPÇÃO A: Baixar arquivos individualmente
1. Baixe cada arquivo que disponibilizei
2. Coloque todos em `C:\do\`

### OPÇÃO B: Copiar da pasta atual
```bash
# Copiar arquivos de C:\Users\heloi\Downloads\AudiosIEAA\ para C:\do\
copy C:\Users\heloi\Downloads\AudiosIEAA\audiometria_generator_v3.py C:\do\
copy C:\Users\heloi\Downloads\AudiosIEAA\explorar_banco.py C:\do\
```

## ✅ PASSO 2: INSTALAR DEPENDÊNCIAS

Abra o PowerShell em C:\do\ e execute:

```bash
cd C:\do
python -m pip install reportlab pdfplumber pyodbc
```

## ✅ PASSO 3: EXPLORAR O BANCO

```bash
python explorar_banco.py
```

Isso vai mostrar:
- Todas as tabelas do BancoIEAA
- Estrutura de cada tabela
- Quantidade de registros
- Exemplos de dados

**IMPORTANTE:** Me envie o resultado completo deste comando!

## ✅ PASSO 4: AJUSTAR O CONECTOR

Depois de ver a estrutura do banco, vou te ajudar a ajustar o arquivo 
`database_connector_sqlserver.py` para buscar os dados corretos.

## ✅ PASSO 5: TESTAR O SISTEMA

```bash
python testar_sistema.py
```

## ✅ PASSO 6: GERAR TODOS OS PDFs

```bash
python gerar_todos_pdfs.py
```

---

## 📝 CONFIGURAÇÃO DO BANCO

O sistema está configurado para:
- **Servidor:** localhost\MSSQLSERVER03
- **Banco:** BancoIEAA
- **Autenticação:** Windows (Trusted_Connection)

Se precisar mudar, edite a linha de configuração em cada arquivo:

```python
config = {
    'server': 'localhost\\MSSQLSERVER03',
    'database': 'BancoIEAA',
    'trusted_connection': 'yes'
}
```

---

## 🐛 PROBLEMAS COMUNS

### Erro: "ODBC Driver not found"
**Solução:** Instale o ODBC Driver 17
https://aka.ms/downloadmsodbcsql

### Erro: "Cannot open database BancoIEAA"
**Solução:** Verifique se o banco está online no SQL Server

### Erro: "Module 'reportlab' not found"
**Solução:**
```bash
python -m pip install reportlab --break-system-packages
```

---

## 📞 PRÓXIMOS PASSOS

1. Execute `python explorar_banco.py`
2. Me envie TODO o resultado
3. Vou customizar o conector para seu banco específico
4. Você terá um sistema 100% funcional!

---

Desenvolvido para: CLÍNICA OTOSANTANA
Banco: BancoIEAA (SQL Server)
Localização: C:\do\
