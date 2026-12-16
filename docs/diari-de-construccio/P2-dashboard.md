# P2 de l'auditoria · El dashboard: una sola adreça, «Què vol dir?» plegat i «Inscripcions per mes»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 01:42 | c348096c | 8 unitàries i 1 e2e noves, 5 adaptades | [A comprovar] |

**En tres línies:** l'auditoria ([T-DX-220](../plans/auditoria-disseny-2026-12.md), P2, files de /gestio/dashboard/ i F16) troba que /gestio/dashboard/general/ era un duplicat, que «Què vol dir?» ocupava més que la xifra, que «Inscripcions per setmana» mostrava mesos amb 12 files «menys de 3», que els missatges de contacte no portaven enlloc i que un saldo negatiu no deia res. Ara hi ha una sola adreça, la definició és plegada, el títol diu l'agrupació de debò i, si tots els mesos són amagats, una sola línia. Els missatges enllacen a la safata (amb el permís) i un import negatiu ho diu en text.

## Què s'ha fet
- `apps/dashboard/views.py`: /gestio/dashboard/general/ porta a /gestio/dashboard/ (302, amb el període, després de comprovar DB1); les pestanyes i el filtre enllacen a l'adreça canònica. El títol de la targeta d'inscripcions diu «Inscripcions per mes» quan s'agrupa per mesos, i si totes les files són amagades, «Massa poques inscripcions per mostrar-les.» amb el total.
- `apps/dashboard/panels.py`: un import negatiu surt «-12,50 € (en negatiu)» (saldos i marge).
- `apps/dashboard/indicators.py`: «Missatges de contacte pendents» té el detall de la safata de contacte (permís WP5, `website.contact`); la definició de les inscripcions diu que poden anar per mes.
- `templates/dashboard/dashboard.html`: «Què vol dir?» en un `details` plegat; el títol de cada targeta és text pla i, si el compte té el permís del mòdul, un enllaç «Veure el detall» a sota.
- Sense migracions, ajustos, CSS ni llavor.

## Decisions i perquè
- **302 i no 301:** un navegador no recorda la redirecció si algun dia el panell general torna a tenir adreça pròpia.
- **El plegable:** no hi ha cap component genèric de «text plegat» a l'administració; es fa servir el de la taula del gràfic (`details.grafic-taula`, §6.30), que la pàgina ja carrega. Per al DISSENY: un nom de classe genèric, i el «+»/«−» en lloc del triangle del navegador.
- **Títols iguals:** el títol ja no és un enllaç; el detall és «Veure el detall» (amb el nom del bloc per al lector de pantalla). Així el mateix estil tant si enllaça com si no, sense CSS nou.
- **«Massa poques…» només a les inscripcions:** el plegat de les files amagades d'«Altes i baixes» (panell de socis) és una altra fila de l'auditoria.
- **Una sola paraula per a la xifra amagada: no es fa.** «Menys de N» (amb N de `dashboard.min_group_size`) és la regla RN-M08-02 i el CA-M08-03; «amagat» és un grup de N o més que s'amaga perquè no es dedueixi, i dir-ne «menys de N» seria fals. Unificar-ho canvia una norma del pla: decisió del propietari.
- **«Trànsit del proveïdor «fake»»:** és el nom desat del compte de tresoreria; no es toca aquí.

## Com se sap que funciona
- `apps/dashboard/tests/test_p2_dashboard.py`: la redirecció amb el període i el permís, «Què vol dir?» dins de `summary` i els títols sense enllaç, el títol «Inscripcions per mes», la línia única quan tot és amagat (i el gràfic quan no), l'enllaç a la safata només per a la secretaria i el saldo negatiu.
- E2E `test_dashboard_p2.py`: els quatre panells tocats, amb dades inventades.
- Adaptades: `test_weeks_by_month.py`, `test_charts.py`, `test_views.py`, `test_principi_a_fi_08.py` (general: 302) i l'e2e `test_dashboard_llavor.py` (amb la llavor, els mesos poden quedar tots amagats).

## Evidències
- Captura: `captures/2026-12-16_0142_P2-dashboard_general-1280.png`
  ![Panell general, 1280 px](captures/2026-12-16_0142_P2-dashboard_general-1280.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Captura: `captures/2026-12-16_0142_P2-dashboard_general-390.png`
  ![Panell general, 390 px](captures/2026-12-16_0142_P2-dashboard_general-390.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Captura: `captures/2026-12-16_0142_P2-dashboard_economic-1280.png`
  ![Panell econòmic amb un saldo negatiu, 1280 px](captures/2026-12-16_0142_P2-dashboard_economic-1280.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Captura: `captures/2026-12-16_0142_P2-dashboard_economic-390.png`
  ![Panell econòmic amb un saldo negatiu, 390 px](captures/2026-12-16_0142_P2-dashboard_economic-390.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Captura: `captures/2026-12-16_0142_P2-dashboard_activitat-1280.png`
  ![Panell d'activitat, inscripcions per mes, 1280 px](captures/2026-12-16_0142_P2-dashboard_activitat-1280.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Captura: `captures/2026-12-16_0142_P2-dashboard_activitat-390.png`
  ![Panell d'activitat, inscripcions per mes, 390 px](captures/2026-12-16_0142_P2-dashboard_activitat-390.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Captura: `captures/2026-12-16_0142_P2-dashboard_comunicacio-1280.png`
  ![Panell de comunicació amb l'enllaç a la safata, 1280 px](captures/2026-12-16_0142_P2-dashboard_comunicacio-1280.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Captura: `captures/2026-12-16_0142_P2-dashboard_comunicacio-390.png`
  ![Panell de comunicació amb l'enllaç a la safata, 390 px](captures/2026-12-16_0142_P2-dashboard_comunicacio-390.png)
  *16/12/2026 01:42 (Europa/Madrid) · local, dades inventades (e2e) · commit c348096c*
- Sortida de proves · commit c348096c · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/dashboard/tests -q
  161 passed, 1 failed (test_charts: adaptada i tornada a passar amb la nova)
  $ pytest apps/dashboard/tests/test_charts.py apps/dashboard/tests/test_p2_dashboard.py -q
  27 passed
  $ pytest -m e2e apps/core/tests/e2e/test_dashboard_p2.py apps/core/tests/e2e/test_dashboard.py apps/core/tests/e2e/test_dashboard_dx115.py apps/core/tests/e2e/test_dashboard_llavor.py apps/core/tests/e2e/test_codis_fora_p12b.py -q
  9 passed, 2 failed (nom de l'enllaç i la llavor: adaptades)
  $ pytest -m e2e apps/core/tests/e2e/test_dashboard_p2.py apps/core/tests/e2e/test_dashboard_llavor.py -q
  2 passed
  ```
