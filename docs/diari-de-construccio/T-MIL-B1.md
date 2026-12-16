# T-MIL-B1 · Revisar pagaments sense haver de buscar

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 22:30 | [A comprovar] | 3 de vista noves i 3 d'e2e ajustades | [A comprovar] |

**En tres línies:** la safata «Per revisar» de l'inici ja no avisa de res que és a zero: si no hi ha res, diu «Res per revisar ara.». A «Tots els intents de pagament», cada fila «A revisar» té el botó «Revisa», igual que la taula de dalt. Només canvia com es mostra: el permís es continua comprovant al servidor.

## Què s'ha fet
- `templates/payments/_safata.html`: un comptador a 0 no es mostra (ni el seu enllaç); si tots són a 0, una sola frase sense enllaços. Sense permís, no hi ha safata (com abans).
- `templates/payments/payments.html`: columna «Acció» a «Tots els intents», amb «Revisa» només a les files «a revisar» i només amb B6 amb edició.
- Proves: tres casos de la safata (alguns >0, tots a 0, sense permís), el botó amb i sense permís, i tres e2e ajustades (ara hi ha dos «Revisa» a la pantalla).

## Decisions i perquè
- Comptadors a 0 amagats: era una petició del propietari («avisa d'una cosa que no fa falta»). Decisió 117 i P-983 = A es mantenen: la safata continua només per a qui té el permís.
- El botó reutilitza la ruta i el permís de la taula de dalt: cap permís nou.
- No s'ha fet el botó per registrar un pagament a mà (és un moviment de diners): queda com a pregunta.

## Problemes trobats
Les dues e2e que cliquen «Revisa» ja no eren úniques; s'hi ha posat `.first`.

## Com se sap que funciona
Proves de vista a `apps/payments/tests/test_safata.py` i `test_review_close.py`. Captures: [A comprovar] (no s'han fet en aquesta sessió).

## Evidències
- Sense captures (no s'han pogut fer en aquesta sessió).

## Termes nous
Cap.
