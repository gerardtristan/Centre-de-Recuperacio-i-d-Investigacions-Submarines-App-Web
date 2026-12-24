# CAT-13 · Catàleg al dia fins a la PR #1102

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 24/12/2026 01:44 | 337d3036, 062cb9db, 63c984e5 i e1f0d1cd | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1079 a #1102, que són els lots T, U i V. El catàleg passa de 382 a 383 funcions.

## Què s'ha fet
- **Àrees:** una funció nova, anul·lar una remesa amb motiu (B-59, fictícia fins que hi hagi el banc de veritat). Recalcular el marge d'un període reobert (D-15) passa de «sense pantalla» a «funciona». Canvien, entre altres, el marge d'una activitat i l'informe per departament (D-10, D-14, D-16, D-21 i D-23), el material que segueix les dates (C-10, C-82 i C-88), les cancel·lacions amb classes de reforç (C-13, C-30 a C-33 i C-39), les devolucions de llicències (C-65, C-72 i C-73) i els intents sense permís als ajuts (A-22, D-24 a D-41).
- **Catàleg:** recompte (383: 312 funcionen, 46 apagades, 16 fictícies, 9 sense pantalla), connexions, historial i índex per perfil. Els ajustos passen de 204 a 205 valors, i els textos de correus que s'editen, de 67 a 68.
- **Mancances:** tres de noves: els certificats de donatius (MAN-61), una quota amb un pagament per revisar que el soci pot tornar a pagar (MAN-62, P-1249) i una inscripció o una llicència cancel·lada que es pot tornar a pagar si es desfà la conciliació (MAN-63, P-1258). Posades al dia: MAN-32 i MAN-59. Cap de resolta del tot.
- **Encàrrecs:** cap canvi des d'aquí; els porta el PILOT a la branca del lot.
- **Instruccions:** el punt sobre la prova «fer-se soci» diu que ja és arreglada (#1022 i #1049).

## Problemes trobats
- Llegint el codi van sortir dos forats: un ingrés es podia apuntar amb data futura, i una acció d'un ajut sense permís no quedava al registre. Tots dos són tancats a l'[ENC-098](ENC-098.md).
- La fitxa d'una activitat cancel·lada no ensenya «Què falta per tancar»; només ho fa la pantalla del marge (C-17).
- El lot V es va llegir abans de fusionar-se. El commit de `master` queda pendent a les capçaleres, a «Base» i a «Revisat fins a».

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els títols i les marques de l'índex coincideixen amb les fitxes; els canvis no afegeixen cap connexió d'un sol costat; els enllaços existeixen, excepte els dels diaris ENC-094 a ENC-099, que arriben amb el lot V; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Evidències
- Document: `docs/funcionalitats/ · 24/12/2026`

## Termes nous
- Cap.
