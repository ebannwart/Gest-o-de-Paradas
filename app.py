from io import BytesIO

from flask import Flask, render_template, request, redirect, url_for, send_file, jsonify, session
import pandas as pd

from config import SECRET_KEY, TEMPO_REFRESH_MS
from bd import (
    inicializar_banco,
    sincronizar_monitor,
    get_status_linha,
    get_parada_aberta,
    registrar_motivo_parada,
    listar_paradas,
    buscar_parada_por_id,
    atualizar_parada,
    get_motivos_parada,
    get_app_titulo,
    get_admin_senha,
    set_motivos_parada,
    set_ciclo_limite_sem_b,
    set_ciclo_limite_com_b,
    get_ciclo_limite_sem_b,
    get_ciclo_limite_com_b,
    set_app_titulo,
    apagar_historico_por_periodo,
)

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY


def calcular_duracao_minutos(segundos):
    if segundos is None or segundos == "":
        return ""

    try:
        segundos = float(segundos)
    except (TypeError, ValueError):
        return ""

    minutos = segundos / 60
    return round(minutos, 2)


@app.context_processor
def injetar_variaveis_globais():
    return {
        "app_titulo": get_app_titulo(),
        "admin_logado": session.get("admin_logado", False),
    }


@app.route("/")
def index():
    return redirect(url_for("lancamento"))


@app.route("/lancamento", methods=["GET", "POST"])
def lancamento():
    sincronizar_monitor()
    status = get_status_linha()
    parada_aberta = get_parada_aberta()
    motivos = get_motivos_parada()

    if request.method == "POST":
        parada_id = request.form.get("parada_id")
        motivo = request.form.get("motivo", "").strip()
        observacao = request.form.get("observacao", "").strip()

        if parada_id:
            registrar_motivo_parada(int(parada_id), motivo, observacao)

        return redirect(url_for("lancamento"))

    return render_template(
        "lancamento.html",
        status=status,
        parada_aberta=parada_aberta,
        motivos=motivos,
        tempo_refresh_ms=TEMPO_REFRESH_MS,
    )


@app.route("/historico")
def historico():
    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()

    paradas = listar_paradas(
        data_inicio=data_inicio or None,
        data_fim=data_fim or None,
    )

    for parada in paradas:
        parada["duracao_min"] = calcular_duracao_minutos(parada.get("duracao_segundos"))

    return render_template(
        "historico.html",
        paradas=paradas,
        data_inicio=data_inicio,
        data_fim=data_fim,
        total_registros=len(paradas),
    )


@app.route("/editar")
def editar():
    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()

    paradas = listar_paradas(
        data_inicio=data_inicio or None,
        data_fim=data_fim or None,
    )

    return render_template(
        "edicao.html",
        paradas=paradas,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )


@app.route("/editar/<int:parada_id>", methods=["GET", "POST"])
def editar_parada(parada_id):
    parada = buscar_parada_por_id(parada_id)

    if not parada:
        return "Parada não encontrada.", 404

    if request.method == "POST":
        inicio = request.form.get("inicio", "").strip()
        fim = request.form.get("fim", "").strip()
        motivo = request.form.get("motivo", "").strip()
        observacao = request.form.get("observacao", "").strip()

        atualizar_parada(
            parada_id=parada_id,
            inicio=inicio,
            fim=fim if fim else None,
            motivo=motivo,
            observacao=observacao,
        )

        return redirect(url_for("editar"))

    return render_template(
        "editar_registro.html",
        parada=parada,
        motivos=get_motivos_parada(),
    )


@app.route("/administracao/login", methods=["GET", "POST"])
def administracao_login():
    mensagem = ""

    if request.method == "POST":
        senha = request.form.get("senha", "").strip()

        if senha == get_admin_senha():
            session["admin_logado"] = True
            return redirect(url_for("administracao"))
        else:
            mensagem = "Senha inválida."

    return render_template("administracao_login.html", mensagem=mensagem)


@app.route("/administracao/logout")
def administracao_logout():
    session.pop("admin_logado", None)
    return redirect(url_for("administracao_login"))


@app.route("/administracao", methods=["GET", "POST"])
def administracao():
    if not session.get("admin_logado"):
        return redirect(url_for("administracao_login"))

    mensagem = ""

    if request.method == "POST":
        acao = request.form.get("acao")

        if acao == "salvar_configuracoes":
            app_titulo = request.form.get("app_titulo", "").strip()
            ciclo_limite_sem_b = request.form.get("ciclo_limite_sem_b", "").strip()
            ciclo_limite_com_b = request.form.get("ciclo_limite_com_b", "").strip()
            motivos_texto = request.form.get("motivos_parada", "").strip()

            if not app_titulo:
                app_titulo = "Projeto de Paradas de Linha"

            try:
                ciclo_limite_sem_b = int(ciclo_limite_sem_b)
                ciclo_limite_com_b = int(ciclo_limite_com_b)
            except ValueError:
                ciclo_limite_sem_b = get_ciclo_limite_sem_b()
                ciclo_limite_com_b = get_ciclo_limite_com_b()

            motivos_lista = [linha.strip() for linha in motivos_texto.splitlines() if linha.strip()]

            set_app_titulo(app_titulo)
            set_ciclo_limite_sem_b(ciclo_limite_sem_b)
            set_ciclo_limite_com_b(ciclo_limite_com_b)
            set_motivos_parada(motivos_lista)

            mensagem = "Configurações salvas com sucesso."

        elif acao == "apagar_historico":
            data_inicio_exclusao = request.form.get("data_inicio_exclusao", "").strip()
            data_fim_exclusao = request.form.get("data_fim_exclusao", "").strip()

            quantidade = apagar_historico_por_periodo(
                data_inicio=data_inicio_exclusao or None,
                data_fim=data_fim_exclusao or None,
            )

            mensagem = f"{quantidade} registro(s) removido(s) do histórico."

    return render_template(
        "administracao.html",
        mensagem=mensagem,
        app_titulo_atual=get_app_titulo(),
        ciclo_limite_sem_b=get_ciclo_limite_sem_b(),
        ciclo_limite_com_b=get_ciclo_limite_com_b(),
        motivos_texto="\n".join(get_motivos_parada()),
    )


@app.route("/api/status")
def api_status():
    sincronizar_monitor()
    status = get_status_linha()
    parada_aberta = get_parada_aberta()

    return jsonify({
        "status": status,
        "parada_aberta": parada_aberta
    })


@app.route("/exportar/csv")
def exportar_csv():
    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()

    paradas = listar_paradas(
        data_inicio=data_inicio or None,
        data_fim=data_fim or None,
    )

    output = BytesIO()

    linhas = []
    header = [
        "id",
        "inicio",
        "fim",
        "duracao_min",
        "motivo",
        "observacao",
        "status"
    ]
    linhas.append(";".join(header))

    for p in paradas:
        duracao = calcular_duracao_minutos(p.get("duracao_segundos"))

        row = [
            str(p.get("id", "")),
            str(p.get("inicio", "")),
            str(p.get("fim", "")),
            str(duracao),
            str(p.get("motivo", "")),
            str(p.get("observacao", "")),
            str(p.get("status", "")),
        ]
        linhas.append(";".join(row))

    conteudo = "\n".join(linhas).encode("utf-8-sig")
    output.write(conteudo)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="historico_paradas.csv",
        mimetype="text/csv"
    )


@app.route("/exportar/xlsx")
def exportar_xlsx():
    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()

    paradas = listar_paradas(
        data_inicio=data_inicio or None,
        data_fim=data_fim or None,
    )

    dados = []

    for p in paradas:
        dados.append({
            "id": p.get("id"),
            "inicio": p.get("inicio"),
            "fim": p.get("fim"),
            "duracao_min": calcular_duracao_minutos(p.get("duracao_segundos")),
            "motivo": p.get("motivo"),
            "observacao": p.get("observacao"),
            "status": p.get("status"),
        })

    df = pd.DataFrame(dados)

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Historico")

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="historico_paradas.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


if __name__ == "__main__":
    inicializar_banco()
    app.run(host="0.0.0.0", port=5000, debug=True)