---
name: nieuw-gebouw
description: Een bestaand of verdwenen gebouw nabouwen als gedetailleerd FreeCAD-model met foto's, laserhoogte en gebouwenregister als bron. Gebruik dit bij "voeg gebouw X toe", "maak een model van ...", het verbeteren van een gebouwmodel aan de hand van foto's, of een vraag over bronnen en auteursrecht van een model.
---
# Nieuw gebouw

Doel: een model dat je naast een foto kunt leggen, waarvan bekend is wat gemeten en wat aangenomen is, en waarvan elke bron is vastgelegd.

`TOOLING` is de map van deze repo. In een modelmap staan na stap 1 dezelfde scripts in `scripts/`; dat zijn kopieën, dus een verbetering die voor elk gebouw geldt hoort óók in `TOOLING/gedeeld/`.

## 0. Eerst duidelijk krijgen
- Welk gebouw, en in welke tijd? Bij een verbouwd of gesloopt gebouw maakt het jaar alles uit. Vraag het als het niet uit de opdracht blijkt.
- Oefenen of publiceren? Zonder duidelijke opdracht blijft alles lokaal: geen repo aanmaken, niets op de site.
- Gaat het om een woonhuis van een particulier, overleg dan eerst: gevels zijn openbaar, een plattegrond of interieur niet.

## 1. Beginnen
```sh
TOOLING/nelleke nieuw <map> "<adres>"                    # of "51.49,4.28", RD "78628,390340" of "rijksmonument 517119"
```
Dit haalt adres, BAG-omtrek, laserhoogte (AHN), luchtfoto's en buurpanden (3DBAG) op, zet een bouwbaar blokmodel klaar en begint de bronnenlijst. Bekijk daarna **altijd** `scripts/lokaal/lucht_*.jpg` en de gekozen omtrek: is dit het goede pand?

- `--pand <nr>`: ander of extra BAG-pand. `--verdwenen`: gesloopt gebouw, geen pand zoeken.
- `--omtrek "x,y x,y ..."` (RD): het gebouw is een deel van een groter pand, zoals een kapel in een kloostercomplex. De rest blijft als buurpand staan. Neem de omtrek aan de vrije kanten een halve meter ruimer dan de muur, inclusief portaal en steunberen, anders blijven er splinters van het buurpand voor de gevel staan.
- De oorsprong is het midden van de omtrek en verschuift dus mee met een andere omtrek. Leg een vast punt van het gebouw in RD vast en reken daarmee.

## 2. Bronnen en rechten
Leg elke bron vast op het moment dat je hem opent, niet achteraf.
```sh
scripts/bronnen.py zoek "Category:..."      # Wikimedia Commons; zonder woorden: foto's rond het gebouw
scripts/bronnen.py commons 1 4 7            # ophalen met maker, licentie, versie en controlesom
scripts/bronnen.py monument 517119          # tekst uit het Rijksmonumentenregister
scripts/bronnen.py url <adres> --titel .. --maker .. --licentie ..
scripts/bronnen.py gebruik B01 maten,voorbeeld --onderdelen "voorgevel, portaal"
scripts/bronnen.py ontwerper "Naam" --sterfjaar 1914
scripts/bronnen.py lijst; scripts/bronnen.py controle
```
Zoek verder in regionale archieven, beeldbanken, het monumentenregister, kerk- en molendatabanken en oude kranten. Weigert een site automatisch ophalen, omzeil dat niet; vraag de gebruiker om de foto.

Regels:
- **Maten en vormen aflezen** mag van elke foto die je mag bekijken. **De foto zelf** (als textuur, op de site, in de repo) alleen met een licentie die dat toestaat.
- Modellen zijn CC BY-NC 4.0. Materiaal onder "GelijkDelen" (CC BY-SA) of "alle rechten voorbehouden" komt dus nooit ín het model.
- Foto's van anderen gaan niet mee in git; `referentie/bronnen.json` en `RECHTEN.md` wel.
- Op het **ontwerp** kan ook auteursrecht rusten, tot 70 jaar na het overlijden van de ontwerper. Vul het sterfjaar in. Bij een recent gebouw, beeld of logo: meld het aan de gebruiker vóór publicatie.
- Komt er een **claim** binnen: antwoord niet namens de gebruiker. Zoek de bron op in `bronnen.json`, laat zien wat ervan is gebruikt, onder welke licentie en waar het bewijs staat, en stel voor wat er kan: naam toevoegen, onderdeel vervangen of het model tijdelijk offline halen. Verwijder geen bewijs. Dit is een administratie, geen juridisch advies.

## 3. Meten
Volgorde van vertrouwen: opmeting of bouwtekening, laserhoogte, luchtfoto, teruggerekende foto, schatting.

- **Laser**: nokhoogte, dakhelling, goothoogte, richting. Bij daken klopt dat op enkele centimeters. De rand van een dak is geen muurvlak: trek de overstek eraf.
- **Foto's terugrekenen** met `scripts/passen.py foto.jpg punten.json`. Kies punten op verschillende diepten, niet allemaal in één gevel. Een restfout onder 0,3% van de fotobreedte is goed. `--meet` leest maten af in een gevelvlak, `--over` tekent het model over de foto.
- Meerdere foto's: reken standpunten én onbekende maten in één keer uit, met de laserhoogte als houvast. Eén foto alleen geeft een schaalfout die je niet ziet.
- Let op bij afgelezen maten: ze gelden alleen voor het vlak dat je opgeeft. Een deur in een kopse muur geeft in het vlak van de zijmuur onzin. Kloppen luchtfoto en foto niet met elkaar, dan is het vlak meestal verkeerd.
- Herhaling helpt: vensterassen, steunberen en baksteenlagen liggen op een vaste maat.
- Bij kerken zijn "west" en "zuid" in beschrijvingen vaak liturgisch. Controleer met de kaart.
- Schrijf bij elke maat of hij gemeten of aangenomen is ([L] laser, [O] luchtfoto, [F] foto, [A] aangenomen). Dat komt later op de site.

## 4. Bouwen
Alles in `scripts/bouw_model.py`, met `gereedschap.py`, `bekleding.py` (losse bakstenen, leien, pannen), `vrij.py` (krullen, bladeren, geveegde profielen) en `beelden.py`. Teken in de assen van het gebouw en draai alles aan het eind naar x = oost, y = noord. Houd groepen en namen leesbaar: de gebruiker werkt verder in FreeCAD.

```sh
scripts/bouw.sh                                          # let op "ongeldige vormen: []"
LICHT=0 scripts/proef.sh proef.jpg 12 900x700 geheel:215,40 lucht:215,42
```

Waar het in de praktijk op misging; loop dit na:
- Vlak en gladjes: geef dagkanten, dorpels, lijsten, sluitstenen, hemelwaterafvoer, beugels, verweerde steen, echt gras en rimpels in water.
- Aantallen: tel lagen natuursteen, schoorsteenstijlen, roeden, vensters en ornamenten op de foto en in het model.
- Elke **deur**, lantaarn, regenpijp en elk bord apart nalopen. Een laag bakstenen kan een deur of venster afdekken: controleer openingen met een render recht van voren.
- Ornamenten per stuk vergelijken; links en rechts zijn niet altijd gelijk.
- Achter topgevels en torens: geen gaten in het dak.
- Gespiegelde of zwevende bekleding op zijvlakken van uitbouwen.
- Niets toevoegen dat op geen enkele foto staat. Wat je niet ziet: eenvoudig houden en melden als aangenomen.

## 5. Vergelijken met de foto
Render vanaf het standpunt van de fotograaf (`--pos --doel --hoek --schuif`, `passen.py` geeft de waarden) en leg beide naast elkaar. Staat er nu nieuwbouw op die plek, gebruik `--kaal`. Vergelijk ook kleur bij vergelijkbaar zonlicht. Herhaal tot je alleen nog verschillen ziet die je kunt uitleggen.

Daarna: `scripts/inkleuren.py` draaien in de FreeCAD-GUI (of `nelleke <map> bouw`, dat doet beide), aantal objecten vergelijken met de uitvoer van de bouw, en `scripts/renders.sh`.

## 6. Publiceren (alleen na akkoord)
1. `scripts/bronnen.py controle` zonder fouten; aandachtspunten met de gebruiker bespreken.
2. README van het model: wat is gemeten, wat aangenomen, bronnen met links. Geen persoonsgegevens, ook niet in git-naam en e-mailadres.
3. Repo in de organisatie, GitHub Pages via Actions, en de pagina laten bouwen uit het `.FCStd`.
4. Site: regel in `bron/gebouwen.py` met tekst, gemeten/aangenomen, feiten en bronnen; bijschriften per camera; repo toevoegen aan `bron/alles_bijwerken.sh`.
5. Overzicht van de organisatie en de lijst met modellen in de workflow van deze repo aanvullen.
6. Live controleren: pagina opent, model laadt, aantal driehoeken klopt met het nieuwe bestand.

## Klaar als
- Model en foto naast elkaar kloppen, gemeten en aangenomen delen zijn benoemd en de bronnencontrole slaagt.
- De gebruiker de renders heeft gezien, met een eerlijke lijst van wat nog geschat is.
