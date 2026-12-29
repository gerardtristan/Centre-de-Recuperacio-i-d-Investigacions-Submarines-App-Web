# 139. Respostes del propietari del 29/12/2026, al vespre: «Busseig», les llistes arxivades i el canvi de tipus

- **Data:** 29/12/2026
- **Estat:** Acceptada (missatge escrit del propietari del 29/12/2026). La P-1348 i la P-1349 són provisionals fins que les confirmi el responsable de material. Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa:** la [134](134-millores-de-la-plataforma-lots-a-a-j.md) (lot F) i la [138](138-respostes-del-propietari-del-29-12-2026.md). Cap regla del pla no canvia: la RN-M03-17 ja diu que cada tipus d'activitat té una llista per defecte.

## Context

L'ENC-148 va deixar tres preguntes sobre les llistes de material (P-1348 a P-1350). I la migració de l'ENC-149 podia deixar dues columnes que ja no serveixen: les de l'avís de tornar a calcular el cost previst.

## Decisió

1. **Columnes que s'esborren (ENC-149).** A més de les tres de la 138, la migració esborra `material_cost_outdated` i `material_cost_moved`. El seu valor no es passa al registre. La migració es pot desfer: les columnes tornen amb el valor per defecte.
2. **P-1348, B (provisional).** «Busseig» es posa sola als tipus d'activitat de busseig que no tenen cap llista. No canvia cap llista ja triada ni cap activitat ja creada.
3. **P-1349, A (provisional).** Qui ja fa servir una llista arxivada la conserva. Ja construït (ENC-148).
4. **P-1350, B.** En canviar el tipus d'una activitat, un avís diu si el material s'ha canviat o s'ha conservat, amb l'enllaç.

## Com s'aplica la P-1348

La fa la migració `equipment/0017`, també a una instal·lació nova i a les dades de demostració.

- **Un tipus és de busseig si té marcada la característica «Busseig»** (`OutingType.is_diving`, RN-M02-70). El nom del tipus no es mira. Al començament ho són quatre: «Sortida de busseig», «Sortida de medi ambient», «Sèniors» i «Jornada oberta».
- **El que algú ha decidit no es toca,** també si va ser «cap llista»: és al registre d'activitat. Val igual per a qui, abans de les llistes, havia tret tot el material d'un tipus.
- **Les fitxes del catàleg no canvien,** ni els tipus que es creïn després.
- **Sense «Busseig», o si és arxivada, no fa res.**
- **Es pot desfer:** només treu el que va posar. Si algú ha reanomenat «Busseig», la llista es queda on és.

## Conseqüències

Una activitat nova d'aquests quatre tipus demana a la inscripció els 12 materials obligatoris de «Busseig» i ofereix els 2 opcionals. El responsable de material pot canviar la llista, o treure-la d'un tipus, a «Llistes de material».

## Font

Missatge escrit del propietari del 29/12/2026:

> SÍ: autoritzo que la migració de l'ENC-149 esborri també material_cost_outdated i material_cost_moved, a més de les tres que ja vaig aprovar. Només serveixen per a l'avís de recalcular, que desapareix. No cal passar-ne el valor al registre. La migració s'ha de poder desfer: les columnes tornen amb el valor per defecte.
>
> - P-1348 B: «Busseig» es posa sola als tipus d'activitat de busseig que avui no tenen cap llista. No canvia cap llista ja triada ni cap activitat ja creada.
> - P-1349 A: qui ja fa servir una llista arxivada la conserva.
> - P-1350 B: en canviar el tipus d'una activitat, un avís diu si el material s'ha canviat o s'ha conservat, amb l'enllaç.
>
> La P-1348 i la P-1349 són provisionals fins que les confirmi el responsable de material.
