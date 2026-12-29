# ENC-172 (quarta part) · «Com va» a la fitxa de l'activitat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 09:48 | 428dda8c | 1.067 unitàries i 15 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** qui té plaça en una activitat i n'obre la fitxa pública hi veu en quin punt és, i el botó de pagar si cal. Un visitant veu la mateixa pàgina que abans. A més, l'avís d'un pagament anul·lat ja només arriba a qui porta aquella activitat.

## Què s'ha fet
- La fitxa pública ensenya la mateixa peça que l'inici, amb la mateixa regla de què es pot pagar.
- Qui ja hi té plaça no hi veu «Inscriu-te» ni els requisits: ja s'hi ha inscrit.
- `core.notices.send_to_editors` accepta l'objecte de l'avís. Qui no el passa avisa els mateixos que abans.

## Decisions i perquè
- El títol és «Com va», no el nom de l'activitat, que ja és el de la pàgina.
- El representant d'un menor no hi veu el recorregut del menor, com a l'inici.

## Seguretat i privacitat
- L'adreça és pública i la pàgina ara porta dades d'una persona. Amb sessió, la resposta diu que ningú no la desi (`no-store`). La de sense sessió varia per galeta.
- La web instal·lable només desa el carnet i els estils: una prova ho comprova.
- Abans, l'avís del pagament anul·lat deia el títol d'una activitat a comptes que no la porten.

## Com se sap que funciona
`apps/activities/tests/test_com_va_fitxa_enc172.py` i, al navegador, `apps/core/tests/e2e/test_com_va_enc172.py`.

## Termes nous
- **`no-store`:** l'ordre d'una pàgina al navegador i als servidors del mig perquè no en guardin cap còpia.

## Captures
![Sense sessió, com abans, 1280 px](captures/2026-12-29_0946_ENC-172d_sense-sessio-1280.png)
![Sense sessió, com abans, 390 px](captures/2026-12-29_0946_ENC-172d_sense-sessio-390.png)
![Amb el pagament pendent, 1280 px](captures/2026-12-29_0946_ENC-172d_per-pagar-1280.png)
![Amb el pagament pendent, 390 px](captures/2026-12-29_0946_ENC-172d_per-pagar-390.png)
![Amb la inscripció pagada, 1280 px](captures/2026-12-29_0946_ENC-172d_pagada-1280.png)
![Amb la inscripció pagada, 390 px](captures/2026-12-29_0946_ENC-172d_pagada-390.png)

*29/12/2026 09:46 (Europa/Madrid) · local, dades inventades · commit 428dda8c*
