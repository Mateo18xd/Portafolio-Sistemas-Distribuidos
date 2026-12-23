<p align="center"><img src="../assets/encabezado10.svg" alt="APE 10" width="100%"></p>

<p align="center">
<img src="../assets/java.svg" alt="Java"> <img src="../assets/individual.svg" alt="Individual"> <a href="APE10_MATEO_ROJAS.pdf"><img src="../assets/pdf.svg" alt="PDF"></a> <a href="../README.md"><img src="../assets/inicio.svg" alt="Volver al inicio"></a>
</p>

# APE 10 - Elección de coordinador con el algoritmo Bully

**Estudiante:** Mateo Rojas

Simulación en Java del algoritmo Bully. Cuando el coordinador falla, los procesos activos hacen una elección y
gana el de mayor ID.

## Estructura

| Archivo (`codigo/`) | Contenido |
|---|---|
| `Proceso.java` | Un proceso del sistema, con su ID y su estado |
| `Red.java` | Envío de mensajes entre procesos |
| `SistemaBully.java` | Algoritmo de elección |
| `Main.java` | Parte 1: creación de los procesos |
| `Parte2.java` | Parte 2: coordinador inicial y envío de mensajes |
| `Parte3.java` | Parte 3: falla del coordinador y nueva elección |
| `Parte4.java` | Parte 4: mensajes y tiempo de convergencia con 5, 10, 15 y 20 procesos |

El informe está en `APE10_MATEO_ROJAS.pdf`.

## Ejecución

Solo necesita un JDK (probado con Java 21):

```bash
cd codigo
javac -encoding UTF-8 -d out *.java
java -cp out Main
java -cp out Parte2
java -cp out Parte3
java -cp out Parte4     # tarda unos 15 segundos
```

## Resultado esperado

En la Parte 3 falla P5 y el nuevo coordinador es P4. En la Parte 4 el total de mensajes crece así:

| Procesos | ELECTION | OK | COORDINATOR | Total | Nuevo coordinador |
|---|---|---|---|---|---|
| 5 | 6 | 3 | 3 | 12 | P4 |
| 10 | 36 | 28 | 8 | 72 | P9 |
| 15 | 91 | 78 | 13 | 182 | P14 |
| 20 | 171 | 153 | 18 | 342 | P19 |
