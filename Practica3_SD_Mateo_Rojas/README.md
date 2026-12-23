<p align="center"><img src="../assets/encabezado3.svg" alt="APE 3" width="100%"></p>

<p align="center">
<img src="../assets/java.svg" alt="Java"> <img src="../assets/spring.svg" alt="Spring Boot"> <img src="../assets/react.svg" alt="React"> <img src="../assets/grupal.svg" alt="Grupal"> <a href="APE3_MATEO_ROJAS.pdf"><img src="../assets/pdf.svg" alt="PDF"></a> <a href="../README.md"><img src="../assets/inicio.svg" alt="Volver al inicio"></a>
</p>

# APE 3 - Concurrencia y sincronización

**Integrantes:** Mateo Rojas, Leonardo Sánchez y Tayron Morales

Implementación de cinco ejercicios de concurrencia mediante microservicios independientes desarrollados con Spring Boot y una interfaz web que permite visualizar y ejecutar las simulaciones.

## Tecnologías

- Java 21 o superior
- Spring Boot
- Maven 3.9+
- JavaScript y Vite
- Semáforos, mutex, locks y condiciones

## Ejercicios implementados

- **Ejercicio 1:** control de un estacionamiento mediante un semáforo contador, con capacidad configurable para vehículos. Puerto `8081`.
- **Ejercicio 2:** simulación bancaria con un mutex justo para proteger el saldo durante operaciones concurrentes. Puerto `8082`.
- **Ejercicio 3:** problema productor-consumidor mediante `LinkedBlockingQueue`, semáforos y sincronización del estado. Puerto `8083`.
- **Ejercicio 4:** control de un puente de una sola vía mediante `ReentrantLock(true)` y `Condition`. Puerto `8084`.
- **Ejercicio 5:** coordinación secuencial de diseño, revisión e impresión de documentos utilizando semáforos. Puerto `8085`.

## Ejecución

### 1. Requisitos

Tener instalados Java 21 o superior, Maven 3.9 o posterior y Node.js con npm.

### 2. Iniciar los microservicios

Desde la carpeta `Practica3_SD_Mateo_Rojas`, ejecutar:

```bash
for dir in ejercicio-1 ejercicio-2 ejercicio-3 ejercicio-4 ejercicio-5; do
  (cd "$dir" && mvn spring-boot:run) &
done
wait
```

Este comando inicia los cinco microservicios en segundo plano dentro de la misma terminal.

### 3. Iniciar el frontend

Abrir otra terminal desde `Practica3_SD_Mateo_Rojas`:

```bash
cd frontend
npm install
npm run dev
```

### 4. Acceder al sistema

Abrir en el navegador la dirección indicada por Vite, normalmente:

http://localhost:5173

Desde la interfaz web se puede seleccionar cualquiera de los cinco ejercicios, configurar sus parámetros y observar los resultados de las simulaciones.

## Resultado esperado

- Ejecución independiente de los cinco microservicios.
- Control del acceso concurrente a recursos compartidos.
- Sincronización de hilos mediante semáforos, mutex y locks.
- Visualización de estados y eventos desde el frontend.

## Propósito académico

Comprender los mecanismos de concurrencia y sincronización en sistemas distribuidos, evitando condiciones de carrera y coordinando correctamente la ejecución de procesos y tareas.
