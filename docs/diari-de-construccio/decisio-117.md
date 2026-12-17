# decisio-117 · Respostes del propietari del 15/12/2026

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 15:25 | 5fcaba12 | cap (document) | [A comprovar] |

**En tres línies:** el propietari ha respost els 14 dubtes de l'auditoria del disseny (P-980 a P-993, totes amb l'opció A) i ha dit «aplica» al pla P0-P2. Les correccions que toquen diners (P-982) i el carnet nou (P-984) van darrere d'un interruptor apagat, i no s'encén res a producció. La feina es reparteix entre el PILOT (pagaments, activitats i nucli) i la REVISIÓ DE DISSENY (socis, compte i web), i queda escrita a la [117](../decisions/117-respostes-del-propietari-del-15-12-2026.md).

## Què s'ha fet
- Decisió 117 i la seva fila a l'índex de les decisions.
- `pendents.md`: P-980 a P-993 passen a «Resolts».
- Tauler: se'n treuen les 14 entrades.
- Respostes de la nit del 15/12/2026: P-998 (96 € en total, amb 6 € de recàrrec) i P-999 (valors del carnet físic) passen a «Resolts», provisionals, amb els interruptors apagats. El text «96 € sense recàrrec» es corregeix a la 115, a `pendents.md` (P-61), a `fase1-pendents-externs.md` i a la 117.
- Inclou la prova e2e dels missatges de contacte bloquejats amb una data de recepció versemblant (T-M07-48).

## Decisions i perquè
- La 118 (paleta, P-980) i la 119 (carnet nou o físic, P-984) les escriuen la sessió DISSENY i la REVISIÓ DE DISSENY, segons el repartiment de números acordat el 15/12/2026.
- Aquí no es toca `planning.md`. Les regles del 01 que canvien (P-984 i P-991) van en les seves PR de regla, que tenen el «fusiona» del propietari.

## Problemes trobats
- El missatge del propietari demana fer primer «la secció 43 (respostes del 14/12)». Les respostes del 14/12 són a la [115](../decisions/115-respostes-del-propietari-del-14-12-2026.md) (#703) i les regles del pla, a la #711, però cap document del repositori no té una secció 43. Queda com a pregunta al resum de la sessió.
