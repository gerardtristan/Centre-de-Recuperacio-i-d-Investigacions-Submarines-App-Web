# MIL-C4b · Dades de demostració riques (2/2): activitats de tots els tipus i estats amb inscrits, resultats i titulacions del club

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 22:40 | e3f659cc | 1 ampliada (i les del seed, en verd) | [A comprovar] |

**En tres línies:** Les dades de demostració ara tenen sortides i cursos de tots els tipus i estats (oberts, plens, tancats, cancel·lats, fets), amb inscrits, convidats, resultats de medi ambient i alumnes amb la titulació del club.

## Què s'ha fet
- `apps/activities/demo_rich_activities.py`: sortides, medi ambient i cursos pels serveis del 02, amb el responsable i l'instructor de prova.
- `seed_demo_data`: la crida després de l'ampliació 1/2 i el resum («N activitats i M inscripcions més»).
- Prova: ampliada amb els estats, la llista d'espera, els convidats, els resultats ambientals i les titulacions del club; dues aserts de `test_seed_demo_data.py` compten només les activitats d'abans.
- Guia: secció «Activitats».

## Decisions i perquè
- Les activitats ja fetes es creen obertes (avui, quan els socis ja ho són) i es porten al passat; així la pertinença de soci per data i l'append-only dels historials no es toquen.
- Els convidats només a sortides sense edat mínima (un curs amb edat mínima demana la data de naixement).

## Problemes trobats
Primer intent: inscriure socis a una activitat passada falla perquè els socis de la demostració ho són des d'avui; i l'historial de canvis d'estat és d'afegir només (no es pot datar enrere). Es va resoldre portant l'activitat al passat, no el soci.

## Com se sap que funciona
`apps/core/tests/test_seed_demo_data_rich.py` (ampliada) i les del seed i del dashboard amb les dades inventades.

## Evidències
- Sense captures: la sessió MILLORES no ha pogut fer les captures a 1280 i 390 px (màquina justa de memòria); les fa el CI o la revisió.
- Sortida de proves · commit e3f659cc · executada el 16/12/2026 en local (PostgreSQL): 42 passed (seed, staging, activitats i dashboard) més la de `test_demo_data.py` ajustada, 6 passed

## Termes nous
Cap.
