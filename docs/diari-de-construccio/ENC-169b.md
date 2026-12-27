# ENC-169 (retocs) · Els diàlegs, després de la revisió

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 [HORA] | [COMMIT] | [PROVES] | [A comprovar] |

**En tres línies:** abans de perdre un text escrit, el diàleg pregunta «Vols sortir sense fer res?»; els formularis curts comencen pel primer camp; treure un avís i retirar un rol es confirmen. Al mòbil, la barra del soci s'amaga mentre s'escriu.

## Què s'ha fet
- `dialeg.js`: la pregunta abans de sortir amb text escrit i el focus al primer camp.
- «Treu» i «Treu tots els llegits» (safata d'avisos) i «Retira el rol» es confirmen en una finestra; sense JavaScript continuen funcionant.
- El diàleg de retirar una notícia diu què passa: desapareix de la web i no es pot tornar a publicar.
- Neteja: el gràfic de barres ja no té la branca de les xifres amagades (el dashboard no n'amaga cap).

## Decisions i perquè
- **Els servidors no canvien:** els permisos i les validacions són els mateixos.

## Com se sap que funciona
- Proves al navegador del diàleg (rol, sense JavaScript, sessió caducada, 404, barra del soci) i de la safata d'avisos.
