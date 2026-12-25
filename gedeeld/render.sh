#!/bin/sh
# Blender-omgeving wordt gedeeld met het klussen-project (~/.cache/klussen-render)
exec "$HOME/.cache/klussen-render/bin/python" "$(dirname "$0")/render.py" "$@"
