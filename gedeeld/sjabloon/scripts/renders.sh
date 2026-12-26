#!/bin/bash
# alle vaste beelden naar renders/: camera, zon (richting,hoogte), belichting, formaat
cd "$(dirname "$0")"; printf '%s\n' "geheel 215,38 -.05 1400x1050" "zuid 200,38 -.05 1400x1050" "oost 130,38 -.05 1400x1050" "noord 250,38 -.05 1400x1050" "west 240,38 -.05 1400x1050" "lucht 215,42 -.1 1400x1100" |
xargs -P 2 -L 1 sh -c './render.sh --camera $0 --zon $1 --licht=$2 --formaat $3 --samples ${SAMPLES:-72} >/dev/null 2>&1 && echo $0'
