#!/usr/bin/env bash
# =====================================================================
#  Captura el trafico de un algoritmo en las 3 maquinas a la vez
#  (PC1 = este Ubuntu, PC2 y PC3 = VMs) y junta los .pcap y logs.
#
#  Uso:  ./vms/capturar.sh <cristian|berkeley|lamport|vectores> [segundos]
#  Ejecutalo MIENTRAS los nodos estan corriendo. Por defecto 60 s.
#  Resultado: resultados/<alg>_<hora>/  (abrir con: wireshark archivo.pcap)
# =====================================================================
set -uo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(cd "$DIR/.." && pwd)"
KEY="$DIR/clave_vms"
SSHOPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=4)
ALG=${1:-}; SEG=${2:-60}
case "$ALG" in
  cristian) PUERTO=5000 ;; berkeley) PUERTO=5001 ;; lamport) PUERTO=5002 ;; vectores) PUERTO=5003 ;;
  *) echo "Uso: $0 <cristian|berkeley|lamport|vectores> [segundos]"; exit 1 ;;
esac
[ -f "$DIR/nodos.json" ] || { echo "Falta vms/nodos.json: ejecuta primero ./vms/montar_vms.sh"; exit 1; }
IP=($(python3 -c "import json;d=json.load(open('$DIR/nodos.json'));print(d['1'],d['2'],d['3'])"))
IFAZ=$(ip -4 -o addr | awk -v ip="${IP[0]}" '$4 ~ "^"ip"/" {print $2; exit}')
RES="$RAIZ/resultados/${ALG}_$(date +%H%M%S)"
mkdir -p "$RES"
FILTRO="port $PUERTO"

echo "Capturando '$FILTRO' durante $SEG s en PC1 ($IFAZ), PC2 y PC3..."
sudo -v
sudo timeout "$SEG" tcpdump -Z root -U -i "$IFAZ" -w "$RES/${ALG}_PC1.pcap" $FILTRO >/dev/null 2>&1 &
for n in 2 3; do
  ssh "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}" \
    "sudo timeout $SEG tcpdump -Z root -U -i lan0 -w /tmp/${ALG}_PC$n.pcap $FILTRO >/dev/null 2>&1 < /dev/null &" &
done
sleep "$SEG"; sleep 2
sudo chown "$(id -u):$(id -g)" "$RES"/*.pcap 2>/dev/null
for n in 2 3; do
  scp -q "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}:/tmp/${ALG}_PC$n.pcap" "$RES/" 2>/dev/null
  scp -q -r "${SSHOPTS[@]}" "ubuntu@${IP[$((n-1))]}:codigo/logs" "$RES/logs_PC$n" 2>/dev/null
done
cp -r "$RAIZ/codigo/logs" "$RES/logs_PC1" 2>/dev/null
echo "Listo: $RES"
ls -la "$RES"
