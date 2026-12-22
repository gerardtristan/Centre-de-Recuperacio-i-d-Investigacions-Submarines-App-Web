# ENC-025 (a) · Un convidat menor de 14 anys l'inscriu el taulell

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 19:43 | d3dfe842 | 16 unitàries noves + 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** qui té menys de 14 anys i no és soci ja no s'inscriu a una activitat des del web: el missatge diu que es posi en contacte amb el club. L'inscriu el taulell, amb el nom, el correu i el telèfon del representant i la seva autorització. Tots els correus van al representant.

## Què s'ha fet
- `apps/activities/guardians.py` i el model `EnrolmentGuardian` (`activities/0039`): el representant i l'autorització de cada inscripció, amb qui l'ha registrat i quan.
- Al web: cap persona ni inscripció nova, i un missatge que no diu per què.
- Al taulell: si la data és de menys de 14 anys, el formulari demana el representant. També quan es tria una persona que ja existeix.
- El destinatari: la regla comuna de `members/recipients.py` ara també coneix el representant d'un convidat. No n'hi ha cap de segona.
- `docs/planning.md`: RN-M02-35, una sola edició, amb la [decisió 128](../decisions/128-respostes-del-propietari-del-22-12-2026.md).

## Decisions i perquè
- **El mínim de dades:** del menor no es desa ni correu ni telèfon. No es demana cap document ni cap dada de salut.
- **A l'exportació del menor surt la data de l'autorització, no les dades del representant.** Són d'una altra persona, com ja passa amb el representant d'una alta (CA-M01-18). En esborrar el menor, s'esborren; que hi va haver autorització, i quan, es queda.
- **Els correus van al representant més recent del menor**, no al de cada inscripció. És una drecera escrita al codi: dues inscripcions vives amb representants diferents són un cas rar.
- **De 14 anys en amunt, i els socis menors, tot igual:** la decisió només parla dels convidats de menys de 14 anys.

## Problemes trobats
- Demanar un enllaç nou per a un menor sense cap adreça hauria fallat: ara se salta (`core/guest_links.py`).

## Com se sap que funciona
- `test_convidats_menors_enc025.py`: el web no crea res; el taulell no inscriu si falta qualsevol dada; cap correu no va al menor; l'enllaç nou es demana amb l'adreça del representant; exportació, esborrat i registre.
- `test_guests.py`: la prova que acceptava qualsevol data ara comprova els 14 anys, perquè la regla ha canviat.
- e2e a `test_activitats_inscripcio.py`: el web, i el taulell amb el representant.

## Evidències
- Al web: ![1280](captures/2026-12-22_1943_ENC-025_menor-web-1280.png) ![390](captures/2026-12-22_1943_ENC-025_menor-web-390.png)
- Al taulell: ![1280](captures/2026-12-22_1943_ENC-025_menor-taulell-1280.png) ![390](captures/2026-12-22_1943_ENC-025_menor-taulell-390.png)
  *22/12/2026 (Europa/Madrid) · local, dades inventades · commit d3dfe842*

## Termes nous
- Cap.
