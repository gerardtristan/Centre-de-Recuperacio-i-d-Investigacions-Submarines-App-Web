# ENC-176 (a) · El mapa de la web, per mirar

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 18:34 | 090d83faa | 15 de noves, les de la web i una de navegador, en local | [A comprovar] |

**En tres línies:** una pantalla diu quina pàgina de la web porta a quina, quins enllaços no porten enlloc i a quines pàgines no arriba ningú. Si es retira una pàgina enllaçada, avisa i diu des d'on. És la taula; el dibuix amb targetes i cables el fa DISSENY.

## Decisions i perquè
- **Llegeix el publicat i l'esborrany**, i ho diu a cada enllaç. El publicat és el que troba un visitant: decideix a quines pàgines no arriba ningú i què s'avisa en retirar-ne una. L'esborrany hi és perquè un canvi fet des del mapa hi va, i s'ha de veure.
- **No es desa res.** Es calcula cada vegada, i amb 100 pàgines fa les mateixes consultes que amb 3.
- **Qui només edita algunes pàgines** no veu els esborranys dels altres ([P-1388](../decisions/pendents.md), opció conservadora).

## Problemes trobats
- El revisor de l'editor no mirava els enllaços escrits dins del text d'una targeta: un de trencat no s'avisava. Ara el revisor i el mapa llegeixen els enllaços amb la mateixa funció, `blocks.links`.

Encàrrec: [ENC-176](../plans/millores-2026-12/lot-j.md#enc-176). Regla: RN-M07-30 del [pla](../planning.md#M07-addenda-106).
