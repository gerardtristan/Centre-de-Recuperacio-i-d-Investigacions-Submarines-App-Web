# ENC-172 (tercera part) · «Com va»: un curs i una activitat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 06:45 | 94382e3c | 7.256 unitàries i 64 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** qui té plaça en un curs veu a l'inici quantes classes s'han fet, quan és la pròxima i què falta fins a la titulació. En una activitat, si l'ha pagada, si té el material i quin dia és. L'administració ho veu a la fitxa de la persona, sense el botó de pagar.

## Què s'ha fet
- `activities.journey.activity_journeys` dona les etapes a partir de la inscripció, el càrrec, les sessions, el resultat i la tramitació. Cap estat ni camp nou.
- El mòdul de material diu si ja és tot lliurat, sense que el d'activitats l'hagi d'importar.
- Els textos de les onze etapes s'editen a «Ajustos». La migració `core/0145` crea els ajustos buits i es pot desfer.

## Decisions i perquè
- Una classe compta quan ja ha passat, encara que la persona hi faltés ([P-1307](../decisions/pendents.md)).
- Amb un «no apte» o una titulació rebutjada, el recorregut deixa de sortir: la peça només sap dir «Rebutjada» ([P-1308](../decisions/pendents.md)).
- El material és fet quan és tot lliurat, no quan només és assignat ([P-1309](../decisions/pendents.md)).
- Una activitat deixa de sortir l'endemà de l'últim dia, si no queda res per pagar. Un curs que espera el club continua sortint ([P-1334](../decisions/pendents.md)).
- El recorregut que espera un pagament va primer i diu fins quan es pot pagar.
- «Homologació» només surt si el curs dona una titulació oficial.

## Problemes trobats
- Una etapa sola del resultat deia com havien anat les altres. Si falta el permís d'una, no en surt cap.
- Cada inscripció afegia vuit consultes a la fitxa. Ara es llegeixen totes de cop i el nombre no creix.
- Amb una devolució total, l'etapa «Pagament» tornava a dir «Ara». Ara no surt.

## Seguretat i privacitat
El pagament només surt fet amb el càrrec pagat al servidor. A l'administració, cada etapa demana el permís del lloc on ja surt la dada. Mai hi surten notes, motius ni si la persona va faltar.

## Com se sap que funciona
`apps/activities/tests/test_com_va_enc172.py` i, al navegador, `apps/core/tests/e2e/test_com_va_enc172.py`.

## Captures
![L'inici amb un curs i una activitat per pagar, 1280 px](captures/2026-12-29_0740_ENC-172c_inici-1280.png)
![L'inici amb un curs i una activitat per pagar, 390 px](captures/2026-12-29_0740_ENC-172c_inici-390.png)
![La fitxa de l'administració, 1280 px](captures/2026-12-29_0740_ENC-172c_fitxa-1280.png)
![La fitxa de l'administració, 390 px](captures/2026-12-29_0740_ENC-172c_fitxa-390.png)

*29/12/2026 07:40 (Europa/Madrid) · local, dades inventades · commit 8110c139*
