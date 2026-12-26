#!/bin/sh
# Bouwt model/@NAAM@.FCStd buiten de FreeCAD-GUI om. PY = de python uit de FreeCAD-AppImage (standaard: die van de draaiende FreeCAD).
M=$(ls -d /tmp/.mount_freeca* 2>/dev/null | head -1)
[ -n "$M" ] || { echo "Start eerst FreeCAD (AppImage)"; exit 1; }
PYTHONPATH="$M/usr/lib" exec "$M/usr/bin/python" "$(dirname "$0")/bouw_model.py"
