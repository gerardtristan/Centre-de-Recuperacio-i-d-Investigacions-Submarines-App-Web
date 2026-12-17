# MILLORES-E · Cap menú a les pantalles d'alta i de recuperació

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 17/12/2026 00:19 | 28af942a | 24 noves | [A comprovar] |

**En tres línies:** les pantalles per entrar amb un enllaç del correu, recuperar la contrasenya, acceptar una invitació, confirmar el correu i crear el compte ja no mostren la barra lateral ni el menú, encara que en aquest navegador hi hagi una sessió oberta d'una altra àrea. És la continuació de la MILLORES-A1. La sessió oberta no es toca.

## Què s'ha fet
- `ENTRY_CHROME` (usuari anònim i cap menú d'administració al context) viu ara a `apps/accounts/sessions.py` i les vistes d'aquestes pantalles el passen al context.
- Pantalles: entrada per correu (sol·licitud i confirmació), contrasenya oblidada (sol·licitud i contrasenya nova), invitació, confirmar el correu, tornar a demanar l'enllaç de confirmació i crear el compte.

## Decisions i perquè
- Només l'aspecte: cap permís, cap sessió tancada i cap flux de TOTP canvia. Qui ja ha entrat a l'àrea de socis continua redirigit (T-DX-225).
- Les pàgines de Google ja redirigeixen qui té sessió, i «Com instal·lar la plataforma a l'iPhone» té sentit amb sessió: no s'hi ha tocat.
- Sense captures: la màquina anava justa i no s'ha pogut fer l'e2e.

## Com se sap que funciona
24 proves noves (8 pantalles, sense sessió, amb sessió d'administració i amb sessió de soci): les 7 que es poden pintar amb sessió d'administració fallaven abans i passen ara.

## Termes nous
- Cap.
