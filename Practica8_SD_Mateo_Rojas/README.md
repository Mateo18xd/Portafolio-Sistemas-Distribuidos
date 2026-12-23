<p align="center"><img src="../assets/encabezado8.svg" alt="APE 8" width="100%"></p>

<p align="center">
<img src="../assets/python.svg" alt="Python"> <img src="../assets/virtualbox.svg" alt="VirtualBox"> <img src="../assets/individual.svg" alt="Individual"> <a href="APE8_MATEO_ROJAS.pdf"><img src="../assets/pdf.svg" alt="PDF"></a> <a href="../README.md"><img src="../assets/inicio.svg" alt="Volver al inicio"></a>
</p>

# Práctica 8: sincronización de relojes en sistemas distribuidos

**Sistemas Distribuidos · 6.º ciclo "A" · Universidad Nacional de Loja**
Estudiante: Mateo Rojas · Docente: Ing. José O. Guamán Q.

Implementación de los algoritmos de **Cristian**, **Berkeley**, **Lamport** y **vectores de tiempo**
en tres máquinas: un anfitrión Ubuntu (PC1) y dos máquinas virtuales Ubuntu Server sin entorno gráfico
(PC2 y PC3) conectadas en modo *bridge*. Cada nodo muestra en la terminal un panel en vivo con la hora
**NOW**, el estado de los tres nodos (ACTIVO / CAÍDO) y los eventos del algoritmo.

## Estructura

| Carpeta | Contenido |
|---|---|
| `codigo/nodo.py` | Programa único con los 4 algoritmos y el panel (solo librería estándar de Python 3) |
| `codigo/nodos.json` | IPs de los tres nodos |
| `vms/montar_vms.sh` | Crea las 2 VMs en VirtualBox (Ubuntu Server 24.04 cloud, 1 GB RAM, bridge) |
| `vms/capturar.sh` | Captura con `tcpdump` en las 3 máquinas a la vez |
| `vms/todo.sh` | Ejecuta automáticamente Berkeley, Lamport, Vectores, Cristian con jitter y la caída de un nodo |
| `APE8_MATEO_ROJAS.pdf` | Informe de la práctica |
| `resultados/` | Capturas `.pcap` y logs de las pruebas |

## Uso

```bash
./vms/montar_vms.sh                 # una sola vez: crea las VMs y escribe codigo/nodos.json
cd codigo
python3 nodo.py --id 1 --alg cristian                              # PC1 (anfitrión)
python3 nodo.py --id 2 --alg cristian --offset -300 --deriva 3000  # PC2 (VM)
python3 nodo.py --id 3 --alg cristian --offset 120 --deriva -2000  # PC3 (VM)
```

Algoritmos: `--alg cristian | berkeley | lamport | vectores`. Opciones útiles: `--proto tcp` (Cristian),
`--escenario` (concurrencia de la guía en vectores), `--offset` (desfase inicial en s), `--deriva` (ppm),
`--periodo` (s entre sincronizaciones). Al apagar una VM, los otros nodos la marcan **CAÍDO** a los 5 s.

### Prueba rápida en una sola máquina (Linux, sin VMs)

Usa una dirección local distinta para cada nodo. En tres terminales, desde `codigo/`:

```bash
echo '{"1":"127.0.0.1","2":"127.0.0.2","3":"127.0.0.3"}' > /tmp/local.json
python3 nodo.py --id 1 --alg berkeley --nodos /tmp/local.json
python3 nodo.py --id 2 --alg berkeley --nodos /tmp/local.json --offset 300     # terminal 2
python3 nodo.py --id 3 --alg berkeley --nodos /tmp/local.json --offset -180    # terminal 3
```

| Algoritmo | Puerto | Filtro de Wireshark |
|---|---|---|
| Cristian | 5000 UDP/TCP | `udp.port==5000 \|\| tcp.port==5000` |
| Berkeley | 5001 TCP | `tcp.port==5001` |
| Lamport | 5002 UDP | `udp.port==5002` |
| Vectores | 5003 UDP | `udp.port==5003` |
| Latidos (estado) | 5009 UDP | `udp.port==5009` |

## Resultados principales

- **Cristian:** RTT de 0.3–0.5 ms en Wireshark y 0.5–1 ms medido por la aplicación; con TCP cada
  sincronización usa 10 paquetes frente a 2 con UDP. Con jitter (40 ms ± 15 ms) un pico de 1364 ms
  produjo un ajuste erróneo de −647 ms.
- **Berkeley:** desfases de +300 s y −180 s → promedio +39.992 s; los tres relojes convergen al promedio.
- **Lamport:** `L = max(1, 6) + 1 = 7`; se observó un mensaje con L=7 enviado después de otro con L=8 (concurrencia).
- **Vectores:** `[2,0,0] || [0,1,0]` → eventos concurrentes.
- **Caída:** PC3 apagada a las 13:18:05; PC1 la marcó CAÍDO 4.8 s después y Berkeley siguió con 2 nodos.
