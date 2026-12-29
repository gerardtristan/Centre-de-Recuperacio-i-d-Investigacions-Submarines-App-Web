# ENC-151 (peces) · Costos i preus del material, i el preu que puja

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 15:40 | (aquest mateix) | 135 entre unitàries i de navegador; després de l'últim retoc, 12 (les de la peça) | [A comprovar] |

**En tres línies:** una fila per material i origen amb el cost i el preu, i sota el preu el que hi guanya o hi perd el club. El participant veu el preu d'abans, el nou i dues respostes. Són peces amb dades inventades a `/en-construccio/material-costos/`; res no s'encén.

## Què s'ha fet
- `equipment/_costos_material.html` i `equipment/_canvi_preu.html`, amb els estils a `material.css`.
- `docs/design-system.md` §6.50.

## Decisions i perquè
- El guany el calcula el servidor i la peça el diu en desar-ho («Desa igualment»): així no hi ha dos càlculs de diners.
- Els botons del participant diuen l'import («Accepto pagar 18,00 €»), no «Accepta».
- L'etiqueta dels camps d'import va a sobre quan la taula s'apila: a 320 px no hi cabien de costat.

## Seguretat i privacitat
`equipment.rental_charges_enabled` continua apagat i la P-1269 és de la junta. La peça no és cap control. Cap canvi a models, serveis, vistes ni permisos.

## Què queda
Connectar-les (PILOT), amb el motiu i el càlcul al servidor. No s'ha provat amb un lector de pantalla ni amb un telèfon de debò.

## Captures
![Costos i preus, 1280 px](captures/2026-12-29_1540_ENC-151d_costos-1280.png)
![Costos i preus, 390 px](captures/2026-12-29_1540_ENC-151d_costos-390.png)

*29/12/2026 15:40 (Europa/Madrid) · local, dades inventades*
