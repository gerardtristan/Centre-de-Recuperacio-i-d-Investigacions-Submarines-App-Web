# CAT-20 · Catàleg al dia fins a la PR #1287

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 23:05 | e36f3bb5 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1264 a #1287 (l'onada 5 de la decisió 134, de l'ENC-148 a l'ENC-152, i les decisions 138 i 139), fins a `3e7535a0`. El catàleg passa de 399 a 402 funcions.

## Què s'ha fet
- **Tres fitxes noves:** «Costos i preus» del material d'una activitat (C-107), el preu que puja i que ha d'acceptar el participant (C-108, apagada) i canviar el material que es va demanar (C-109).
- **Quatre fitxes amb un nom nou:** «Llistes de material» (C-80, abans «Material típic»), «Càrrec del material al participant» (C-85, ara també el del club; apagada), «Cost i preu d'ús del material del club» (C-89) i «Catàleg de material» (C-96).
- **Cost de material previst (C-15):** surt sol. S'han tret del catàleg el camp escrit a mà, l'avís que havia quedat antic, el botó de recalcular i el permís AC23, a les fitxes, a les connexions i a les notes.
- **Graella:** assignar, lliurar i retornar (C-82 i C-83) es fan a la pestanya «Material» de l'activitat.
- **Menú (F-30):** «Material» sense pestanyes; «Tarifes i plantilles» i «Cost d'ús» ja no hi són.
- **Ajustos:** dos valors nous, 235 en total: fins quan es pot canviar el material i el text del correu d'un preu que puja.
- **Mancances:** cap de tancada ni de nova. La MAN-70 val ara també per al material del club.

## Problemes trobats
- La #1271 diu que una línia pot demanar fins a 99 unitats i el codi n'admet 100. La fitxa no en posa cap xifra.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; cap connexió nova d'un sol costat; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla. Les #1283 a #1287 es van llegir de la seva branca (`e39a71ec`), abans de fusionar-la.

## Què queda
- Els càrrecs del material continuen apagats fins que hi hagi resposta a la P-1269, la P-1357, la P-1371, la P-1390 i les P-1393 a P-1396, i es faci la MAN-70.

## Evidències
- Document: `docs/funcionalitats/ · 29/12/2026`

## Termes nous
- Cap.
