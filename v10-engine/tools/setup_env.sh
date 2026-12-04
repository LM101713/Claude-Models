#!/bin/bash
# Everything the V8 pipeline needs on a fresh Ubuntu 24.04 machine (found the hard way on
# 2026-12-04: a new cloud container had none of it). Run once, as root:
#     tools/setup_env.sh
# Then:  python3.13 tools/pipeline_v8.py   and   python3.13 tools/verify_all.py
set -e
cd "$(dirname "$0")/.."
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
# slicer (print check), KiCad 7 (board build), offscreen OpenGL for the VTK pictures
# (without libosmesa6 / libegl1 tools/printcheck.py dies with a segmentation fault), PDF tools
apt-get install -y -q --no-install-recommends prusa-slicer kicad kicad-footprints python3-numpy zip \
    libosmesa6 libegl1 libgl1-mesa-dri poppler-utils g++
PY="${PY:-python3.13}"
$PY -m pip install -q -r requirements.txt
$PY -m pip install -q "bpy==5.2.3" || $PY -m pip install -q bpy     # Blender as a module (skin build)
$PY -c "import cadquery, trimesh, shapely, networkx, cairosvg, bpy; print('python side ok, bpy', bpy.app.version_string)"
/usr/bin/python3 -c "import pcbnew; print('KiCad', pcbnew.Version())"
prusa-slicer --help > /dev/null && echo "slicer ok"
# Real ESP32 build of the firmware (2026-12-04: Flash 69.5 %): needs the hosts
# api.registry.platformio.org and dl.registry.platformio.org allowed in the network settings.
$PY -m pip install -q platformio && echo "platformio ok: cd firmware && pio run"
