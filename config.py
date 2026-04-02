from pathlib import Path

BASE_DIR = Path(r"C:\Users\eduar\OneDrive\Documentos\Projeto_Paradas")

DB_PATH = BASE_DIR / "paradas.db"

SECRET_KEY = "trocar_esta_chave_depois"

STATUS_TABLE = "status_linha"
PARADAS_TABLE = "paradas"
CONFIG_TABLE = "configuracoes"

LINHA_NOME = "Linha 1"

TEMPO_REFRESH_MS = 3000

APP_TITULO_PADRAO = "Projeto de Paradas de Linha"
ADMIN_SENHA_PADRAO = "1234"

CICLO_LIMITE_SEM_B_PADRAO = 5
CICLO_LIMITE_COM_B_PADRAO = 5

MOTIVOS_PARADA_PADRAO = [
    "Mecânica",
    "Elétrica",
    "Automação",
    "Operacional",
    "Falta de material",
    "Setup",
    "Qualidade",
    "Instrumentação",
    "Processo",
    "Utilidades",
    "Outros",
]