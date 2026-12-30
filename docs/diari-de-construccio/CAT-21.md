# CAT-21 · Catàleg al dia fins a la PR #1310

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 14:56 | 6b92e639 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1288 a #1310: les respostes de la decisió 140 (ENC-180) i el principi de l'onada 6 (ENC-153 a ENC-156). El catàleg passa de 402 a 406 funcions.

## Què s'ha fet
- **Quatre fitxes noves:** la cerca global (F-38), les dreceres de l'inici (F-39), la barra de pestanyes de l'administració (F-40) i les pestanyes fixades (F-41). Totes funcionen.
- **Inici de l'administració (F-28):** refeta. Ja no hi ha les targetes del menú.
- **Marge previst (C-15, D-10 i D-12):** sense cap inscripció, és el marge «si s'omple».
- **Material (C-81, C-82, C-85 i C-91):** «Ho porto tot», «No li cal res més» i les regles noves dels càrrecs, que continuen apagats. El tresorer pot anul·lar el d'una inscripció cancel·lada (B-60).
- **Medi ambient (C-51, C-54 i C-55):** dues persones que desen alhora i documents lligats a un projecte.
- **Decisió 140:** on deia «opció per defecte», ara hi ha la resposta.
- **Ajustos:** cinc valors nous, 240 en total.
- **Mancances:** cap de tancada ni de nova.

## Problemes trobats
- La #1302 diu que el correu d'un no soci no surt al resultat de la cerca, i sí que hi surt. És el mateix que ja es veu al llistat «No socis», amb el mateix permís. El text de la PR ja està corregit.
- El límit de 30 cerques per minut també compta obrir la finestra i cada pausa mentre s'escriu.
- La RN-M01-110 diu que els ajustos es troben pel nom i per l'ajuda. El codi només mira el nom i l'apartat, perquè cap ajust no té text d'ajuda. La #1310 corregeix el text de la regla.
- La fitxa de les pantalles en construcció (F-34) en comptava 21, i en són 24.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; cap connexió nova d'un sol costat; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla. Les #1297 a #1310 es van llegir de la seva branca (`690d1974`), abans de fusionar-la.

## Què queda
- Els càrrecs del material esperen la P-1269, la MAN-70 i la confirmació de la junta i el tresorer.
- Continuen obertes la P-1376 i la P-1377 (què troba la cerca), la P-1381 (les accions habituals de l'inici) i la P-1397 (quan es mira el marge baix).

## Evidències
- Document: `docs/funcionalitats/ · 30/12/2026`

## Termes nous
- Cap.
