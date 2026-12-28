# ENC-140 (b) · Pagaments de persones sense compte

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 19:08 | 09d0cddd | 9.607 unitàries i 29 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** «Enllaços de convidat» ara es diu «Pagaments de persones sense compte» i és al grup «Cobraments» del menú. Qui paga amb un enllaç, un cop pagat, veu una invitació per crear el compte. La fitxa de qui no és soci diu quan se li va enviar l'última invitació i la torna a enviar.

## Què s'ha fet
- **El nom nou,** també al catàleg de permisos, al registre d'activitat i a «Reenvia un enllaç de pagament». Les adreces i els permisos són els mateixos.
- **A la llista,** el nom porta a la fitxa. Enviar l'enllaç de pagament continua sent un botó petit.
- **Després de pagar,** la pàgina ofereix «Crea el compte».
- **A la fitxa de no soci,** la data de l'última invitació, si encara serveix, i un botó per tornar-la a enviar o el motiu pel qual no es pot.
- **«Sense compte»** surt d'una sola consulta, la mateixa per al llistat de no socis i per a la pantalla de pagaments.

Detall: [lot C](../plans/millores-2026-12/lot-c.md#enc-140), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md).

## Decisions i perquè
- **La invitació diu el mateix a tothom.** Si només sortís a qui no té compte, qui té l'enllaç sabria si aquell correu ja n'és d'un. Per això el text comença amb una pregunta.
- **Només quan el servidor té el càrrec pagat.** Tornar de la pàgina del proveïdor no és cap prova.
- **No surt** als menors de 14 anys, que no poden tenir compte, a qui no té correu a la fitxa ni a qui ja ha entrat amb un compte.
- **El motiu pel qual no es pot enviar, només a qui l'enviaria.** «Té menys de 14 anys» diria al tresorer més que «Menor d'edat», que és el que li toca veure.
- **Els 7 dies de l'enllaç es queden al codi.** L'encàrrec els donava per un ajust; són un termini de seguretat (V-02), i el text del pla ho diu ara així.

## Problemes trobats
- **Dues fitxes amb el mateix correu.** El motiu deia només que calia un altre correu, i la secretaria no sabia què fer. Ara diu que el canviï en una de les dues, sense dir de qui és l'altra. El text és el mateix si el correu és d'un compte.
- **Aquest correu no es pot treure, només canviar:** «Edita les dades» no deixa buidar un correu que ja hi és (ENC-138 c). El text de l'encàrrec deia «treure'l» i s'ha corregit.

## Com se sap que funciona
- `apps/payments/tests/test_convida_compte_enc140.py`: la invitació només amb el pagament confirmat, el mateix text amb compte i sense, i l'enllaç, que no obre cap altre càrrec (criteri 5).
- `apps/accounts/tests/test_compte_a_la_fitxa_enc140.py`: la data, el botó i els motius de la fitxa (criteri 2).
- `apps/members/tests/test_non_members_r18_12.py`: el llistat i la pantalla de pagaments diuen les mateixes persones (criteri 6). El criteri 4 ja és provat a la [part (a)](ENC-140a.md).
- Al navegador: enviar l'enllaç, pagar, anar a «Crea el compte» i tornar; i reenviar la invitació des de la fitxa.

## Evidències
- La pantalla nova: ![1280](captures/2026-12-28_1911_ENC-140b_llista-1280.png) ![390](captures/2026-12-28_1911_ENC-140b_llista-390.png)
- Després de pagar: ![1280](captures/2026-12-28_1911_ENC-140b_pagat-1280.png) ![390](captures/2026-12-28_1911_ENC-140b_pagat-390.png)
- La fitxa, amb la invitació acabada d'enviar: ![1280](captures/2026-12-28_1911_ENC-140b_fitxa-1280.png) ![390](captures/2026-12-28_1911_ENC-140b_fitxa-390.png)
  *28/12/2026 19:11 (commit 09d0cddd) · Europa/Madrid · local, dades inventades de les proves al navegador*
- Sortida de proves · commit 09d0cddd · executada el 28/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest (comptes i nucli; socis; pagaments, llicències i material; previsualitzacions i convidats)
  6148 passed, 1592 passed, 1659 passed i 208 passed
  $ pytest -m e2e (enllaç, pagament, fitxa, menú, reenviament i no socis)
  17 passed
  $ pytest -m e2e (accessibilitat, «Fes-lo soci» i pagament a revisar)
  12 passed
  Després de portar-hi els retocs de l'ENC-138 i de canviar el text del correu repetit:
  $ pytest (els fitxers de la tasca, els de l'ENC-138 i les previsualitzacions)
  328 passed
  $ pytest -m e2e (fitxa, «Fes-lo soci», enllaç i documents d'una llicència)
  9 passed
  ```

## Termes nous
- Cap.
