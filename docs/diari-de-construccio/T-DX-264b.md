# T-DX-264b · Aprovar una alta respecta la baixa del butlletí posterior a la sol·licitud

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 17/12/2026 08:20 | 06b566cf, 38bb1434 | 2 unitàries noves | [A comprovar] |

**En tres línies:** des de la T-DX-264, aprovar una alta amb el butlletí acceptat demana la doble confirmació. Si la persona s'havia donat de baixa del butlletí després d'enviar la sol·licitud, l'aprovació li tornava a enviar el correu de confirmació i la deixava pendent. Ara la baixa guanya: ni subscripció ni correu (ordre del propietari del 17/12/2026, punt 3).

## Què s'ha fet
- `apps/website/clients.py`: `objected_since(person, since)` diu si algun correu de la persona (el de contacte i els d'entrada dels comptes personals) té un «no» posterior a `since`. El «no» és `ClientObjection`, l'empremta que deixa qualsevol baixa del butlletí (enllaç, programa de correu o perfil) i la casella «No vull rebre informació d'activitats».
- `clients.object_to`: un «no» repetit actualitza la data, perquè una baixa d'abans de la sol·licitud no tapi una altra de posterior.
- `apps/website/newsletter.py`: `request_from_join` rep la persona i quan va acceptar el butlletí, i no fa res si hi ha un «no» posterior. L'únic que el crida és `admissions.approve_join` (web i presencial).

## Decisions i perquè
- El límit és la data de l'acceptació a la sol·licitud (`JoinAcceptance.created_at`): una baixa anterior continua demanant la doble confirmació, com ja feia la T-DX-264, perquè la casella de l'alta és un «sí» més nou.
- Es fa servir l'empremta del «no» perquè la baixa ja no guarda el correu (`forget`): és l'única traça d'una baixa lligada al correu, i és el que ja fa servir l'excepció de client perquè un pagament no torni a donar d'alta qui ha dit que no. Compta qualsevol «no», també la casella de no rebre informació del 02 i del 06: és la [P-1004](../decisions/pendents.md) (opció per defecte A, la conservadora).

## Problemes trobats
- `ClientObjection` es creava una sola vegada (`get_or_create`) amb la data del primer «no». Sense actualitzar-la, una segona baixa posterior a la sol·licitud no es veia. Ho cobreix la segona prova.

## Com se sap que funciona
- Primer les proves, que fallaven (commit 06b566cf): la baixa després de sol·licitar l'alta, i una segona baixa quan ja n'hi havia una d'anterior. Ara passen.
- Les proves que ja hi havia de la T-DX-264 (sense baixa, baixa anterior, enllaç pendent, ja confirmat, presencial, menors) continuen en verd: el comportament sense baixa posterior no canvia.

## Evidències
- Sense pantalles tocades: no hi ha captures.
- Sortida de proves · commit 38bb1434 · executada el 17/12/2026 en local (PostgreSQL 16), `apps/website` i les proves d'alta, aprovació, butlletí i privacitat d'`apps/members`:
  ```
  961 passed
  ```

## Què queda
- L'aprovació encara dona el consentiment del butlletí de la 00 amb l'acceptació de la sol·licitud (`_grant_applicant_acceptances`), encara que la persona l'hagi retirat després. No s'ha tocat: la Q-044 de la 072 (congelada) diu que l'aprovació dona les acceptacions del sol·licitant. És la [P-1003](../decisions/pendents.md), que decideix el propietari.
- Què passa si la persona es torna a subscriure després de la baixa i abans de l'aprovació: avui la baixa posterior a la sol·licitud guanya igualment i l'aprovació no fa res; la subscripció que ella mateixa ha demanat segueix el seu curs a la web. És la [P-1005](../decisions/pendents.md) (opció per defecte A).
