# CAT-17 · Catàleg al dia fins a la PR #1201

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 10:58 | d1838e0a, 2242b276 i 947087f0 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1160 a #1201, tota l'onada 2 de la decisió 134, fins a `232d8543`. El catàleg passa de 383 a 388 funcions.

## Què s'ha fet
- **Cinc fitxes noves:** el calendari del club (A-91), «Afegeix-ne un de nou» als desplegables (A-92), la fitxa d'un pagament (B-61), les sessions que es repeteixen (C-99) i el «Mode consulta» (F-37).
- **Llistats:** la cerca, els filtres de dates i l'ordre, a les fitxes de cada llistat de les àrees A, B, C i E.
- **Socis:** l'historial d'altes (A-44), els apartats plegats de la fitxa (A-49) i «No socis» (A-86), que torna a dir-se així per la decisió 136.
- **Diners:** «Devolucions» en una sola taula (B-33), els tres passos de la conciliació (B-47) i el mandat des de la fitxa del soci (B-21).
- **Web, mòbil i dashboard:** escriure sobre la vista prèvia (E-09), la barra que recorda on eres (F-31) i les xifres que obren el seu llistat (F-01).
- **Ajustos:** un apartat nou, el calendari del club, i un valor nou, `members.detail_rows`: ara són 19 apartats i 206 valors.
- **Mancances:** la MAN-87, resolta. Cap de nova i cap pregunta nova.
- **Encàrrecs:** l'ENC-157, al dia; la resta ja l'havien posat les tasques.

## Problemes trobats
- La #1159 i la #1185, del mateix dia, diuen el contrari sobre el nom de qui no és soci. Val la segona; l'historial ho explica.
- El cos de la #1195 diu que «cada xifra» del dashboard obre el seu llistat ja filtrat. N'hi ha que obren la pantalla sense filtrar, i si el compte hi trobaria un altre nombre no hi ha enllaç.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; cap connexió nova d'un sol costat; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Evidències
- Document: `docs/funcionalitats/ · 28/12/2026`

## Termes nous
- Cap.
