# ENC-180 (e) · «Ho porto tot»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 10:14 | 7f534c73 | 262 unitàries i 13 de navegador (la tria del material, la inscripció i les pantalles comunes) | [A comprovar] |

**En tres línies:** qui té tot l'equip ja no ha de respondre dotze vegades «El porto» per apuntar-se a una sortida. Prem «Ho porto tot» i canvia només el que li falta.

## Què s'ha fet
- **Un botó a sobre dels obligatoris** els marca tots com a «El porto» i diu quants n'ha marcat. El missatge també el llegeix un lector de pantalla.
- **No envia res i no toca els opcionals.** Cada material es pot canviar després.
- **És a tot arreu on es tria el material:** la inscripció del soci i la del no soci, la presencial i «Canvia el material». Les quatre pantalles fan servir la mateixa peça.
- **Només surt amb dos obligatoris o més.** Sense JavaScript no hi és, i tot funciona com sempre.

Encàrrec: [ENC-180](../funcionalitats/encarrecs.md#enc-180), decisió [140](../decisions/140-respostes-del-propietari-del-30-12-2026.md).

## Decisions i perquè
- **També canvia el que ja s'havia marcat com a «El necessito»:** el botó diu «tot». La talla que s'hagi escrit no s'esborra.
- **El servidor no se'n refia:** torna a comprovar cada resposta, com abans.

## Com se sap que funciona
`test_ho_porto_tot_enc180.py`, al navegador i amb la llista «Busseig» (12 obligatoris): es prem, se'n canvia un, s'envia i queden desats 11 de propis i un jaquet de la talla M. També prova «Canvia el material» i la pàgina sense JavaScript.

## Captures
![Inscripció amb un material canviat, 1280 px](captures/2026-12-30_1002_ENC-180e_ho-porto-tot-1280.png)
![Inscripció amb un material canviat, 390 px](captures/2026-12-30_1002_ENC-180e_ho-porto-tot-390.png)

*30/12/2026 10:14 (Europa/Madrid) · local, dades inventades · commit 7f534c73*
