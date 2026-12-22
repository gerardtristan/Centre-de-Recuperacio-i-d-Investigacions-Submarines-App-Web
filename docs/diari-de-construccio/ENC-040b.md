# ENC-040 (b) · El butlletí segueix el correu d'entrada

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 23:01 | 729a0ddf | 11 unitàries noves | [A comprovar] |

**En tres línies:** la subscripció al butlletí es guarda per adreça. Si un soci canviava el correu del compte, la subscripció es quedava a l'adreça antiga: el perfil deia que havia retirat el consentiment i el butlletí hi hauria continuat arribant. Ara la subscripció hi va també. El butlletí continua apagat.

## Què s'ha fet
- `newsletter.follow_login`, que crida la confirmació del canvi de correu (`accounts.email_links`), dins de la mateixa operació.
- El registre d'activitat en deixa una entrada, sense cap adreça.

## Decisions i perquè
- **Es mou la mateixa fila**, no se'n crea una de nova: així l'enllaç de baixa dels butlletins ja enviats continua valent, i es conserven la data i la preferència.
- **Només amb el consentiment de la persona.** Una bústia compartida la pot haver subscrit un altre amb el formulari públic. En aquest cas la subscripció es queda on és: moure-la subscriuria algú que no ho ha demanat.
- **Val la voluntat més recent** ([decisió 122](../decisions/122-retirada-del-butlleti-posterior-a-la-sollicitud.md), punt 2): si l'adreça nova va dir que no després del consentiment, la subscripció s'acaba. Un «no» d'abans no compta.
- **Sense migració:** un tipus d'esdeveniment nou en demanava una; l'entrada del registre ja diu qui i quan.

## Problemes trobats
- Un subscriptor que més tard marca «No vull rebre informació d'activitats» continua subscrit. Cap regla no ho aclareix: és la [P-1076](../decisions/pendents.md), i no s'ha tocat.

## Com se sap que funciona
- Primer les proves: 8 en vermell. Les altres tres comproven el que no s'ha de moure, i ja passaven.
- Després del canvi de correu, aturen el butlletí el perfil, l'àrea del soci i l'enllaç d'un correu antic.

## Evidències
- Sense pantalla nova ni canviada.
- Sortida de proves · commit 729a0ddf · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (butlletí, àrea del soci, enllaços per correu i registre)
  237 passed
  ```

## Termes nous
- Cap.
