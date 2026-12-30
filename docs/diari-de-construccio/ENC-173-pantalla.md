# ENC-173 · Quant triga cada tràmit (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 19:31 | 1828499d6 | dashboard, comparació, vistes prèvies, menú i la de navegador (279), en local | [A comprovar] |

**En tres línies:** al panell General, l'etapa que frena cada tràmit porta l'etiqueta «on s'encalla». En obrir una etapa, les barres creixen un cop. «Lapso» és a la pàgina de comparació.

## Què s'ha fet
- L'etiqueta, amb icona i paraules, en lloc del parèntesi.
- Les barres creixen en obrir l'etapa; amb el moviment reduït, hi són d'entrada.

## Decisions i perquè
Es conserva la taula i els desplegables del servidor: ja funcionen amb teclat i sense JavaScript.

## Seguretat i privacitat
Cap canvi: el bloc no porta cap nom i cada enllaç demana el permís del seu mòdul.

## Captures
Abans: [el bloc](captures/2026-12-30_1735_ENC-173_tramits-1280.png) i [al mòbil](captures/2026-12-30_1735_ENC-173_tramits-390.png).

Després: [el bloc](captures/2026-12-30_1931_ENC-173_pantalla.png) i [al mòbil](captures/2026-12-30_1931_ENC-173_pantalla-mobil.png).

## Per al catàleg
- Al dashboard, «Quant triga cada tràmit» marca amb «on s'encalla» l'etapa que frena.
