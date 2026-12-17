# P-997 (A) · L'administrador edita els 12 ajustos sense cel·la

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 16:52 | 1ec67cc5 | 3 unitàries noves, 2 adaptades; 1 e2e nova | [A comprovar] |

**En tres línies:** la P-992 va posar al catàleg AJ02-26, AJ02-27 i AJ07-15 a AJ07-24 sense cap cel·la, i com que cap rol no té «Sí» als apartats d'ajustos d'activitats ni de la web, ningú no podia canviar, per exemple, `website.youtube_enabled` ni la política de cancel·lació. El propietari va triar la A de la [P-997](../decisions/pendents.md) (16/12/2026): l'administrador té «Sí» a les 12 cel·les. Els altres rols no canvien.

## Què s'ha fet
- `docs/planning.md` (PR de regla a part, branca `docs/regla-p997-administrador`): la columna Admin. de les 12 files passa a «Sí», amb la nota de la P-997.
- `apps/core/permission_catalog.py`: `initial={R.ADMINISTRATOR: _ALL}` a les 12 entrades; comentaris al dia.
- `apps/core/migrations/0107_settings_admin_cells_p997.py`: les 12 cel·les de l'administrador i una versió nova de la matriu (060), amb el patró de la 0104; el revers només treu les cel·les que va crear.
- `docs/decisions/pendents.md`: la P-997 passa a «Resolts». `docs/decisions/tauler-preguntes.yml`: l'entrada de «noves» s'esborra (regla de la capçalera).

## Decisions i perquè
- La 0107 depèn de la 0106 de la sessió REVISIÓ (la 0105 i la 0106 són seves i es fusionen abans).
- Només la cel·la de la clau, no tot l'apartat (la B): l'administrador continua consultant la resta d'ajustos d'activitats sense editar-los.
- No encén res a producció ni toca cap diner ni cap dada real (decisió 100).

## Com se sap que funciona
- `test_settings_catalog_992.py::test_p_997_the_administrator_edits_the_twelve_settings_and_no_other_role_does`: `business_settings.can_edit` diu sí a l'administrador i no a cap altre rol, per a les 12 claus (fallava abans del canvi).
- `test_the_new_entries_need_the_section_and_only_the_administrator_has_the_cell`: catàleg i migració coincideixen (fallava abans del canvi).
- `test_p_997_the_migration_reverse_removes_only_its_cells_and_load_is_idempotent`.
- E2E `test_ajustos_sense_codis_992.py::test_p_997_the_administrator_changes_a_website_setting`: un compte només administrador obre «Vídeos de YouTube a la web» i hi té «Canvia el valor».

## Evidències
- Captura: `captures/2026-12-16_1652_P-997-administrador_fitxa-youtube-1280.png`
  ![Fitxa de l'ajust «Vídeos de YouTube a la web» per a l'administrador, 1280 px](captures/2026-12-16_1652_P-997-administrador_fitxa-youtube-1280.png)
  *16/12/2026 16:52 (Europa/Madrid) · local, dades inventades (e2e) · commit 1ec67cc5*
- Captura: `captures/2026-12-16_1652_P-997-administrador_fitxa-youtube-390.png`
  ![Fitxa de l'ajust «Vídeos de YouTube a la web» per a l'administrador, 390 px](captures/2026-12-16_1652_P-997-administrador_fitxa-youtube-390.png)
  *16/12/2026 16:52 (Europa/Madrid) · local, dades inventades (e2e) · commit 1ec67cc5*
- Sortida de proves · commit 1ec67cc5 · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/core/tests/test_settings_catalog_992.py apps/core/tests/test_permission_matrix.py apps/core/tests/test_permission_matrix_screen.py apps/core/tests/test_permissions.py apps/core/tests/test_roles.py apps/core/tests/test_business_settings.py apps/core/tests/test_business_settings_views.py apps/core/tests/test_texts.py apps/core/tests/test_locked_data.py apps/core/tests/test_under_construction.py apps/core/tests/test_activities_core.py -q
  3371 passed
  $ pytest -m e2e apps/core/tests/e2e/test_ajustos_sense_codis_992.py -q
  2 passed
  ```
