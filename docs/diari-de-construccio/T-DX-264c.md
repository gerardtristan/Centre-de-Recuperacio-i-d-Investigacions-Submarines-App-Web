# T-DX-264c · Aprovar una alta no dona el consentiment del butlletí a qui hi ha dit «no» després

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 18/12/2026 20:52 | 1718e9c2, 4a966f56 | 5 unitàries noves | [A comprovar] |

**En tres línies:** la T-DX-264b ja evitava que aprovar una alta tornés a subscriure al butlletí qui se n'havia donat de baixa després de sol·licitar-la, però l'aprovació encara li donava el consentiment del butlletí de la 00. Amb la [decisió 122](../decisions/122-retirada-del-butlleti-posterior-a-la-sollicitud.md) (P-1003, P-1004 i P-1005, A; respostes del propietari del 18/12/2026), el «no» posterior guanya també per al consentiment.

## Què s'ha fet
- `apps/members/admissions.py`: `_grant_applicant_acceptances` no passa a `core.Consent` l'acceptació del butlletí si `website.clients.objected_since` diu que algun correu de la persona hi ha dit «no» després d'acceptar-lo a la sol·licitud. Les altres acceptacions (privacitat, condicions de soci, imatges) passen com sempre.
- El registre de l'aprovació (`members.join_request.approved`) porta `newsletter_withheld`: si s'ha deixat el consentiment del butlletí per un «no» posterior. `consents_granted` compta només els que s'han donat.
- La crida va després d'actualitzar el contacte (Q-042), perquè el «no» es busqui als mateixos correus que la subscripció de la T-DX-264b.

## Decisions i perquè
- Compta qualsevol «no» posterior (P-1004 A): una baixa del butlletí (enllaç, baixa d'un clic o perfil) o la casella «No vull rebre informació d'activitats» del 02 i del 06. És la mateixa empremta (`ClientObjection`) que ja feia servir la T-DX-264b, a través del servei del 07: el 01 no llegeix cap model del 07.
- Un «no» anterior a la sol·licitud no compta: la casella de l'alta és un «sí» més nou.
- Una persona que es torna a subscriure entre el «no» i l'aprovació (P-1005 A): l'aprovació tampoc no li dona el consentiment. Mana la seva doble confirmació a la web.
- Sense interruptor ni migració: el canvi només fa que es donin menys consentiments, no encén res i no toca diners.

## Com se sap que funciona
- Primer les proves, que fallaven (commit 1718e9c2), a `apps/members/tests/test_consentiment_butlleti_p1003.py`: baixa del butlletí després de la sol·licitud; la casella del 02 i del 06 després de la sol·licitud; un «no» anterior, que no bloqueja; una nova subscripció confirmada entre el «no» i l'aprovació; i sense cap «no», el consentiment es dona. Ara passen.
- Les proves de la T-DX-264 i la T-DX-264b, de l'aprovació (072 i 079) i del formulari d'alta (T-M01-41) continuen en verd.

## Evidències
- Sense pantalles tocades: no hi ha captures.
- Sortida de proves · commit 4a966f56 · executada el 18/12/2026 en local (PostgreSQL 16), les proves d'alta, aprovació i butlletí d'`apps/members`:
  ```
  184 passed
  ```

## Què queda
- Res d'aquesta tasca. La regla és al pla (addenda de la 072 del M01, «Menors i alta (T-M01-14)»), amb la decisió 122.
