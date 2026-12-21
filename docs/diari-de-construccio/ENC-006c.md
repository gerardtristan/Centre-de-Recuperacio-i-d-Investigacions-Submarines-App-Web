# ENC-006c · Revisions del material i peces vençudes

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 23:59 | 23ea52e7 | 5 unitàries noves, 1 e2e nova | [A comprovar] |

**En tres línies:** les revisions (T-M03-14) tenien els serveis i l'avís diari per correu, però cap pantalla per registrar-les. Ara «Material → Revisions» ensenya les peces que vencen aviat o ja han vençut, les revisions obertes i el formulari per programar-ne una; cada revisió té la seva fitxa per marcar-la enviada i tancar-la.

## Què s'ha fet
- Vistes `apps/equipment/views_reviews.py`: la llista (peces que vencen, revisions obertes i «Programa la revisió») i la fitxa d'una revisió («Marca-la enviada» i «Tanca la revisió»). Tot passa pels serveis de `reviews`, que tornen a comprovar MT11 i deixen el registre.
- Plantilles `templates/equipment/reviews.html` i `review.html`: només components que ja existien.
- Menú: entrada «Revisions» al grup «Material», amb MT11 (text i lloc provisionals per a DISSENY).
- Detall: [encàrrec ENC-006](../funcionalitats/encarrecs.md#enc-006), punt (c), i [M03](../planning.md#M03).

## Decisions i perquè
- **Els dies d'avís són l'ajust de sempre:** la llista fa servir `reviews.due_items`, que llegeix `equipment.review_notice_days` (VC-29); cap número al codi.
- **Vençuda i «venç aviat», amb símbol i text:** no només color (estat del sistema de disseny).
- **Fallida no es desfà:** la peça es dona de baixa amb el motiu que posa el servei (CA-M03-12). El text d'ajuda del resultat ho diu abans de triar.
- **Una revisió tancada no es modifica:** la fitxa ja no té formularis.

## Problemes trobats
- A la prova al navegador, «Correcta» també era dins del text d'ajuda de la propera revisió; la prova tria el botó d'opció per l'etiqueta exacta.

## Com se sap que funciona
- Primer la prova que falla: `test_review_views.py` fallava (la ruta no existia).
- Proves de les peces vençudes i a prop (i no les llunyanes), de programar-ne una i de la segona revisió oberta (no es pot), d'enviar-la, de tancar-la correcta sense i amb la propera data (amb el cost en cèntims), de tancar-la fallida (la peça es dona de baixa) i de «no trobat» sense MT11 (instructor, junta i secretaria), també per POST.
- E2e `test_the_keeper_records_a_review` a 1280, 390 i 320 px.

## Evidències
- Captura: `captures/2026-12-20_2359_ENC-006c_revisions-1280.png` i `-390.png`
  *20/12/2026 23:59 (Europa/Madrid) · local, dades inventades · commit 23ea52e7*
- Captura: `captures/2026-12-20_2359_ENC-006c_revisio-tanca-1280.png` i `-390.png`
  *20/12/2026 23:59 (Europa/Madrid) · local, dades inventades · commit 23ea52e7*
