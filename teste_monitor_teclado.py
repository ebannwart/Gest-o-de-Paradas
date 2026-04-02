import time
import msvcrt

from monitor import inicializar_banco, set_status_linha, sincronizar_monitor, get_status_linha, get_parada_aberta


CICLO_LIMITE_SEM_B = 5
CICLO_LIMITE_COM_B = 5


def avisa_aplicacao(status):
    set_status_linha(status)
        

def main():
    status = 'RODANDO'
    recebendo_b = False
    ciclos_b = 0
    recebendo_sb = False
    ciclos_sb = 0
    aux = 0
    tempo = 0 
    ultimo_inicio_b = 0
    
    while True:
        agora = time.time()

        recebeu_b = False
        while msvcrt.kbhit():
            tecla = msvcrt.getwch()

            if tecla.lower() == "b":
                recebeu_b = True
            

        #Recebebndo B
        if (recebeu_b == True) & (recebendo_b == False):          
            recebendo_b = True
            ciclos_b = 0
            ciclos_sb = 0
            tempo = agora-ultimo_inicio_b
            #print(tempo)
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


        if (ciclos_b > CICLO_LIMITE_COM_B) or (ciclos_sb > CICLO_LIMITE_SEM_B):
            if status == 'RODANDO':      
                status = 'PARADA'
                avisa_aplicacao('parada')
            print(status)

        else:
            if status == 'PARADA':
                status = 'RODANDO'
                avisa_aplicacao('rodando')
            print(status)
            
        
        time.sleep(0.5)     


if __name__ == "__main__":
    main()