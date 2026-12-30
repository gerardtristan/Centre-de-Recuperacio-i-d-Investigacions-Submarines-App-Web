# ENC-161 · Fotos sense sortir de la pàgina (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 20:37 | 68d466a0c, 948c7fb2b | web, vistes prèvies, verificació i editor al navegador (1438), en local | [A comprovar] |

**En tres línies:** es deixa anar una foto de l'ordinador sobre la vista prèvia, es substitueix i es retalla i centra sense sortir de la pàgina. El diàleg demana text alternatiu, permís d'ús i consentiment. El centre es nota on la foto es retalla.

## Què s'ha fet
- Deixar anar una foto (entre blocs o damunt d'una altra), eines «Substitueix» i «Retalla i centra» damunt la foto i botons al panell.
- Diàleg de pujada i diàleg de retall (estirant, amb reguladors o amb un clic al centre).
- Avís al diàleg amb les fotos de la web apagades (`images_on` al context de l'editor).
- Punt central amb classes (la CSP no admet `style=`).
- De passada: la llista de fotos del panell tornava a posar el nom al costat de la foto; ara va a sota.
- El gest, a la comparació («Montaje · fotos»), perquè el propietari el validi.

## Decisions i perquè
«Descripció» del dibuix j1 no s'ha fet: no hi ha cap acció al servidor per canviar el text d'una foto des de la pàgina; es fa a la biblioteca. El mateix diàleg avisa que des d'aquí no es pot corregir.

## Seguretat i privacitat
El servidor comprova el fitxer, el text alternatiu, el permís d'ús i el consentiment, i cap permís nou. El retall no amaga res (la foto sencera continua publicada) i cap text no el proposa per treure ningú.

## Captures
Abans: [l'editor sense eines de foto](captures/2026-12-30_2015_ENC-162_columnes.png).

Després: [eines damunt la foto](captures/2026-12-30_2037_ENC-161_eines.png), [al mòbil](captures/2026-12-30_2037_ENC-161_eines-390.png), [el diàleg de pujada](captures/2026-12-30_2037_ENC-161_dialeg-390.png) i [el retall](captures/2026-12-30_2037_ENC-161_retall-390.png).

## Per al catàleg
- A l'editor de la web, es poden deixar anar fotos a la pàgina, substituir-les i retallar-les i centrar-les.
