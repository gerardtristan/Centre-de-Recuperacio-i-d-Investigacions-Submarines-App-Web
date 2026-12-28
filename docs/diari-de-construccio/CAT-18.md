# CAT-18 · Catàleg al dia fins a la PR #1216

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 19:27 | d8efb716 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1203 a #1216, tota l'onada 3 de la decisió 134, fins a `9a83c980`. El catàleg passa de 388 a 393 funcions.

## Què s'ha fet
- **Cinc fitxes noves:** la fitxa d'un no soci (A-93), editar-ne les dades (A-94), convidar-lo a crear el compte (A-95), els documents d'una llicència (C-100) i la còpia del DNI (C-101, apagada).
- **No socis:** el llistat (A-86), que ara també veu la secretaria, i «Fes-lo soci» a l'alta presencial (A-43).
- **Cobraments:** «Enllaços de convidat» es diu «Pagaments de persones sense compte» (A-33), i la pàgina del convidat hi afegeix com crear el compte (A-34).
- **Web:** els subscriptors del butlletí, amb els pendents de confirmar i el CSV de les files filtrades (E-47).
- **Ajustos:** cinc valors nous, 211 en total, i dos interruptors: la invitació automàtica (encesa) i la còpia del DNI de les homologacions (apagada).
- **Mancances:** una de nova, la MAN-88 (la caducitat declarada sense màxim, P-1285), i la MAN-53, precisada. Cap de tancada i cap pregunta nova.
- **Encàrrecs:** les tasques ja els havien posat al dia.

## Problemes trobats
- Els cossos de la #1211 i la #1214 diuen que el menú no marca «No socis» des de la fitxa. Amb la #1216 ja ho fa.
- El cos de la #1207 diu que el permís i els ajustos dels documents no fan res. Era cert en aquella PR; amb la #1208, la #1210 i la #1212 ja funcionen.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; cap connexió nova d'un sol costat; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Què queda
- Quan la branca porti `master`, es posa el commit de fusió a les capçaleres i a la línia «Revisat fins a» de l'historial.

## Evidències
- Document: `docs/funcionalitats/ · 28/12/2026`

## Termes nous
- Cap.
