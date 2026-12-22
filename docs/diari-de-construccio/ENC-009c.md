# ENC-009c · Repartir una despesa entre activitats

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 15:33 | 5cf944c8 | 9 unitàries noves i 1 e2e nova | [A comprovar] |

**En tres línies:** el servei que reparteix una despesa entre activitats existia, però no tenia pantalla: el marge real de cap activitat no tenia costos de despeses. Ara la fitxa d'una despesa mostra el repartiment i porta a «Reparteix entre activitats». El tresorer tria les activitats i el criteri, el sistema proposa els imports i ell els confirma o els corregeix.

## Què s'ha fet
- Pantalla `/gestio/despeses/<id>/reparteix/` (MG3, «Repartir una despesa entre activitats»), en dos passos: (1) les activitats (les obertes a costos: ni esborranys, ni cancel·lades, ni tancades) i el criteri (per participants, a parts iguals o a mà); (2) els imports proposats per `allocation.propose`, que es poden corregir.
- Desar crida `allocation.allocate`, que torna a comprovar el permís, l'estat de la despesa i que la suma no passi de l'import (CA-M09-06). Si el tresorer ha canviat algun import, el repartiment queda «a mà».
- A la fitxa de la despesa, la secció «Repartiment entre activitats»: cada activitat amb el seu import i criteri, i el que queda al departament sense activitat.
- Detall: [encàrrec ENC-009](../funcionalitats/encarrecs.md#enc-009), punt (c), i [D-16](../funcionalitats/arees/d-despeses-marge-ajuts.md#d-16).

## Decisions i perquè
- **«A mà» comença amb la proposta a parts iguals:** és el punt de partida més senzill de corregir (P-M09-B, pas 2).
- **Imports corregits, criteri «a mà»:** el registre ha de dir com s'ha fet el repartiment de debò, no el criteri que es va triar al principi.
- **Tornar a repartir substitueix l'anterior:** ho fa el servei, que guarda l'anterior i el nou al registre; una despesa ja dins el marge d'una activitat tancada no es torna a repartir (RN-M09-07).
- **Sense permís, «no trobat»:** el President veu la fitxa (MG1) però no el botó, i la pantalla de repartir respon «no trobat».

## Problemes trobats
- Cap.

## Com se sap que funciona
- Les 9 proves de `apps/expenses/tests/test_allocation_views.py` es van escriure abans de la vista: CA-M09-04 per pantalla (200 i 300 €), imports corregits desats «a mà», CA-M09-06 (la suma de 500,01 € sobre 500 € es rebutja i no es desa res), despesa anul·lada i «no trobat» sense MG3.
- E2e: el tresorer obre la despesa, tria dues sortides i «Per participants», desa i veu el repartiment.

## Evidències
- Captura: `captures/2026-12-21_1531_ENC-009c_repartiment-proposta-1280.png` i `-390.png`
  *21/12/2026 15:31 (Europa/Madrid) · local, dades inventades · commit 5cf944c8*
- Captura: `captures/2026-12-21_1531_ENC-009c_despesa-repartida-1280.png` i `-390.png`
  *21/12/2026 15:31 (Europa/Madrid) · local, dades inventades · commit 5cf944c8*
