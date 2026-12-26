# Tooling

<a href="https://nelleke-3d-modelleke.github.io/"><img src="https://raw.githubusercontent.com/nelleke-3d-modelleke/.github/main/profile/beeld/logo.png" align="right" width="130" alt="Nelleke 3D Modelleke"></a>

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

- **Het FreeCAD-bestand is de bron.** Iets gewijzigd in FreeCAD? `nelleke <map> scene` leest `model/*.FCStd` opnieuw in, daarna kloppen `render` en `renders` met je wijziging. Doe dit ook de eerste keer na het klonen.
- `bouw` maakt het model opnieuw uit de scripts en **overschrijft** `model/*.FCStd`. Wijzigingen die je met de hand in FreeCAD deed, ben je dan kwijt.
- Binnen de container heet de map van het model `/werk`. Renderen gebeurt op de processor.
- De hele Sint-Gertrudiskerk: `KERK=1 tooling/nelleke peperbus bouw`.
- `renders` werkt niet bij `peperbus`, `gevangenpoort` en `markiezenhof`; gebruik daar `render --camera ...`.

## Nieuw gebouw beginnen
```sh
tooling/nelleke nieuw mijn-gebouw "Dorpsstraat 28 Ossendrecht"      # adres, coördinaten of "rijksmonument 517119"
tooling/nelleke mijn-gebouw bronnen zoek                            # foto's op Wikimedia Commons, met maker en licentie
tooling/nelleke mijn-gebouw passen foto.jpg punten.json             # standpunt van een foto terugrekenen en maten aflezen
tooling/nelleke mijn-gebouw bronnen controle                        # is van elke bron vastgelegd wat mag?
```

- Je krijgt een map met een blokmodel op de juiste plek, hoogte uit de laserscan (AHN), luchtfoto's, buurpanden (3DBAG), camera's en een bronnenlijst. Alleen voor adressen in Nederland.
- Hoort het gebouw bij een groter pand, geef dan de omtrek mee: `--omtrek "x,y x,y ..."` in RD-coördinaten.
- `referentie/bronnen.json` en `RECHTEN.md` leggen per bron maker, licentie, versie, ophaaldatum en gebruik vast. Foto's van anderen blijven op je eigen computer.
- De hele werkwijze staat in [`.claude/skills/nieuw-gebouw`](.claude/skills/nieuw-gebouw/SKILL.md), ook leesbaar zonder Claude. Overal gebruiken in Claude Code: `ln -s "$PWD/tooling/.claude/skills/nieuw-gebouw" ~/.claude/skills/`.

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
Bij elke wijziging bouwt GitHub Actions het image en daarna alle modellen: zelfde onderdelen als het gepubliceerde model, ingekleurd, en een proefrender die niet leeg is. Alleen als alles slaagt, wordt het image `latest`.

Zelf bouwen: `docker build -t tooling .` en dan `NELLEKE_IMAGE=tooling ./nelleke ...`.

## Licentie
Eigen bestanden: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.nl), met naamsvermelding (*nelleke-3d-modelleke*). De programma's in het image houden hun eigen licentie, onder meer FreeCAD (LGPL) en Blender (GPL). Gemaakt met hulp van Claude.
