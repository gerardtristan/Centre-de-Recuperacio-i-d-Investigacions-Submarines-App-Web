# ENC-002b · «Torna els diners» demana confirmació abans de tornar res

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 16:20 | 54e8f27a, 9a562788 | 9 unitàries noves, 2 adaptades i 2 e2e adaptades; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** «Torna els diners» ja no torna res d'un sol clic. L'import no ve omplert i, abans de fer la devolució, un resum diu «Tornaràs X d'un pagament de Y» i si el càrrec i el rebut quedaran anul·lats; només «Sí, torna els diners» la fa. A «Revisa una devolució», el resum d'errors diu el nom del motiu del formulari que s'ha enviat, i la cancel·lació del 02 parla de «motiu», no de «nota».

## Què s'ha fet
- Fitxa d'un pagament ([ENC-002](ENC-002.md)): el camp de l'import surt buit; «Revisa la devolució» valida l'import (més de zero i no més del que queda per tornar) i el motiu i ensenya el resum, sense tornar res. «Sí, torna els diners» crida `payments.refunds.refund`, que torna a validar-ho tot; «Canvia-ho» torna al formulari amb el que s'havia escrit.
- «Revisa una devolució»: l'etiqueta del motiu a la vista és «Motiu de la devolució» si s'ha enviat «Fes la devolució» i «Motiu per descartar-la» si s'ha enviat «Descarta». Les dues etiquetes són en un sol diccionari que la vista passa a la plantilla de la [T-DX-340](T-DX-340.md), que ja no les repeteix: el camp i el resum d'errors diuen el mateix.
- `activities.cancellation.decide_refund`: «Cal un motiu que expliqui la decisió.» (abans «Cal una nota…»); les llicències ja deien «Cal un motiu.» (només el docstring de `licences.services.decide_refund` deia «nota»).
- El text de la fitxa: si es torna tot, el rebut queda anul·lat «amb el motiu de la devolució» (abans «amb una nota»). La mateixa frase de la guia del tresorer la canvia la sessió REVISIÓ.

## Decisions i perquè
- La clau de la devolució la posa el servidor en obrir la pantalla i passa amagada pels dos passos: tornar a enviar la confirmació retorna la mateixa devolució, sense un segon apunt.
- El resum diu «el càrrec i el rebut quedaran anul·lats» amb el mateix càlcul que el servei (les devolucions fetes més aquesta igualen el pagat), no amb el «queda per tornar», que també compta les pendents.
- El límit de l'import es comprova al primer pas perquè el resum no proposi mai una devolució impossible; en confirmar, el control és el del servei (amb el pany del pagament).

## Problemes trobats
- L'etiqueta del camp s'ha de canviar abans de validar el formulari: Django crea els camps lligats en validar i el resum d'errors en llegeix l'etiqueta.

## Com se sap que funciona
- Primer la prova que falla (commit 7698ac5c): un sol POST amb el formulari omplert tornava tot el pagament.
- `apps/payments/tests/test_refund_confirm_enc002b.py`: l'import no ve omplert; un POST del formulari no torna res i ensenya el resum (total i en part) amb la mateixa clau; l'import de més i el zero són errors abans del resum; «Canvia-ho» conserva el que s'havia escrit; la confirmació enviada dues vegades fa una sola devolució; el resum d'errors diu «Motiu per descartar-la» o «Motiu de la devolució» i «motiu», no «nota»; la fitxa diu «amb el motiu de la devolució».
- `test_refund_screens.py`: el pas que torna diners és el de confirmar. `apps/activities/tests/test_cancellation.py`: el rebuig sense motiu diu «Cal un motiu que expliqui la decisió.».
- e2e `test_devolucions_enc002.py` (el pas de confirmar, sense cap devolució abans de prémer «Sí») i `test_devolucions_descarta_dx340.py` (el missatge nou).

## Evidències
- Torna els diners, sense import: ![1280](captures/2026-12-20_1620_ENC-002b_torna-els-diners-1280.png) ![390](captures/2026-12-20_1620_ENC-002b_torna-els-diners-390.png)
  *20/12/2026 16:20 (Europa/Madrid) · local, dades inventades · commit 9a562788*
- Confirma la devolució: ![1280](captures/2026-12-20_1620_ENC-002b_confirma-devolucio-1280.png) ![390](captures/2026-12-20_1620_ENC-002b_confirma-devolucio-390.png)
- «Descarta» sense motiu: el resum d'errors diu «Motiu per descartar-la», com el camp: ![1280](captures/2026-12-20_1620_ENC-002b_descarta-sense-motiu-1280.png) ![390](captures/2026-12-20_1620_ENC-002b_descarta-sense-motiu-390.png)
