# ENC-123 (c) · Les activitats i els pagaments, a la fitxa del soci

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 20:55 | d911ed64 | les dels fitxers tocats: unitàries, rutes i 7 de navegador | [A comprovar] |

**En tres línies:** la fitxa d'un soci diu també a quines activitats és inscrit i què ha pagat, amb les mateixes seccions plegades que les quotes. Cada secció surt només a qui ja podia veure aquelles dades al seu lloc.

## Què s'ha fet
- **«Activitats»:** cada inscripció viva, amb l'activitat, la data i l'estat ([especificació](../plans/millores-2026-12/lot-a.md#enc-123); [135](../decisions/135-respostes-del-propietari-del-27-12-2026.md), P-1275 B).
- **«Pagaments»:** cada intent de pagament, també els fallits, amb la data, el concepte, el mètode, l'estat i l'import. El concepte porta a la fitxa del pagament.

## Decisions i perquè
- **«Pagaments» no repeteix «Quotes».** «Quotes» diu què es deu i fins quan, amb les accions; «Pagaments» diu com i quan s'ha pagat, o s'ha provat de pagar, qualsevol càrrec: quotes, activitats o llicències. La línia plegada diu la data, el mètode i l'estat, no la quota.
- **Les activitats demanen dos permisos:** obrir la fitxa d'una activitat (AC7) i veure qui hi va inscrit (AC8). Qui a la llista de participants només veu les seves sessions, aquí només veu les inscripcions confirmades d'on fa classe.
- **Amb la configuració inicial, les dues seccions les veuen el tresorer i l'administrador.** La secretaria no, perquè avui tampoc no veu ni els participants ni els pagaments.
- **Les inscripcions cancel·lades i caducades no surten**, com a la llista de participants, i la secció ho diu. Queda preguntat: [P-1276](../decisions/pendents.md).
- **Cada mòdul llegeix les seves dades:** la fitxa les demana a un servei de les activitats i a un dels pagaments, que comproven el permís.

## Problemes trobats
Cap.

## Revisió independent (27/12/2026)
- **Un pagament tornat del tot deia «✓ Pagat».** En tornar tots els diners, el càrrec s'anul·la però l'intent continua com a pagat. Ara hi diu «Diners tornats», a la fitxa del soci, al llistat de pagaments i a la fitxa del pagament. Amb una devolució parcial continua dient «Pagat», i el detall és a la fitxa del pagament.
- Permisos i privacitat: cap troballa.

## Com se sap que funciona
- `test_fitxa_activitats_pagaments_enc123.py`: cada rol, amb i sense cada permís; «les seves sessions»; cap motiu ni nota a la pàgina; i les mateixes consultes amb 2 files que amb 40.
- Al navegador: obrir-les amb el teclat, carregar-ne més, anar a la fitxa del pagament i entrar com a secretaria, que no en veu cap.

## Evidències
- Les dues seccions, plegades a [1280 px](captures/2026-12-27_2055_ENC-123c_plegades-1280.png) i obertes a [390 px](captures/2026-12-27_2055_ENC-123c_obertes-390.png).
  *27/12/2026 20:55 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit d911ed64*
- Sortida de proves · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  122 passed                      (la fitxa, l'edició, la navegació i els informes d'activitats)
  7 passed                        (navegador: la fitxa)
  1101 passed                     (pagaments, activitats i pantalles que porten a la fitxa; abans de la revisió)
  1118 passed, 659 deselected     (rutes i permisos; abans de la revisió)
  ```

## Termes nous
- **Intent de pagament:** cada vegada que algú prova de pagar un càrrec. Un càrrec en pot tenir més d'un: un de fallit i, després, un de pagat.
