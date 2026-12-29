# ENC-147 (b) · Els resultats de medi ambient, amb filtres, totals i fitxer

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 07:51 | df4980b8 | 250 unitàries i 12 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** els resultats es busquen per nom, lloc o espècie i es filtren per dates, subtipus i projecte. Les xifres són les del filtre, i es poden veure per projecte o per subtipus. El CSV porta la mateixa taula.

## Decisions i perquè
- El filtre d'any d'abans són ara les dates, com als altres llistats.
- El que no té projecte o subtipus té una fila pròpia: així els dos repartiments sumen el mateix.
- El CSV no porta cap persona i, com el de l'ocupació, no queda al registre d'activitat.

## Problemes trobats
A 1280 px, un projecte amb un nom llarg eixampla el desplegable i tapa el del costat. És de la barra comuna de llistats: queda per a DISSENY.

## Captures
![Resultats filtrats, 1280 px](captures/2026-12-29_0751_ENC-147b_resultats-1280.png)
![Resultats filtrats, 390 px](captures/2026-12-29_0751_ENC-147b_resultats-390.png)
![Per projecte, 1280 px](captures/2026-12-29_0751_ENC-147b_per-projecte-1280.png)
![Per projecte, 390 px](captures/2026-12-29_0751_ENC-147b_per-projecte-390.png)

*29/12/2026 (Europa/Madrid) · local, dades inventades · commit df4980b8*
