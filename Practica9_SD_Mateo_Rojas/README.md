<p align="center"><img src="../assets/encabezado9.svg" alt="APE 9" width="100%"></p>

<p align="center">
<img src="../assets/python.svg" alt="Python"> <img src="../assets/individual.svg" alt="Individual"> <a href="APE9_MATEO_ROJAS.pdf"><img src="../assets/pdf.svg" alt="PDF"></a> <a href="../README.md"><img src="../assets/inicio.svg" alt="Volver al inicio"></a>
</p>

# APE 9 - Exclusión mutua distribuida

**Estudiante:** Mateo Rojas

Simulación en Python de tres algoritmos de exclusión mutua distribuida: servidor centralizado, Ricart-Agrawala y
anillo de token. Cada nodo es un proceso (`multiprocessing`) y los mensajes viajan por colas. Hay 3 nodos y cada
uno intenta entrar 2 veces a la sección crítica. También incluye un experimento de inanición con el anillo de
token.

## Estructura

| Archivo (`codigo/`) | Contenido |
|---|---|
| `algoritmos_exclusion.py` | Los tres algoritmos y un menú para elegir cuál ejecutar |
| `ejecutar_opcion_1_centralizado.py` | Ejecuta el servidor centralizado sin pasar por el menú |
| `ejecutar_opcion_2_ricart_agrawala.py` | Ejecuta Ricart-Agrawala sin pasar por el menú |
| `ejecutar_opcion_3_anillo_token.py` | Ejecuta el anillo de token sin pasar por el menú |
| `experimento_inanicion.py` | Experimento de inanición en el anillo (variantes A y B) |
| `ejecutar_experimento_A.py` | Variante A: el Nodo 0 alarga su estancia, pero suelta el token |
| `ejecutar_experimento_B.py` | Variante B: el Nodo 0 retiene el token y entra 6 veces seguidas |

El informe está en `APE9_MATEO_ROJAS.pdf`.

**Cambio posterior al informe:** en Ricart-Agrawala se agregó el mensaje `DONE`. Antes, un nodo que terminaba
sus 2 accesos dejaba de responder, y si otro nodo pedía la sección crítica después, se quedaba esperando un
`REPLY` para siempre (pasó en 1 de 5 ejecuciones). Ahora cada nodo, al terminar, envía `DONE` a los demás y
sigue respondiendo `REQUEST` hasta recibir `DONE` de todos. Los `DONE` se envían una sola vez al final y no
cuentan en los 2(N-1) mensajes por acceso del algoritmo.

## Ejecución

Solo necesita Python 3, sin librerías externas (probado con Python 3.13). En Windows se usa `python` en lugar
de `python3`.

```bash
cd codigo
python3 algoritmos_exclusion.py               # menú: escribir 1, 2 o 3
python3 ejecutar_opcion_1_centralizado.py     # unos 11 segundos
python3 ejecutar_opcion_2_ricart_agrawala.py  # entre 11 y 14 segundos
python3 ejecutar_opcion_3_anillo_token.py     # entre 5 y 7 segundos
python3 ejecutar_experimento_A.py             # unos 12 segundos
python3 ejecutar_experimento_B.py             # unos 37 segundos
```

`experimento_inanicion.py` también se puede ejecutar directo: `python3 experimento_inanicion.py A` o `B`.

## Resultado esperado

Los tiempos de espera son aleatorios, así que el orden de los nodos cambia en cada ejecución.

| Programa | Resultado |
|---|---|
| Servidor centralizado | 6 entradas a la sección crítica. El servidor otorga la SC en el orden de las solicitudes y solo a un nodo a la vez |
| Ricart-Agrawala | 6 entradas. Entra primero la solicitud con menor tiempo lógico y, si empatan, el nodo de menor ID. En 30 ejecuciones seguidas todas terminaron solas, con 6 entradas y sin dos nodos adentro a la vez |
| Anillo de token | El token pasa 0 → 1 → 2 → 0. En cada uno de sus 6 turnos con el token, el nodo entra con probabilidad 2/3 (`random.choice([True, True, False])`), así que hay entre 0 y 6 entradas, 4 en promedio (en las pruebas hubo 4) |
| Experimento A | El Nodo 0 entra en las 3 rondas, pero el token sigue llegando a los Nodos 1 y 2: no hay inanición |
| Experimento B | El Nodo 0 entra 6 veces sin soltar el token. Los Nodos 1 y 2 entran recién después, y al final el programa los detiene con `Proceso 1 detenido: seguía esperando el token.` y lo mismo para el Proceso 2 |

Ejemplo de salida de Ricart-Agrawala:

```text
[R&A] Nodo 2 solicita SC (Tiempo lógico: 1)
[R&A] Nodo 1 solicita SC (Tiempo lógico: 1)
[R&A] Nodo 0 solicita SC (Tiempo lógico: 1)
[R&A]   NODO 0 ENTRANDO a la Sección Crítica...
[R&A]       NODO 0 SALIENDO de la Sección Crítica.
[R&A]   NODO 1 ENTRANDO a la Sección Crítica...
[R&A]       NODO 1 SALIENDO de la Sección Crítica.
[R&A]   NODO 2 ENTRANDO a la Sección Crítica...
[R&A]       NODO 2 SALIENDO de la Sección Crítica.
```
