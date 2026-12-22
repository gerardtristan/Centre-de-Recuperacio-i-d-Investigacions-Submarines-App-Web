# ENC-009f · Factura manual i rectificatives, apagades amb la facturació

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 15:26 | 47098bbd | 14 unitàries noves, 2 e2e noves i 2 adaptades (menú) | [A comprovar] |

**En tres línies:** els serveis de la factura manual i de la rectificativa existien, sense pantalla. Ara hi ha «Factura manual» i «Rectificatives», enllaçades entre elles. Com que la facturació continua apagada (P-02 i P-47), les dues pantalles només diuen que no està activada i l'entrada «Despeses i ajuts → Factura manual» no surt al menú fins que s'encengui (DISSENY, #934); llavors ja tindran el formulari.

## Què s'ha fet
- `/gestio/factures/manual/` (MG9): l'empresa o entitat, el NIF o CIF i fins a tres línies (descripció, quantitat i preu unitari); desa amb `invoicing.issue_manual`.
- `/gestio/factures/rectificatives/` (MG9): les devolucions d'un cobrament amb factura emesa que encara no tenen rectificativa, cadascuna amb el motiu i «Emet la rectificativa» (`invoicing.issue_rectification`).
- Apagada (`billing.enabled_charge_kinds` buit): només l'avís, cap formulari, i el POST respon «no trobat».
- Detall: [encàrrec ENC-009](../funcionalitats/encarrecs.md#enc-009), punt (f), i [D-46 i D-47](../funcionalitats/arees/d-despeses-marge-ajuts.md#d-46).

## Decisions i perquè
- **Les dues, apagades amb el mateix interruptor:** el servei de la rectificativa no el mira, però sense facturació no n'hi ha cap per rectificar; la pantalla ho deixa clar i no accepta cap POST.
- **El PDF no s'obre d'aquí:** qui obre el d'una factura manual, que no és de cap persona, és la P-592 (pendent d'una persona de fora). La pantalla diu el número emès i prou.
- **Cap nom a la llista de devolucions:** el número de la factura, la data i l'import són prou per triar-la.
- **Tres línies:** prou per a un patrocini; si en calen més, un formulari que n'afegeixi.

## Problemes trobats
- Cap.

## Com se sap que funciona
- Les 14 proves de `apps/invoicing/tests/test_admin_views.py` es van escriure abans de les vistes: apagades, avís sense formulari i POST «no trobat»; enceses (proves amb l'interruptor simulat), una factura manual de 351,00 € amb dues línies, una línia a mitges rebutjada, la rectificativa d'una devolució una sola vegada i sense noms, i «no trobat» sense MG9.
- E2e: les dues pantalles apagades i, amb la facturació simulada, el formulari de la manual.

## Evidències
- Captura: `captures/2026-12-21_1523_ENC-009f_factura-manual-apagada-1280.png` i `-390.png`
  *21/12/2026 15:23 (Europa/Madrid) · local, dades inventades · commit 47098bbd*
- Captura: `captures/2026-12-21_1523_ENC-009f_factura-manual-1280.png` i `-390.png` (facturació simulada)
  *21/12/2026 15:23 (Europa/Madrid) · local, dades inventades · commit 47098bbd*
