# ENC-162 · Columnes i arrossegar sobre la pàgina (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 20:15 | f456b039c | web, vistes prèvies, verificació i editor al navegador (1436 i les que fallaven), en local | [A comprovar] |

**En tres línies:** a la vista prèvia, els blocs s'arrosseguen per la nansa, també entre columnes, i una línia diu on cauran. La secció es fa d'1, 2 o 3 columnes. Sense arrossegar: «Mou a», amb la llista dels blocs niada.

## Què s'ha fet
- Nansa a cada bloc de la vista prèvia i arrossegar entre columnes (Sortable, que ja hi era).
- Columnes amb botons 1, 2 i 3, «+» a les columnes buides i la secció fora del tauler dins d'una columna.
- «Mou a» amb els llocs que diu el servidor, i els blocs de dins a la llista.
- El contenidor dels missatges és una regió viva: el lector de pantalla hi sent on ha quedat el bloc.
- El gest, a la comparació («Montaje · arrossegar»), perquè el propietari el validi.

## Decisions i perquè
El navegador només diu d'on surt el bloc i sota de què cau; el moviment el fa el servidor, que ja en té les regles. Si no el pot fer, la vista prèvia es torna a carregar.

## Seguretat i privacitat
Cap permís nou. El servidor torna a comprovar la revisió, d'1 a 3 columnes i cap secció dins d'una altra.

## Captures
Abans: [l'editor](captures/2026-12-30_1914_ENC-177_aspecte.png) i [al mòbil](captures/2026-12-30_1914_ENC-177_aspecte-mobil.png).

Després: [columnes](captures/2026-12-30_2015_ENC-162_columnes.png), [al mòbil](captures/2026-12-30_2015_ENC-162_columnes-390.png), [apilades al mòbil](captures/2026-12-30_2015_ENC-162_apilades-390.png) i [la mostra del gest](captures/2026-12-30_2015_ENC-162_mostra.png).

## Per al catàleg
- A l'editor de la web, els blocs es poden arrossegar sobre la pàgina i una secció es fa d'una, dues o tres columnes.
