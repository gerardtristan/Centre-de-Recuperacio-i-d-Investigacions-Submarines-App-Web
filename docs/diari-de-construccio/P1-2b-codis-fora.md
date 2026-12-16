# P1-2b de l'auditoria (1a part) · Codis interns i valors tècnics fora de les pantalles

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 01:01 | 7d479927 | 6 unitàries i 2 e2e noves, 3 adaptades | [A comprovar] |

**En tres línies:** el dashboard explicava els indicadors amb codis del pla (RN-M01-07, VC-41, CA-M03-15), els pagaments deien «T-M05b-16b», «fake» i «paid», les remeses «P-230» i el registre mostrava `auth.login_succeeded`, `core.setting 111`, True/False i motius amb «(T-M07-37)». L'auditoria ([T-DX-220](../plans/auditoria-disseny-2026-12.md), causes CF2a i CF2b, fila P1-2b) ho troba vocabulari intern. Ara tot surt en català i els codis queden en comentaris del codi.

## Què s'ha fet
- `apps/dashboard/indicators.py`: les set definicions de «Què vol dir?» sense codi.
- `templates/payments/payments.html` i `apps/payments/payment_admin_views.py`: fora «T-M05b-16b»; a les notificacions sense intent, el proveïdor i el tipus amb el nom (`providers.NAMES`, `providers.STATUS_LABELS`; un codi sense nom surt tal com és).
- `apps/payments/remittance_views.py`: l'ajuda del període sense «P-230». `apps/payments/campaigns.py`: els motius de bloqueig de la campanya sense RN-M05a-04 ni T-M05a-01.
- `apps/core/views/audit.py` i `templates/core/audit_log.html`: l'acció en paraules (diccionari de les accions del nucli, dels socis, dels ajustos i de les pàgines web), l'objecte amb el nom del model («Ajust 111», «Compte 4»), Sí/No en lloc de True/False, i els mateixos noms als desplegables del filtre.
- Els motius que el codi escriu al registre ja no porten codi: pàgines inicials (T-M07-37), pagat amb un altre mètode (P-136), transferència no arribada, pagament sense rebut (P-137), mandat caducat, llicència d'un dia no tramitada, alta sense quota i baixa amb data efectiva.
- Sense migracions, ajustos ni CSS.

## Decisions i perquè
- **Una acció sense etiqueta surt amb la clau**, com abans: n'hi ha més de cinc-centes entre tots els mòduls. El diccionari cobreix les del nucli i les que surten a l'auditoria; la resta s'hi afegeix a mesura que surtin (comentari `shortcut:` a la vista).
- **Les entrades que ja hi ha no canvien:** el registre només s'hi afegeixen files. Els motius de les migracions de permisos (per exemple «… VC-17 (T-AJ-02)») continuen amb el codi.
- **Fora d'aquesta part:** la matriu de permisos i `permission_catalog.py` (DX1, M2), després de P1-2a; les claus d'ajust (la columna «Camp» del registre en mostra una, `website.contact_enabled`) són de P1-2a; el codi del tipus de soci (`supporter`, `full`) a /gestio/socis/tipus/ demana generar-lo del nom (fila de la secció 5); el nom del compte de trànsit «Trànsit del proveïdor «fake»» és una dada que el tresorer pot reanomenar; les marques [A validar] i [A verificar] amb codi (P-233, T-M05a-01) es mantenen a propòsit.
- L'alta presencial ja no mostrava Q-16 ni Q-028 (T-M01-16b, commit 8fa80e8d).

## Com se sap que funciona
- `apps/core/tests/test_codis_fora_p12b.py`: cap definició del dashboard amb codi, els motius sense codi, la campanya, el proveïdor i el tipus en català, les remeses sense codi i el registre amb accions, objectes i Sí/No llegibles (una acció desconeguda, amb la clau).
- E2E `apps/core/tests/e2e/test_codis_fora_p12b.py`: el tresorer obre el dashboard, els pagaments i les remeses, i l'administrador el registre; cap codi al `main`.
- Adaptades: `test_review_close.py`, `test_transfer.py` i `test_member_requests.py`.

## Evidències
- Captura: `captures/2026-12-16_0101_P1-2b_dashboard-1280.png`
  ![Panell General del dashboard, 1280 px](captures/2026-12-16_0101_P1-2b_dashboard-1280.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Captura: `captures/2026-12-16_0101_P1-2b_dashboard-390.png`
  ![Panell General del dashboard, 390 px](captures/2026-12-16_0101_P1-2b_dashboard-390.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Captura: `captures/2026-12-16_0101_P1-2b_pagaments-1280.png`
  ![Llistat de pagaments, 1280 px](captures/2026-12-16_0101_P1-2b_pagaments-1280.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Captura: `captures/2026-12-16_0101_P1-2b_pagaments-390.png`
  ![Llistat de pagaments, 390 px](captures/2026-12-16_0101_P1-2b_pagaments-390.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Captura: `captures/2026-12-16_0101_P1-2b_remeses-1280.png`
  ![Remeses, 1280 px](captures/2026-12-16_0101_P1-2b_remeses-1280.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Captura: `captures/2026-12-16_0101_P1-2b_remeses-390.png`
  ![Remeses, 390 px](captures/2026-12-16_0101_P1-2b_remeses-390.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Captura: `captures/2026-12-16_0101_P1-2b_registre-1280.png`
  ![Registre d'activitat, 1280 px](captures/2026-12-16_0101_P1-2b_registre-1280.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Captura: `captures/2026-12-16_0101_P1-2b_registre-390.png`
  ![Registre d'activitat, 390 px](captures/2026-12-16_0101_P1-2b_registre-390.png)
  *16/12/2026 01:01 (Europa/Madrid) · local, dades inventades (e2e) · commit 7d479927*
- Sortida de proves · commit 7d479927 · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/members/tests/test_member_requests.py apps/members/tests/test_admissions.py apps/licences/tests/test_day.py apps/website/tests/test_initial_pages_37.py apps/core/tests/test_codis_fora_p12b.py apps/core/tests/test_audit_log.py -k "not Concurrent" -q
  196 passed, 1 failed (prova adaptada després: test_leave_cancels_later_unpaid_fees_and_keeps_earlier_ones)
  $ pytest apps/core/tests/test_codis_fora_p12b.py apps/core/tests/test_audit_log.py apps/dashboard/tests apps/payments/tests … -q
  (les ~1.950 primeres, totes en verd tret de la prova adaptada; aturada a les proves lentes de migració, que s'han passat a part)
  $ pytest apps/dashboard/tests <la prova adaptada> <les classes transaccionals i de migració de payments i members> -q
  168 passed in 924.25s
  $ pytest -m e2e apps/core/tests/e2e/test_codis_fora_p12b.py apps/core/tests/e2e/test_pagaments_llistat.py apps/core/tests/e2e/test_dashboard.py apps/core/tests/e2e/test_remeses.py -q
  10 passed
  ```
