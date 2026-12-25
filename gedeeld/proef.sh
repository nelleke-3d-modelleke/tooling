#!/bin/bash
# proefrenders naast elkaar: proef.sh uit.jpg samples formaat camera[:azimut,hoogte]...
u=$1; n=$2; f=$3; shift 3; d=$(mktemp -d); i=0
for c in "$@"; do i=$((i+1)); z=${c#*:}; [ "$z" = "$c" ] && z=225,40; "$(dirname "$0")/render.sh" --licht=${LICHT:--.12} --camera "${c%%:*}" --zon "$z" --samples $n --formaat $f --uit "$d/$i.png" > "$d/$i.log" 2>&1 & done; wait
python3 "$(dirname "$0")/contact.py" "$u" ${f%x*} 2 $d/*.png; rm -r "$d"
