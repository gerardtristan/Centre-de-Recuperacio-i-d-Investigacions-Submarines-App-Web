# ENC-034 (b) · Desfer una càrrega de l'inventari

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 22:59 | 46068225, a32b6063 | 16 unitàries noves i 1 e2e ampliada; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** si es carregava un fitxer equivocat, calia donar de baixa les peces una per una. Ara la pàgina de càrrega té la llista de càrregues, i una càrrega es pot desfer amb un motiu. Només es pot fer si encara no se n'ha tocat cap peça.

## Què s'ha fet
- La llista de les 20 últimes càrregues, amb les peces noves, les que ja hi eren i les files excloses.
- Desfer esborra les peces d'aquella càrrega i ho deixa al registre d'activitat, amb qui i per què.
- Si alguna peça ja s'ha assignat, revisat o canviat, no es desfà res i la pàgina diu quines són.
- Un cop desfeta, el mateix fitxer es pot tornar a carregar.

## Decisions i perquè
- **Tot o res.** Desfer només una part deixaria l'inventari a mitges i sense saber què en queda.
- **Una assignació cancel·lada també compta com a ús.** La peça ja té historial, i les peces amb historial no s'esborren.
- **Primer es bloquegen les peces i després es mira si s'han fet servir.** Si algú n'assigna una mentrestant, l'assignació acaba primer i es veu.

## Problemes trobats
- Assignar, revisar o canviar una peça que s'acabava d'esborrar hauria donat un error del servidor. Ara surt «Aquesta peça ja no hi és».

## Com se sap que funciona
- Dues proves amb dues connexions a la vegada: una peça que s'està assignant atura el desfer, i una peça que s'està esborrant no es pot assignar.
- Bloquejar una peça no fa esperar qui en fa servir una altra del mateix tipus. La revisió del codi ho va trobar; ara hi ha una prova, que fallava abans.
- Sense el bloqueig, la primera falla. Amb la manera d'abans de buscar la peça, falla la segona.

## Evidències
- La llista, amb una càrrega feta: ![1280](captures/2026-12-22_2259_ENC-034b_carrega-feta-1280.png) ![390](captures/2026-12-22_2259_ENC-034b_carrega-feta-390.png)
- La càrrega desfeta: ![1280](captures/2026-12-22_2259_ENC-034b_carrega-desfeta-1280.png) ![390](captures/2026-12-22_2259_ENC-034b_carrega-desfeta-390.png)
  *22/12/2026 22:59 (Europa/Madrid) · proves e2e en local, dades inventades · commit 46068225*
- Sortida de proves · commit 46068225 · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (material, tipus de lot, permisos del 03, menú i mapa de proves)
  2 failed, 549 passed
  $ pytest -q apps/equipment (commit a32b6063)
  318 passed
  $ pytest -q -m e2e apps/core/tests/e2e/test_carrega_inventari.py
  1 passed
  ```
  Les dues que fallen venen de la base d'aquesta branca, i ja estan arreglades als lots on s'ajunta: l'entrada «Registre d'activitat» del tresorer i una prova e2e que faltava al mapa.
