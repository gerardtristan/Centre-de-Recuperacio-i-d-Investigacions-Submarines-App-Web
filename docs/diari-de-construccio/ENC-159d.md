# ENC-159 (d) · L'editor: barra de format i vista prèvia

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 09:14 | 2a132729 | 268 unitàries i les de navegador de l'editor | [A comprovar] |

**En tres línies:** a la barra de format, el botó que està posat (negreta, cursiva, llista) es veu marcat. La vista prèvia de l'editor comença al mòbil.

## Què s'ha fet
- La barra té classe i estil propis al CSS; ja no en posa el JavaScript.
- El botó premut pren el color de «sistema».
- A «Dispositiu», «Mòbil» és el triat d'entrada. Tauleta i Escriptori, a un clic.

## Decisions i perquè
A la columna de l'editor, l'escriptori es pinta a menys de la meitat (també en una pantalla de 1920 px, perquè la pàgina no passa de 1200) i no s'hi pot escriure.

## Com se sap que funciona
Prova de navegador: l'editor obre amb «Mòbil», i «Escriptori» pinta a 1280 px i cap al marc.

## Què queda
Cap mòbil de debò.

## Captures
![Barra de format, 1280 px](captures/2026-12-28_0914_ENC-159d_barra-1280.png)
![Barra de format, 390 px](captures/2026-12-28_0914_ENC-159d_barra-390.png)
![La vista prèvia comença al mòbil, 1280 px](captures/2026-12-28_0914_ENC-159d_mobil-1280.png)

*28/12/2026 09:14 (Europa/Madrid) · local, dades inventades · commit 2a132729*
