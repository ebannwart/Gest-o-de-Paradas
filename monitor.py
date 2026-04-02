import time
import msvcrt

from bd import (
    inicializar_banco,
    set_status_linha,
    sincronizar_monitor,
    get_status_linha,
    get_ciclo_limite_sem_b,
    get_ciclo_limite_com_b,
)


def avisa_aplicacao(status):
    set_status_linha(status)
    sincronizar_monitor()


def main():
    inicializar_banco()

    status_banco = get_status_linha()
    if status_banco and status_banco.get("status") in ("rodando", "parada"):
        status = status_banco["status"].upper()
    else:
        status = "RODANDO"
        set_status_linha("rodando")
        sincronizar_monitor()

    recebendo_b = False
    ciclos_b = 0
    recebendo_sb = False
    ciclos_sb = 0
    aux = 0
    tempo = 0
    ultimo_inicio_b = 0

    print("Monitor iniciado. Pressione 'b' para simular o sensor.")
    print("Pressione ESC para sair.")

    while True:
        ciclo_limite_sem_b = get_ciclo_limite_sem_b()
        ciclo_limite_com_b = get_ciclo_limite_com_b()

        agora = time.time()

        recebeu_b = False
        while msvcrt.kbhit():
            tecla = msvcrt.getwch()

            if tecla == "\x1b":
                print("Encerrando monitor...")
                return

            if tecla.lower() == "b":
                recebeu_b = True

        # Recebendo B
        if (recebeu_b == True) & (recebendo_b == False):
            recebendo_b = True
            ciclos_b = 0
            ciclos_sb = 0
            tempo = agora - ultimo_inicio_b
            ultimo_inicio_b = agora

        elif (recebeu_b == True) & (recebendo_b == True):
            recebendo_b = True
            ciclos_b = ciclos_b + 1
            ciclos_sb = 0

        # Sem receber B
        elif (recebeu_b == False) & (recebendo_b == True):
            recebendo_b = False
            recebendo_sb = True
            ciclos_sb = 0
            ciclos_b = 0

        elif (recebeu_b == False) & (recebendo_b == False):
            recebendo_b = False
            recebendo_sb = True
            ciclos_sb = ciclos_sb + 1
            ciclos_b = 0

        if (ciclos_b > ciclo_limite_com_b) or (ciclos_sb > ciclo_limite_sem_b):
            if status == "RODANDO":
                status = "PARADA"
                avisa_aplicacao("parada")
            print(status)

        else:
            if status == "PARADA":
                status = "RODANDO"
                avisa_aplicacao("rodando")
            print(status)

        time.sleep(0.5)


if __name__ == "__main__":
    main()