# Alles om de modellen van nelleke-3d-modelleke te bouwen, in te kleuren en te renderen.
FROM ubuntu:24.04 AS freecad
ARG FREECAD_VERSIE=26.3
ARG FREECAD_SHA256=e2028091b1e4168ce75f62f49e9a6694932f7865911a712efed1368ee96c39b2
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl
RUN curl -fsSL --retry 5 -o /tmp/fc.AppImage "https://github.com/FreeCAD/FreeCAD/releases/download/${FREECAD_VERSIE}/FreeCAD_${FREECAD_VERSIE}-Linux-x86_64.AppImage" \
 && echo "${FREECAD_SHA256}  /tmp/fc.AppImage" | sha256sum -c - \
 && chmod +x /tmp/fc.AppImage && cd /opt && /tmp/fc.AppImage --appimage-extract >/dev/null \
 && mv squashfs-root freecad && rm -rf /tmp/fc.AppImage freecad/usr/include freecad/usr/share/doc && chmod -R a+rX freecad

FROM ubuntu:24.04
LABEL org.opencontainers.image.source="https://github.com/nelleke-3d-modelleke/tooling" \
      org.opencontainers.image.description="FreeCAD, Blender en Python voor de modellen van nelleke-3d-modelleke"
# xvfb + mesa: inkleuren gebeurt in de FreeCAD-GUI, hier op een onzichtbaar scherm
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git gawk xvfb xauth fontconfig fonts-dejavu-core \
      libgl1 libglx-mesa0 libgl1-mesa-dri libegl1 libopengl0 libglu1-mesa libsm6 libice6 libx11-xcb1 libxkbcommon0 libxkbcommon-x11-0 \
      libxrender1 libxi6 libxxf86vm1 libxfixes3 libxcursor1 libxinerama1 libxrandr2 libxext6 libxt6t64 libdbus-1-3 libgomp1 \
 && rm -rf /var/lib/apt/lists/*
COPY --from=freecad /opt/freecad /opt/freecad
ARG UV_VERSIE=0.13.8
COPY image/requirements.txt /opt/requirements.txt
# BLENDER=0: kleine image zonder Blender, genoeg om een FreeCAD-bestand uit te lezen (taak 'scene')
ARG BLENDER=1
RUN curl -fsSL --retry 5 "https://github.com/astral-sh/uv/releases/download/${UV_VERSIE}/uv-x86_64-unknown-linux-gnu.tar.gz" | tar xz -C /usr/local/bin --strip-components=1 \
 && if [ "$BLENDER" = 0 ]; then sed -i '/bpy\|blender/d' /opt/requirements.txt; fi \
 && export UV_PYTHON_INSTALL_DIR=/opt/python UV_CACHE_DIR=/tmp/uv \
 && uv venv -q --python 3.11 /opt/blender && for i in 1 2 3 4 5 6; do uv pip install -q --python /opt/blender/bin/python -r /opt/requirements.txt && break; [ $i = 6 ] && exit 1; echo "poging $i mislukt, blender.org weigert soms even"; sleep 45; done \
 && rm -rf /tmp/uv && chmod -R a+rX /opt/python /opt/blender
ENV HOME=/home/nelleke PATH=/opt/blender/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin PYTHONDONTWRITEBYTECODE=1 LANG=C.UTF-8 XDG_RUNTIME_DIR=/tmp
# De scripts in de modelrepo's zoeken FreeCAD en Blender op deze twee plekken
RUN ln -s /opt/freecad /tmp/.mount_freecad && mkdir -p /home/nelleke/.cache /home/nelleke/Programming \
 && ln -s /opt/blender /home/nelleke/.cache/klussen-render && chmod -R a+rwX /home/nelleke && chmod a+w /etc/passwd
COPY gedeeld /opt/gedeeld
COPY image/taak image/inkleuren_start.py image/controle.py image/scene.py /opt/nelleke/
WORKDIR /werk
ENTRYPOINT ["/opt/nelleke/taak"]
CMD ["help"]
