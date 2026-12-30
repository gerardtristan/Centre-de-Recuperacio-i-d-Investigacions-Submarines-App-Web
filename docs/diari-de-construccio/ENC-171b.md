# ENC-171 (b) · El quadrant de la setmana

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 18:29 | 81cd80f47 | 21 unitàries i 1 de navegador | [A comprovar] |

**En tres línies:** el quadrant ensenya les sessions de la setmana que no té ningú i proposa qui les pot donar. Quan no en pot cobrir alguna, diu quina regla ho impedeix i què ho arreglaria. Res no es desa fins que algú ho confirma.

## Què s'ha fet
- **La proposta** respecta els requisits per fer classe, el que ha dit cadascú, les sessions que ja té, el descans i el màxim de la setmana. A igualtat, primer qui té menys sessions aquell mes. Amb les mateixes dades surt sempre la mateixa.
- **Confirmar** ho torna a comprovar tot, ho desa tot o res, ho deixa al registre i avisa cada instructor. Fa servir el mateix servei que «Canvia qui la dona».
- **Els requisits es miren en bloc,** amb la mateixa regla de sempre. «Canvia qui la dona» també hi guanya.

Encàrrec: [ENC-171](../plans/millores-2026-12/lot-i.md#enc-171), regla RN-M02-74 del [pla](../planning.md), [decisió 134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md).

## Decisions i perquè
- **El límit de temps compta passos, no segons:** un rellotge donaria una proposta diferent en un ordinador més lent.
- **La mida de la prova** l'hem triada nosaltres, perquè l'encàrrec no en diu cap: 30 instructors i 60 sessions en una setmana, en menys de 2 segons.
- **Tres preguntes obertes:** si una sessió pot necessitar més d'un instructor (P-1383), si s'ha de mirar la titulació (P-1384) i si cal avisar els inscrits (P-1385).

## Què falta
La peça (Retén) i l'entrada al menú són de DISSENY.

## Com se sap que funciona
`test_quadrant_enc171.py` i `test_quadrant_pantalla_enc171.py`; al navegador, `test_quadrant_enc171.py`.

## Captures
![El quadrant amb la proposta, 1280 px](captures/2026-12-30_1829_ENC-171b_quadrant-1280.png)
![El quadrant amb la proposta, 390 px](captures/2026-12-30_1829_ENC-171b_quadrant-390.png)

*30/12/2026 18:29 (Europa/Madrid) · local, dades inventades · commit 81cd80f47*
