# Lot G. Cobraments i tresoreria

**Què s'hi guanya:** es pot respondre «jo ja he pagat» en un minut, i l'administrador pot conciliar i fer la resta de feines de tresoreria.
**Peticions:** G1 a G3 · **Respostes:** 11 = B i 18 = A · **Depèn de:** el lot A per als cercadors. L'ENC-130 no depèn de res.

<a id="enc-130"></a>
## ENC-130 · L'administrador té, de sortida, tots els permisos editables · PILOT · M · `risc:alt` (permisos i diners)

- **Què cal fer:** afegir l'administrador a la configuració inicial dels permisos editables que li falten, i donar-los-hi allà on la plataforma ja està instal·lada. Comptats al catàleg (`permission_catalog.py`, PR #1132) són **18 accions, 10 apartats d'ajustos i 29 permisos d'un sol ajust** (`settings.edit.<clau>`). El document de recerca en deia 13: es va llegir de la taula del pla, i el catàleg en té més. *Corregit en fer l'encàrrec (26/12/2026): la primera versió no comptava els 29 permisos d'un sol ajust.*

| Permís | Què deixa fer |
|---|---|
| M9 · T4 · T8 | Importar l'extracte · conciliar i desfer-ho · excloure una línia |
| M14 · P9 · P21 | Registrar un cobrament a mà · marcar un impagat · revocar un carnet |
| P22 · P23 · P7a | Eximir o anul·lar una quota · editar els terminis · anul·lar el suplement d'un canvi de tipus |
| B4 · B5 · AC18 · LC7 | Retornats · devolucions · devolució d'una activitat · d'una llicència |
| AC24 · AC25 · AC32 | Veure i gestionar fotos de titulacions · fitxa resumida d'un participant |
| M11b · DX1 | Registrar en persona una petició RGPD · veure les pantalles en construcció (lot I) |
| AJ00, AJ01, AJ02, AJ03, AJ5b, AJ06, AJ07, AJ09, AJ09-M i AJ09-A | De «Cons.» a «Sí»: editar tots els ajustos de cada apartat. L'avís al tresorer dels canvis de diners es manté (RN-AJ-04) |
| AJ01-3, -4 i -8 · AJ5b-4 a -9 i -12 · AJ06-2 a -5 · AJ03-1 a -3 · AJ09-M2 · AJ02-1, -2, -3, -6 a -12 i -23 | Editar aquell ajust tot sol. Amb el «Sí» de l'apartat ja els edita tots (RN-RP-22): es donen perquè la regla i la prova del criteri 1 valen per a tot permís editable, i perquè es mantinguin si algú li torna l'apartat a «Cons.» |

- **Què queda igual:** B3 (el fitxer de remeses, amb els IBAN) és del tresorer; C5 i AJ12 (documents de justificació), del tresorer i la junta (decisions 044 i 051; resposta 18 = A). A9 (IBAN complet) no el té ningú. Avaluar, proposar reforç i posar l'apte continua sent de qui fa la sessió (AC10a, AC10b i AC12; RN-RP-04).
- **On:** `apps/core/permission_catalog.py` (`initial`) i una migració amb el patró de `core/0114` i `core/0099`: crea la cel·la si no hi és, passa de «Cons.» a «Sí» només les dels apartats d'ajustos, desa una `PermissionMatrixVersion` amb la nota i es pot desfer.
- **Regla del pla:** les cel·les de la [matriu](../../planning.md#rols-i-permisos-059-matriu), i RN-RP-23 nova: «**L'administrador, tots els permisos editables.** A la configuració inicial, el rol administrador té tots els permisos no protegits amb l'abast més ampli, tret dels que només admeten «les seves sessions». Es poden treure a l'editor. Un permís editable nou també li neix donat (decisió 134).»
- **Criteris d'acceptació:** (1) una prova recorre el catàleg i falla si un permís editable, sense abast tancat, no el té l'administrador; (2) B3, C5, AJ12 i A9 continuen protegits i sense administrador; (3) desfer la migració només torna enrere les cel·les que va crear o canviar; (4) no toca els altres rols; (5) les 18 accions funcionen amb el compte d'administrador, també «Conciliació»; (6) el canvi queda a l'historial de versions de la matriu.
- **Avís:** una mateixa persona pot donar accessos i moure diners. Ho compensen el TOTP, el motiu obligatori de cada acció i el registre d'activitat, que no s'edita. Ningú no pot fer aquestes accions sobre els seus propis càrrecs quan el servei ja ho impedeix: això no canvia.

<a id="enc-131"></a>
## ENC-131 · La fitxa d'un pagament · PILOT i DISSENY · M · `risc:mitja`

![Proposta: la fitxa d'un pagament](../../../design/wireframes/millores-2026-12/g1.png)

- **Què cal fer:** cada fila de «Pagaments» obre una fitxa amb quatre blocs: **què i qui** (import, concepte, càrrec, activitat o quota, persona), **què ha passat** (creat, enviat, notificació rebuda, pagat, fallit o caducat, revisat i conciliat, amb l'hora), **altres intents del mateix càrrec** i **què s'hi pot fer** (les accions que ja hi ha: revisar, reenviar l'enllaç, tornar els diners, veure el rebut).
- **On:** `apps/payments/payment_detail_views.py`, ruta nova `pagaments/<id>/` (l'identificador és el de l'intent) i plantilla. Surt de `PaymentAttempt`, `ProviderEvent` (per ordre i transacció), `ReviewClosure`, `Payment`, les devolucions fetes, la remesa i la conciliació. L'intent no guarda l'hora de cada canvi d'estat: «enviat», «pagat», «fallit» i «caducat» surten del registre d'activitat (`payments.attempt_status_changed`). La línia de passos és la de Tramite, en vertical. **Cap model nou.**
- **Corregit en fer-lo (27/12/2026):**
  - «Veure el rebut» no era cap acció que ja hi fos: el rebut només l'obre qui paga, des del seu compte o amb l'enllaç. La fitxa en diu el número i si és anul·lat, sense botó ([P-1294](../../decisions/pendents.md)). Des de l'ENC-179 (b), el botó hi és, per a qui té B6 (decisió 137).
  - Un pagament a mà i una transferència conciliada tenen intent, i per tant fitxa. En queda fora el que no en té cap i ja surt a part a «A revisar»: una transferència conciliada sense rebut, una quota que la targeta guardada no ha cobrat i una notificació sense intent.
- **Permís:** B6 per obrir-la; el pagador, només amb P4 (P-247); cada acció, amb el seu.
- **Criteris d'acceptació:** (1) un pagament a la segona ensenya els dos intents; (2) un pas sense hora desada no s'inventa: no surt; (3) sense P4 no hi ha cap nom, tampoc als altres intents; (4) mai cap número de targeta, IBAN ni el cos d'una notificació; (5) no hi ha cap acció nova: les rutes de cada botó tornen a comprovar el permís.

<a id="enc-132"></a>
## ENC-132 · Mandats enllaçats, conciliació entenedora i «Mode consulta» · PILOT i DISSENY · M · `risc:mitja`

![Proposta: la conciliació amb els tres passos](../../../design/wireframes/millores-2026-12/g3.png)

- **Què cal fer:** (a) a «Mandats», el nom enllaça a la fitxa (ENC-122) i, a la fitxa del soci, «Mètode de pagament» porta al seu mandat; (b) a «Conciliació», els tres passos a dalt («El banc diu», «La plataforma proposa», «Tu confirmes»), el cercador i les dates, i les accions a cada línia; (c) l'etiqueta «Mode consulta» de l'ENC-119 a totes les pantalles que el compte pot mirar però no tocar.
- **On:** `templates/payments/mandates.html`, `templates/treasury/reconciliation.html` i `match*.html`; el panell de la línia (§6.22) i el teclat no canvien. Cap canvi a `treasury/reconciliation.py`.
- **Criteris d'acceptació:** (1) amb T4 hi ha les accions i no surt «Mode consulta»; amb només T1, al revés, i diu qui ho pot fer; (2) els tres passos es poden plegar i ho recorda el navegador; (3) l'IBAN del mandat continua emmascarat; (4) una prova recorre les pantalles amb permís de consulta i edició i comprova que l'etiqueta surt només quan toca.
- **Correccions en construir-lo (27/12/2026):** (1) la fitxa del soci no tenia cap fila «Mètode de pagament»: s'hi ha afegit, només dels socis actius (els que surten a «Mètodes i mandats») i amb el permís A4; amb «Cons.» diu «Sí» o «No», com el llistat (P-193). (2) Els tres passos només surten amb T4: a qui només mira, «Tu confirmes» no li diu res. (3) El botó «Canvia» de la proposta no es fa: una línia proposada no es pot casar amb un altre càrrec sense tocar `treasury/reconciliation.py`; queda «Exclou la línia». (4) La clau que recorda els passos plegats s'ha afegit a l'esborrany de la política de galetes, que llista tot el que es desa al navegador. (5) «Mode consulta» surt a les 36 pantalles que algú pot obrir sense poder-hi canviar res (`SCREENS`, a `apps/members/templatetags/consulta.py`). No surt on ningú no pot canviar res (informes, registre, llistat de socis) ni on el permís que obre la pantalla ja és el d'edició.
