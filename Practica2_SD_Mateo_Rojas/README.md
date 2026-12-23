<p align="center"><img src="../assets/encabezado2.svg" alt="APE 2" width="100%"></p>

<p align="center">
<img src="../assets/python.svg" alt="Python"> <img src="../assets/individual.svg" alt="Individual"> <a href="APE2_MATEO_ROJAS.pdf"><img src="../assets/pdf.svg" alt="PDF"></a> <a href="../README.md"><img src="../assets/inicio.svg" alt="Volver al inicio"></a>
</p>

# APE 2 - Comunicación cliente-servidor con archivos

**Estudiante:** Mateo Rojas

El cliente y el servidor son dos procesos que se comunican por medio de archivos de texto, sin usar la red.
El cliente escribe un mensaje, el servidor lo pasa a mayúsculas y el cliente muestra la respuesta.

## Estructura

| Archivo | Contenido |
|---|---|
| `Cliente/cliente.py` | Pide el mensaje, lo guarda y espera la respuesta (hasta unos 12 segundos) |
| `Servidor/servidor.py` | Revisa cada segundo si hay mensajes nuevos y los procesa |
| `Comunicacion/entrada_servidor.txt` | Mensajes que envía el cliente |
| `Comunicacion/salida_servidor.txt` | Respuestas del servidor |
| `APE2_MATEO_ROJAS.pdf` | Informe |

## Ejecución

Solo necesita Python 3. Desde `Practica2_SD_Mateo_Rojas`, en dos terminales:

```bash
python3 Servidor/servidor.py    # terminal 1, primero
python3 Cliente/cliente.py      # terminal 2
```

Al iniciar, el servidor vuelve a procesar los mensajes que ya están en `entrada_servidor.txt`. Por eso conviene
esperar unos segundos antes de escribir el primer mensaje.

## Resultado esperado

```text
Ingrese un mensaje (o 'salir' para terminar): prueba uno
Mensaje enviado al servidor.
Esperando respuesta...

Respuesta del servidor:
PRUEBA UNO
```

El cliente termina al escribir `salir` y el servidor con `Ctrl+C`.
