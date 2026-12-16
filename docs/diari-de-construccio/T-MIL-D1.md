# T-MIL-D1 · Tres enllaços que faltaven a quotes i tresoreria

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 17/12/2026 | (vegeu la PR) | 4 noves | [A comprovar] |

**En tres línies:** a «Quotes i impagats» el nom del soci duu a la seva fitxa; a «Comptes i saldos» cada compte té un «Moviments» que obre els moviments d'aquell compte; i a «Conciliació» hi ha un «Importa un extracte». Cada enllaç només surt a qui ja pot obrir la pantalla de destí.

## Què s'ha fet
- `templates/members/fees.html`: el nom és un enllaç a la fitxa només amb el permís de la llista de socis (el mateix patró que la taula «sense adreça» d'aquella pantalla).
- `templates/treasury/accounts.html`: una columna d'accions amb «Moviments» cap a `moviments/?account=<id>`, el filtre que la pantalla ja tenia.
- `templates/treasury/reconciliation.html` i la vista: `can_import` (permís de la importació d'extracte) i l'enllaç «Importa un extracte» a la capçalera.

## Decisions i perquè
- Cap permís nou: el servidor de cada destí continua demanant el seu. «Moviments» no necessita porta pròpia perquè comptes i moviments demanen el mateix permís (T1).

## Problemes trobats
Cap. No s'han fet captures (entorn sense navegador en aquest carril).

## Com se sap que funciona
`apps/treasury/tests/test_enllacos_mil_d.py`: amb permís surt l'enllaç al destí correcte; sense, no surt.

## Evidències
- Proves de vista executades en local (vegeu l'informe de la PR). Sense captures.

## Termes nous
Cap.
