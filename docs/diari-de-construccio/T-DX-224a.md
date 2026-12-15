# T-DX-224a · Estats del soci, primera part: la baixa, el canvi i les quotes retornades

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 16:15 | a9e04091 | 263 unitàries (7 noves) i 22 e2e | [A comprovar] |

**En tres línies:** primera de les dues PR de la [P1-6 de l'auditoria de disseny](../plans/auditoria-disseny-2026-12.md). Un soci amb la baixa demanada podia demanar el pas a simpatitzant (F6), i una quota retornada no comptava com a pendent ni deia què se'n faria (F10). A més, la baixa i el canvi de tipus demanats no deien quin era el seu estat. Està apilada sobre la T-DX-221, perquè toca els mateixos fitxers.

## Què s'ha fet
- **F6.** `member_requests.downgrade_problem` mira si hi ha una baixa pendent o programada (`open_leaves`) i, si n'hi ha, no deixa demanar el pas a simpatitzant. Ho comproven la pantalla i el servei.
- **F10, el ventall.** Primer vaig fer que `has_pending_fee` comptés també les retornades, i el ventall hi posava «Paga ara». Però l'spec del 05b (P-M05b-F i RN-M05b-14) diu que una quota retornada no es paga fins que la tresoreria envia l'alternativa i el càrrec torna a «pendent». Per això `has_pending_fee` es queda com era: el «Paga ara» del ventall només surt per a una de pendent. Una prova ho comprova (`test_a_returned_fee_has_no_pay_now_in_the_menu`).
- **«Les meves quotes».** Una quota pendent té «Paga ara» a la fila (la pantalla de pagament del 05b torna a comprovar el càrrec). Una de retornada no es pot pagar en línia fins que la tresoreria decideix el reintent o l'alternativa (T-M05b-12; `payments/attempts.py:123` només cobra un càrrec pendent): la pàgina ho diu en un avís, sense cap botó que no porti enlloc.
- **La baixa.** Amb la baixa demanada, el títol és «La teva baixa», amb el motiu i el pas següent (la secretaria fixarà la data efectiva i rebrà un correu). Retirar-la depèn de la P-72 i no s'ofereix. Abans de demanar-la, l'avís «Tens pagaments pendents» de «Esborra el compte» (la mateixa regla) i què passa amb el canvi de tipus obert: el pendent es cancel·la en validar la baixa (RN-M01-74), i amb el canvi aprovat i el suplement per pagar, si la baixa es valida abans de pagar-lo, el canvi no es fa (`_apply_paid_supplement` no canvia el tipus d'un soci que no és actiu).
- **El canvi pendent.** Diu quin canvi és («De simpatitzant a ple dret») i el suplement que tindrà si s'aprova, amb el mateix càlcul que en aprovar-lo (Q-049) i els dies de VC-53.

## Què no s'ha fet
- F8 (`payments/fee_method.html`, «Ara pagues per domiciliació» amb el mandat inactiu) és del carril B.
- Un «Paga ara» de debò per a una quota retornada demana tocar els pagaments: també és del carril B.

## Com se sap que funciona
- Primer les proves que reprodueixen els errors, en un commit propi (`59c81913`): 6 de 7 fallaven.
- Després de l'arreglo: les proves noves i les de les sol·licituds, les quotes, el ventall, la renovació i el canvi de tipus, 263 passades. E2E de les pantalles tocades (quotes, revisió de pantalles, navegació del soci, pas a simpatitzant, terminis, canvi de tipus i accessibilitat del 05b): 22 en verd. `test_admin_payments_and_remittances` va fallar una vegada a la tanda i passa tota sola: no toca cap fitxer d'aquesta tasca. Ruff i `makemigrations --check` nets.

## Seguretat i privacitat
- Cap ruta nova ni cap identificador nou: tot surt del soci de la sessió. El motiu de la baixa el va escriure el mateix soci i només el veu ell.
- Amagar el formulari no és el control: el servei torna a comprovar la baixa oberta en desar el pas a simpatitzant.

## Evidències
- Abans (fora de git): `D:/CRIS/tmp/auditoria/aplica/T-DX-224a/abans-*.png`.
- Després, mirades:

![La teva baixa (512), 1280 px](captures/2026-12-15_1608_T-DX-224a_baixa-512-1280.png)
![La teva baixa (512), 390 px](captures/2026-12-15_1608_T-DX-224a_baixa-512-390.png)
![Pas a simpatitzant amb la baixa demanada (512), 1280 px](captures/2026-12-15_1608_T-DX-224a_canvi-tipus-512-1280.png)
![Pas a simpatitzant amb la baixa demanada (512), 390 px](captures/2026-12-15_1608_T-DX-224a_canvi-tipus-512-390.png)
![Baixa amb el suplement per pagar (510), 1280 px](captures/2026-12-15_1608_T-DX-224a_baixa-510-1280.png)
![Baixa amb el suplement per pagar (510), 390 px](captures/2026-12-15_1608_T-DX-224a_baixa-510-390.png)
![Canvi pendent (509), 1280 px](captures/2026-12-15_1608_T-DX-224a_canvi-tipus-509-1280.png)
![Canvi pendent (509), 390 px](captures/2026-12-15_1608_T-DX-224a_canvi-tipus-509-390.png)
![Quota retornada (504), 1280 px](captures/2026-12-15_1608_T-DX-224a_quotes-504-1280.png)
![Quota retornada (504), 390 px](captures/2026-12-15_1608_T-DX-224a_quotes-504-390.png)
![Quota pendent amb «Paga ara» (509), 1280 px](captures/2026-12-15_1608_T-DX-224a_quotes-509-1280.png)
![Quota pendent amb «Paga ara» (509), 390 px](captures/2026-12-15_1608_T-DX-224a_quotes-509-390.png)

## Seguiment (15/12/2026)
- Quan va entrar la T-DX-222 (#719), la baixa va passar a fer servir el seu `unpaid_charges()` per als pagaments pendents, la mateixa regla que «Esborra el compte» i l'inici. La conducta no canvia: les 77 proves de la baixa i del canvi passen.
