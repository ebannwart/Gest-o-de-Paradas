from bd import inicializar_banco, set_status_linha, sincronizar_monitor, get_status_linha, get_parada_aberta


def main():
    inicializar_banco()

    set_status_linha("rodando")
    sincronizar_monitor()

    status = get_status_linha()
    parada_aberta = get_parada_aberta()

    print("Status atualizado com sucesso.")
    print(f"Linha: {status['linha_nome']}")
    print(f"Novo status: {status['status']}")
    print(f"Última atualização: {status['ultima_atualizacao']}")

    if parada_aberta:
        print("Ainda existe uma parada aberta.")
        print(f"Parada ID: {parada_aberta['id']}")
        print(f"Início da parada: {parada_aberta['inicio']}")
    else:
        print("Nenhuma parada aberta. Se havia uma parada, ela foi encerrada com sucesso.")


if __name__ == "__main__":
    main()