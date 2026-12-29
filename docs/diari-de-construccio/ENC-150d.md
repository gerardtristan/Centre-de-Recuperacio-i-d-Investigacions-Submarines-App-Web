# ENC-150 (peça) · La graella de material d'una activitat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 15:33 | (aquest mateix) | 124 unitàries i 1 de navegador (les de la peça, les mostres i els tokens) | [A comprovar] |

**En tres línies:** una fila per participant i una columna per tipus de material, amb l'estat de cada cel·la dit amb paraules. A 390 px, una targeta per participant. És la peça amb dades inventades, a `/en-construccio/material-graella/`; la pantalla de debò l'ha de connectar el servidor.

## Què s'ha fet
- `equipment/_graella_material.html` i `static/css/material.css`.
- Estats de la cel·la: propi, club (codi i talla), centre (talla o unitats), per assignar, sense resposta i no el demana.
- Les accions en bloc i la llista de lloguer, a dalt.
- `docs/design-system.md` §6.48.

## Decisions i perquè
- «Per assignar» porta barra ambre i no el fons daurat del dibuix: el daurat ple és només per a l'acció principal (P-981 A).
- A partir de 600 px la graella es desplaça de costat quan no hi cap, amb el nom fix a l'esquerra: el club pot tenir vuit o nou tipus.

## Seguretat i privacitat
La peça només pinta el que rep: les accions i els enllaços hi són si el compte els pot fer, i el servidor ho ha de tornar a comprovar. Cap dada de salut. Cap canvi a models, serveis, vistes ni permisos.

## Què queda
Connectar-la a la pantalla de l'activitat (PILOT) i la pestanya «Material». No s'ha provat amb un lector de pantalla ni amb un telèfon de debò.

## Captures
![La graella, 1280 px](captures/2026-12-29_1533_ENC-150d_graella-1280.png)
![La graella, 390 px](captures/2026-12-29_1533_ENC-150d_graella-390.png)

*29/12/2026 15:33 (Europa/Madrid) · local, dades inventades*

## Retocs demanats en connectar la graella
- Tres claus opcionals: `files[].id` (àncora `#participant-<id>`), `celles[].alerta` (icona, «No es pot lliurar» i barra d'avís) i `celles[].accio` (botó petit per a «Lliura» o «Retorna», per POST amb CSRF). Sense les claus, la graella surt com abans.
- A 1280 px, amb cinc tipus i els botons, la graella hi cap sense desplaçar-se (ho comprova la prova de navegador).
- Proves: 46 (les de la peça, la de navegador de la graella i el mapa de proves). CI: [A comprovar].

![La graella amb botons i avís, 1280 px](captures/2026-12-29_1725_ENC-150d_accions-1280.png)
![La graella amb botons i avís, 390 px](captures/2026-12-29_1725_ENC-150d_accions-390.png)

*29/12/2026 17:25 (Europa/Madrid) · local, dades inventades*
