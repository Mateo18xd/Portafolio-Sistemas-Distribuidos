
import sys, time, random
from multiprocessing import Process, Queue
from algoritmos_exclusion import execute_critical_section

ROUNDS = 3

def nodo_justo(node_id, queues, n, initial_token=False, T0=0):
    has_token = initial_token
    for r in range(ROUNDS):
        if not has_token:
            if queues[node_id].get() == "TOKEN":
                has_token = True
        want_cs = True if node_id == 0 else random.choice([True, True, False])
        if want_cs:
            print(f"[Anillo-A] t={time.time()-T0:5.1f}s Nodo {node_id} tiene el token (ronda {r+1})", flush=True)
            execute_critical_section(node_id, "Anillo-A")
            if node_id == 0:
                time.sleep(2)  # el Nodo 0 alarga su estancia en la SC
        has_token = False
        nxt = (node_id + 1) % n
        queues[nxt].put("TOKEN")
        print(f"[Anillo-A] Nodo {node_id} pasa Token a Nodo {nxt}", flush=True)
        time.sleep(0 if node_id == 0 else 0.1)  # el Nodo 0 vuelve a pedir de inmediato

def nodo_codicioso(node_id, queues, n, initial_token=False, T0=0):
    has_token = initial_token
    for r in range(ROUNDS):
        if not has_token:
            if queues[node_id].get() == "TOKEN":
                has_token = True
        if node_id == 0:
            # MODIFICACIÓN: mientras quiera la SC, el Nodo 0 retiene el token
            for k in range(6):
                print(f"[Anillo-B] t={time.time()-T0:5.1f}s Nodo 0 vuelve a entrar (acceso {k+1}) sin soltar el token", flush=True)
                execute_critical_section(0, "Anillo-B")
            print("[Anillo-B] Nodo 0 por fin suelta el token", flush=True)
        else:
            print(f"[Anillo-B] t={time.time()-T0:5.1f}s Nodo {node_id} recibe el token", flush=True)
            execute_critical_section(node_id, "Anillo-B")
        has_token = False
        nxt = (node_id + 1) % n
        queues[nxt].put("TOKEN")
        print(f"[Anillo-B] Nodo {node_id} pasa Token a Nodo {nxt}", flush=True)
        if node_id == 0:
            break

def main(variante):
    target = nodo_justo if variante == "A" else nodo_codicioso
    print(f"--- Experimento de inanición: variante {variante} ---", flush=True)
    T0 = time.time()
    qs = [Queue() for _ in range(3)]
    ps = [Process(target=target, args=(i, qs, 3, i == 0, T0)) for i in range(3)]
    for p in ps: p.start()
    for p in ps: p.join(timeout=15)
    for p in ps:
        if p.is_alive():
            p.terminate()
            print(f"Proceso {ps.index(p)} detenido: seguía esperando el token.", flush=True)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "A")
