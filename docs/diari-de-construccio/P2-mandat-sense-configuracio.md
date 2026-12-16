# P2 de l'auditoria · El mandat sense la configuració del club

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 07:15 | cc8142c2 | 1 adaptada; 1 e2e adaptada | [A comprovar] |

**En tres línies:** quan encara no es pot signar el mandat, la pantalla del soci deia «Falta el text del mandat aprovat o l'identificador de creditor del club» i una fila «Encara no disponible» (auditoria [T-DX-220](../plans/auditoria-disseny-2026-12.md), fila de /socis/pagaments/mandat/ «Sense sentit»). Ara diu només «La domiciliació encara no està disponible» i com pagar mentrestant.

## Què s'ha fet
- `templates/payments/mandate.html`: el bloc «Encara no es pot signar el mandat» amb el text neutre, sense la llista.

## Decisions i perquè
- **L'identificador de creditor des d'«Ajustos» no es fa aquí:** és la variable d'entorn `SEPA_CREDITOR_IDENTIFIER`, que fan servir la signatura dels mandats i les remeses del 05a (congelat, D1). Treure-la de l'entorn és un canvi de regla amb diners: va al propietari.
- L'entrada del menú ja depèn de l'interruptor de signatura (P-127, decisió 095).

## Com se sap que funciona
- `test_mandate_signing.py`: sense identificador, la pàgina diu el text neutre i no conté «creditor».
- E2E `test_mandat_signatura.py`: el text nou es veu abans de signar.

## Evidències
- Captura: `captures/2026-12-16_0715_P2-mandat_no-disponible-1280.png`
  ![Mandat no disponible, 1280 px](captures/2026-12-16_0715_P2-mandat_no-disponible-1280.png)
  *16/12/2026 07:15 (Europa/Madrid) · local, dades inventades (e2e) · commit cc8142c2*
- Captura: `captures/2026-12-16_0715_P2-mandat_no-disponible-390.png`
  ![Mandat no disponible, 390 px](captures/2026-12-16_0715_P2-mandat_no-disponible-390.png)
  *16/12/2026 07:15 (Europa/Madrid) · local, dades inventades (e2e) · commit cc8142c2*
- Sortida de proves · commit cc8142c2 · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/payments/tests/test_mandate_signing.py -q
  16 passed
  $ pytest -m e2e apps/core/tests/e2e/test_mandat_signatura.py -q
  2 passed
  ```
