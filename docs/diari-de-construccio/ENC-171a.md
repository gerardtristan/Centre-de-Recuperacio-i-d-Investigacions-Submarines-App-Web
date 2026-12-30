# ENC-171 (a) · Cada instructor diu quan pot fer classe

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 18:29 | 0ec7ba00c | 20 unitàries i 2 de navegador | [A comprovar] |

**En tres línies:** cada instructor apunta si pot o no pot un dia, uns dies, unes hores o cada setmana. Mai no se li demana per què, i no hi ha cap lloc on escriure-ho. Només ho veu la mateixa persona i qui gestiona activitats.

## Què s'ha fet
- **La pantalla de cada instructor,** amb el que ha apuntat i les sessions que té assignades, i si hi quadren.
- **La llista d'instructors,** per a qui gestiona activitats, que ho pot apuntar per un altre. Al registre queda que ho ha fet, però no quan ni si pot.
- **Avís:** si la canvia i deixa de quadrar amb una sessió que ja té, s'avisa qui gestiona activitats. No es treu ningú de cap sessió, i l'avís no diu el nom.
- **El passat s'esborra** cada dia, segons l'ajust de dies de conservació. També la de qui deixa de ser instructor.

Encàrrec: [ENC-171](../plans/millores-2026-12/lot-i.md#enc-171), regla RN-M02-73 del [pla](../planning.md), decisions [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md) i [141](../decisions/141-respostes-del-propietari-del-30-12-2026-tarda.md).

## Decisions i perquè
- **Callar no vol dir poder:** surt com a «No ho ha dit». I si diu que pot i que no pot, mana que no.
- **Una prova vigila que ningú no hi afegeixi un camp de text,** ni a la taula ni al formulari: el motiu podria ser una dada de salut.
- **En dues PR:** primer les dades i les regles, després les pantalles, per no passar de la mida.

## Què falta
L'entrada al menú és de DISSENY. Mentrestant s'hi arriba per l'adreça i pel quadrant.

## Com se sap que funciona
`test_disponibilitat_enc171.py` i `test_disponibilitat_pantalla_enc171.py`; al navegador, `test_disponibilitat_enc171.py`.

## Captures
![Quan puc fer classe, 1280 px](captures/2026-12-30_1829_ENC-171a_disponibilitat-1280.png)
![Quan puc fer classe, 390 px](captures/2026-12-30_1829_ENC-171a_disponibilitat-390.png)

*30/12/2026 18:29 (Europa/Madrid) · local, dades inventades · commit 0ec7ba00c*
