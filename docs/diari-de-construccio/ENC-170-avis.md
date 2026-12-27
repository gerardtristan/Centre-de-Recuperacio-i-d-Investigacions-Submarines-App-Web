# ENC-170 (a3) · Un festiu avisa, però no prohibeix

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 22:08 | c7ab9adf | 84 unitàries i 1 e2e (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** si es desa una activitat o una sessió en un dia que és al calendari del club, la pantalla ho diu i ho desa igualment.

## Què s'ha fet
- **L'avís**, en crear o editar: «El 26/03/2027 és al calendari del club (Festiu: Divendres Sant). S'ha desat igualment.»
- **Quins dies es miren:** d'una sortida, tots; d'un curs, el primer i l'últim, perquè els altres són els de les sessions; d'una sessió, el seu. Només surt si la data ha canviat.

Especificació: [ENC-170](../plans/millores-2026-12/lot-e.md#enc-170).

## Com se sap que funciona
`test_criterion_1_*` (avisa i desa; no es repeteix si la data no canvia) i `test_criterion_2_*` (treure un festiu no mou cap sessió), i al navegador `test_criterion_1_a_holiday_is_told_after_saving`.

## Evidències
- L'avís, [1280 px](captures/2026-12-27_2208_ENC-170-avis_avis-1280.png) i [390 px](captures/2026-12-27_2208_ENC-170-avis_avis-390.png).
  *27/12/2026 22:08 (Europa/Madrid) · local, dades d'exemple · commit c7ab9adf*

## Termes nous
- Cap.
