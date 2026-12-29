# ENC-165 (a) · El calendari de l'administració: les peces

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 00:17 | 3c2f740a | 105 unitàries i 32 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** hi ha les tres peces del calendari de l'administració: la setmana, la llista de xocs i el detall d'un dia. Es veuen amb dades inventades a `/en-construccio/calendari-administracio/`. Falta que el servidor hi passi les activitats reals.

## Què s'ha fet
- `templates/core/calendari/_setmana.html`, `_xocs.html` i `_dia.html`, sobre l'Horario que ja tenia l'àrea del soci.
- Sistema de disseny §6.43.

## Decisions i perquè
- El dia diu quants inscrits hi ha i porta a l'activitat: els noms no s'hi repeteixen.
- El tipus surt amb el nom i un color; el daurat no, perquè és de l'acció principal.

## Seguretat i privacitat
Les peces només pinten el que reben. El servidor no passa «Canvia qui la dona» ni el material a qui no en té permís. La mostra és darrere del permís de «En construcció», amb dades inventades.

## Què queda
El servidor (PILOT) i les parts (b), reassignar, i (c), la vista de mes. Cap mòbil de debò.

## Captures
![El calendari, 1280 px](captures/2026-12-29_0017_ENC-165a_calendari-1280.png)
![El calendari, 390 px](captures/2026-12-29_0017_ENC-165a_calendari-390.png)

*29/12/2026 00:17 (Europa/Madrid) · local, dades inventades · commit 3c2f740a*
