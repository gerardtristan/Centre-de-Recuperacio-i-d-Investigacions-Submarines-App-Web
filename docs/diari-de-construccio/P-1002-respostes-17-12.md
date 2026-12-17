# P-1002 · Mínim de 3 anys i respostes del propietari del 17/12/2026

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 17/12/2026 08:27 | (vegeu la PR) | 2 unitàries noves, 1 adaptada | [A comprovar] |

**En tres línies:** la T-DX-267 va crear l'ajust `members.left_profile_lock_years` (3 anys, d'1 a 6). El propietari ha respost la [P-1002](../decisions/pendents.md) (17/12/2026): «3 anys per defecte, configurable de 3 a 6 (coherent amb la P-941)». Ara el mínim és 3, i a `pendents.md` i al tauler hi ha les respostes del mateix dia i les preguntes noves que ha obert la T-DX-264b.

## Què s'ha fet
- `apps/members/migrations/0033_left_profile_lock_min_3.py`: el `min_value` de l'ajust passa de 1 a 3; la inversa el torna a 1.
- `docs/decisions/pendents.md`:
  - a «Resolts», la P-1000 (A, decisió 121), la P-1001 (el compte de trànsit del proveïdor) i la P-1002 (de 3 a 6);
  - obertes, la P-1003, la P-1004 i la P-1005 (T-DX-264b) i la P-1006 (T-DX-266: amb quin mètode consta un pagament lligat).
- `docs/decisions/tauler-preguntes.yml`: la P-1000 surt de «noves» i hi entren la P-1003 a la P-1006, amb les opcions A a D i la recomanació.

## Decisions i perquè
- **P-1001.** La resposta diu «A, el compte de trànsit del proveïdor». Al tauler, la lletra A era «el tresorer tria el compte» i el compte de trànsit era la B. Es construeix el que diu el text (la recomanació), i la discrepància queda [A validar] a la fila de resolts. El codi és a la T-DX-266 (#818), darrere d'un interruptor apagat.
- **P-1002.** Cap valor desat no es toca: amb l'interruptor apagat, l'ajust no anonimitza ningú, i fora de producció no hi ha cap valor per sota de 3 que s'hagi de corregir.
- **P-1003** (irreversible, RGPD) no es construeix. La Q-044 de la 072, congelada per la D1, diu que l'aprovació de l'alta dona les acceptacions del sol·licitant; canviar-ho demana una decisió numerada del propietari.
- La P-935 i la P-941 ja estaven confirmades (16/12/2026) i no es tornen a demanar.

## Com se sap que funciona
- `test_anonimitzar_baixa_dx267.py::test_the_term_is_between_3_and_6_years_p_1002`: 0, 1, 2 i 7 es rebutgen.
- `test_3_and_6_years_are_accepted_p_1002`: 3 i 6 s'accepten.
- `test_the_term_is_read_from_the_setting`: abans canviava l'ajust a 1; ara una baixa de fa 3 anys i mig no s'anonimitza amb 4 anys i sí amb 3.
