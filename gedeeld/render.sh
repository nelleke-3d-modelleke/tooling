#!/bin/sh
# eigen Blender-omgeving (bpy); alle modellen delen die
exec "$HOME/.cache/klussen-render/bin/python" "$(dirname "$0")/render.py" "$@"
