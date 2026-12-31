# CAT-22 · Catàleg al dia fins a la PR #1358

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 31/12/2026 00:42 | 282ecb7c | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1311 a #1358: les respostes de la decisió 141 (ENC-181), l'onada 7 i el final de l'editor de la web. El catàleg passa de 406 a 419 funcions.

## Què s'ha fet
- **Tretze fitxes noves:** els pendents per antiguitat (B-62), guardar una activitat (C-110), la disponibilitat dels instructors (C-111), el quadrant de la setmana (C-112), les finances per àmbit (D-54), les fotos des de l'editor (E-48), l'aspecte de la pàgina (E-49), el mapa de pàgines (E-50), «Fes-la servir» (E-51), les fotos de les activitats a la biblioteca (E-52), quant triga cada tràmit (F-42), les signatures de correu (F-43) i les dues pantalles de costat (F-44). Totes funcionen.
- **Biblioteca de fotos (E-22):** passa de «sense pantalla» a «funciona».
- **Editor de la web (E-08 a E-17):** el «+» amb cercador, les columnes, arrossegar els blocs i 1.000 passos per desfer.
- **Decisió 141:** què troba la cerca global (F-38), quan es mira el marge baix (D-12), els comentaris retirats (A-26) i el projecte d'un document (C-55).
- **Calendari del club (A-91):** els formularis nous que el fan servir.
- **Ajustos:** cinc valors nous, 245 en total. Cap interruptor nou.
- **Mancances:** cap de tancada ni de nova. En queden retallades dues: la MAN-51 (ara només els PDF) i la MAN-34 (la plantilla, l'ordre, l'avís de revisió i Brevo).

## Problemes trobats
- Amb l'interruptor dels PDF encès, «Fotos» deixava pujar un PDF que després no es podia corregir ni retirar. Trobat en aquesta passada i arreglat a la mateixa #1358, amb una prova. És a la MAN-51.
- Pujar una foto no deixa cap entrada al registre d'activitat; la foto sí que desa qui l'ha pujat.
- El recompte de les pantalles en construcció (F-34) baixa de 24 a 20: quatre ja són de debò.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; les connexions noves són als dos costats, tret dels textos dels correus (F-18), que ja parlen de tota l'àrea; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla. Les #1356 i #1357 es van llegir de la seva branca, abans de fusionar-la.

## Què queda
- Continuen obertes, amb una opció aplicada, la P-1353, la P-1354, la P-1374, la P-1375, la P-1378, la P-1379, la P-1382 a la P-1385, la P-1388 i la P-1398.
- Les fotos de la web continuen apagades a producció (P-663).

## Evidències
- Document: `docs/funcionalitats/ · 31/12/2026`

## Termes nous
- Cap.
