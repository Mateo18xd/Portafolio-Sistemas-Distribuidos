<p align="center"><img src="../assets/encabezado11.svg" alt="APE 11" width="100%"></p>

<p align="center">
<img src="../assets/java.svg" alt="Java"> <img src="../assets/spring.svg" alt="Spring Boot"> <img src="../assets/docker.svg" alt="Docker"> <img src="../assets/individual.svg" alt="Individual"> <a href="APE11_MATEO_ROJAS.pdf"><img src="../assets/pdf.svg" alt="PDF"></a> <a href="../README.md"><img src="../assets/inicio.svg" alt="Volver al inicio"></a>
</p>

# Práctica 11 (APE 11): tolerancia a fallas bizantinas (BFT)

**Sistemas Distribuidos · 6.º ciclo "A" · Universidad Nacional de Loja**
Estudiante: Mateo Rojas · Docente: Ing. José O. Guamán Q.

Simulación de un **consenso con fallas bizantinas** sobre el e-commerce distribuido del curso
(microservicios Spring Boot, API Gateway, RabbitMQ, PostgreSQL y frontend React).
Los nodos votan la decisión **"Aprobar Transacción"** y se comprueba en la práctica la condición
**N ≥ 3f + 1**: con N nodos solo se pueden tolerar f nodos bizantinos si se cumple esa desigualdad.

Código completo del e-commerce (rama `ape11-bft`):
https://github.com/Mateo18xd/Comercio-Electr-nico-Distribuido/tree/ape11-bft

## Estructura

| Carpeta | Contenido |
|---|---|
| `codigo/ConsensoBftController.java` | Controlador de la simulación, en `ms-ordenes` (paquete `com.ecommerce.ordenes.controller`) |
| `scripts/encender.sh` | Enciende contenedores (PostgreSQL, RabbitMQ, MailHog), los 6 servicios Java y el frontend |
| `scripts/apagar.sh` | Apaga todo sin borrar contenedores, volúmenes ni datos |
| `vscode/tasks.json` | Tareas de VS Code: una por figura, cada una en su propia terminal |
| `APE11_MATEO_ROJAS.pdf` | Informe de la práctica en PDF |
| `informe/APE11_informe.md` | Informe de la práctica (metodología, resultados, preguntas de control) |
| `resultados/figuraN_*.txt` | Salida real de cada figura en la terminal |
| `resultados/json/` | Respuestas JSON de `/ordenes/bft/simular` para cada caso |

## Cómo funciona la simulación

- **Nodos con N = 4:** Catálogo, Carrito, Notificaciones y Órdenes (coordinador fijo, honesto).
  Con N = 7 se agregan Usuarios, Gateway y Catálogo-2.
- **Bizantinos:** Carrito (f ≥ 1) y Notificaciones (f = 2).
- **Quórum:** `N − ⌊(N − 1)/3⌋` → 3 con N = 4 y 5 con N = 7 (equivale a 2f + 1).
- **Votos (líneas 60–73):** los honestos envían siempre SI. Cada bizantino elige votos al azar y luego
  fuerza un SI a un honesto y un NO a otro, de modo que siempre se contradice.
- **Decisión de cada honesto:** APROBADA si SI ≥ quórum, RECHAZADA si NO ≥ quórum, si no SIN DECISIÓN.
- **Consenso:** todos los honestos llegan a la misma decisión y no es SIN DECISIÓN.
- **Semilla fija** `new Random(11)`: la misma URL siempre devuelve los mismos votos.
- Los votos se simulan en memoria dentro de `ms-ordenes`; no se tocan órdenes, stock, bases ni colas.

| Endpoint (vía gateway, puerto 8080) | Respuesta |
|---|---|
| `/ordenes/bft/simular?n=4&f=2&rondas=5` | JSON con votos, decisiones e inconsistencias por ronda |
| `/ordenes/bft/panel` | Página HTML con botones 0, 1 y 2 bizantinos y Comparar |

## Uso

Desde la carpeta `ecommerce-distribuido/` del repositorio del e-commerce (con `.env` copiado de
`.env.example`, Docker y JDK 21):

```bash
bash encender.sh     # contenedores + servicios en orden (espera "Started") + frontend
curl -s "http://localhost:8080/ordenes/bft/simular?n=4&f=2&rondas=100" | jq .porcentaje   # 55
bash apagar.sh       # apaga todo sin borrar datos
```

Para las capturas: copiar `vscode/tasks.json` a `.vscode/tasks.json` y en VS Code
`Ctrl+Shift+P → Tasks: Run Task → APE11 TODAS LAS FIGURAS`.

| Figura | Contenido | Archivo de resultado |
|---|---|---|
| 1 | `ms-ordenes` en ejecución (`Started OrdenesApplication`) | `figura1_ms-ordenes.txt` |
| 2 | Usuario Mateo Rojas y sus órdenes CONFIRMADA (psql) | `figura2_usuario_ordenes.txt` |
| 3 | Simulación con 0 bizantinos | `figura3_0_bizantinos.txt` |
| 4 | Código del nodo bizantino (líneas 60–73) | `figura4_codigo_bizantino.txt` |
| 5 | 2 bizantinos, ronda 1, con inconsistencias | `figura5_2biz_ronda1.txt` |
| 6 | 2 bizantinos, rondas 2 a 5 | `figura6_2biz_rondas2a5.txt` |
| 7 | 1 bizantino, 5 rondas | `figura7_1_bizantino.txt` |
| 8 | Comparación de 100 rondas por caso | `figura8_comparacion.txt` |

## Resultados principales

| N | f | 3f + 1 | ¿N ≥ 3f + 1? | Quórum | Rondas con consenso |
|---|---|---|---|---|---|
| 4 | 0 | 1 | Cumple | 3 | **100 %** |
| 4 | 1 | 4 | Cumple | 3 | **100 %** |
| 4 | 2 | 7 | No cumple | 3 | **55 %** (45 rondas SIN CONSENSO) |
| 7 | 2 | 7 | Cumple | 5 | **100 %** |

- **N = 4, f = 1:** los 3 honestos aportan 3 SI, que ya es el quórum; el bizantino no rompe el acuerdo.
- **N = 4, f = 2:** solo quedan 2 honestos (2 SI) y cada uno depende de un SI bizantino. En la ronda 1
  los dos bizantinos enviaron NO a Catálogo y SI a Órdenes: Órdenes vio 4/0 y aprobó, Catálogo vio 2/2
  y quedó SIN DECISIÓN → **SIN CONSENSO**. En 5 rondas hubo consenso en 4 (80 %).
- **N = 7, f = 2:** los 5 honestos alcanzan el quórum de 5 por sí solos → 100 %.

## Limitaciones

- Los votos se simulan en un solo proceso (`ms-ordenes`); no hay mensajes reales entre servicios ni firmas.
- El coordinador es fijo y se asume honesto; no se ejecuta el algoritmo Bully.
- Los honestos siempre votan SI, por eso el fallo aparece como "aprobado / sin decisión" y nunca como RECHAZADA.
