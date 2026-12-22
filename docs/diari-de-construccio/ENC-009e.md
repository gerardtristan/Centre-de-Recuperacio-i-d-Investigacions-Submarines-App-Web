# ENC-009e · Hores de voluntariat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 15:16 | b37017c0 | 8 unitàries noves, 1 e2e nova i 2 adaptades (menú) | [A comprovar] |

**En tres línies:** el servei per registrar hores de voluntariat existia, però sense pantalla. Ara hi ha «Despeses i ajuts → Hores de voluntariat», amb la llista i el total d'hores i el formulari: data, hores, funció, departament i descripció. Mai el nom de qui hi ha anat i mai un valor en euros.

## Què s'ha fet
- Pantalla `/gestio/despeses/voluntariat/` (MG13): la llista (funció, data, departament, descripció i hores) amb el total, i, amb «veure i editar», el formulari.
- Desar crida `expenses.record_volunteer_hours`, que torna a comprovar el permís i els límits (més de 0 i fins a 999,99 hores; la funció, de 80 caràcters).
- Detall: [encàrrec ENC-009](../funcionalitats/encarrecs.md#enc-009), punt (e), i [D-22](../funcionalitats/arees/d-despeses-marge-ajuts.md#d-22).

## Decisions i perquè
- **Per funció, mai per persona (RN-M09-21):** el formulari no té cap camp de persona, i l'ajuda de «Funció» i de «Descripció» ho recorda.
- **Sense euros:** les hores no es valoren dins el marge; la pantalla no en mostra cap import.
- **Sense permís, «no trobat»:** el President, la Junta, la Secretaria i el Responsable de cursos no hi entren (el «[A validar]» de la Junta a la matriu queda com és: sense accés).

## Problemes trobats
- Cap.

## Com se sap que funciona
- Les 8 proves de `apps/expenses/tests/test_volunteering_views.py` es van escriure abans de la vista: les hores es desen amb el registre, sense cap camp de persona ni cap «€», el límit de 999,99 i «no trobat» sense MG13.
- E2e: el tresorer registra 3,5 hores de «Patró de l'embarcació» i les veu a la llista.

## Evidències
- Captura: `captures/2026-12-21_1506_ENC-009e_voluntariat-formulari-1280.png` i `-390.png`
  *21/12/2026 15:06 (Europa/Madrid) · local, dades inventades · commit b37017c0*
- Captura: `captures/2026-12-21_1506_ENC-009e_voluntariat-1280.png` i `-390.png`
  *21/12/2026 15:06 (Europa/Madrid) · local, dades inventades · commit b37017c0*
