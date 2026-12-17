# MIL-C4a · Dades de demostració riques (1/2): més socis en cada estat, persones que no són sòcies, catàleg, llocs i titulacions

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 22:40 | 44d1c1ab | 1 nova (i les 35 del seed, en verd) | [A comprovar] |

**En tres línies:** Les dades de demostració tenen ara molts més socis (actius, pendents, impagats i de baixa), persones que no són sòcies, un catàleg més ple i titulacions de diferents agències. Hi ha una guia amb tots els comptes de prova.

## Què s'ha fet
- `apps/members/demo_rich.py`: 19 socis i 4 persones que no ho són, pels serveis del 01 (alta presencial, aprovació, pagament, retornat, impagat, baixa); l'edat depèn de la llavor.
- `apps/activities/demo_rich.py`: agències, nivells, cursos, especialitats, llocs, un tipus de sortida i subtipus, i les titulacions declarades i importades.
- `seed_demo_data`: crida les dues peces al final i escriu un resum; els socis nous surten a la llista de casos de l'àrea personal.
- `docs/guies/dades-demo.md`: comptes d'administració i personals, persones sense compte i què no fa. Una prova comprova que cada compte hi surt.

## Decisions i perquè
- Tot al final del seed, perquè els números de soci i els identificadors dels casos de la revisió no canviïn.
- Tipus de soci: només els dos que ja hi ha (crear-ne és configuració del club, no de la demostració).
- Els ajustos no s'omplen: queden amb el valor inicial.
- La web («pàgines inicials en esborrany» i la portada darrere de `website.public_home_enabled`) no es toca: és una pregunta per al propietari.

## Problemes trobats
Un adult no es pot donar d'alta sense correu ni telèfon (RN de l'alta), així que no hi ha cap adult sense correu; hi són els menors dels casos de la revisió. Una prova per cada cas costava uns minuts perquè el seed és llarg: la prova nova és una de sola.

## Com se sap que funciona
`apps/core/tests/test_seed_demo_data_rich.py` (determinisme de les edats; estats dels socis; no socis sense fitxa; tot inventat; titulacions de diverses agències, verificades o no; catàleg i llocs; la guia diu tots els comptes). Els 35 tests de `test_seed_demo_data.py` i `test_seed_demo_data_staging.py`, sense canvis.

## Evidències
- Sense captures: la sessió MILLORES no ha pogut fer les captures a 1280 i 390 px (màquina justa de memòria); les fa el CI o la revisió.
- Sortida de proves · commit 44d1c1ab · executada el 16/12/2026 en local (PostgreSQL): 36 passed (seed, proves i ampliació)

## Termes nous
Cap.
