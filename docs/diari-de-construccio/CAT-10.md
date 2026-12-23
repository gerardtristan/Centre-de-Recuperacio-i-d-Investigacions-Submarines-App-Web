# CAT-10 · Catàleg al dia fins a la PR #1020

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 03:28 | 0ace1cca, aa05643a | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #999 a #1015, la #1018 i la #1020 (aquesta, a la seva branca, abans de fusionar-la); la #1016 i la #1017 només n'agrupen d'altres. El recompte no canvia: 377 funcions. Les passades fins a la #980 i fins a la #997 (PR #981 i #998) no van tenir entrada al diari.

## Què s'ha fet
- **Àrees:** cap funció nova. Canvien fitxes que ja hi eren: el registre d'activitat amb noms i euros (A-22), el nivell oficial dels cursos (C-01, C-47), les agències de titulació (C-03), la llicència que algú ja té (C-62), els enllaços nous (C-46, C-49, C-57, D-10, D-23), dos textos (B-28, E-47), l'avís d'una despesa anul·lada (D-44) i les dades d'un any de vida (F-35).
- **Catàleg:** recompte igual (307 funcionen, 45 apagades, 15 fictícies, 10 sense pantalla), connexions, historial i índex per perfil.
- **Mancances:** resoltes MAN-56 i MAN-57; en part, MAN-19 i MAN-36. Cap de nova.
- **Encàrrecs:** fets ENC-020 i ENC-044 a ENC-050; en part, ENC-032.

## Problemes trobats
- L'índex per perfil no posava C-30, C-44, C-45 i C-62 al soci i al no soci, posava C-30 al públic i no posava C-57 a tots els rols que la fan servir. Corregit.
- Les PR de les dades de demostració diuen «cap funcionalitat nova», però el conjunt «any» encén tres interruptors (butlletí, formulari de contacte i carnet físic) al servidor de proves. No toca cap valor inicial. Ara és a F-35 i a l'apartat de la demo de la web.
- La MAN-57 és resolta, però d'inici no hi ha cap nivell de titulació: s'han de crear els de la FECDAS i dir quins cursos en porten [A verificar: responsable de cursos i sortides].
- Uns quants camps del registre d'activitat sortien en anglès, i la pantalla d'una remesa ensenyava el codi «(P-233)». Arreglat a la #1020 (ENC-050).

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els enllaços i les àncores existeixen; les connexions de les fitxes canviades són a tots dos costats; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Evidències
- Document: `docs/funcionalitats/ · 23/12/2026`

## Termes nous
- Cap.
