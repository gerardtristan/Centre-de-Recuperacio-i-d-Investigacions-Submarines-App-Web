# T-MIL-F · Fitxa d'una alta pendent

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 17/12/2026 | (vegeu la PR) | 5 noves | [A comprovar] |

**En tres línies:** qui revisa una alta ja pot obrir-ne la fitxa abans d'aprovar-la i veure-hi tot el que s'ha escrit i acceptat. Cada targeta de «Altes pendents» té un enllaç «Veure tota la sol·licitud». La fitxa diu clarament que l'alta no porta cap fitxer.

## Què s'ha fet
- `apps/members/views/admin.py`: la fila d'una alta es construeix amb una sola funció (`_join_row`) que fan servir la llista i la fitxa nova (`join_request_detail_view`), perquè les dues apliquin les mateixes regles de visibilitat.
- `templates/members/join_request_detail.html`: dades de la persona (telèfon, adreça), sol·licitud, pare/mare/tutor, textos legals acceptats amb versió, qui i quan, altres sol·licituds de la mateixa persona i una nota sobre els fitxers.
- Ruta `socis/altes/<id>/` amb el mateix permís que la llista (P3a), declarada a la taula de permisos i com a filla de l'entrada «Altes pendents» del menú.

## Decisions i perquè
- Aprovar i rebutjar es queden a la llista: no es dupliquen els formularis. La fitxa hi torna amb l'ancora de l'alta.
- Fitxers: la plataforma no desa còpia del document d'identitat. Que n'hi hagi (opcionals) és una decisió de dades personals: P-1115, amb A = cap, com ara.
- Si el document coincideix amb una persona existent, les dades són les d'aquella persona i la fitxa ho avisa.

## Problemes trobats
- Cap pantalla nova pot quedar fora del menú ni de la taula de permisos: dues proves ho van detectar i s'ha declarat.

## Com se sap que funciona
`apps/members/tests/test_alta_detall_millores_f.py`: contingut i historial, enllaç des de la llista, sense C1 ni C2 no hi ha data, document ni adreça, sense P3a «no trobat», una alta ja resolta no té fitxa.

## Evidències
- Proves de vista en local. Sense captures a 1280 i 390 px (entorn sense navegador): cal mirar-la a la demo.

## Termes nous
Cap.
