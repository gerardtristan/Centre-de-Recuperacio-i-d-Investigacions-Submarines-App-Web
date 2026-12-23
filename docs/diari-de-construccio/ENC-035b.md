# ENC-035 (b) · Els avisos del paquet de justificació, a la safata «Avisos»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 21:52 | 7e4988a0 | 3 unitàries noves i 1 e2e ampliada; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** si s'anul·lava una despesa d'un paquet que ja s'havia enviat, només ho deia un correu, i el pla demana correu i avís a l'app. Ara surt també a «Avisos». Els altres dos avisos del paquet, també.

## Què s'ha fet
- Tres avisos nous a la safata: una despesa que queda fora del paquet, una despesa anul·lada d'un paquet enviat i un document il·legible d'un paquet enviat.
- Els reben els mateixos comptes que el correu, el responsable i el tresorer, també si no tenen cap correu posat.
- Els correus no canvien.

## Decisions i perquè
- **Un avís igual que encara no s'ha llegit no es repeteix.** Generar el paquet tres vegades no omple la safata. Si ja s'ha llegit, un paquet nou torna a avisar.
- **L'avís de la despesa anul·lada porta l'import,** perquè ho demana la regla (RN-M09A-18).
- L'enllaç porta a la justificació de l'ajut i només surt si el compte la pot obrir.

## Problemes trobats
- **No tocat:** el correu de la despesa anul·lada no diu l'import, i la mateixa regla el demana.

## Com se sap que funciona
- Les 3 proves noves fallaven amb el codi d'abans: la safata era buida.
- Al navegador, el tresorer genera un paquet amb una despesa sense factura, obre l'avís i arriba a la justificació.

## Evidències
- La safata: ![1280](captures/2026-12-22_2152_ENC-035b_safata-1280.png) ![390](captures/2026-12-22_2152_ENC-035b_safata-390.png)
  *22/12/2026 21:52 (Europa/Madrid) · proves e2e en local, dades inventades · commit 7e4988a0*
- Sortida de proves · commit 7e4988a0 · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (ajuts i documents de les despeses)
  280 passed
  $ pytest -q -m e2e (generar i enviar el paquet)
  1 passed
  ```
