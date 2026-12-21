# ENC-004b · Els quatre avisos arriben a la safata

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 17:03 | d4eecaf0 | 8 unitàries noves | [A comprovar] |

**En tres línies:** amb la safata de l'ENC-004a feta, els quatre avisos que l'esperaven ja hi arriben: la renovació de la quota, el darrer recordatori de la campanya de mandats, els avisos de les activitats i, a l'administració, les revisions del material. El correu continua igual.

## Què s'ha fet
- T-M01-43c (`apps/members/fees.py`): amb el correu de renovació, «La teva quota es renova aviat», amb la data i l'enllaç a «Les meves quotes».
- T-M05a-13e (`apps/payments/campaigns.py`): amb el darrer recordatori, «Tria com vols pagar la quota», amb el dia del cobrament i l'enllaç a «Com pago la quota».
- T-M02-21 (`apps/activities/notifications.py`): cada correu a l'alumne porta el seu avís, amb el títol de l'activitat i l'enllaç a «Les meves activitats».
- T-M03-14 (`apps/equipment/reviews.py`, només el servei): «Hi ha material per revisar» a cada compte amb MT11.
- `notices.create_for_person` (el compte personal de la persona) i el títol tallat a la mida del camp.
- Detall: [encàrrec ENC-004](../funcionalitats/encarrecs.md#enc-004).

## Decisions i perquè
- **L'avís va amb el correu:** dins la mateixa transacció i amb la mateixa marca d'un sol cop; si el correu no surt, l'avís tampoc, i una tasca que torna a córrer no en duplica cap.
- **Activitats: només el títol.** L'avís no repeteix el motiu d'una cancel·lació, l'import ni el nom de qui envia un missatge: els detalls són al correu.
- **Material: un de sol mentre no es llegeix,** també per a qui no té correu de notificació: un avís cada dia faria una safata que ningú no llegeix.
- **Un convidat sense compte** només rep el correu, com fins ara.

## Problemes trobats
- La prova de la campanya necessita la signatura de mandats encesa: la fixture `ready` de les proves de la campanya.

## Com se sap que funciona
- Primer la prova que falla: `apps/core/tests/test_notices_producers_enc004b.py` fallava (cap avís).
- Les proves dels correus de `members` (renovació), `payments`, `activities` i `equipment`: 3.508 verdes, sense cap canvi.

## Evidències
- Sense pantalla nova: les pantalles són les de l'ENC-004a.
