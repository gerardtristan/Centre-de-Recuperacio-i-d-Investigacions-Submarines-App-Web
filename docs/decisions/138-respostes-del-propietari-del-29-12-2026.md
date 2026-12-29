# 138. Respostes del propietari del 29/12/2026: l'onada 5 i les llistes de material

- **Data:** 29/12/2026
- **Estat:** Acceptada (missatge escrit del propietari del 29/12/2026). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa:** la [134](134-millores-de-la-plataforma-lots-a-a-j.md) (lot F). Cada regla del pla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md), a la PR del codi (D1).

## Context

El dibuix de les llistes de material (ENC-148) no deia el mateix que el text en dos punts. I el lot F canvia regles del pla, que demanen el sí escrit del propietari.

## Decisió

1. **Una llista que parteix d'una altra en rep totes les línies.** Des de la llista filla no se'n pot treure cap; si en sobra alguna, es fa una llista a part.
2. **La llista per defecte la posa el tipus d'activitat o la fitxa del catàleg**, no el projecte.
3. **Regles del pla que canvien amb el lot F**, tal com les descriu la 134: [RN-M03-17, RN-M03-11](../planning.md#M03-7-regles), [RN-M02-43](../planning.md#M02-7-regles) i [RN-M09-06](../planning.md#M09-7-regles). També:
   - es retira el permís AC23 del catàleg i de la matriu, i la P-1072 i la P-1231 queden substituïdes;
   - la RN-M03-10 diu que el cost canviat en bloc substitueix l'estimat i no s'hi suma;
   - s'esborren les tres columnes del cost previst, després de passar al registre de l'activitat el valor escrit a mà.

## Límits

1. Aquestes PR es fusionen soles si només contenen això, tenen el CI verd i no encenen cap interruptor.
2. Abans i després de l'ENC-149 es comprova, amb les dades de demostració d'un any, que el marge real i els períodes tancats no canvien cap cèntim.
3. `equipment.rental_charges_enabled` continua apagat, i la [P-1269](pendents.md) oberta per a la junta.
4. L'onada 6 no comença fins que el propietari ho digui.

## Font

Missatge escrit del propietari del 29/12/2026:

> Sóc el propietari. SÍ: autoritzo fusionar les PR de l'onada 5 que canvien la RN-M03-17, la RN-M02-43, la RN-M09-06 i la RN-M03-11 tal com les descriu la decisió 134 (lot F), si només contenen això, tenen el CI verd i no encenen cap interruptor.
>
> El sí també cobreix el que aquell mateix text ja demana:
> - Retirar el permís AC23 del catàleg i de la matriu, i tancar la P-1072 i la P-1231 com a substituïdes.
> - Ajustar la RN-M03-10, només perquè digui que el cost canviat en bloc substitueix l'estimat i no s'hi suma.
> - Esborrar les tres columnes del cost previst, després de passar al registre de l'activitat el valor escrit a mà.
>
> Condicions:
> - Abans i després de l'ENC-149, comprova amb les dades de demostració d'un any que el marge real i els períodes tancats no canvien cap cèntim.
> - equipment.rental_charges_enabled continua apagat, i la P-1269 oberta per a la junta.
>
> Els dos dubtes del dibuix: fes el que diu el text. Una llista que parteix d'una altra en rep totes les línies; si en sobra alguna, es fa una llista a part. I la llista per defecte la posen el tipus d'activitat o la fitxa del catàleg, no el projecte. Registra-ho com a resposta meva; no cal deixar-ho com a pregunta oberta.
>
> Acaba l'onada 5, passa el subagent del catàleg i atura't amb el resum D4. No comencis l'onada 6 fins que t'ho digui.
