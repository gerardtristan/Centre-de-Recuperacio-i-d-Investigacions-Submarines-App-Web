# CAT-12 · Catàleg al dia fins a la PR #1078

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 20:55 | e03ad7d6 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1053 a #1078, que són els lots Q, R i S, i la decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). El catàleg passa de 381 a 382 funcions.

## Què s'ha fet
- **Àrees:** una funció nova, respondre les baixes d'activitat que demanen els socis (C-98). Tancar una notificació del proveïdor sense intent (B-14) passa d'apagada a funciona: només lligar-la a un càrrec continua apagat. Canvien, entre altres, la conciliació (B-46 a B-52), el pagament a mitges i el rebut d'una transferència (B-03 a B-06), els mandats i la campanya (B-21 a B-24), la targeta guardada (B-18 i B-26), les titulacions declarades (C-43 i C-49), la fitxa resumida (C-57) i la destrucció de dades de proveïdors (D-53, apagada).
- **Catàleg:** recompte (382: 311 funcionen, 46 apagades, 15 fictícies, 10 sense pantalla), connexions, historial i índex per perfil. Els ajustos passen de 195 a 204 valors, i els textos de correus que s'editen, de 62 a 67.
- **Mancances:** dues de noves, totes dues a «Bloqueja deixar Cluber»: una remesa que el banc abona menys els retornats immediats no es pot casar (MAN-59, pendent del banc, P-237) i les dades legals del club (MAN-60, P-1243 i P-1240). Posades al dia: MAN-03, MAN-05, MAN-15, MAN-18, MAN-20, MAN-21, MAN-23, MAN-34, MAN-51 i MAN-58. Cap de resolta del tot.
- **Encàrrecs:** cap de nou. Vuit dels antics (ENC-002, 005, 017, 030, 052, 054, 056 i 058) diuen la resposta que ha donat la decisió 131 i on s'ha fet.

## Problemes trobats
- El pla diu que els rebuts retornats a l'instant es registren i la remesa es concilia (L-M05b-05), però el codi no deixa registrar un retornat abans de liquidar la remesa. És la MAN-59.
- La data d'una factura d'una despesa es comprova al formulari i no al servei. Avui és l'únic lloc per on entra.
- Hi havia desenes de connexions d'un sol costat a les fitxes amb canvis. S'han completat. A les altres encara n'hi ha.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els títols i les marques de l'índex coincideixen amb les fitxes; els enllaços i les àncores existeixen; les connexions de les fitxes amb canvis de contingut són a tots dos costats (algunes, amb un interval o el nom de l'àrea); gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Evidències
- Document: `docs/funcionalitats/ · 23/12/2026`

## Termes nous
- Cap.
