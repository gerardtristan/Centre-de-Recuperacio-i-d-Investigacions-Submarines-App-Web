# ENC-172 (primera part) · «Com va»: fer-se soci

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 02:44 | 03bd4132 | 6.716 unitàries i unes 110 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** qui demana fer-se soci veu a l'inici en quin punt és: sol·licitud enviada, revisada, quota pagada i carnet. Quan toca pagar, hi té el botó. L'administració veu el mateix a la fitxa de la persona, sense el botó.

## Què s'ha fet
- `members.journey.join_journey` dona les etapes a partir de la sol·licitud, el soci i el càrrec. Cap estat ni taula nova.
- Surt a l'inici, després d'enviar la sol·licitud «per a mi» i a les fitxes de soci i de no soci.
- Els textos de les etapes s'editen a «Ajustos», com els altres textos. Els de les llicències ja hi són; el seu recorregut va a la PR següent.
- La migració `core/0142` crea els ajustos buits i es pot desfer.

## Decisions i perquè
- Un sol botó principal: el pagament que toca surt a «Esperem una cosa teva» i ja no es repeteix a «Què has de fer ara».
- Un rebuig no diu el motiu, perquè avui tampoc no es comunica i pot portar notes internes ([P-1289](../decisions/pendents.md)).
- Una alta rebutjada surt fins que la persona n'envia una altra o es fa sòcia ([P-1298](../decisions/pendents.md)).

## Problemes trobats
- La sol·licitud per a una altra persona no pot ensenyar el recorregut: diria si aquella persona ja hi era (CA-M01-02).
- Sense permís per veure les quotes, l'etapa del carnet hauria dit si la quota és pagada. Ara surt sempre pendent.

## Seguretat i privacitat
La quota només surt feta amb el pagament confirmat al servidor. A l'administració, l'alta demana el permís de veure sol·licituds, i l'etapa de la quota, el de veure quotes. Mai hi surten notes internes ni qui ho ha revisat.

## Com se sap que funciona
`apps/members/tests/test_com_va_enc172.py` i, al navegador, `apps/core/tests/e2e/test_com_va_enc172.py`.

## Captures
![L'inici amb la quota per pagar, 1280 px](captures/2026-12-29_0202_ENC-172a_inici-per-pagar-1280.png)
![L'inici amb la quota per pagar, 390 px](captures/2026-12-29_0202_ENC-172a_inici-per-pagar-390.png)
![Una alta rebutjada, 390 px](captures/2026-12-29_0202_ENC-172a_inici-rebutjada-390.png)
![La fitxa de l'administració, 1280 px](captures/2026-12-29_0202_ENC-172a_fitxa-1280.png)

*29/12/2026 02:02 (Europa/Madrid) · local, dades inventades · commit 03bd4132*
