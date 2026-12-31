# ENC-182 (c) i (d) · La pestanya que creix, el resum que s'omple, i Firefox i Safari

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 31/12/2026 08:41 | 915178230 | pestanyes, cerca, dues pantalles, inscripció i material a Chromium; les quatre primeres, també a Firefox i WebKit, en local | [A comprovar] |

**En tres línies:** a l'administració, la pestanya oberta creix quan el seu títol no s'hi llegeix. A la inscripció presencial, el resum del material s'omple mentre es tria. Les pestanyes, la cerca i les dues pantalles de costat s'han provat amb Firefox i amb el motor de Safari.

## Què s'ha fet
- `solapas.js` i `solapas.css`: l'oberta creix el que li falta al títol, i mai més que la tira. Les altres continuen iguals ([design-system §6.11](../design-system.md)).
- `resum-tria.js`: cada material amb resposta surt al resum amb les paraules del resum final. No toca cap import (§6.47).
- Les proves del navegador es poden passar amb `--browser firefox` i `--browser webkit`.

## Decisions i perquè
- Són la P-1420 C i la P-1421 C de la [decisió 142](../decisions/142-respostes-del-propietari-del-31-12-2026.md).
- La pestanya creix sense moure's: la barra es pinta de nou a cada pàgina, i un moviment a cada clic cansaria.
- «Els imports es posen al dia en continuar» ja no surt a la inscripció presencial: allà el material no té preu.

## Problemes trobats
Cap error de la plataforma a Firefox ni a WebKit. El que fallava era de les proves:
- Firefox no comença les transicions del que hi ha dins d'un plegable tancat, i l'espera de la captura no acabava mai.
- Si la barra es pinta de nou amb el cursor quiet a sobre, Firefox i WebKit no tornen a ensenyar «Posa-la al costat» fins que el cursor es mou.
- A WebKit, el treballador de servei de la web instal·lable es salta les respostes simulades de les proves.
- A WebKit, el clic simulat movia la pàgina 56 px; amb el ratolí i amb el teclat no es mou.

## Com se sap que funciona
`test_solapas.py`, `test_inscripcio_passos_enc144.py` i `test_activitats_inscripcio.py`: l'amplada, el text sencer, el resum en viu, el text amb HTML com a text, el total que no canvia i el moviment reduït. El CI les passa amb Chromium; Firefox i WebKit s'han passat en local.

## Seguretat i privacitat
El resum només repeteix el que hi ha al formulari de la mateixa pantalla: no es desa ni s'envia res.

## Captures
[La pestanya oberta](captures/2026-12-31_0830_ENC-182_pestanya.png) i [el resum del material](captures/2026-12-31_0830_ENC-182_resum.png).
