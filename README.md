# Portafolio de Sistemas Distribuidos

- **Estudiante:** Mateo Rojas
- **Carrera:** Computación, Universidad Nacional de Loja · 6.º ciclo "A"
- **Docente:** Ing. José O. Guamán Q.

Aquí están las prácticas (APE) de la asignatura. Cada carpeta corresponde a un APE y, si tiene código, incluye
un README con los requisitos, los pasos para ejecutarlo y el resultado esperado.

## Prácticas

| APE | Tema | Tecnologías | Modalidad | Informe |
|---|---|---|---|---|
| [1](Practica1_SD_Mateo_Rojas) | Análisis de las arquitecturas de un sistema distribuido | Práctica teórica | Grupal (1) | [PDF](Practica1_SD_Mateo_Rojas/APE1_MATEO_ROJAS.pdf) |
| [2](Practica2_SD_Mateo_Rojas) | Comunicación cliente-servidor con archivos | Python | Individual | [PDF](Practica2_SD_Mateo_Rojas/APE2_MATEO_ROJAS.pdf) |
| [3](Practica3_SD_Mateo_Rojas) | Concurrencia: semáforos, mutex y problemas clásicos | Java, Spring Boot, React | Grupal (2) | [PDF](Practica3_SD_Mateo_Rojas/APE3_MATEO_ROJAS.pdf) |
| [4](Practica4_SD_Mateo_Rojas) | Arquitectura distribuida con gateway e IPC | Python, sockets | Grupal (2) | |
| [5](Practica5_SD_Mateo_Rojas) | Mensajería con MQTT y RabbitMQ | Python, Mosquitto, RabbitMQ, SQLite | Grupal (2) | |
| [6](Practica6_SD_Mateo_Rojas) | Microservicios con RabbitMQ | Java, Spring Boot, RabbitMQ | Grupal (2) | [PDF](Practica6_SD_Mateo_Rojas/APE6_MATEO_ROJAS.pdf) |
| [7](Practica7_SD_Mateo_Rojas) | Análisis comparativo de algoritmos de sincronización | Práctica teórica | Individual | [PDF](Practica7_SD_Mateo_Rojas/APE7_MATEO_ROJAS.pdf) |
| [8](Practica8_SD_Mateo_Rojas) | Sincronización de relojes: Cristian, Berkeley, Lamport y vectores | Python, VirtualBox | Individual | [PDF](Practica8_SD_Mateo_Rojas/APE8_MATEO_ROJAS.pdf) |
| [9](Practica9_SD_Mateo_Rojas) | Exclusión mutua distribuida: centralizado, Ricart-Agrawala y anillo de token | Python | Individual | [PDF](Practica9_SD_Mateo_Rojas/APE9_MATEO_ROJAS.pdf) |
| [10](Practica10_SD_Mateo_Rojas) | Elección de coordinador con el algoritmo Bully | Java | Individual | [PDF](Practica10_SD_Mateo_Rojas/APE10_MATEO_ROJAS.pdf) |
| [11](Practica11_SD_Mateo_Rojas) | Tolerancia a fallas bizantinas | Java, Spring Boot, Docker | Individual, sobre el e-commerce del Grupo 6 | [PDF](Practica11_SD_Mateo_Rojas/APE11_MATEO_ROJAS.pdf) |

- (1) Con Israel Rodríguez, Isabel Morocho y Fabricio Ruiz.
- (2) Con Leonardo Sánchez y Tayron Morales. El código de los APE 3 al 6 viene del
  [repositorio de Leonardo](https://github.com/Sebaslsst/Sistemas_Distribuidos_Portafolio).

## Cómo ejecutar una práctica

```bash
git clone https://github.com/Mateo18xd/Portafolio-Sistemas-Distribuidos.git
cd Portafolio-Sistemas-Distribuidos
```

Luego se entra a la carpeta del APE y se siguen los pasos de su README.

| APE | Qué necesita | Comando principal |
|---|---|---|
| 2 | Python 3 | `python3 Servidor/servidor.py` y `python3 Cliente/cliente.py` |
| 3 | Java 21, Maven 3.9, Node.js | `mvn spring-boot:run` en cada ejercicio y `npm run dev` en `frontend` |
| 4 | Python 3 y `requests` | `python3 main.py` |
| 5 | Python 3.10, Docker | `docker compose up -d` y los scripts de Python |
| 6 | Java 17, Maven, Docker | `bash start.sh` |
| 8 | Python 3 (VirtualBox para las VMs) | `python3 nodo.py --id 1 --alg cristian` |
| 10 | JDK 21 | `javac -encoding UTF-8 -d out *.java` y `java -cp out Parte3` |
| 11 | JDK 21, Maven, Docker, Node.js | `bash encender.sh` en el [repositorio del e-commerce](https://github.com/Mateo18xd/Comercio-Electr-nico-Distribuido/tree/ape11-bft) |

**Puertos:** conviene ejecutar una práctica a la vez. Los APE 5, 6 y 11 usan RabbitMQ en el puerto `5672`, y los
APE 3 y 11 comparten los puertos `8081` a `8085` y `5173`. Antes de pasar a otra hay que detener la anterior.
