# DEMO-ANY-3 · Un any de dades de demostració: el catàleg, els centres i els dotze cursos

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:35 | 79a953cf | 16 unitàries noves | [A comprovar] |

**En tres línies:** el conjunt «any» ja té el catàleg de cursos, els llocs, els centres amb les tarifes i els dotze cursos sencers: inscripcions, pagaments, assistència, avaluacions, certificats i tancament. Tot passa pels serveis de l'app, cada fet el seu dia i amb la persona que el faria. També hi ha la manera comuna de pagar qualsevol càrrec, que fan servir els altres mòduls.

## Què s'ha fet
- **El catàleg** (tipus, subtipus, projectes, llocs i fitxes de cursos) i **els sis centres** amb la tarifa de cada temporada, llegits de les taules 3.2, 3.3, 3.4 i 3.6 del document.
- **Els dotze cursos** de l'apartat 9: s'obren, es publiquen, cada alumne s'inscriu i paga, l'instructor passa llista i avalua a cada sessió, i al final hi ha el resultat, el certificat, el tràmit a la federació i el tancament econòmic.
- **`pay`**, a `apps/payments/demo_year.py`: cobra un càrrec amb targeta, Bizum, transferència o efectiu pel mateix camí que l'app (sessió i avís signat del proveïdor fals, o registre del tresorer).

## Decisions i perquè
- **Cada alumne s'inscriu des del seu compte.** Qui no en té, l'inscriu l'administració i paga amb un enllaç de convidat, com passarà de debò.
- **El que és després d'avui no es carrega.** El C09 i el C12 queden a mitges, i si es carrega un altre dia, avancen sols fins aquell dia.
- **Els requisits, en mode «avís».** Els cursos de gener es publiquen abans que l'instructor tingui la llicència de l'any nou; en mode «bloqueig» no es podrien obrir.

## Problemes trobats
- **La llicència inclosa del B1E la crea l'app en emetre el certificat**, i només als aptes; el document la posava a mig curs i a tothom. Mana l'app. Les diferències són al cos de la PR.

## Com se sap que funciona
- Una sola càrrega amb data fixa (22/12/2026) i vuit proves a sobre: 12 cursos, 53 alumnes, les faltes i les avaluacions de l'apartat 9.1, i els cobraments mes a mes iguals que la columna «Cursos» de l'apartat 16.2.
- Una altra prova comprova que el registre d'activitat porta la data de cada fet, i no la de la càrrega.

## Evidències
- Sortida de proves · commit 79a953cf · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/payments/tests/test_demo_year.py apps/activities/tests/test_demo_year.py
  16 passed
  ```

## Termes nous
- Cap.
