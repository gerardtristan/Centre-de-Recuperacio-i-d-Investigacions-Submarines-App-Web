# ENC-170 (a3) · Un festiu avisa, però no prohibeix

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 22:08 | c7ab9adf | 84 unitàries i 1 e2e (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** si es desa una activitat o una sessió en un dia que és al calendari del club, la pantalla ho diu i ho desa igualment.

## Què s'ha fet
- **L'avís**, en crear o editar: «El 26/03/2027 és al calendari del club (Festiu: Divendres Sant). S'ha desat igualment.»
- **Quins dies es miren:** d'una sortida, tots; d'un curs, el primer i l'últim, perquè els altres són els de les sessions; d'una sessió, el seu. Només surt si la data ha canviat.

Especificació: [ENC-170](../plans/millores-2026-12/lot-e.md#enc-170).

## Després de la revisió
- **Triar massa de pressa escrivia un altre dia o un altre camp.** Mentre el mes es carrega, ara no s'hi pot triar res. Si la petició falla, el mes que hi havia es queda i es pot tornar a provar.
- **L'hora escrita es perdia.** Amb només l'hora posada, el calendari no s'obre i el camp diu què falta.
- **Les 00:00 que ningú no ha triat.** En triar un dia amb el camp buit, l'hora queda a les 00:00. Ara ho diuen el camp, també quan el formulari torna amb un error, i un avís en desar.
- **La finestra diu per a quin camp és la data:** «Data d'inici · Març 2027».
- **Com a màxim, cinc avisos i «I 41 dies més…».** Un any de final mal escrit en treia centenars.
- **La llista enganxada:** un interval («26/03/2027-28/03/2027 Setmana Santa») o un any com 0207 ja no s'accepten a mitges; la línia surt com a no entesa.

## Com se sap que funciona
`test_criterion_1_*` (avisa i desa; no es repeteix si la data no canvia) i `test_criterion_2_*` (treure un festiu no mou cap sessió), i al navegador `test_criterion_1_a_holiday_is_told_after_saving`. De la revisió, al navegador: `test_nothing_is_written_while_the_month_loads`, `test_after_a_failed_request_the_calendar_still_works` i `test_an_hour_nobody_chose_is_never_silent`. S'ha comprovat que cada prova nova falla si es treu el que comprova.

## Evidències
- L'avís, [1280 px](captures/2026-12-27_2208_ENC-170-avis_avis-1280.png) i [390 px](captures/2026-12-27_2208_ENC-170-avis_avis-390.png).
  *27/12/2026 22:08 (Europa/Madrid) · local, dades d'exemple · commit c7ab9adf*
- L'hora sense data, [1280 px](captures/2026-12-27_2243_ENC-170-avis_hora-sense-data-1280.png) i [390 px](captures/2026-12-27_2243_ENC-170-avis_hora-sense-data-390.png); el títol de la finestra, [1280 px](captures/2026-12-27_2243_ENC-170-avis_titol-1280.png).
  *27/12/2026 22:43 (Europa/Madrid) · local, dades d'exemple · commit 8862faa8*

## Termes nous
- Cap.
