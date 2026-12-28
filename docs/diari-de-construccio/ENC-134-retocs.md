# ENC-134 · Retocs de les pantalles de documents

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 19:01 | ebdd6fa9 | 318 (les dels fitxers tocats, les vistes de mostra i les de navegador); les comprovacions noves han fallat primer | [A comprovar] |

**En tres línies:** la llista de documents s'assembla més al dibuix acceptat, i «obligatori» ja no es llegeix com si fos part del nom del camp. La pàgina diu també quan caduca la llicència.

## Què s'ha fet
- Cada document és una fila amb icona, el tipus i, a sota, quan i qui l'ha pujat. «Obre» i «Retira» van de costat.
- La capçalera diu «Caduca el …».
- L'etiqueta «obligatori» va separada i més fluixa, a totes les pantalles que la fan servir.

## Decisions i perquè
- Es manté la taula (és la del sistema de disseny i se'n llegeix bé al mòbil) i s'hi porta l'aspecte del dibuix.
- El dibuix ensenyava noms de fitxer i el format HEIC: la pantalla no en mostra, i HEIC no s'accepta.

## Seguretat i privacitat
Només plantilla i estils: cap permís ni cap dada nous. La icona surt del tipus de fitxer, no del nom.

## Què queda
Cap mòbil de debò.

## Captures
![Els documents d'una llicència, 1280 px](captures/2026-12-28_1901_ENC-134-retocs_documents-1280.png)
![Retirar un document, 390 px](captures/2026-12-28_1901_ENC-134-retocs_retira-390.png)

*28/12/2026 19:01 (Europa/Madrid) · local, dades inventades · commit ebdd6fa9*
