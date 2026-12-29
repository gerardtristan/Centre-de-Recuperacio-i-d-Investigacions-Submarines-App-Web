# Error · Les dades de demostració, passant per la mitjanit

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 00:29 | a81289c7 | 73 unitàries (les de les dades de demostració) | [A comprovar] |

**En tres línies:** si la càrrega de les dades de demostració passava per la mitjanit, s'aturava i no desava res. Ara mira el dia a cada pas. Només afecta dades inventades.

## Què passava
El CI de master va fallar la nit del 29 al 30 de desembre. La càrrega es guardava «avui» en començar: un soci hi entrava amb data del 30 i es donava de baixa amb data del 29, i la plataforma ho rebutja, com ha de fer.

## Què s'ha fet
El dia es torna a llegir cada vegada que cal. La regla de les baixes no canvia.

## Com se sap que funciona
`apps/members/tests/test_demo_mitjanit.py` fa que el dia canviï a mitja càrrega. Abans de l'arreglo fallava amb el mateix error.
