#!/usr/bin/env python3
"""
nodo.py - Practica 8 (Sistemas Distribuidos, UNL)
Sincronizacion de relojes con panel en vivo en la terminal.

Algoritmos:  cristian | berkeley | lamport | vectores
Cada maquina ejecuta este mismo programa con su numero de nodo:

    python3 nodo.py --id 1 --alg cristian            # PC1 = servidor / coordinador
    python3 nodo.py --id 2 --alg cristian --offset -300 --deriva 3000
    python3 nodo.py --id 3 --alg cristian --offset 120  --deriva -2000

El panel muestra:
  - NOW: la hora del reloj del nodo (se actualiza sola y cambia cuando el
    algoritmo la ajusta).
  - El estado de los 3 nodos (ACTIVO / CAIDO) segun los latidos (heartbeat)
    que se envian cada segundo. Si se apaga una VM, los demas la marcan CAIDO.
  - Los ultimos eventos del algoritmo.

Todo queda tambien en logs/<alg>_PC<id>.log y logs/<alg>_PC<id>.csv
Solo usa la libreria estandar de Python 3.
"""
import argparse
import csv
import datetime
import json
import os
import platform
import random
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections import deque

PUERTO = {"cristian": 5000, "berkeley": 5001, "lamport": 5002, "vectores": 5003, "latido": 5009}
LATIDO_CADA = 1.0       # s
CAIDO_TRAS = 5.0        # s sin latidos -> CAIDO
TIMEOUT_RED = 1.5       # s

# ----------------------------------------------------------------- colores
VERDE, ROJO, AMARILLO, CIAN, GRIS, NEGRITA, FIN = (
    "\033[32m", "\033[31m", "\033[33m", "\033[36m", "\033[90m", "\033[1m", "\033[0m")


# En la consola de texto de una VM (TERM=linux) se usan simbolos ASCII
ASCII = os.environ.get("TERM", "") == "linux" or os.environ.get("P8_ASCII") == "1"
OK_SIM, CAIDO_SIM, SEP = ("*", "X", "-") if ASCII else ("●", "✖", "·")


def fmt(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%H:%M:%S.%f")[:-3]


def cargar_nodos(ruta):
    with open(ruta, encoding="utf-8") as f:
        return {int(k): v for k, v in json.load(f).items()}


def comparar_vectores(a, b):
    """'->' a antes que b, '<-' b antes que a, '==' iguales, '||' concurrentes"""
    le = all(x <= y for x, y in zip(a, b))
    ge = all(x >= y for x, y in zip(a, b))
    if le and ge:
        return "=="
    if le:
        return "->"
    if ge:
        return "<-"
    return "||"


# ================================================================= reloj
class Reloj:
    """Reloj fisico simulado: hora del sistema + desfase + deriva.

    offset : desfase inicial en segundos (ej. -300 = 5 min atrasado)
    deriva : ppm (partes por millon). 3000 ppm = se adelanta 3 ms por segundo.
             Sirve para que en el video se vea que el reloj se desvia solo
             y que el algoritmo lo vuelve a corregir.
    aplicar: si es True, los ajustes cambian tambien la hora del SO (sudo date).
    """

    def __init__(self, offset=0.0, deriva=0.0, aplicar=False):
        self.offset = float(offset)
        self.deriva = float(deriva) * 1e-6
        self.t0 = time.time()
        self.aplicar = aplicar
        self.lock = threading.Lock()
        self.total_ajustado = 0.0

    def ahora(self):
        r = time.time()
        with self.lock:
            return r + self.offset + (r - self.t0) * self.deriva

    def ajustar(self, delta):
        with self.lock:
            self.offset += delta
            self.total_ajustado += delta
        if self.aplicar and platform.system() == "Linux":
            subprocess.run(["sudo", "date", "-s", "@%.6f" % (time.time() + delta)],
                           capture_output=True)
            with self.lock:
                self.offset -= delta     # el SO ya quedo ajustado


# ================================================================= nodo
class Nodo:
    def __init__(self, a):
        self.a = a
        self.id = a.id
        self.alg = a.alg
        self.nodos = cargar_nodos(a.nodos)
        if self.id not in self.nodos:
            sys.exit(f"El nodo {self.id} no esta en {a.nodos}")
        self.ids = sorted(self.nodos)
        self.n = len(self.ids)
        # comprobar que esta es la maquina correcta y que no hay otro nodo corriendo
        self.sock_latido = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock_latido.bind((self.nodos[self.id], PUERTO["latido"]))
        except OSError as e:
            ip = self.nodos[self.id]
            if e.errno == 98:
                sys.exit(f"\n[ERROR] El puerto {PUERTO['latido']} ya esta en uso: hay OTRO nodo corriendo "
                         f"en esta maquina.\n        Cierralo con Ctrl+C en su pestana, o ejecuta: "
                         f"pkill -f nodo.py\n")
            sys.exit(f"\n[ERROR] Esta maquina no tiene la IP {ip} (la de PC{self.id}).\n"
                     f"        Ejecuta --id {self.id} en la maquina correcta (revisa nodos.json).\n")
        self.reloj = Reloj(a.offset, a.deriva, a.aplicar)
        self.lock = threading.Lock()
        self.eventos = deque(maxlen=a.eventos)
        self.estado_alg = ""            # linea de resumen del algoritmo
        self.inicio = time.monotonic()
        # info de los otros nodos recibida por latidos
        self.vistos = {i: None for i in self.ids if i != self.id}  # monotonic del ultimo latido
        self.info = {i: {} for i in self.ids}
        # logicos
        self.L = 0
        self.V = [0] * self.n
        self.idx = self.ids.index(self.id)
        self.ultimo_v_recibido = None
        self.concurrencias = 0
        # registros
        os.makedirs("logs", exist_ok=True)
        base = os.path.join("logs", f"{self.alg}_PC{self.id}")
        self.flog = open(base + ".log", "a", encoding="utf-8")
        nuevo = not os.path.exists(base + ".csv")
        self.fcsv = open(base + ".csv", "a", newline="", encoding="utf-8")
        self.wcsv = csv.writer(self.fcsv)
        self.csv_cabecera_pendiente = nuevo

    # ------------------------------------------------------------ utilidades
    def evento(self, texto, color=""):
        linea = f"[{fmt(self.reloj.ahora())}] {texto}"
        with self.lock:
            self.eventos.append((color, linea))
        self.flog.write(linea + "\n")
        self.flog.flush()
        if self.a.sin_panel:
            print(linea, flush=True)

    def fila_csv(self, cabecera, fila):
        if self.csv_cabecera_pendiente:
            self.wcsv.writerow(cabecera)
            self.csv_cabecera_pendiente = False
        self.wcsv.writerow(fila)
        self.fcsv.flush()

    def activo(self, i):
        if i == self.id:
            return True
        t = self.vistos.get(i)
        return t is not None and time.monotonic() - t < CAIDO_TRAS

    def activos_otros(self):
        return [i for i in self.ids if i != self.id and self.activo(i)]

    def hilo(self, f, *args):
        threading.Thread(target=f, args=args, daemon=True).start()

    # ------------------------------------------------------------ latidos
    def latidos(self):
        s = self.sock_latido
        estaba = {}

        def emisor():
            while True:
                msg = {"tipo": "LATIDO", "id": self.id, "reloj": self.reloj.ahora(),
                       "L": self.L, "V": self.V}
                for i in self.ids:
                    if i != self.id:
                        try:
                            s.sendto(json.dumps(msg).encode(), (self.nodos[i], PUERTO["latido"]))
                        except OSError:
                            pass
                time.sleep(LATIDO_CADA)

        def vigilante():
            while True:
                for i in self.vistos:
                    act = self.activo(i)
                    if estaba.get(i) is not None and estaba[i] != act:
                        if act:
                            self.evento(f"PC{i} ACTIVO (recibo sus latidos)", VERDE)
                        else:
                            self.evento(f"PC{i} CAIDO (sin latidos hace {CAIDO_TRAS:.0f} s)", ROJO)
                    estaba[i] = act
                time.sleep(0.5)

        self.hilo(emisor)
        self.hilo(vigilante)
        while True:
            datos, _ = s.recvfrom(4096)
            try:
                m = json.loads(datos.decode())
            except ValueError:
                continue
            i = m.get("id")
            if i in self.vistos:
                self.vistos[i] = time.monotonic()
                self.info[i] = {"reloj": m["reloj"], "mi_hora": self.reloj.ahora(),
                                "L": m.get("L"), "V": m.get("V")}

    # ============================================================ CRISTIAN
    def cristian(self):
        srv = self.a.servidor
        proto = self.a.proto
        if self.id == srv:
            self.estado_alg = f"Servidor de tiempo ({proto.upper()}) esperando solicitudes"
            if proto == "udp":
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.bind((self.nodos[self.id], PUERTO["cristian"]))
                while True:
                    _, addr = s.recvfrom(1024)
                    t2 = self.reloj.ahora()
                    s.sendto(json.dumps({"t2": t2}).encode(), addr)
                    self.evento(f"Solicitud de {self.nombre(addr[0])} -> envio t2={fmt(t2)}")
            else:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind((self.nodos[self.id], PUERTO["cristian"]))
                s.listen(8)
                while True:
                    c, addr = s.accept()
                    with c:
                        c.settimeout(TIMEOUT_RED)
                        try:
                            c.recv(1024)
                            t2 = self.reloj.ahora()
                            c.sendall((json.dumps({"t2": t2}) + "\n").encode())
                            self.evento(f"Solicitud TCP de {self.nombre(addr[0])} -> t2={fmt(t2)}")
                        except OSError:
                            pass

        # ---- cliente
        self.estado_alg = f"Cliente: sincroniza con PC{srv} cada {self.a.periodo:.0f} s"
        time.sleep(2)
        rep = 0
        while True:
            rep += 1
            try:
                t1 = self.reloj.ahora()
                p1 = time.perf_counter()
                if proto == "udp":
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    s.settimeout(TIMEOUT_RED)
                    s.sendto(b'{"tipo":"PEDIR_HORA"}', (self.nodos[srv], PUERTO["cristian"]))
                    datos, _ = s.recvfrom(1024)
                else:
                    s = socket.create_connection((self.nodos[srv], PUERTO["cristian"]), TIMEOUT_RED)
                    t1 = self.reloj.ahora()
                    p1 = time.perf_counter()
                    s.sendall(b'{"tipo":"PEDIR_HORA"}\n')
                    datos = s.makefile("rb").readline()
                rtt = time.perf_counter() - p1
                s.close()
                t3 = t1 + rtt
                t2 = json.loads(datos.decode())["t2"]
                delay = rtt / 2
                nuevo = t2 + delay
                ajuste = nuevo - t3
                self.reloj.ajustar(ajuste)
                self.estado_alg = (f"Ultima sync: RTT={rtt*1000:.3f} ms  Delay={delay*1000:.3f} ms  "
                                   f"ajuste={ajuste:+.6f} s")
                self.evento(f"RTT={rtt*1000:.3f}ms ajuste={ajuste:+.6f}s Nuevo=t2+RTT/2={fmt(nuevo)} "
                            f"| t1={fmt(t1)} t2={fmt(t2)} t3={fmt(t3)}", CIAN)
                self.fila_csv(["rep", "proto", "t1", "t2", "t3", "rtt_ms", "delay_ms", "ajuste_s"],
                              [rep, proto, f"{t1:.6f}", f"{t2:.6f}", f"{t3:.6f}",
                               f"{rtt*1000:.3f}", f"{delay*1000:.3f}", f"{ajuste:.6f}"])
            except (OSError, ValueError):
                self.estado_alg = f"Servidor PC{srv} NO responde: el reloj no se puede sincronizar"
                self.evento(f"Servidor PC{srv} no responde; el reloj sigue desviandose", ROJO)
            time.sleep(self.a.periodo)

    # ============================================================ BERKELEY
    def berkeley(self):
        coord = self.a.coordinador
        if self.id != coord:
            self.estado_alg = f"Esclavo: espera ordenes del coordinador PC{coord}"
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((self.nodos[self.id], PUERTO["berkeley"]))
            s.listen(4)
            while True:
                c, addr = s.accept()
                self.hilo(self.berkeley_atender, c)

        self.estado_alg = f"Coordinador: ronda cada {self.a.periodo:.0f} s"
        time.sleep(3)
        ronda = 0
        while True:
            ronda += 1
            self.berkeley_ronda(ronda)
            time.sleep(self.a.periodo)

    def berkeley_atender(self, c):
        with c:
            f = c.makefile("rwb")
            try:
                for linea in f:
                    m = json.loads(linea.decode())
                    if m["tipo"] == "PEDIR_HORA":
                        h = self.reloj.ahora()
                        f.write((json.dumps({"hora": h}) + "\n").encode())
                        f.flush()
                        self.evento(f"Coordinador pide la hora -> respondo {fmt(h)}")
                    elif m["tipo"] == "AJUSTE":
                        self.reloj.ajustar(m["segundos"])
                        f.write((json.dumps({"hora": self.reloj.ahora()}) + "\n").encode())
                        f.flush()
                        self.estado_alg = f"Ultimo ajuste recibido: {m['segundos']:+.6f} s"
                        self.evento(f"Orden: 'ajusta tu reloj sumando {m['segundos']:+.6f} s'", CIAN)
            except (OSError, ValueError):
                pass

    def berkeley_ronda(self, ronda):
        resultados = {}
        conexiones = {}

        def preguntar(i):
            try:
                c = socket.create_connection((self.nodos[i], PUERTO["berkeley"]), TIMEOUT_RED)
                c.settimeout(TIMEOUT_RED)
                f = c.makefile("rwb")
                p1 = time.perf_counter()
                f.write(b'{"tipo":"PEDIR_HORA"}\n')
                f.flush()
                h = json.loads(f.readline().decode())["hora"]
                rtt = time.perf_counter() - p1
                est = h + rtt / 2
                resultados[i] = (est - self.reloj.ahora(), rtt)
                conexiones[i] = (c, f)
            except (OSError, ValueError, KeyError):
                resultados[i] = None

        hilos = [threading.Thread(target=preguntar, args=(i,)) for i in self.ids if i != self.id]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()

        diffs = {self.id: 0.0}
        caidos = []
        for i, r in sorted(resultados.items()):
            if r is None:
                caidos.append(i)
            else:
                diffs[i] = r[0]
        if self.a.umbral is not None:
            diffs = {i: d for i, d in diffs.items() if abs(d) <= self.a.umbral}
        prom = sum(diffs.values()) / len(diffs)
        self.evento(f"Ronda {ronda}: " + "  ".join(
            f"PC{i} d={d:+.3f}s" + (f" RTT={resultados[i][1]*1000:.1f}ms" if i in resultados else "")
            for i, d in sorted(diffs.items())) + f"  -> promedio {prom:+.3f} s", CIAN)
        if caidos:
            self.evento("No responden (se excluyen del promedio): " +
                        ", ".join(f"PC{i}" for i in caidos), ROJO)
        for i, (c, f) in conexiones.items():
            if i not in diffs:
                c.close()
                continue
            aj = prom - diffs[i]
            try:
                f.write((json.dumps({"tipo": "AJUSTE", "segundos": aj}) + "\n").encode())
                f.flush()
                f.readline()
            except OSError:
                pass
            c.close()
            self.fila_csv(["ronda", "pc", "diferencia_s", "rtt_ms", "ajuste_s"],
                          [ronda, i, f"{diffs[i]:.6f}", f"{resultados[i][1]*1000:.3f}", f"{aj:.6f}"])
        self.reloj.ajustar(prom)
        self.fila_csv(["ronda", "pc", "diferencia_s", "rtt_ms", "ajuste_s"],
                      [ronda, self.id, "0", "0", f"{prom:.6f}"])
        vivos = len(diffs)
        self.estado_alg = (f"Ronda {ronda}: promedio de {vivos} relojes = {prom:+.6f} s; "
                           f"{len(caidos)} nodo(s) sin respuesta")

    # ============================================================ LAMPORT
    def lamport(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind((self.nodos[self.id], PUERTO["lamport"]))
        self.sock_logico = s
        self.hilo(self.envios_automaticos)
        self.estado_alg = "Chat con relojes de Lamport (envios automaticos)"
        while True:
            datos, _ = s.recvfrom(4096)
            m = json.loads(datos.decode())
            with self.lock:
                antes = self.L
                self.L = max(self.L, m["L"]) + 1
                L = self.L
            self.evento(f"RECIBO de PC{m['origen']} '{m['texto']}' L_msg={m['L']} -> "
                        f"L=max({antes},{m['L']})+1={L}", CIAN)
            self.fila_csv(["tipo", "otro", "L_msg", "L"], ["recepcion", m["origen"], m["L"], L])

    # ============================================================ VECTORES
    def vectores(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind((self.nodos[self.id], PUERTO["vectores"]))
        self.sock_logico = s
        self.hilo(self.envios_automaticos)
        self.estado_alg = "Relojes vectoriales (envios automaticos)"
        while True:
            datos, _ = s.recvfrom(4096)
            m = json.loads(datos.decode())
            with self.lock:
                antes = list(self.V)
                self.V = [max(w, v) for w, v in zip(self.V, m["V"])]
                self.V[self.idx] += 1
                V = list(self.V)
                previo = self.ultimo_v_recibido
                self.ultimo_v_recibido = (m["origen"], m["V"])
            self.evento(f"RECIBO de PC{m['origen']} V_msg={m['V']} W={antes} -> {V}", CIAN)
            self.fila_csv(["tipo", "otro", "V_msg", "V"], ["recepcion", m["origen"], m["V"], V])
            if previo and previo[0] != m["origen"]:
                rel = comparar_vectores(previo[1], m["V"])
                if rel == "||":
                    self.concurrencias += 1
                    self.evento(f"CONCURRENTES: msg PC{previo[0]} {previo[1]} || "
                                f"msg PC{m['origen']} {m['V']}", AMARILLO)
                else:
                    self.evento(f"Causalidad: msg PC{previo[0]} {previo[1]} {rel} "
                                f"msg PC{m['origen']} {m['V']}")

    # ------------------------------------------------------------ envios
    def enviar_logico(self, destino, texto):
        with self.lock:
            if self.alg == "lamport":
                self.L += 1
                msg = {"origen": self.id, "L": self.L, "texto": texto}
                marca = f"L={self.L}"
            else:
                self.V[self.idx] += 1
                msg = {"origen": self.id, "V": list(self.V), "texto": texto}
                marca = f"V={self.V}"
        self.sock_logico.sendto(json.dumps(msg).encode(),
                                (self.nodos[destino], PUERTO[self.alg]))
        self.evento(f"ENVIO a PC{destino} '{texto}' {marca}")
        self.fila_csv(["tipo", "otro", "marca", ""], ["envio", destino, marca, ""])

    def evento_local(self):
        with self.lock:
            if self.alg == "lamport":
                self.L += 1
                marca = f"L={self.L}"
            else:
                self.V[self.idx] += 1
                marca = f"V={self.V}"
        self.evento(f"Evento LOCAL {marca}", GRIS)

    def envios_automaticos(self):
        frases = ["hola", "como van?", "ya sincronice", "probando", "ok", "listo"]
        time.sleep(4)
        if self.a.escenario and self.alg == "vectores":
            # escenario de la guia: PC2 -> PC3 y mientras viaja PC1 -> PC3
            if self.id == 1:
                self.evento_local()
                time.sleep(0.05)
                self.enviar_logico(3, "hola desde PC1")
            elif self.id == 2:
                self.enviar_logico(3, "hola desde PC2")
            time.sleep(6)
        enviados = 0
        while self.a.mensajes == 0 or enviados < self.a.mensajes:
            time.sleep(random.uniform(2.5, 6.0))
            if random.random() < 0.25:
                self.evento_local()
            otros = self.activos_otros()
            if not otros:
                self.evento("No hay otros nodos activos; no envio", GRIS)
                continue
            self.enviar_logico(random.choice(otros), random.choice(frases))
            enviados += 1

    # ------------------------------------------------------------ panel
    def nombre(self, ip):
        for i, v in self.nodos.items():
            if v == ip:
                return f"PC{i}"
        return ip

    def rol(self, i):
        if self.alg == "cristian":
            return "servidor" if i == self.a.servidor else "cliente"
        if self.alg == "berkeley":
            return "coordinad." if i == self.a.coordinador else "esclavo"
        return "par"

    def panel(self):
        sys.stdout.write("\033[2J")
        while True:
            ancho = max(60, min(shutil.get_terminal_size((100, 30)).columns, 110))
            now = self.reloj.ahora()
            real = time.time()
            out = []
            titulo = f" PRACTICA 8 {SEP} PC{self.id} ({self.nodos[self.id]}) {SEP} {self.alg.upper()} "
            out.append(NEGRITA + titulo.center(ancho, "=") + FIN)
            out.append(f"  {NEGRITA}NOW{FIN} (reloj del nodo): {NEGRITA}{VERDE}{fmt(now)}{FIN}"
                       f"   hora del sistema: {fmt(real)}")
            out.append(f"  dif. con el sistema: {now - real:+.3f} s  deriva: {self.a.deriva:+.0f} ppm"
                       f"  ajustado: {self.reloj.total_ajustado:+.3f} s")
            if self.alg == "lamport":
                out.append(f"  {NEGRITA}Reloj de Lamport L = {self.L}{FIN}")
            elif self.alg == "vectores":
                out.append(f"  {NEGRITA}Vector V = {self.V}{FIN}   concurrencias detectadas: "
                           f"{self.concurrencias}")
            out.append("")
            out.append(NEGRITA + " NODOS ".center(ancho, "-") + FIN)
            for i in self.ids:
                ip = self.nodos[i]
                if i == self.id:
                    est = f"{VERDE}{OK_SIM} ACTIVO (yo){FIN}"
                    extra = ""
                elif self.activo(i):
                    inf = self.info.get(i, {})
                    dif = (inf["reloj"] - inf["mi_hora"]) if "reloj" in inf else 0.0
                    est = f"{VERDE}{OK_SIM} ACTIVO{FIN}"
                    extra = f"  reloj {fmt(inf['reloj']) if 'reloj' in inf else '--'} dif {dif:+.3f}s"
                    if self.alg == "lamport":
                        extra += f"  L={inf.get('L')}"
                    elif self.alg == "vectores":
                        extra += f"  V={inf.get('V')}"
                else:
                    t = self.vistos.get(i)
                    hace = f"hace {time.monotonic() - t:.0f} s" if t else "nunca visto"
                    est = f"{ROJO}{CAIDO_SIM} CAIDO{FIN}"
                    extra = f"  {GRIS}sin latidos ({hace}){FIN}"
                out.append(f"  PC{i} {ip:<15} {self.rol(i):<11}{est}{extra}")
            out.append("")
            out.append(NEGRITA + " ALGORITMO ".center(ancho, "-") + FIN)
            out.append("  " + self.estado_alg)
            out.append("")
            out.append(NEGRITA + " ULTIMOS EVENTOS ".center(ancho, "-") + FIN)
            with self.lock:
                ev = list(self.eventos)
            for color, linea in ev:
                if len(linea) > ancho - 3:
                    linea = linea[:ancho - 6] + "..."
                out.append("  " + (color + linea + FIN if color else linea))
            out.append(GRIS + f"  (Ctrl+C para salir - log: logs/{self.alg}_PC{self.id}.log)" + FIN)
            # sin parpadeo: cursor al inicio, se borra el resto de cada linea
            sys.stdout.write("\033[H" + "\n".join(x + "\033[K" for x in out) + "\n\033[J")
            sys.stdout.flush()
            time.sleep(self.a.refresco)

    # ------------------------------------------------------------ arranque
    def correr(self):
        self.evento(f"Inicio PC{self.id} alg={self.alg} offset={self.a.offset:+.3f}s "
                    f"deriva={self.a.deriva:+.0f}ppm nodos={self.nodos}")
        self.hilo(self.latidos)
        self.hilo(getattr(self, self.alg))
        if self.a.sin_panel:
            while True:
                time.sleep(1)
        else:
            self.panel()


def main():
    p = argparse.ArgumentParser(description="Nodo de la Practica 8 con panel en vivo")
    p.add_argument("--id", type=int, required=True, help="numero de este nodo (1, 2, 3)")
    p.add_argument("--alg", required=True, choices=["cristian", "berkeley", "lamport", "vectores"])
    p.add_argument("--nodos", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "nodos.json"))
    p.add_argument("--offset", type=float, default=0.0, help="desfase inicial (s), ej. -300")
    p.add_argument("--deriva", type=float, default=0.0, help="deriva del reloj en ppm, ej. 3000")
    p.add_argument("--aplicar", action="store_true", help="ajustar tambien la hora del SO (sudo)")
    p.add_argument("--periodo", type=float, default=10.0, help="segundos entre sincronizaciones")
    p.add_argument("--proto", choices=["udp", "tcp"], default="udp", help="Cristian: UDP o TCP")
    p.add_argument("--servidor", type=int, default=1, help="Cristian: nodo servidor")
    p.add_argument("--coordinador", type=int, default=1, help="Berkeley: nodo coordinador")
    p.add_argument("--umbral", type=float, default=None, help="Berkeley: ignorar diferencias > umbral (s)")
    p.add_argument("--mensajes", type=int, default=0, help="Lamport/Vectores: max. envios (0 = sin limite)")
    p.add_argument("--escenario", action="store_true",
                   help="Vectores: al inicio PC2->PC3 y PC1->PC3 (concurrencia de la guia)")
    p.add_argument("--eventos", type=int, default=12, help="eventos visibles en el panel")
    p.add_argument("--refresco", type=float, default=0.25, help="refresco del panel (s)")
    p.add_argument("--sin-panel", action="store_true", help="solo imprime eventos, sin panel")
    a = p.parse_args()
    try:
        Nodo(a).correr()
    except KeyboardInterrupt:
        print(FIN + "\nNodo detenido.")


if __name__ == "__main__":
    main()
