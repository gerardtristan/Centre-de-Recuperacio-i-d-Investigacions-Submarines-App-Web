# MIL-C2 · Participants: el nom enllaça la fitxa del soci, només amb el permís de la llista de socis

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 22:40 | e79d4b59 | 1 nova | [A comprovar] |

**En tres línies:** A la llista de participants d'una activitat, el nom de cada soci és un enllaç a la seva fitxa, però només per a qui ja pot veure la llista de socis. Els convidats i l'instructor ho veuen com sempre.

## Què s'ha fet
- `reports.participants_table` torna capçaleres, files i el soci de cada fila (sense consultes de més: `select_related`); `participants_report` i el CSV no canvien.
- La vista decideix l'enllaç amb `has_perm(members.list)`; la plantilla fa el nom un `<a>` només si hi ha soci i permís.
- Prova: amb permís (tresorer), sense (responsable de cursos i instructor), convidat (sense fitxa de soci) i CSV sense enllaços.

## Decisions i perquè
- Pas petit i segur: un enllaç normal. El diàleg (pop-up) amb la fitxa resumida queda com a proposta, amb permís al servidor, per a un altre pas.
- No es toca cap permís: el servidor continua protegint la fitxa del soci.

## Problemes trobats
Cap.

## Com se sap que funciona
`apps/activities/tests/test_admin_reports.py::test_millores_c2_the_name_links_the_member_sheet_only_with_the_members_permission`.

## Evidències
- Sense captures: la sessió MILLORES no ha pogut fer les captures a 1280 i 390 px (màquina justa de memòria); les fa el CI o la revisió.
- Sortida de proves · commit e79d4b59 · executada el 16/12/2026 en local (PostgreSQL): `test_admin_reports.py` i `test_reports.py` 13 passed

## Termes nous
Cap.
