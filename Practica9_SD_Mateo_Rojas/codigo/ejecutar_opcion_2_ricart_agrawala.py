# Ejecuta directamente la opción 2 del menú (sin escribir en la terminal).
from algoritmos_exclusion import *

if __name__ == '__main__':
    print("--- Práctica de Exclusión Mutua Distribuida ---")
    print("Opción 2 seleccionada")
    num_nodes = 3
    queues = [Queue() for _ in range(num_nodes)]
    nodes = [Process(target=ricart_agrawala_node, args=(i, queues, num_nodes)) for i in range(num_nodes)]
    for n in nodes: n.start()
    for n in nodes: n.join()
