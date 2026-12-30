# ENC-170 (c) · El camp de data a tots els formularis on es programa un dia

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 20:12 | 73267af9 | les dels fitxers tocats, i 12 de navegador | [A comprovar] |

**En tres línies:** el calendari del club ja surt a tots els llocs on es tria un dia futur, i un festiu avisa en desar. La revisió final de la decisió 134 va trobar que en faltaven set.

## Què s'ha fet
- **Ara també:** copiar una activitat, reobrir les inscripcions, les classes de reforç, les revisions del material, la data de cobrament d'una remesa, i programar una pàgina o destacar una activitat a la web.
- **«Duplica» des del llistat:** el calendari s'obre en una segona finestra, damunt de la primera, i hi torna amb el dia triat.
- **L'avís del festiu** surt en desar i no ho prohibeix.

## Després de la revisió
- **«Duplica» podia perdre un clic.** La petició del text de sota del camp heretava les regles del formulari: arribava buida i, amb una xarxa lenta, feia perdre l'enviament. Ara va sola.
- **Un curs copiat** avisa també de les sessions que cauen en festiu, no només del primer i l'últim dia.
- **La remesa** diu el festiu a la previsualització, abans de crear-la.
- La fitxa d'una peça té el mateix camp a «Propera revisió», i reobrir diu quants dies falten per a l'inici.

Especificació: [ENC-170](../plans/millores-2026-12/lot-e.md#enc-170).

## Com se sap que funciona
`test_copying_an_activity_shows_the_calendar_and_warns` i `test_reopening_has_the_common_field`; una comprovació a la prova de cada altra pantalla, i al navegador `test_the_copy_window_opens_the_calendar_on_top`, també amb una petició que no contesta mai.

## Evidències
- La còpia, [1280 px](captures/2026-12-30_2012_ENC-170c_duplica-1280.png) i [390 px](captures/2026-12-30_2012_ENC-170c_duplica-390.png); reobrir, [1280 px](captures/2026-12-30_2012_ENC-170c_reobrir-1280.png) i [390 px](captures/2026-12-30_2012_ENC-170c_reobrir-390.png).
  *30/12/2026 20:12 (Europa/Madrid) · local, dades d'exemple · commit 73267af9*

## Termes nous
- Cap.
