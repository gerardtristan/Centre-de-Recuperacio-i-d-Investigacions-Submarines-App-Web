# ENC-169 (retocs) · Els diàlegs, després de la revisió

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 11:16 | 4315f945 | 951 unitàries i 96 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** abans de perdre un text escrit, el diàleg pregunta «Vols sortir sense fer res?»; els formularis curts comencen pel primer camp; treure un avís i retirar un rol es confirmen. Al mòbil, la barra del soci s'amaga mentre s'escriu.

## Què s'ha fet
- `dialeg.js`: la pregunta abans de sortir amb text escrit i el focus al primer camp.
- «Treu» i «Treu tots els llegits» (safata d'avisos) i «Retira el rol» es confirmen en una finestra; sense JavaScript continuen funcionant.
- El diàleg de retirar una notícia diu què passa: desapareix de la web i no es pot tornar a publicar.
- Neteja: el gràfic de barres ja no té la branca de les xifres amagades (el dashboard no n'amaga cap).
- Homologacions: una sola paraula, «Enviada a la federació», a l'etiqueta d'estat, al missatge i a l'ajuda del CSV.
- Conciliació: les dues frases ja no diuen que només confirma el tresorer (des de l'ENC-130 l'administrador també ho fa).

## Decisions i perquè
- **Els servidors no canvien:** els permisos i les validacions són els mateixos.

## Com se sap que funciona
- Proves al navegador del diàleg (rol, sense JavaScript, sessió caducada, 404, barra del soci) i de la safata d'avisos.

## Captures
![Retirar un rol, a la finestra, 1280 px](captures/2026-12-27_1116_ENC-169b_rol-finestra-1280.png)
![La pregunta abans de perdre el text, 390 px](captures/2026-12-27_1116_ENC-169b_rol-sortir-390.png)
![La safata d'avisos amb «Treu», 390 px](captures/2026-12-27_1116_ENC-169b_safata-treu-390.png)

*27/12/2026 11:16 (Europa/Madrid) · local, dades inventades · commit 4315f945*
