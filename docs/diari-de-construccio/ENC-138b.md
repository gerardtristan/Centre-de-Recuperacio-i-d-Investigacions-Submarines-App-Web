# ENC-138 (b) · La fitxa de qui no és soci

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 17:15 | 351cafd8 | 4.201 unitàries i 45 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** cada persona del llistat de no socis té ara una fitxa, com la dels socis: dades, compte, activitats, pagaments i consentiments. Cada compte hi veu només el que els seus permisos ja li deixaven veure. El responsable de cursos hi arriba des dels participants i només hi troba el contacte i les inscripcions a les seves activitats.

## Què s'ha fet
- **La fitxa** ([especificació](../plans/millores-2026-12/lot-c.md#enc-138), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)), amb les seccions plegables i el «Carrega'n més» de la del soci. No s'han copiat: les dues fitxes fan servir les mateixes peces.
- **«Pagaments» diu també què hi ha per pagar**, amb «Registra un pagament a mà» per a qui en té el permís.
- **El nom porta a la fitxa** a tots els llistats on ja hi portava el d'un soci, i també des dels participants d'una activitat i dels subscriptors del butlletí.
- **Qui ja és soci porta a la fitxa de soci**, i una alta pendent s'hi diu amb l'enllaç per revisar-la.

## Decisions i perquè
- **Una secció sense permís no surt, ni es diu que hi falti.** Tampoc no se'n diu el recompte.
- **Demanar la fitxa d'una altra persona respon igual que si no existís.** Així el responsable de cursos no pot esbrinar qui hi ha a la base de dades. L'intent queda al registre.
- **Una inscripció cancel·lada ja no obre la fitxa.** És el mateix límit que la llista de participants.
- **Una persona anonimitzada no té cap acció**, tampoc la de registrar-ne un pagament.

## Problemes trobats
- La primera versió mirava si la petició era de lectura abans de mirar el permís. Un compte sense permís rebia una resposta diferent segons com ho demanés. La prova de rutes i rols ho va trobar; ara el permís va primer.
- El menú encara no marca «No socis» quan s'és a la fitxa. És una línia del menú, que és feina de la sessió de disseny.

## Com se sap que funciona
- Cada rol obre la fitxa i se'n mira l'HTML: només hi ha les dades i les seccions que els seus permisos cobreixen.
- Amb la matriu buida, es proven totes les combinacions dels permisos de la fitxa, una a una.
- El responsable de cursos no obre la fitxa de qui és a l'activitat d'un altre ni la de qui ha cancel·lat.
- Una persona anonimitzada surt amb la referència, i cap dada antiga no hi és.
- El llistat fa les mateixes consultes amb una persona que amb sis, també ara que el nom és un enllaç.

## Evidències
- La fitxa, vista per la tresoreria, a [1280 px](captures/2026-12-28_1710_ENC-138b_tresoreria-1280.png) i [390 px](captures/2026-12-28_1710_ENC-138b_tresoreria-390.png), i pel responsable d'un curs, a [390 px](captures/2026-12-28_1710_ENC-138b_responsable-390.png).
  *28/12/2026 17:10 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 7ed7ceca*
- Proves · commit 351cafd8 · executades el 28/12/2026 en local (PostgreSQL 16), en tandes: 4.201 unitàries (mòdul de socis, previsualitzacions, participants, navegació, noms i subscriptors) i 45 de navegador. Unes quantes esperaven que el nom d'un no soci fos text sense enllaç, o fallaven per la base compartida de la tanda: corregides o repetides soles, passen. La suite sencera la passa el CI.
- Fragment de codi: `apps/members/non_members.py · commit 7ed7ceca · 28/12/2026`
  ```python
  if contact and (contact != SCOPE_ALL or not full):
      contact = own_enrolments(viewer, person).exists()
  if not full and not contact:
      return None
  ```

## Termes nous
Cap.
