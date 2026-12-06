# Estat de la fase 2 a la represa (PILOT, 06/12/2026)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 06/12/2026 02:22 | 30986adf | Cap (només documentació) | [A comprovar] |

**En tres línies:** després de fusionar el lot 3 (#637), les files de l'estat que deien «en curs», «feta en part» o «bloquejada» però ja eren fetes a `master` passen a «feta», i les que no, diuen exactament què queda i de qui depèn. `fase2-pendents-externs.md` resumeix què queda per tancar la fase 2, per mòdul i per qui ho fa, amb les preguntes obertes principals. L'índex de l'estat diu que el projecte es va reprendre el 05/12/2026.

## Què s'ha fet
- A «feta»: T-M00-08 (només en quedava la 08f, «no cal»), T-M07-05, T-M07-06b (Probador, #635) i T-M07-30 (lot 3), i T-M08-13 (T-DX-146 de DISSENY, 25/11). La resta del lot 3 (T-M07-24, 26, 27, 28, 33, 35, 37, 38 i T-M09-32) ja hi era amb la #637.
- Notes al dia: T-RP-02b (feta al lot `lot/06-12-petit`, falta fusionar-la), T-RP-02c (P-330, propietari), T-M03-14 (lloc d'avisos: DISSENY i mòdul 10), T-M07-01, 16 i 19 (DISSENY; Mitjans i Dades del club a les #642 i #643), T-M07-36 (casella del 01, P-693; encendre-la, P-710 gestoria), T-M08-01 (encara sense tasca T-DX).
- [`fase2-pendents-externs.md`](../estat/fase2-pendents-externs.md): què queda i qui ho fa, les preguntes per qui respon (també P-790 a P-794, P-800, P-801 i P-810) i que la 089 i la 100 s'han de tornar a decidir en acabar la fase 2.

## Decisions i perquè
- **Les files del pla no es toquen** (D1): només `docs/estat/`.
- Una tasca acabada pel que fa al pilot amb una peça de DISSENY ja apuntada a `DX.md` (T-M07-05, T-M07-30) passa a «feta» i la nota diu quina T-DX queda.

## Problemes trobats
- Cap.
