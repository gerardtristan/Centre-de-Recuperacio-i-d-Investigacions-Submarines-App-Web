# ENC-120 · La barra de filtres, sense «Filtra» sol ni opcions tallades

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 16:52 | f2d26d2a | 82 de navegador dels menús i els llistats; la nova ha fallat primer | [A comprovar] |

**En tres línies:** amb cinc camps, a 1280 px el botó «Filtra» queia sol a una segona línia, i a «Subscriptors» l'opció «Pendent de confirmar» sortia tallada. Ara el botó es queda a la fila i cada desplegable fa prou amplada per a la seva opció més llarga.

## Què s'ha fet
- Els camps de la barra parteixen d'una amplada més curta i es reparteixen el que sobra.
- Un desplegable no s'estreny per sota de la seva opció més llarga.
- Dos comentaris del menú sobre «No socis», al dia.
- Al mòbil no canvia res: els camps continuen apilats.

## Seguretat i privacitat
Només estils: cap filtre, cap permís ni cap dada nous.

## Què queda
Cap mòbil de debò.

## Captures
![La barra de «No socis», 1280 px](captures/2026-12-28_1652_ENC-120-filtres_barra-1280.png)
![La barra de «Subscriptors», 390 px](captures/2026-12-28_1652_ENC-120-filtres_barra-390.png)

*28/12/2026 16:52 (Europa/Madrid) · local, dades inventades · commit f2d26d2a*
