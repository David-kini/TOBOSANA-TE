#!/bin/bash
# Faux Wi-Fi pour les essais : N machines virtuelles (mk1, mk2...) avec chacune son adresse 192.168.77.N, reliées entre elles. Demande les droits root.
# reseau_local.sh creer N | supprimer N
set -e
N=${2:-2}
if [ "$1" = supprimer ]; then for i in $(seq $N); do ip netns del mk$i 2>/dev/null || true; done; ip netns del mkw 2>/dev/null || true; exit; fi
ip netns add mkw; ip -n mkw link add wifi type bridge; ip -n mkw link set wifi up
for i in $(seq $N); do
	ip netns add mk$i; ip -n mk$i link set lo up; ip link add v$i netns mk$i type veth peer name p$i netns mkw
	ip -n mkw link set p$i master wifi up; ip -n mk$i addr add 192.168.77.$i/24 brd + dev v$i; ip -n mk$i link set v$i up; ip -n mk$i route add default via 192.168.77.254
done
