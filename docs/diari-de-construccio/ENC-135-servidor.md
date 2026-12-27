# ENC-135 · Una homologació, pas a pas: part de servidor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 08:32 | 37fbe0a1 | 4.065 unitàries (les dels fitxers tocats) i 2 marcades com a pendents | [A comprovar] |

**En tres línies:** el servidor ja sap dir quines homologacions fa massa dies que esperen la federació. Els dies són un ajust: 30, d'1 a 365. La pantalla encara no ho ensenya: el filtre, la línia de passos i el botó de cada pas són la part de DISSENY.

## Què s'ha fet
- **El filtre**, a «Homologacions pendents»: amb `?espera=1` només surten les enviades a la federació, encara sense resoldre, des de fa més de N dies. Amb qualsevol altre valor, la llista de sempre.
- **L'ajust** `activities.filing_waiting_days` ([VC-79](../planning.md#valors-configurables)), amb el permís AJ02-31, de l'administrador.
- **El llistat porta carregada la fitxa de soci de cada persona**, perquè l'enllaç del nom (ENC-122) no faci una consulta per fila.
- **Dues migracions que es poden desfer:** `activities/0048` (l'ajust) i `core/0133` (el permís).

## Decisions i perquè
- **N dies justos encara no hi entren:** el filtre diu «des de fa més de N dies».
- **Compta el dia del club**, no el del servidor: una homologació enviada a les 00:15 és d'aquell dia, encara que en l'hora universal (UTC) sigui el dia abans.

## Problemes trobats
- **El servidor deixa tancar com a feta una homologació que no s'ha marcat com a enviada.** El pla diu que primer s'envia i després es resol (RN-M02-51). No s'ha canviat: és la pregunta [P-1280](../decisions/pendents.md), i una prova marcada com a pendent ho recorda per a les homologacions i per als cursos.

## Com se sap que funciona
A `apps/activities/tests/test_homologacions_espera_enc135.py`:
- la taula de casos i la vora de N dies: `test_only_the_ones_at_the_federation_for_more_than_n_days`;
- l'hora del club: `test_the_days_are_the_ones_of_the_clubs_clock`;
- els límits 1 i 365: `test_vc_79_the_administrator_edits_the_days_from_1_to_365`;
- cap consulta per fila: `test_the_list_does_not_ask_for_the_member_of_each_row`;
- una ruta cridada fora de pas no canvia res, en homologacions i en cursos (criteris 2 i 4): `test_criteria_2_and_4_a_route_called_out_of_step_changes_nothing`;
- les migracions, en els dos sentits: `test_the_migrations_can_be_undone_and_done_again`.

## Evidències
- Sense captures: la pantalla no canvia.
- Sortida de proves · commit 37fbe0a1 · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  # homologacions, primera estrella, permisos, matriu i ajustos
  4065 passed, 2 xfailed
  ```
- Fragment de codi: `apps/activities/views/admin_filings.py · commit 37fbe0a1 · 27/12/2026`
  ```python
  limit = timezone.localdate() - datetime.timedelta(days=waiting_days)
  rows = rows.filter(status=F.Status.FILED, filed_at__date__lt=limit)
  ```

## Termes nous
- **Prova marcada com a pendent** (`xfail`): una prova que avui ha de fallar, i que avisa el dia que deixa de fer-ho.
