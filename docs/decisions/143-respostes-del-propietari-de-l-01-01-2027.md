# 143. Respostes del propietari de l'01/01/2027: la titulació verificada i el material «si s'omple»

- **Data:** 01/01/2027
- **Estat:** Acceptada (ordre del propietari de l'01/01/2027, «Lot 0»). Cap interruptor no s'encén per aquesta decisió.
- **Completa:** la [142](142-respostes-del-propietari-del-31-12-2026.md) (P-1384 i P-1354). Cada regla del pla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md) (D1).

## Context

En construir l'[ENC-182](../funcionalitats/encarrecs.md#enc-182) van sortir dues preguntes que les respostes de la 142 no deien. Cada una es va construir amb l'opció recomanada.

## Decisió

El propietari accepta les dues recomanades. «Confirma» diu qui més l'ha de respondre: fins que ho faci, és una **resposta provisional del propietari**.

| Pregunta | Resposta | Tema | Què vol dir | Codi | Confirma |
|---|---|---|---|---|---|
| P-1422 | **A** | La titulació d'instructor que demana un curs ha de ser verificada? | Sí: el quadrant només compta les verificades i les d'un curs del club. A mà s'hi pot continuar posant qualsevol instructor. | Ja construït (ENC-182, RN-M02-74) | responsable de cursos |
| P-1425 | **A** | En tancar una activitat sense cap inscrit, compta el material que només es gastaria si s'omplís? | No: només els costos que hi ha encara que no vingui ningú. Una activitat que només tingui aquell material no avisa. | Ja construït (ENC-182, RN-M09-14) | tresorer |

## Conseqüències

- El codi no canvia: l'opció A ja era la que hi havia, i cada una té la seva prova (`test_instructors_que_calen_enc182.py` i `test_cost_previst_enc180.py`).
- [`pendents.md`](pendents.md): les dues respostes passen a «Resolts». El [tauler](tauler-preguntes.yml) només conserva les obertes.

## Font

Ordre del propietari de l'01/01/2027 («Lot 0»): P-1422 = A i P-1425 = A.
