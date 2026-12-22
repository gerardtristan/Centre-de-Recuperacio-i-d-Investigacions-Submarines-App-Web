# CAT-09 · Catàleg al dia fins a la PR #962

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 22:12 | 9c817d3d | document | [A comprovar] |

**En tres línies:** cinquena passada del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #941 a #947 i #950 a #960; la #961 i la #962 només n'agrupen d'altres. El recompte passa de 369 a 371 funcions, amb 43 apagades en lloc de 42.

## Què s'ha fet
- **Àrees:** dues funcions noves: B-56 (anul·lar un pagament registrat a mà, apagada) i C-94 (representant d'un convidat menor de 14 anys). La resta són canvis a fitxes que ja hi eren: cues de feina, safata d'avisos, textos dels correus, fotos amb menors i dades bloquejades.
- **Catàleg:** recompte (371: 301 funcionen, 43 apagades, 15 fictícies, 12 sense pantalla), connexions, historial i índex per perfil. Els ajustos passen de 143 a 163 valors, en 16 apartats.
- **Mancances:** resoltes MAN-33, 37 i 39; en part, MAN-18, 20, 21, 32 i 41. Noves: MAN-50 a MAN-55.
- **Encàrrecs:** fets ENC-017, 023, 024, 025, 026 i 031; en part, ENC-018 (a, b i d), ENC-028 (a) i ENC-029 (la part de DISSENY).

## Problemes trobats
- El catàleg deia que les activitats creades abans d'una plantilla de material no demanen mai el material (C-80, C-81, MAN-46). El codi fa el contrari: sense llista pròpia, segueixen la plantilla. Corregit, també a l'historial.
- El PDF d'una factura d'una persona esborrada no es destrueix en acabar el termini legal, i la identitat sí (MAN-55). Avui no n'hi ha cap: la facturació és apagada.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els enllaços i les àncores existeixen; les connexions noves són a tots dos costats; gitleaks no troba res.

## Evidències
- Document: `docs/funcionalitats/ · 22/12/2026`

## Termes nous
- Cap.
