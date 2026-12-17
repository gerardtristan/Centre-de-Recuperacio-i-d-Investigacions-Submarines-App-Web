# P1-2b de l'auditoria (part 2) · Els permisos sense codis interns

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 07:27 | 556a2698 | 2 noves; 1 e2e adaptada | [A comprovar] |

**En tres línies:** la matriu de permisos mostrava «DX1», «M2», «M3b» davant de cada permís, «(059, punt 4.13)» a les files protegides i «(decisió 059)» a l'avís; «Qui edita» deia «WP1a o WP1b» (auditoria [T-DX-220](../plans/auditoria-disseny-2026-12.md), CF-CODIS i files de /gestio/permisos/ i /gestio/web/pagines/N/editors/). Ara el permís es diu en paraules i «Qui edita» enllaça a la matriu.

## Què s'ha fet
- `templates/core/permission_matrix.html`: fora el codi de cada fila, de l'etiqueta accessible de cada cel·la i del resum «En paraules»; la fila protegida diu «Protegit: només l'Administrador»; l'avís, sense «(decisió 059)».
- `templates/website/admin/page_editors.html` i `apps/website/page_editors.py`: «editar o publicar pàgines» en lloc de «WP1a o WP1b», i l'enllaç «Matriu de permisos».

## Decisions i perquè
- El codi es queda al catàleg (`permission_catalog.py`), al registre d'activitat i al correu d'avís als administradors: és la referència estable per buscar-lo al pla. Només surt de les pantalles.
- L'entrada «Pàgines» del menú ja es marcava a «Qui edita» (T-DX-236).
- A 390 px, la insígnia «Protegit» de les files protegides no es veu dins la graella (la disposició és de la T-DX-250, ja era així abans): avisat a la sessió DISSENY.

## Com se sap que funciona
- `test_permission_matrix_screen.py::test_no_internal_codes_on_the_screen`: cap «M2», «DX1» ni «059» a la pantalla.
- `test_page_editors_26b2.py::test_the_screen_names_permissions_in_words_and_links_the_matrix`: cap «WP1» i l'enllaç a la matriu.
- E2E `test_permisos.py` (la cel·la es troba pel nom del permís), `test_matriu_permisos_dx250.py` i `test_editor_web_per_pagina.py`.

## Evidències
- Captura: `captures/2026-12-16_0727_P1-2b-permisos_matriu-1280.png`
  ![Matriu de permisos, 1280 px](captures/2026-12-16_0727_P1-2b-permisos_matriu-1280.png)
  *16/12/2026 07:27 (Europa/Madrid) · local, dades inventades (e2e) · commit 556a2698*
- Captura: `captures/2026-12-16_0727_P1-2b-permisos_matriu-390.png`
  ![Matriu de permisos, 390 px](captures/2026-12-16_0727_P1-2b-permisos_matriu-390.png)
  *16/12/2026 07:27 (Europa/Madrid) · local, dades inventades (e2e) · commit 556a2698*
- Captura: `captures/2026-12-16_0727_P1-2b-permisos_qui-edita-390.png`
  ![Qui edita una pàgina, 390 px](captures/2026-12-16_0727_P1-2b-permisos_qui-edita-390.png)
  *16/12/2026 07:27 (Europa/Madrid) · local, dades inventades (e2e) · commit 556a2698*
- Sortida de proves · commit 556a2698 · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/core/tests/test_permission_matrix_screen.py apps/website/tests/test_page_editors_26b2.py apps/website/tests/test_page_scope_26b.py -q
  37 passed
  $ pytest -m e2e apps/core/tests/e2e/test_permisos.py apps/core/tests/e2e/test_matriu_permisos_dx250.py apps/core/tests/e2e/test_editor_web_per_pagina.py -q
  4 passed
  ```
