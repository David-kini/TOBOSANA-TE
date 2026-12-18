#!/bin/bash
# installer_outils.sh : réinstalle les outils de test (conteneur neuf) : pspdev, PPSSPPHeadless patché (appuis, captures), Blender (bpy), gltf-transform
set -e
mkdir -p /tmp/setup && cd /tmp/setup
[ -d /opt/pspdev ] || { curl -sSL -o pspdev.tar.gz https://github.com/pspdev/pspdev/releases/latest/download/pspdev-ubuntu-latest-x86_64.tar.gz && tar xzf pspdev.tar.gz -C /opt; }
apt-get install -y -qq libgl-dev libglu1-mesa-dev libegl-dev libsdl2-dev libgles-dev libglx-dev zlib1g-dev libzip-dev >/dev/null
if [ ! -x /tmp/ppsspp/build/PPSSPPHeadless ]; then   # v1.19.3 : les versions suivantes demandent SDL3
  cd /tmp && git clone -q --depth 1 -b v1.19.3 --recurse-submodules --shallow-submodules https://github.com/hrydgard/ppsspp.git ppsspp
  cd /tmp/ppsspp && git apply "$(dirname "$(readlink -f "$0")")/ppsspp_headless_makila.patch" 2>/dev/null || patch -p1 < "$(dirname "$(readlink -f "$0")")/ppsspp_headless_makila.patch"
  mkdir -p build && cd build && cmake .. -DHEADLESS=ON -DCMAKE_BUILD_TYPE=Release -DUSING_QT_UI=OFF -DUNITTEST=OFF >/dev/null && make -j4 PPSSPPHeadless >/dev/null
fi
[ -x /tmp/bpyenv/bin/python ] || { python3.11 -m venv /tmp/bpyenv && /tmp/bpyenv/bin/pip install -q bpy==5.0.1; }
[ -d /tmp/gt/node_modules ] || { mkdir -p /tmp/gt && cd /tmp/gt && npm init -y >/dev/null && npm i -s @gltf-transform/core @gltf-transform/functions @gltf-transform/extensions meshoptimizer; }
echo "outils prêts (export PSPDEV=/opt/pspdev PATH=\$PATH:/opt/pspdev/bin)"
