# ENC-178 · La biblioteca de fotos: triar i arrossegar (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 21:58 | 4acc592df | biblioteca, comparació, mapa, vistes prèvies, comptes, verificació i web (2.780 en verd; les 7 del menú, que fallen barrejades amb les del navegador, passen soles), en local | [A comprovar] |

**En tres línies:** a «Fotos» es poden triar unes quantes fotos fent un rectangle i arrossegar-les en pila fins a una carpeta. Al mòbil hi ha «Selecciona». «Fotos» ja és al menú de l'administració.

## Què s'ha fet
- Rectangle amb el ratolí, Maj per afegir, pila que segueix el punter, carpeta ressaltada i ventall en deixar-les anar.
- El moviment el fa el formulari que ja hi havia: cap acció nova al servidor.
- Entrada «Fotos» a «Web pública», amb les seves subpàgines.
- El gest, a `/en-construccio/recursos-comparacio/`, perquè el propietari el validi.
- D'ENC-176: les dues claus que el mapa desava al navegador ara són una (`cris-mapa`) i la política de galetes la declara.

## Decisions i perquè
Sense arrossegar es fa el mateix: caselles, desplegable i «Mou les fotos», també amb teclat. Amb el moviment reduït no hi ha ventall.

## Seguretat i privacitat
Només es pot arrossegar si el compte pot gestionar la biblioteca (si no, no hi ha ni caselles ni carpetes de destinació); el servidor torna a comprovar el permís. La pila és una còpia de les miniatures que ja són a la pantalla. No es desa res al navegador.

## Captures
Abans: la graella amb una casella a cada foto i el desplegable «Mou les triades a» a sota.

Després: [triades amb el rectangle](captures/2026-12-30_2158_ENC-178_rectangle.png) i [«Selecciona» al mòbil](captures/2026-12-30_2158_ENC-178_selecciona-390.png).

## Per al catàleg
- A «Web pública › Fotos» es poden moure unes quantes fotos alhora arrossegant-les fins a una carpeta; al mòbil, amb «Selecciona».
