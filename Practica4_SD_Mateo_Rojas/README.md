<p align="center"><img src="../assets/encabezado4.svg" alt="APE 4" width="100%"></p>

<p align="center">
<img src="../assets/python.svg" alt="Python"> <img src="../assets/sockets.svg" alt="Sockets"> <img src="../assets/grupal.svg" alt="Grupal"> <a href="APE4_MATEO_ROJAS.pdf"><img src="../assets/pdf.svg" alt="PDF"></a> <a href="../README.md"><img src="../assets/inicio.svg" alt="Volver al inicio"></a>
</p>

# APE 4 - Arquitectura distribuida e IPC

**Integrantes:** Mateo Rojas, Leonardo Sánchez y Tayron Morales

Implementación de un sistema distribuido en Python que integra clientes, servidores, un gateway de comunicación y mecanismos de comunicación entre procesos (IPC).

El proyecto organiza diferentes componentes para gestionar solicitudes y coordinar el intercambio de información.

## Tecnologías

- Python 3
- Arquitectura cliente-servidor
- Comunicación entre procesos (IPC)
- Gateway de comunicación
- Procesamiento distribuido

## Componentes del proyecto

- **Cliente:** `cliente_system/cliente.py` y `app.py`, componentes del sistema cliente.
- **Gateway:** `gateway-system/gateway.py`, intermediario de comunicación entre componentes.
- **Agente de IA:** `gateway-system/agente_ia.py`, módulo destinado a funciones relacionadas con inteligencia artificial.
- **Servidores:** `servidores-system/server.py` y `worker.py`, componentes de procesamiento.
- **IPC:** `productor.py` y `procesador.py`, módulos para la comunicación entre procesos.

## Ejecución

### 1. Requisitos

Tener instalado Python 3 y pip.

### 2. Instalar dependencias

Desde la carpeta `Practica4_SD_Mateo_Rojas`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configurar el agente de IA (opcional)

Sin configurar nada, el sistema funciona igual: el gateway muestra `[IA] Error, usando Round Robin` y reparte
los pedidos por turnos entre los dos workers. Para usar el agente de IA hace falta un servidor Open WebUI:

```bash
cp .env.example .env      # completar la URL y la clave
set -a; source .env; set +a
```

### 4. Iniciar el proyecto

Desde la carpeta `Practica4_SD_Mateo_Rojas`:

```bash
python3 main.py
```

`main.py` levanta los dos workers (puertos `7001` y `7002`), el gateway (`6000`) y los clientes.
Se detiene con `Ctrl+C`.

## Resultado esperado

- Ejecución de los componentes del sistema distribuido.
- Comunicación entre clientes, gateway y servidores.
- Intercambio de información entre procesos.
- Coordinación de operaciones entre los módulos implementados.

## Propósito académico

Comprender la organización de una arquitectura distribuida y el funcionamiento de los mecanismos de comunicación e intercambio de información entre procesos y servicios.
