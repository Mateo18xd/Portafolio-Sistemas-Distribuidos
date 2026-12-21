#!/usr/bin/env bash
# =====================================================================
#  Practica 8 - Ejecuta AUTOMATICAMENTE todas las pruebas que faltan
#  y guarda logs + capturas en resultados/auto_<hora>/
#
#    1. Berkeley (PC3 con retardo 40ms +-15ms)          ~45 s
#    2. Lamport                                          ~40 s
#    3. Vectores de tiempo (escenario de concurrencia)   ~30 s
#    4. Cristian UDP con jitter en PC3 (para I/O Graph)  ~60 s
#    5. Caida de un nodo: se APAGA la VM P8-PC3 en plena
#       ejecucion de Berkeley y luego se vuelve a encender  ~2-3 min
#
#  Uso:  cd ~/Documentos/practica8 && bash vms/todo.sh
#  (cierra antes los nodos que tengas abiertos; pide tu contrasena una vez)
# =====================================================================
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(cd "$DIR/.." && pwd)"
KEY="$DIR/clave_vms"
SSHOPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5)
IP=($(python3 -c "import json;d=json.load(open('$RAIZ/codigo/nodos.json'));print(d['1'],d['2'],d['3'])"))
IFAZ=$(ip -4 -o addr | awk -v ip="${IP[0]}" '$4 ~ "^"ip"/" {print $2; exit}')
OUT="$RAIZ/resultados/auto_$(date +%H%M%S)"
mkdir -p "$OUT"

log() { echo -e "\n\033[1;32m==> $*\033[0m"; }
vm()  { local n=$1; shift; ssh "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}" "$@"; }

parar_todo() {
  pkill -f "nodo.py" 2>/dev/null
  for n in 2 3; do vm "$n" "pkill -f nodo.py; true" 2>/dev/null; done
  sleep 1
}

arrancar() {   # $1 = PC, resto = argumentos de nodo.py
  local n=$1; shift
  if [ "$n" = 1 ]; then
    (cd "$RAIZ/codigo" && nohup python3 nodo.py --id 1 "$@" --sin-panel > "$FASE/consola_PC1.txt" 2>&1 < /dev/null &)
  else
    # cd separado con ';' para que SSH no se quede esperando al proceso de fondo
    vm "$n" "cd ~/codigo; nohup python3 nodo.py --id $n $* --sin-panel > /tmp/consola.txt 2>&1 < /dev/null &" < /dev/null
  fi
}

limpiar_logs() {
  rm -rf "$RAIZ/codigo/logs"
  for n in 2 3; do vm "$n" "rm -rf ~/codigo/logs /tmp/consola.txt; sudo rm -f /tmp/*.pcap; true"; done
}

capturar() {   # $1 nombre  $2 segundos  $3 filtro
  sudo timeout "$2" tcpdump -Z root -U -i "$IFAZ" -w "$FASE/$1_PC1.pcap" $3 >/dev/null 2>&1 &
  for n in 2 3; do
    vm "$n" "sudo timeout $2 tcpdump -Z root -U -i lan0 -w /tmp/$1_PC$n.pcap $3 >/dev/null 2>&1 < /dev/null &" < /dev/null
  done
}

recoger() {   # $1 nombre de la captura
  sudo chown -R "$(id -u):$(id -g)" "$FASE" 2>/dev/null
  cp -r "$RAIZ/codigo/logs" "$FASE/logs_PC1" 2>/dev/null
  for n in 2 3; do
    scp -q "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}:/tmp/$1_PC$n.pcap" "$FASE/" 2>/dev/null
    scp -q -r "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}:codigo/logs" "$FASE/logs_PC$n" 2>/dev/null
    scp -q "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}:/tmp/consola.txt" "$FASE/consola_PC$n.txt" 2>/dev/null
  done
}

netem() {   # on/off en PC3
  if [ "$1" = on ]; then vm 3 "sudo tc qdisc replace dev lan0 root netem delay 40ms 15ms"
  else vm 3 "sudo tc qdisc del dev lan0 root 2>/dev/null; true"; fi
}

# ------------------------------------------------------------- preparacion
log "Preparando (pide tu contrasena una vez)"
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) 2>/dev/null &
KEEP=$!
trap 'kill $KEEP 2>/dev/null; parar_todo; netem off' EXIT
parar_todo
for n in 2 3; do
  scp -q "${SSHOPTS[@]}" "$RAIZ/codigo/nodo.py" "$RAIZ/codigo/nodos.json" "ubuntu@${IP[$((n-1))]}:codigo/" \
    || { echo "No puedo conectar con PC$n (${IP[$((n-1))]}). Esta encendida la VM?"; exit 1; }
  vm "$n" "sudo timedatectl set-timezone America/Guayaquil"
done
echo "PC1=${IP[0]} ($IFAZ)  PC2=${IP[1]}  PC3=${IP[2]}   resultados -> $OUT"

# ------------------------------------------------------------- 1. Berkeley
FASE="$OUT/berkeley"; mkdir -p "$FASE"
log "1/5 Berkeley (PC3 con retardo 40ms +-15ms) - 45 s"
limpiar_logs; netem on
arrancar 2 --alg berkeley --offset 300 --deriva 3000
arrancar 3 --alg berkeley --offset -180
sleep 3
capturar berkeley 45 "port 5001"
arrancar 1 --alg berkeley
sleep 46; parar_todo; netem off; recoger berkeley

# ------------------------------------------------------------- 2. Lamport
FASE="$OUT/lamport"; mkdir -p "$FASE"
log "2/5 Lamport - 40 s"
limpiar_logs
capturar lamport 40 "udp port 5002"
arrancar 1 --alg lamport; arrancar 2 --alg lamport; arrancar 3 --alg lamport
sleep 41; parar_todo; recoger lamport

# ------------------------------------------------------------- 3. Vectores
FASE="$OUT/vectores"; mkdir -p "$FASE"
log "3/5 Vectores de tiempo (escenario de concurrencia) - 30 s"
limpiar_logs
capturar vectores 30 "udp port 5003"
arrancar 3 --alg vectores --escenario; arrancar 2 --alg vectores --escenario; arrancar 1 --alg vectores --escenario
sleep 31; parar_todo; recoger vectores

# ------------------------------------------------------------- 4. Cristian con jitter
FASE="$OUT/cristian_jitter"; mkdir -p "$FASE"
log "4/5 Cristian UDP con jitter en PC3 (cada 2 s) - 60 s"
limpiar_logs; netem on
capturar cristian 60 "port 5000"
arrancar 1 --alg cristian --periodo 2
arrancar 2 --alg cristian --offset -300 --deriva 3000 --periodo 2
arrancar 3 --alg cristian --offset 120 --deriva -2000 --periodo 2
sleep 61; parar_todo; netem off; recoger cristian

# ------------------------------------------------------------- 5. Caida de un nodo
FASE="$OUT/caida"; mkdir -p "$FASE"
log "5/5 Caida de PC3 durante Berkeley"
limpiar_logs
arrancar 2 --alg berkeley --offset 300 --deriva 3000
arrancar 3 --alg berkeley --offset -180
sleep 2; arrancar 1 --alg berkeley
echo "   Berkeley con los 3 nodos durante 25 s..."; sleep 25
echo "   Recogiendo logs de PC3 antes de apagarla..."
scp -q -r "${SSHOPTS[@]}" "ubuntu@${IP[2]}:codigo/logs" "$FASE/logs_PC3_antes" 2>/dev/null
date '+%H:%M:%S' > "$FASE/hora_apagado.txt"
echo "   APAGANDO la VM P8-PC3 ($(cat "$FASE/hora_apagado.txt"))"
VBoxManage controlvm P8-PC3 poweroff >/dev/null 2>&1
echo "   PC1 y PC2 siguen solos durante 30 s..."; sleep 30
echo "   Encendiendo de nuevo P8-PC3"
VBoxManage startvm P8-PC3 --type headless >/dev/null 2>&1
for i in $(seq 1 40); do vm 3 true 2>/dev/null && break; sleep 4; done
vm 3 "sudo timedatectl set-timezone America/Guayaquil; sudo timedatectl set-ntp false"
date '+%H:%M:%S' > "$FASE/hora_reinicio.txt"
arrancar 3 --alg berkeley --offset -180
echo "   PC3 de vuelta ($(cat "$FASE/hora_reinicio.txt")); 25 s mas..."; sleep 25
parar_todo
cp -r "$RAIZ/codigo/logs" "$FASE/logs_PC1" 2>/dev/null
for n in 2 3; do scp -q -r "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}:codigo/logs" "$FASE/logs_PC$n" 2>/dev/null; done

log "LISTO. Resultados en: $OUT"
find "$OUT" -type f | sed "s|$RAIZ/||" | sort
