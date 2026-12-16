# T-M02-31 (nucli) · Lot i «desfer» de la importació de titulacions (carril H)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 16:18 | cb12f1c0, b70f3b60 | 6 noves, 1 e2e ampliada | [A comprovar] |

**En tres línies:** la importació de titulacions des de Cluber ja queda registrada com un lot, igual que la de socis o la de llicències. Si es va importar un fitxer equivocat, la secretaria la pot desfer amb un motiu: les titulacions d'aquell lot s'esborren i el lot queda «desfet». Si algú ja n'ha verificat alguna, no es desfà res.

## Què s'ha fet
- **Lot** (`core/0101`): tipus de lot nou per a les titulacions; cada importació confirmada n'obre un, amb l'empremta del fitxer i els recomptes.
- **Lligam** (`activities/0030`): cada titulació importada sap de quin lot ve.
- **Desfer** (`certification_import.undo`): amb AC29, la importació activada i un motiu; esborra les titulacions del lot, marca el lot desfet amb el servei comú del nucli (P-445) i ho registra.
- **Pantalla:** «Importacions fetes», amb «Desfés la importació» i el motiu.

## Decisions i perquè
- **Una titulació ja verificada atura tot** (P-923, opció més conservadora): desfer ha de tornar exactament on s'era, sense perdre la feina de la secretaria.
- **Esborrar i no anul·lar:** una titulació importada per error no és un registre econòmic; el registre d'activitat guarda qui, quan, el motiu i quantes.
- **Apagat com la importació:** fora de producció no es pot desfer, perquè tampoc no es pot importar.

## Com se sap que funciona
- `test_certification_import_undo.py`: el lot i el lligam; desfer amb motiu, registre i estat; una verificada atura tot; apagada o sense AC29, res; la pantalla llista el lot i el desfà.
- e2e `test_importacio_titulacions.py`: després d'importar, la secretaria la desfà amb motiu.

## Evidències
Sortida de proves · commit b70f3b60 · executada el 15/12/2026 en local (PostgreSQL 16): `24 passed` (importació, «desfer» i menú) i, al navegador, `1 passed`.

![Importació feta, amb «Desfés la importació», 1280 px](captures/2026-12-15_1618_T-M02-31-nucli_importacio-feta-1280.png)
*15/12/2026 16:18 (Europa/Madrid) · local, dades inventades · commit b70f3b60*

![Importació feta, 390 px](captures/2026-12-15_1618_T-M02-31-nucli_importacio-feta-390.png)
*15/12/2026 16:18 (Europa/Madrid) · local, dades inventades · commit b70f3b60*

![Importació desfeta, 1280 px](captures/2026-12-15_1618_T-M02-31-nucli_importacio-desfeta-1280.png)
*15/12/2026 16:18 (Europa/Madrid) · local, dades inventades · commit b70f3b60*

![Importació desfeta, 390 px](captures/2026-12-15_1618_T-M02-31-nucli_importacio-desfeta-390.png)
*15/12/2026 16:18 (Europa/Madrid) · local, dades inventades · commit b70f3b60*
