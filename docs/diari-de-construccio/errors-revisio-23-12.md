# Errors · Tres casos que va trobar la revisió del 23/12/2026

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 10:21 | 1eb81f6f | 4 unitàries noves i 1 e2e ampliada; 596 dels fitxers afectats i 30 e2e, en verd | [A comprovar] |

**En tres línies:** la revisió dels canvis del dia va trobar tres casos que ningú no havia previst. La fitxa no avisava quan canviava el tipus d'una sortida, el «no» d'un menor es perdia al taulell i una marca no sortia a tota la llista. Els tres estan arreglats.

## Què passava
- **El tipus de sortida i el cost.** Una sortida sense llista de material pròpia segueix la plantilla del seu tipus. Si algú li canviava el tipus, el material era un altre i la fitxa no deia que el cost havia quedat antic.
- **La casella del taulell.** Si algú marcava «No vull rebre informació d'activitats» en inscriure un menor de 14 anys, no es desava res, i ningú no ho deia. El representant continuava rebent el butlletí.
- **«Passar llista».** «Falta l'autorització» sortia a la llista, però no a «Pendents de pagament».

## Què s'ha fet
- El material compara la llista d'abans i la d'ara quan canvia el tipus de la sortida. Si és diferent, la fitxa mostra l'avís de sempre.
- El «no» d'un menor de 14 anys es desa amb el correu del representant. És el que ja fa «Fer-se soci».
- La marca surt també als pendents de pagament, i l'explicació de dalt surt encara que només la porti algú d'aquell grup.

## Decisions i perquè
- **Cap avís si el material no canvia.** Una activitat amb llista pròpia, o dos tipus amb la mateixa plantilla, no avisen, encara que el cost s'hagi corregit a mà. Si el cost d'ara és el mateix que hi ha, tampoc.
- **Un curs no té aquest cas:** la seva fitxa del catàleg no es pot canviar després de crear-lo.
- **Canviar les dates o el lloc continua sense avisar.** La regla només parla del material.
- **Els altres formularis amb la casella estan bé.** La llicència d'un convidat, «Crea el compte» i les pantalles amb sessió fan servir sempre un correu que tenen.

## Com se sap que funciona
- Tres de les quatre proves noves fallaven abans de l'arreglo. La quarta vigila que no surti cap avís de més.
- Al navegador, el responsable veu la marca d'un menor que encara no ha pagat i l'enllaç per registrar-ne l'autorització.

## Evidències
- «Passar llista», amb la marca als pendents de pagament: ![1280](captures/2026-12-23_1021_errors-revisio_passar-llista-1280.png) ![390](captures/2026-12-23_1021_errors-revisio_passar-llista-390.png)
  *23/12/2026 10:16 (Europa/Madrid) · proves e2e en local, dades inventades · commit 1eb81f6f*
- Sortida de proves · commit 1eb81f6f · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (els tres fitxers de les proves noves, abans de l'arreglo)
  4 failed, 43 passed: tres per l'error i una per com estava escrita la prova
  $ pytest -q (els mateixos, després de l'arreglo)
  47 passed
  $ pytest -q (material, activitats afectades, marges i «Fer-se soci»)
  596 passed
  $ pytest -q -m e2e (les 12 que tria el mapa, en dues tandes)
  21 passed · 9 passed
  ```
