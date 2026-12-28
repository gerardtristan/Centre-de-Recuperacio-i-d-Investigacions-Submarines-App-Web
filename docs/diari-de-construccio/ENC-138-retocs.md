# ENC-138 i ENC-134 · La fitxa de no soci, com al dibuix, i el menú

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 20:25 | a928c445 | 3.693 unitàries i 84 de navegació, i 70 de navegador (les dels fitxers tocats); les comprovacions noves han fallat primer | [A comprovar] |

**En tres línies:** la fitxa de qui no és soci avisa que no té compte i ensenya a dalt el que té per pagar. Les pantalles dels documents marquen la seva entrada de menú. «Pagaments de persones sense compte» ja no ocupa tres línies.

## Què s'ha fet
- Avís «Encara no té compte.» amb el botó de la invitació al costat (abans, un botó petit a la capçalera).
- Targeta amb el total per pagar i cada concepte, a dalt de la columna de la dreta.
- «Documents de la llicència» i «Còpia del DNI», a les entrades de menú de l'administració i de l'àrea del soci; al mòbil surten amb la fletxa de tornada.
- Al menú lateral, les entrades d'un grup van a 14 px: el text continua alineat amb el nom del grup i hi ha un 12 % de marge.

## Decisions i perquè
- El botó de l'avís no és groc com al dibuix: la capçalera ja té el principal, «Fes-lo soci» (D19).
- El text del botó és el que ja hi havia i no el del dibuix, «Convida'l a crear el compte», que dona per fet el gènere.
- «Envia un enllaç de pagament» no hi és: demanaria dades i permisos que la vista no passa.

- Al CI, amb la lletra de Linux, treure només marge no n'hi havia prou: tornava a fer tres línies. La prova ara mira que no desbordi, no quantes línies fa.

## Seguretat i privacitat
Cap vista, permís ni dada nous. La targeta del pendent surt de la secció «Pagaments», que ja demana B6, i l'avís, de la mateixa condició que tenia el botó (M2 i P24, i que se li pugui enviar).

## Què queda
Cap mòbil de debò.

## Captures
![La fitxa sense compte, 1280 px](captures/2026-12-28_2030_ENC-138-retocs_fitxa-1280.png)
![El que té per pagar, 390 px](captures/2026-12-28_2030_ENC-138-retocs_pendent-390.png)
![El menú, amb el nom en dues línies](captures/2026-12-28_2030_ENC-138-retocs_menu-1280.png)

*28/12/2026 20:30 (Europa/Madrid) · local, dades inventades · commit a928c445*
