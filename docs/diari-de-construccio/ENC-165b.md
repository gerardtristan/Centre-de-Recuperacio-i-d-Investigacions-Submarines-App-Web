# ENC-165 (b) · Canviar qui dona una sessió: la peça

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 00:35 | a431dc59 | 104 unitàries i de navegador (les dels fitxers tocats) i 32 de navegador | [A comprovar] |

**En tres línies:** hi ha la peça per repartir les sessions d'un instructor que falta. Es veu amb dades inventades a `/en-construccio/reassignar/`. Falta que el servidor proposi els instructors i desi els canvis.

## Què s'ha fet
- `templates/core/calendari/_reassigna.html`: una taula amb un desplegable per sessió i, al costat, a qui s'avisarà i «Confirma els canvis».
- La mostra que ja hi havia fa servir la peça. Sistema de disseny §6.44.

## Decisions i perquè
- Es treu el marge d'hora de la mostra antiga: l'encàrrec només canvia qui dona la sessió. Moure dates és la vista de mes.
- Cada sessió envia la seva versió, perquè el servidor no trepitgi un canvi fet mentrestant.

## Seguretat i privacitat
La peça no decideix res: el servidor ha de tornar a comprovar el permís, cada tria i la versió. La mostra surt desactivada.

## Què queda
El servidor (PILOT) i la part (c), la vista de mes. Cap mòbil de debò.

## Captures
![Reassignar, 1280 px](captures/2026-12-29_0035_ENC-165b_reassignar-1280.png)
![Reassignar, 390 px](captures/2026-12-29_0035_ENC-165b_reassignar-390.png)

*29/12/2026 00:35 (Europa/Madrid) · local, dades inventades · commit a431dc59*
