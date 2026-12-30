# ENC-156 (servidor) · Les pestanyes fixades

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 11:37 | 3432b7795 | 57 unitàries en local: les noves i les de comptes, menú i dades personals | [A comprovar] |

**En tres línies:** cada compte es desa les pestanyes que fixa, i les troba a qualsevol ordinador. Es desa l'adreça i l'ordre; el títol, que pot portar un nom, no.

## Què s'ha fet
- El model (`accounts/0018`) i dues accions: fixar o deixar anar, i ordenar.
- La còpia de dades d'una persona porta les seves pestanyes fixades, i anonimitzar-la les esborra.

## Decisions i perquè
- **Trenta com a màxim, al codi.** És el mateix límit tècnic de la petició de títols, no cap regla del club.
- **Una que ara no es pot obrir no surt, però conserva el lloc.** Si el compte recupera el permís, torna on era.

## Com se sap que funciona
Dues peticions alhora no passen del màxim. Cap compte no veu les d'un altre. La migració va enrere i torna.

## Què queda
Els botons de fixar, tancar-les totes i tornar a obrir l'última (peça de disseny).
