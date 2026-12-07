#!/bin/zsh
# Trace all models and post-process into web/src/drawings/*.json
set -e
cd /Users/veer/OWOW/blender
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python drawings.py -- "$@" 2>&1 | grep -E "DRAWN|Error|rror:" || true
OUT=/Users/veer/OWOW/web/public/drawings
mkdir -p $OUT drawings/preview
post() { python3 svg_post.py "$@"; }
for n in arm manufacturing electronics logistics retail hospitality agriculture; do post $n drawings/raw drawings/preview; done
post hand drawings/raw drawings/preview bolt wrench imu hand
post worker drawings/raw drawings/preview headcam imu task --frame
post deploy drawings/raw drawings/preview robot --frame
post worker_solo drawings/raw drawings/preview headcam imu
python3 gen_terrain.py && post terrain drawings/raw drawings/preview
cp drawings/preview/*.json $OUT/
