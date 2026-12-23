#!/usr/bin/env bash
# Apaga el frontend, los 6 servicios Java y los contenedores.
# No borra contenedores, volúmenes ni datos: se vuelve a encender con bash encender.sh
# Uso: bash apagar.sh
LOGS="$HOME/logs-ecommerce"

for s in frontend api-gateway ms-notificaciones ms-carrito ms-usuarios ms-ordenes ms-catalogo; do
  f="$LOGS/$s.pid"
  [ -f "$f" ] || continue
  pid=$(cat "$f")
  pgid=$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ')
  if [ -n "$pgid" ] && [ "$pgid" = "$pid" ]; then   # solo si es el líder que lanzó encender.sh
    kill -TERM -- "-$pgid"   # todo el grupo: mvn/npm y su proceso hijo (JVM o vite)
    for _ in $(seq 30); do pgrep -g "$pgid" >/dev/null || break; sleep 1; done
    pgrep -g "$pgid" >/dev/null && kill -KILL -- "-$pgid"
    echo "$s apagado"
  fi
  rm -f "$f"
done

for c in ecommerce-mailhog ecommerce-rabbitmq ecommerce-postgres; do
  docker stop "$c" >/dev/null 2>&1 && echo "Contenedor $c detenido (sus datos se conservan)"
done
