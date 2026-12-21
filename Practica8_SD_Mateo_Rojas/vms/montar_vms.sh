#!/usr/bin/env bash
# =====================================================================
#  Practica 8 - Sistemas Distribuidos (UNL)
#  Crea 2 maquinas virtuales Ubuntu Server 24.04 SIN entorno grafico,
#  en modo BRIDGE (toman IP del router por DHCP), 1 GB de RAM cada una.
#     PC1 = este Ubuntu (anfitrion)     PC2 = VM P8-PC2     PC3 = VM P8-PC3
#  Al final escribe codigo/nodos.json con las 3 IPs y copia codigo/ a las VMs.
#
#  Uso:  ./vms/montar_vms.sh                (usa la interfaz de red con salida a Internet)
#        IFAZ=wlp2s0 ./vms/montar_vms.sh    (para elegir la interfaz del bridge)
#  Usuario de las VMs: ubuntu / clave: ubuntu
# =====================================================================
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(cd "$DIR/.." && pwd)"
TRABAJO="$DIR/datos"
OVA_URL="https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.ova"
OVA="$TRABAJO/noble-server-cloudimg-amd64.ova"
BASE="P8-base"
KEY="$DIR/clave_vms"
SSHOPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=4)

log()   { echo -e "\n\033[1;32m==> $*\033[0m"; }
error() { echo -e "\033[1;31m[ERROR] $*\033[0m"; exit 1; }

mkdir -p "$TRABAJO"

# ------------------------------------------------------------ requisitos
log "Revisando requisitos"
command -v VBoxManage >/dev/null || error "No encuentro VBoxManage. Instala VirtualBox."
FALTAN=()
command -v cloud-localds >/dev/null || FALTAN+=(cloud-image-utils)
command -v wget          >/dev/null || FALTAN+=(wget)
command -v ssh           >/dev/null || FALTAN+=(openssh-client)
command -v tcpdump       >/dev/null || FALTAN+=(tcpdump)
command -v wireshark     >/dev/null || FALTAN+=(wireshark)
if [ ${#FALTAN[@]} -gt 0 ]; then
  log "Instalando: ${FALTAN[*]} (pide tu contrasena)"
  # si algun repositorio de terceros falla (ej. Opera), seguimos igual
  sudo apt-get update -qq || echo "[!] apt update mostro errores de otros repositorios; continuo."
  echo "wireshark-common wireshark-common/install-setuid boolean true" | sudo debconf-set-selections
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y "${FALTAN[@]}" \
    || error "No se pudieron instalar: ${FALTAN[*]}. Revisa la salida de apt."
fi

IFAZ="${IFAZ:-$(ip -4 route show default | awk '{print $5; exit}')}"
[ -n "$IFAZ" ] || error "No encuentro la interfaz con salida a la red. Usa IFAZ=<interfaz>."
IP_HOST=$(ip -4 -o addr show "$IFAZ" | awk '{print $4}' | cut -d/ -f1 | head -1)
RED=$(ip -4 -o addr show "$IFAZ" | awk '{print $4}' | head -1)
echo "Bridge sobre: $IFAZ  (IP de este Ubuntu = PC1: $IP_HOST, red $RED)"

# Firewall del anfitrion: abrir los puertos de la practica
if command -v ufw >/dev/null && sudo ufw status | grep -q "Status: active"; then
  log "Abriendo puertos 5000-5009 en el firewall (ufw)"
  sudo ufw allow 5000:5009/tcp >/dev/null
  sudo ufw allow 5000:5009/udp >/dev/null
fi

[ -f "$KEY" ] || ssh-keygen -q -t ed25519 -N "" -C "practica8" -f "$KEY"
PUB=$(cat "$KEY.pub")

# ------------------------------------------------------------ imagen base
if ! VBoxManage showvminfo "$BASE" >/dev/null 2>&1; then
  log "Descargando Ubuntu Server 24.04 (imagen cloud sin entorno grafico, ~600 MB)"
  wget -c -O "$OVA" "$OVA_URL"
  log "Importando la imagen base"
  VBoxManage import "$OVA" --vsys 0 --vmname "$BASE" --basefolder "$TRABAJO"
  VBoxManage modifyvm "$BASE" --uart1 off
  VBoxManage snapshot "$BASE" take base
fi

# ------------------------------------------------------------ VMs
for n in 2 3; do
  VM="P8-PC$n"
  MAC=$(printf "0800270000%02d" "$n")
  MAC_FMT=$(echo "$MAC" | sed 's/../&:/g; s/:$//')
  if VBoxManage showvminfo "$VM" >/dev/null 2>&1; then
    echo "$VM ya existe."
  else
    log "Creando $VM (1 GB RAM, bridge en $IFAZ)"
    VBoxManage clonevm "$BASE" --snapshot base --options link --name "$VM" \
      --register --basefolder "$TRABAJO"
    VBoxManage modifyvm "$VM" --memory 1024 --cpus 1 --uart1 off \
      --nic1 bridged --bridgeadapter1 "$IFAZ" --nicpromisc1 allow-all \
      --macaddress1 "$MAC" --cableconnected1 on
    # que VirtualBox no copie la hora del anfitrion
    VBoxManage setextradata "$VM" "VBoxInternal/Devices/VMMDev/0/Config/GetHostTimeDisabled" 1

    SEED="$TRABAJO/seed-pc$n"
    mkdir -p "$SEED"
    printf "instance-id: p8-pc%s\nlocal-hostname: pc%s\n" "$n" "$n" > "$SEED/meta-data"
    cat > "$SEED/user-data" <<EOF
#cloud-config
hostname: pc$n
timezone: America/Guayaquil
users:
  - name: ubuntu
    sudo: ALL=(ALL) NOPASSWD:ALL
    shell: /bin/bash
    lock_passwd: false
    ssh_authorized_keys:
      - $PUB
chpasswd:
  expire: false
  users:
    - {name: ubuntu, password: ubuntu, type: text}
ssh_pwauth: true
package_update: true
packages: [tcpdump, python3, iputils-ping, iproute2]
runcmd:
  - [timedatectl, set-ntp, "false"]
  - [systemctl, disable, --now, systemd-timesyncd]
EOF
    cat > "$SEED/network-config" <<EOF
version: 2
ethernets:
  lan:
    match:
      macaddress: "$MAC_FMT"
    set-name: lan0
    dhcp4: true
EOF
    cloud-localds --network-config="$SEED/network-config" "$SEED/seed.iso" \
      "$SEED/user-data" "$SEED/meta-data"
    VBoxManage storagectl "$VM" --name SeedCtl --add sata --controller IntelAhci --portcount 1
    VBoxManage storageattach "$VM" --storagectl SeedCtl --port 0 --device 0 \
      --type dvddrive --medium "$SEED/seed.iso"
  fi
  if ! VBoxManage list runningvms | grep -q "\"$VM\""; then
    VBoxManage startvm "$VM" --type headless
  fi
done

# ------------------------------------------------------------ IPs de las VMs
buscar_ip() {   # busca la IP que el router le dio a una MAC
  local mac=$1
  local base
  base=$(echo "$IP_HOST" | cut -d. -f1-3)
  for i in $(seq 1 254); do ping -c1 -W1 "$base.$i" >/dev/null 2>&1 & done
  wait
  ip neigh show dev "$IFAZ" | grep -i "$mac" | awk '{print $1}' | head -1 || true
}

log "Esperando que las VMs arranquen y obtengan IP (2-5 min)"
declare -A IPVM
for n in 2 3; do
  MAC_FMT=$(printf "08:00:27:00:00:%02d" "$n")
  for intento in $(seq 1 30); do
    IPVM[$n]=$(buscar_ip "$MAC_FMT" || true)
    if [ -n "${IPVM[$n]}" ] && ssh "${SSHOPTS[@]}" "ubuntu@${IPVM[$n]}" true 2>/dev/null; then break; fi
    printf "."; sleep 8
  done
  [ -n "${IPVM[$n]}" ] || error "No encontre la IP de P8-PC$n. Abre la VM en VirtualBox, entra con ubuntu/ubuntu y ejecuta: ip -4 addr"
  echo " PC$n = ${IPVM[$n]}"
  ssh "${SSHOPTS[@]}" "ubuntu@${IPVM[$n]}" "cloud-init status --wait >/dev/null 2>&1; true"
done

# ------------------------------------------------------------ nodos.json y codigo
cat > "$RAIZ/codigo/nodos.json" <<EOF
{"1": "$IP_HOST", "2": "${IPVM[2]}", "3": "${IPVM[3]}"}
EOF
cp "$RAIZ/codigo/nodos.json" "$DIR/nodos.json"
log "nodos.json: $(cat "$RAIZ/codigo/nodos.json")"

for n in 2 3; do
  ssh "${SSHOPTS[@]}" "ubuntu@${IPVM[$n]}" "rm -rf ~/codigo"
  scp -q -r "${SSHOPTS[@]}" "$RAIZ/codigo" "ubuntu@${IPVM[$n]}:~/codigo"
done

log "Verificacion"
mkdir -p "$RAIZ/resultados"
{
  echo "PC1 (anfitrion) -> PC2 y PC3"
  ping -c 3 "${IPVM[2]}" | tail -2
  ping -c 3 "${IPVM[3]}" | tail -2
  echo "PC2 -> PC1 y PC3"
  ssh "${SSHOPTS[@]}" "ubuntu@${IPVM[2]}" "ping -c 3 $IP_HOST | tail -2; ping -c 3 ${IPVM[3]} | tail -2"
} | tee "$RAIZ/resultados/ping.txt"
for n in 2 3; do
  ssh "${SSHOPTS[@]}" "ubuntu@${IPVM[$n]}" \
    "echo \"\$(hostname): NTP=\$(timedatectl show -p NTP --value) python3=\$(python3 -V 2>&1) tcpdump=\$(command -v tcpdump >/dev/null && echo si || echo NO)\""
done

log "Listo."
echo "Abre las consolas de las VMs desde VirtualBox (doble clic en P8-PC2 y P8-PC3 -> 'Mostrar')"
echo "o por SSH:  ssh -i vms/clave_vms ubuntu@${IPVM[2]}    |    ssh -i vms/clave_vms ubuntu@${IPVM[3]}"
