# Neteja de codi mort · Dues variables de context que ja no llegia cap pantalla

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 09:10 | 2dda5add | cap prova nova; les de les dues pantalles, en verd | [A comprovar] |

**En tres línies:** dues pantalles de l'administració calculaven un permís per ensenyar un enllaç que ja no hi és. Les pantalles es van redissenyar i l'enllaç va marxar, però el càlcul es va quedar. Ara no es calcula.

## Què s'ha fet
- `apps/payments/remittance_views.py`: fora `can_see_returns` (i l'import de `RETURNS`). Des de la T-DX-332, «Remeses i retornats» són pestanyes d'una mateixa entrada i la plantilla `payments/remittances.html` ja no el llegeix.
- `apps/website/admin_views.py`: fora `can_manage_reasons` de la bústia de contacte. La T-DX-333 va treure el botó «Motius de contacte», que sobrava, i `website/admin/contact_inbox.html` ja no el llegeix.

## Decisions i perquè
- **Abans de treure res, es comprova que és mort:** cap plantilla, prova ni altre fitxer del repositori no fa servir cap de les dues variables; l'historial diu quina tasca en va treure l'ús.
- **La frase «Fora de producció, només fitxers inventats» de la pantalla de retornats es queda.** No és codi mort ni desfasada: és la regla de la [010](../decisions/010-entorns.md), i la mateixa frase és a l'extracte del banc, a la importació de titulacions i a la prova de Cluber. Treure-la només d'aquí faria les pantalles incoherents.

## Com se sap que funciona
- Les proves de les dues pantalles i dels permisos de les rutes de pagaments passen sense cap canvi: les variables no feien res.

## Evidències
- Sense captures: cap canvi visible.
- Sortida de proves · commit 2dda5add · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/payments/tests/test_remittance_screen.py apps/payments/tests/test_return_screen.py apps/payments/tests/test_route_permissions.py apps/website/tests/test_contact_admin_07.py
  849 passed
  ```
