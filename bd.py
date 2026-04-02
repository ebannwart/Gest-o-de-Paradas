import json
import sqlite3
from datetime import datetime

from config import (
    DB_PATH,
    STATUS_TABLE,
    PARADAS_TABLE,
    CONFIG_TABLE,
    LINHA_NOME,
    APP_TITULO_PADRAO,
    ADMIN_SENHA_PADRAO,
    CICLO_LIMITE_SEM_B_PADRAO,
    CICLO_LIMITE_COM_B_PADRAO,
    MOTIVOS_PARADA_PADRAO,
)


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def agora_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def str_para_datetime(valor):
    return datetime.strptime(valor, "%Y-%m-%d %H:%M:%S")


def inicializar_banco():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {STATUS_TABLE} (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            linha_nome TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('rodando', 'parada')),
            ultima_atualizacao TEXT NOT NULL
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {PARADAS_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            inicio TEXT NOT NULL,
            fim TEXT,
            duracao_segundos INTEGER,
            motivo TEXT,
            observacao TEXT,
            status TEXT NOT NULL CHECK (status IN ('aberta', 'fechada')),
            criado_em TEXT NOT NULL,
            atualizado_em TEXT NOT NULL
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {CONFIG_TABLE} (
            chave TEXT PRIMARY KEY,
            valor TEXT NOT NULL
        )
    """)

    cur.execute(f"SELECT COUNT(*) AS total FROM {STATUS_TABLE}")
    total = cur.fetchone()["total"]

    if total == 0:
        agora = agora_str()
        cur.execute(f"""
            INSERT INTO {STATUS_TABLE} (id, linha_nome, status, ultima_atualizacao)
            VALUES (1, ?, 'rodando', ?)
        """, (LINHA_NOME, agora))

    salvar_configuracao_se_nao_existir("app_titulo", APP_TITULO_PADRAO, conn=conn)
    salvar_configuracao_se_nao_existir("admin_senha", ADMIN_SENHA_PADRAO, conn=conn)
    salvar_configuracao_se_nao_existir("ciclo_limite_sem_b", str(CICLO_LIMITE_SEM_B_PADRAO), conn=conn)
    salvar_configuracao_se_nao_existir("ciclo_limite_com_b", str(CICLO_LIMITE_COM_B_PADRAO), conn=conn)
    salvar_configuracao_se_nao_existir("motivos_parada", json.dumps(MOTIVOS_PARADA_PADRAO, ensure_ascii=False), conn=conn)

    conn.commit()
    conn.close()


def salvar_configuracao_se_nao_existir(chave, valor, conn=None):
    fechar_no_final = False
    if conn is None:
        conn = get_connection()
        fechar_no_final = True

    cur = conn.cursor()
    cur.execute(f"SELECT valor FROM {CONFIG_TABLE} WHERE chave = ?", (chave,))
    row = cur.fetchone()

    if row is None:
        cur.execute(f"INSERT INTO {CONFIG_TABLE} (chave, valor) VALUES (?, ?)", (chave, valor))

    if fechar_no_final:
        conn.commit()
        conn.close()


def get_configuracao(chave, default=None):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(f"SELECT valor FROM {CONFIG_TABLE} WHERE chave = ?", (chave,))
    row = cur.fetchone()

    conn.close()

    if row is None:
        return default

    return row["valor"]


def set_configuracao(chave, valor):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(f"""
        INSERT INTO {CONFIG_TABLE} (chave, valor)
        VALUES (?, ?)
        ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor
    """, (chave, str(valor)))

    conn.commit()
    conn.close()


def get_config_int(chave, default):
    valor = get_configuracao(chave, None)

    try:
        return int(valor)
    except (TypeError, ValueError):
        return default


def get_app_titulo():
    return get_configuracao("app_titulo", APP_TITULO_PADRAO)


def set_app_titulo(valor):
    set_configuracao("app_titulo", valor.strip() if valor else APP_TITULO_PADRAO)


def get_admin_senha():
    return get_configuracao("admin_senha", ADMIN_SENHA_PADRAO)


def set_admin_senha(valor):
    set_configuracao("admin_senha", valor if valor else ADMIN_SENHA_PADRAO)


def get_ciclo_limite_sem_b():
    return get_config_int("ciclo_limite_sem_b", CICLO_LIMITE_SEM_B_PADRAO)


def set_ciclo_limite_sem_b(valor):
    set_configuracao("ciclo_limite_sem_b", int(valor))


def get_ciclo_limite_com_b():
    return get_config_int("ciclo_limite_com_b", CICLO_LIMITE_COM_B_PADRAO)


def set_ciclo_limite_com_b(valor):
    set_configuracao("ciclo_limite_com_b", int(valor))


def get_motivos_parada():
    bruto = get_configuracao("motivos_parada", None)

    if not bruto:
        return MOTIVOS_PARADA_PADRAO

    try:
        lista = json.loads(bruto)
        if isinstance(lista, list) and lista:
            return [str(item).strip() for item in lista if str(item).strip()]
    except Exception:
        pass

    return MOTIVOS_PARADA_PADRAO


def set_motivos_parada(lista_motivos):
    lista_tratada = [str(item).strip() for item in lista_motivos if str(item).strip()]
    if not lista_tratada:
        lista_tratada = MOTIVOS_PARADA_PADRAO

    set_configuracao("motivos_parada", json.dumps(lista_tratada, ensure_ascii=False))


def get_status_linha():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(f"SELECT * FROM {STATUS_TABLE} WHERE id = 1")
    row = cur.fetchone()

    conn.close()
    return dict(row) if row else None


def set_status_linha(novo_status):
    if novo_status not in ("rodando", "parada"):
        raise ValueError("Status inválido. Use 'rodando' ou 'parada'.")

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(f"""
        UPDATE {STATUS_TABLE}
        SET status = ?, ultima_atualizacao = ?
        WHERE id = 1
    """, (novo_status, agora_str()))

    conn.commit()
    conn.close()


def get_parada_aberta():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(f"""
        SELECT * FROM {PARADAS_TABLE}
        WHERE status = 'aberta'
        ORDER BY id DESC
        LIMIT 1
    """)
    row = cur.fetchone()

    conn.close()
    return dict(row) if row else None


def abrir_parada_se_necessario():
    status = get_status_linha()
    parada_aberta = get_parada_aberta()

    if status["status"] == "parada" and parada_aberta is None:
        conn = get_connection()
        cur = conn.cursor()
        agora = agora_str()

        cur.execute(f"""
            INSERT INTO {PARADAS_TABLE}
            (inicio, fim, duracao_segundos, motivo, observacao, status, criado_em, atualizado_em)
            VALUES (?, NULL, NULL, NULL, NULL, 'aberta', ?, ?)
        """, (agora, agora, agora))

        conn.commit()
        conn.close()


def fechar_parada_se_necessario():
    status = get_status_linha()
    parada_aberta = get_parada_aberta()

    if status["status"] == "rodando" and parada_aberta is not None:
        conn = get_connection()
        cur = conn.cursor()

        fim = agora_str()
        inicio_dt = str_para_datetime(parada_aberta["inicio"])
        fim_dt = str_para_datetime(fim)
        duracao = int((fim_dt - inicio_dt).total_seconds())

        cur.execute(f"""
            UPDATE {PARADAS_TABLE}
            SET fim = ?,
                duracao_segundos = ?,
                status = 'fechada',
                atualizado_em = ?
            WHERE id = ?
        """, (fim, duracao, fim, parada_aberta["id"]))

        conn.commit()
        conn.close()


def sincronizar_monitor():
    abrir_parada_se_necessario()
    fechar_parada_se_necessario()


def registrar_motivo_parada(parada_id, motivo, observacao):
    conn = get_connection()
    cur = conn.cursor()
    agora = agora_str()

    cur.execute(f"""
        UPDATE {PARADAS_TABLE}
        SET motivo = ?,
            observacao = ?,
            atualizado_em = ?
        WHERE id = ?
    """, (motivo, observacao, agora, parada_id))

    conn.commit()
    conn.close()


def listar_paradas(data_inicio=None, data_fim=None):
    conn = get_connection()
    cur = conn.cursor()

    sql = f"SELECT * FROM {PARADAS_TABLE} WHERE 1=1"
    params = []

    if data_inicio:
        sql += " AND date(inicio) >= date(?)"
        params.append(data_inicio)

    if data_fim:
        sql += " AND date(inicio) <= date(?)"
        params.append(data_fim)

    sql += " ORDER BY id DESC"

    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def buscar_parada_por_id(parada_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(f"SELECT * FROM {PARADAS_TABLE} WHERE id = ?", (parada_id,))
    row = cur.fetchone()

    conn.close()
    return dict(row) if row else None


def atualizar_parada(parada_id, inicio, fim, motivo, observacao):
    conn = get_connection()
    cur = conn.cursor()
    agora = agora_str()

    duracao = None
    status = "aberta"

    if fim:
        inicio_dt = str_para_datetime(inicio)
        fim_dt = str_para_datetime(fim)
        duracao = int((fim_dt - inicio_dt).total_seconds())
        status = "fechada"

    cur.execute(f"""
        UPDATE {PARADAS_TABLE}
        SET inicio = ?,
            fim = ?,
            duracao_segundos = ?,
            motivo = ?,
            observacao = ?,
            status = ?,
            atualizado_em = ?
        WHERE id = ?
    """, (inicio, fim if fim else None, duracao, motivo, observacao, status, agora, parada_id))

    conn.commit()
    conn.close()


def apagar_historico_por_periodo(data_inicio, data_fim):
    conn = get_connection()
    cur = conn.cursor()

    sql = f"DELETE FROM {PARADAS_TABLE} WHERE 1=1"
    params = []

    if data_inicio:
        sql += " AND date(inicio) >= date(?)"
        params.append(data_inicio)

    if data_fim:
        sql += " AND date(inicio) <= date(?)"
        params.append(data_fim)

    cur.execute(sql, params)
    quantidade = cur.rowcount

    conn.commit()
    conn.close()

    return quantidade


if __name__ == "__main__":
    inicializar_banco()
    print("Banco inicializado com sucesso.")