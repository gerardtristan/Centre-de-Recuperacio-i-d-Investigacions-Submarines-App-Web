# ENC-170 · El mes del calendari, en caselles

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 09:26 | 517ecb7c | Les del camp de data i les de navegador dels fitxers tocats | [A comprovar] |

**En tres línies:** el mes del calendari (la finestra del camp de data i la pàgina) és una graella de caselles, com a la proposta. El cap de setmana va ratllat, el festiu i el dia tancat en to d'avís amb F o T, i cada casella diu què hi ha.

## Què s'ha fet
- Una casella per dia, amb el dia triat en l'accent i avui amb vora.
- A la finestra, el nom de l'activitat o del festiu dins de la casella; al mòbil, F, T i quantes activitats hi ha. La llista de sota ho diu tot.
- Els punts de la llista ja no surten tallats per l'esquerra a 390 px.

## Seguretat i privacitat
La casella només diu el que el servidor ja donava al compte: cap dada nova. La prova del criteri 5 continua comptant per la mateixa xifra.

## Què queda
Cap mòbil de debò. La pantalla «Quan es fa?» amb les classes que es repeteixen és una altra tasca.

## Captures
![La finestra del camp de data, 1280 px](captures/2026-12-28_0926_ENC-170-estil_finestra-1280.png)
![El mes sense JavaScript, 390 px](captures/2026-12-28_0926_ENC-170-estil_mes-390.png)

*28/12/2026 09:26 (Europa/Madrid) · local, dades inventades · commit 517ecb7c*
