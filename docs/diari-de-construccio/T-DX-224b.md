# T-DX-224b · Estats del soci, segona part: llicència i titulacions

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 17:00 | 46cab780 | 557 unitàries (3 noves) i 13 e2e | [A comprovar] |

**En tres línies:** segona PR de la [P1-6 de l'auditoria de disseny](../plans/auditoria-disseny-2026-12.md). «La meva llicència» deia «Encara no tens cap llicència» mentre l'inici en mostrava una (F9). «Les meves titulacions» portava l'etiqueta «Activitats». Està apilada sobre la T-DX-224a. La P-989 (el text de «Les meves factures») va a la T-DX-229, perquè un ajust nou necessita l'entrada del catàleg de permisos i una migració de core.

## Què s'ha fet
- **F9.** L'inici llegeix el registre mínim de llicència del 01 (`members.services.licence_record`), i «La meva llicència» només llegia les llicències del 06. Ara, quan la persona no té cap llicència del 06, la pàgina mostra la del registre mínim: el tipus, la caducitat (confirmada, declarada pel soci o desconeguda) i els dies que queden, com a l'inici. Si no hi ha cap oferta, no surt la targeta buida «Demana o renova la llicència»: només la frase que diu que ara no se'n pot demanar cap, i «Registra-la» és el botó principal.
- **Titulacions.** L'etiqueta és «Titulacions». L'estat buit porta a les activitats del club («Mira els cursos i les activitats»).

## Què queda
- La P-989 va a la T-DX-229, amb l'entrada del catàleg i la migració de core.
- F8 (`payments/fee_method.html`) és del carril B.

## Com se sap que funciona
- Primer les proves que reprodueixen els errors, en un commit propi (`b8caff98`): 3 de 3 fallaven.
- Unitàries: les de la tasca, `members` (ajustos del 01), totes les de `licences` i les de les titulacions: 557 passades. La prova del 06 que demana la frase «no hi ha cap llicència que puguis demanar» a qui no en té cap oferta continua passant.
- E2e de la llicència, de les titulacions i d'accessibilitat (028): 13 passades. Ruff net i cap migració pendent.

## Seguretat i privacitat
- Cap ruta nova. La llicència és la de la persona de la sessió, la mateixa que ja mostrava l'inici.

## Evidències
- Abans (fora de git): `D:/CRIS/tmp/auditoria/aplica/T-DX-224b/abans-*.png`.
- Després, mirades:

![La meva llicència amb el registre (504), 1280 px](captures/2026-12-15_1622_T-DX-224b_llicencia-504-1280.png)
![La meva llicència amb el registre (504), 390 px](captures/2026-12-15_1622_T-DX-224b_llicencia-504-390.png)
![La meva llicència sense cap (510), 1280 px](captures/2026-12-15_1622_T-DX-224b_llicencia-510-1280.png)
![La meva llicència sense cap (510), 390 px](captures/2026-12-15_1622_T-DX-224b_llicencia-510-390.png)
![Les meves titulacions (504), 1280 px](captures/2026-12-15_1622_T-DX-224b_titulacions-504-1280.png)
![Les meves titulacions (504), 390 px](captures/2026-12-15_1622_T-DX-224b_titulacions-504-390.png)
