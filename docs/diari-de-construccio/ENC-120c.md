# ENC-120 (c) · Retocs del servei comú de llistats

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 18:30 | 01ac5c4b | 1.350 unitàries i 25 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** als llistats de socis i de pagaments, «garcia núria» troba la Núria García, i la referència d'una transferència es troba encara que s'escrigui sense guions. El que s'escriu mentre la llista es carrega ja no es perd. Si les dates estan girades, «Exporta» torna al llistat amb l'error en lloc de baixar tots els socis.

## Què s'ha fet
- **La cerca va paraula per paraula**, en qualsevol ordre i amb comes o espais de més ([especificació](../plans/millores-2026-12/lot-a.md#enc-120), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)). Cada paraula ha de sortir en algun dels camps que el compte pot veure; no n'hi ha cap de nou.
- **La protecció del text buscat és en un sol lloc:** `Listing.render` diu al navegador que no desi la pàgina, i la barra diu el mateix a l'HTMX. Els llistats nous la tenen sense fer res.
- **Exportar socis amb un filtre no vàlid** no baixa cap fitxer: surt el llistat amb l'error, i res al registre.
- **Amb el teclat**, en arribar a l'última pàgina el focus passa a «Anterior».

## Decisions i perquè
- **Buscar sense dir a quins camps és un error de programa.** Abans hauria tornat totes les files.
- **El nom del pagador es busca juntament amb el concepte:** «coll quota» troba la quota d'en Coll. Sense el permís de veure els socis, o si la persona és anonimitzada, el nom no hi compta.

## Problemes trobats
- **La primera prova del desempat passava també sense el desempat.** Ara canvia una fila entre pàgina i pàgina, i sense el desempat falla.
- **Sense JavaScript, tornar enrere després d'una cerca demana recarregar la pàgina:** el navegador no en desa cap còpia, expressament.
- **Una data a mig escriure** quan arriba la resposta encara es perd: el navegador no diu què s'hi ha escrit fins que és sencera.

## Retocs posteriors (27/12/2026, a la PR #1174)
- **La prova del teclat fallava de tant en tant al CI, i tenia raó.** En passar de pàgina, el botó nou rebia el focus uns mil·lisegons abans de respondre; amb un Retorn molt ràpid, es recarregava tota la pàgina i el focus es perdia. Ara el rep quan ja respon. La prova allarga aquella espera, i així l'error surt sempre.
- **«Filtra» ja no és un botó groc.** La norma en vol un de sol per pantalla, el de l'acció principal, i als llistats amb una acció pròpia n'hi havia dos.

## Com se sap que funciona
- `apps/core/tests/test_listing_enc120.py`: el que el servei garanteix a tots els llistats (cap còpia, cap fila repetida ni perduda entre pàgines, cap cerca sense camps).
- Al navegador, tres proves noves a `test_llistats_enc120.py`: escriure mentre es carrega, passar pàgina amb el teclat i exportar amb les dates girades.

## Evidències
- Exportar amb les dates girades, [1280 px](captures/2026-12-27_1830_ENC-120c_exporta-error-1280.png) i [390 px](captures/2026-12-27_1830_ENC-120c_exporta-error-390.png).
  *27/12/2026 18:30 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 01ac5c4b*
- Sortida de proves · commit 01ac5c4b · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  164 passed in 24.90s                           (llistats)
  205 passed in 178.77s (0:02:58)                (regles de textos, fitxa d'un pagament i conciliació)
  981 passed in 69.76s (0:01:09)                 (previsualitzacions i permisos)
  7 passed · 2 passed · 17 passed                (navegador)
  ```
