#!/usr/bin/env bash
# Enciende todo el e-commerce: contenedores (PostgreSQL, RabbitMQ, MailHog),
# los 6 servicios Java y el frontend. No borra ni recrea datos.
# Uso: bash encender.sh        Logs: ~/logs-ecommerce/<servicio>.log
set -uo pipefail

PROYECTO="$(cd "$(dirname "$0")" && pwd)"
LOGS="$HOME/logs-ecommerce"
mkdir -p "$LOGS"
cd "$PROYECTO"
set -a; source .env; set +a
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PATH="$JAVA_HOME/bin:$PATH"

# ---------- Contenedores ----------
contenedor() { # nombre, opciones de docker run si no existe
  local nombre=$1; shift
  if docker ps -a --format '{{.Names}}' | grep -qx "$nombre"; then
    docker start "$nombre" >/dev/null && echo "Contenedor $nombre encendido"
  else
    docker run -d --name "$nombre" "$@" >/dev/null && echo "Contenedor $nombre creado"
  fi
}
contenedor ecommerce-postgres -p 5433:5432 -e POSTGRES_USER="$POSTGRES_USER" \
  -e POSTGRES_PASSWORD="$POSTGRES_PASSWORD" -v ecommerce-pgdata:/var/lib/postgresql/data postgres:16
contenedor ecommerce-rabbitmq --hostname ecommerce-rabbitmq -p 5672:5672 -p 15672:15672 \
  -e RABBITMQ_DEFAULT_USER="$RABBITMQ_USER" -e RABBITMQ_DEFAULT_PASS="$RABBITMQ_PASSWORD" \
  -v ecommerce-rabbitdata:/var/lib/rabbitmq rabbitmq:3.13-management
contenedor ecommerce-mailhog -p 1025:1025 -p 8025:8025 mailhog/mailhog

echo -n "Esperando PostgreSQL"
until docker exec ecommerce-postgres psql -U "$POSTGRES_USER" -d postgres -tAc 'select 1' >/dev/null 2>&1; do echo -n .; sleep 2; done; echo " listo"
echo -n "Esperando RabbitMQ"
until docker exec ecommerce-rabbitmq rabbitmq-diagnostics -q check_port_connectivity >/dev/null 2>&1; do echo -n .; sleep 2; done; echo " listo"

# ---------- Servicios Java ----------
puerto_ocupado() { ss -ltn "sport = :$1" | grep -q LISTEN; }

arrancar() { # servicio, puerto, argumentos de Spring (opcional)
  local s=$1 puerto=$2 args=${3:-}
  if puerto_ocupado "$puerto"; then
    echo "$s: el puerto $puerto ya está en uso (¿ya estaba encendido?), no lo arranco"; return 0
  fi
  # exec setsid: el PID guardado es el líder del grupo (mvn y la JVM hija)
  ( cd "backend/$s" && exec setsid nohup mvn -B -Dmaven.test.skip=true spring-boot:run \
      ${args:+"-Dspring-boot.run.arguments=$args"} ) > "$LOGS/$s.log" 2>&1 < /dev/null &
  echo $! > "$LOGS/$s.pid"
  echo -n "Arrancando $s"
  for _ in $(seq 150); do
    if grep -q "Started .* in " "$LOGS/$s.log"; then echo " -> Started"; return 0; fi
    kill -0 "$(cat "$LOGS/$s.pid")" 2>/dev/null || break
    echo -n .; sleep 2
  done
  echo " -> FALLÓ. Errores en $LOGS/$s.log:"
  grep -aE "ERROR|Caused by" "$LOGS/$s.log" | head -20
  return 1
}
# ms-ordenes, ms-usuarios y ms-carrito tienen el 5432 fijo en su application.yml
arrancar ms-catalogo 8081 &&
arrancar ms-ordenes 8082 "--spring.datasource.url=jdbc:postgresql://localhost:5433/ordenes_db" &&
arrancar ms-usuarios 8085 "--spring.datasource.url=jdbc:postgresql://localhost:5433/usuarios_db" &&
arrancar ms-carrito 8083 "--spring.datasource.url=jdbc:postgresql://localhost:5433/carrito_db" &&
arrancar ms-notificaciones 8084 &&
arrancar api-gateway 8080 || { echo "Se detuvo el arranque. Para apagar lo encendido: bash apagar.sh"; exit 1; }

# ---------- Frontend ----------
if puerto_ocupado 5173; then
  echo "frontend: el puerto 5173 ya está en uso, no lo arranco"
else
  [ -d frontend/node_modules ] || (cd frontend && npm install > "$LOGS/frontend-install.log" 2>&1)
  ( cd frontend && exec setsid nohup npm run dev ) > "$LOGS/frontend.log" 2>&1 < /dev/null &
  echo $! > "$LOGS/frontend.pid"
  for _ in $(seq 30); do curl -s -o /dev/null localhost:5173 && break; sleep 1; done
  echo "frontend en http://localhost:5173"
fi

echo
echo "Todo encendido: gateway 8080 · catálogo 8081 · órdenes 8082 · carrito 8083 ·"
echo "notificaciones 8084 · usuarios 8085 · tienda http://localhost:5173 ·"
echo "RabbitMQ http://localhost:15672 · MailHog http://localhost:8025 · PostgreSQL 5433"
echo "Panel BFT: http://localhost:8080/ordenes/bft/panel"
