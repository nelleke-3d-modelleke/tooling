# Tooling

Eén Docker-image met alles om de [modellen van Nelleke 3D-modelleke](https://github.com/nelleke-3d-modelleke) te bouwen, in te kleuren en te renderen. FreeCAD of Blender installeren is niet nodig.

## Gebruik
Nodig: Docker op een x86-64-computer en ca. 6 GB schijfruimte.

```sh
git clone https://github.com/nelleke-3d-modelleke/tooling
git clone https://github.com/nelleke-3d-modelleke/oude-station

tooling/nelleke oude-station bouw                     # model opnieuw bouwen en inkleuren
tooling/nelleke oude-station render --camera perron --samples 32 --formaat 1200x800 --uit /werk/renders/proef.png
SAMPLES=24 tooling/nelleke oude-station renders       # alle vaste beelden
tooling/nelleke oude-station shell                    # zelf rondkijken
```

- Bouw altijd eerst: een render gebruikt `renders/scene.npz`, dat bij het bouwen ontstaat en niet in de repo staat.
- `bouw` overschrijft `model/*.FCStd` in jouw kopie.
- Binnen de container heet de map van het model `/werk`. Renderen gebeurt op de processor.
- De hele Sint-Gertrudiskerk: `KERK=1 tooling/nelleke peperbus bouw`.
- `renders` werkt niet bij `peperbus`, `gevangenpoort` en `markiezenhof`; gebruik daar `render --camera ...`.

## Wat zit erin
| | |
|---|---|
| FreeCAD 26.3 | officiële AppImage, gecontroleerd met een controlesom |
| Blender 4.5.18 (`bpy`) | renders met Cycles |
| Python 3.11 | numpy, scipy, shapely, matplotlib, pillow |
| Xvfb + Mesa | onzichtbaar scherm, want inkleuren kan alleen in de FreeCAD-GUI |

- `Dockerfile`, `image/` – het image; `nelleke` – het startscript.
- `gedeeld/` – hulpscripts als basis voor een nieuw gebouw (in het image: `/opt/gedeeld`). Elke modelrepo houdt een eigen kopie, zodat een wijziging hier geen bestaand model verandert.

## Controle
Bij elke wijziging bouwt GitHub Actions het image en daarna alle elf modellen: zelfde onderdelen als het gepubliceerde model, ingekleurd, en een proefrender die niet leeg is. Alleen als alles slaagt, wordt het image `latest`.

Zelf bouwen: `docker build -t tooling .` en dan `NELLEKE_IMAGE=tooling ./nelleke ...`.

## Licentie
Eigen bestanden: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.nl), met naamsvermelding (*nelleke-3d-modelleke*). De programma's in het image houden hun eigen licentie, onder meer FreeCAD (LGPL) en Blender (GPL). Gemaakt met hulp van Claude.
