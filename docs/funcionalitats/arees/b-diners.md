# B. Diners: tresoreria, mètode de pagament i mandats, cobraments

Part del [catàleg de funcionalitats](../cataleg.md). Llegit del codi de `master` COMMITFUS (31/12/2026). Mòduls: 04 Tresoreria, 05a Alta del mètode de pagament i mandats, 05b Cobraments (i la part de diners de la 00: càrrecs, pagaments i importació de l'extracte). Apps: `treasury`, `payments`, i `core` (`charges.py`, `imports/bank_statement.py`, `views/bank_statement.py`).

**Abans de llegir.** L'únic proveïdor de pagaments que hi ha és el de proves (`apps/payments/providers/fake.py`, «Proveïdor de proves»); el real (candidat PaynoPain) no està programat (P-44, P-45). El proveïdor de proves no arrenca a producció (decisió 092). El banc de les remeses i dels retornats també és de proves (fitxers pain.008 i pain.002 d'estàndard, no els del banc real). Tres variables de l'entorn tanquen el que mou diners de debò, totes apagades per defecte a `config/settings/base.py`:

| Variable | Què tanca | Per defecte | Espera |
|---|---|---|---|
| `PAYMENTS_LIVE_CHARGES_ALLOWED` | Amb l'entorn real del proveïdor, cap cobrament (targeta, Bizum, transferència, targeta guardada, remesa, fitxer pain.008, liquidar remesa). Amb l'entorn de proves («sandbox») tot funciona | apagat | Nivell 2 de producció i l'autorització de la junta (025, 042) |
| `MANDATE_SIGNING_ENABLED` | Signar el mandat des del compte personal i la campanya de mandats | apagat (encès en local i al servidor de proves) | Que la junta aprovi el text del mandat i el correu G3 (T-M05a-01) |
| `SAVED_CARD_AUTO_CHARGE_ENABLED` | La tasca diària que cobra les quotes amb la targeta guardada | apagat | El proveïdor real verificat (P-44, P-45) |

Els permisos citats són de la matriu (`apps/core/permission_catalog.py`): T1–T10 (tresoreria), M7, M9, M14 (base), A4–A6 (mandats), B3–B7 (cobraments), P10 (quotes, de l'àrea A).

## Càrrecs i pagaments (estructura comuna)

<a id="b-01"></a>
### B-01 · Càrrec, pagament i els seus estats

- **Qui:** El sistema (servei comú; el criden les quotes, les inscripcions, les llicències i els carnets físics).
- **On:** Sense pantalla pròpia (`apps/core/charges.py`).
- **Entra i surt:** entra la persona, el tipus, l'import (desat en cèntims), el concepte i el departament (les quotes van sempre a «General / Quotes de socis»); surt el càrrec pendent i, quan es paga, el pagament amb el mètode i l'origen. També canvia l'import d'un càrrec pendent sense pagaments, amb motiu.
- **Estats:** càrrec pendent → pagat (proveïdor, conciliació o decisió del tresorer; el pagament a mà a B-16) → retornat (B-30) o anul·lat (devolució total, B-33); pendent → anul·lat amb motiu (també, des de la #1115 i la #1116, el tresorer amb un càrrec que ja no s'ha de pagar o un reforç sense pagar, B-60); pagat → pendent només per desfer una transferència conciliada (B-50) o anul·lar un pagament registrat a mà (B-56, apagada); retornat → pendent només per reintent o alternativa (B-32). Un pagament no s'esborra: s'anul·la amb una fila nova i motiu.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `charges.created`, `charges.status_changed`, `charges.amount_changed`, `charges.payment_cancelled`.
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** B-53 (departaments); B-54 (centres de cost). Els càrrecs els creen els altres mòduls: A-45, A-61, A-66 i A-83 (quotes, suplement i carnet físic), C-21, C-23, C-39, C-47, C-61, C-64 i C-85 (inscripcions, reforços, tramitacions, llicències i lloguer). B-56 (el torna a pendent); B-60 (l'anul·la); B-07; B-13; B-14.
- **Alimenta:** B-02; B-03; B-04; B-05; B-16; A (Quotes); C (Inscripcions; Llicències); A (Carnet físic); B-33; B-44; B-61 (els passos); A-96 («Com va»); F-42 (quant triga cada tràmit); B-62 (els pendents per antiguitat).

<a id="b-02"></a>
### B-02 · Avís «càrrec pagat» a la resta de la plataforma

- **Qui:** El sistema (reacció a cada pagament confirmat, per qualsevol camí).
- **On:** Sense pantalla (esdeveniment `charge.paid`, que lliura la cua amb reintents; i una crida directa per a les quotes).
- **Entra i surt:** entra el càrrec pagat; surt l'esdeveniment `charge.paid` (càrrec, tipus, origen i import), dins la mateixa transacció del pagament. Si el càrrec és una quota, a més es crida directament el servei de socis que activa el soci i n'emet el carnet (`members.on_fee_paid`).
- **Estats:** cap de propi; als subscriptors: inscripció → confirmada; llicència sol·licitada → pagada; comanda de carnet físic → pagada; factura ordinària emesa; alta del client al butlletí.
- **Ajustos i interruptors:** el de l'alta al butlletí és de l'àrea E (apagat).
- **Avisos i correus:** cap de propi. Si un subscriptor falla totes les vegades (vuit intents, unes 24 hores), des de la #1066 l'adreça d'alertes rep un correu (A-38).
- **Registre d'activitat:** `events.emitted`, `events.delivered`, `events.delivery_failed`, `events.delivery_repeated`.
- **Estat:** funciona.
- **Depèn de:** A-38 (la cua que el lliura); B-01; B-07; B-16; B-29; B-47; B-48; B-13; B-14.
- **Alimenta:** A (Activar el soci i emetre el carnet en pagar la quota); A (Carnet físic pagat); C (Inscripció confirmada en pagar-la); C (Llicència pagada); D (Factura ordinària d'un càrrec pagat); E (Alta del client al butlletí, excepció de client); A-96 («Com va»).

## Pagar

<a id="b-03"></a>
### B-03 · Pagar un càrrec amb targeta o Bizum (amb compte)

- **Qui:** El soci, o el no soci amb compte, a la seva àrea, només els seus càrrecs (un d'un altre és «no trobat» i queda al registre).
- **On:** Les meves quotes, Les meves activitats, La meva llicència o Inici → «Paga ara» → pantalla de pagament (`/socis/pagaments/<càrrec>/`, `…/targeta/`, `…/bizum/`); l'estat s'actualitza sol (`/socis/pagaments/<intent>/estat/`). La pàgina de pagament és la del proveïdor de proves (`/pagaments/prova/<ordre>/`).
- **Entra i surt:** entra el mètode; surt un intent de pagament i l'ordre al proveïdor, i el navegador va a la seva pàgina. La tornada del navegador no dona res per pagat: només la notificació (B-07) o la xarxa de seguretat (B-08). Un Bizum que no es confirma a temps diu «no s'ha confirmat a temps». Des de la #1062 (ENC-069, P-83 = B), una targeta deixada a mitges té el botó «Continua el pagament», que torna a la mateixa ordre: abans es pregunta al proveïdor com està. Només surt si el proveïdor ho sap fer (el de proves, sí; el real, P-45). Un Bizum a mitges s'ha d'esperar; es podrà continuar només si el proveïdor de veritat ho permet (P-1239 = B, espera P-45). Des de la #1114 (ENC-102, P-1249 = A), amb un pagament «a revisar» no es pot tornar a pagar el càrrec amb cap mètode, ni un Bizum: la pantalla diu «No tornis a pagar: ho revisem», sense cap botó, i el servidor ho comprova; no depèn de cap interruptor. Des de la #1127 (ENC-115), les pantalles d'on s'hi arriba tampoc no ensenyen «Paga ara», i el text val per a qualsevol motiu: «Tenim un pagament per comprovar. No tornis a pagar: ho revisem i t'avisem.» Si s'ha cobrat un import diferent, des de la #1128 diu «Hem rebut un import diferent del que tocava. El tresorer ho està revisant. No tornis a pagar: t'avisarem.» Des de la #1115 (ENC-103, P-1258 = A), tampoc no es pot pagar el càrrec d'una inscripció, un reforç, una llicència o un lloguer cancel·lats: «Aquest càrrec ja no s'ha de pagar: allò que pagava s'ha cancel·lat.»
- **Estats:** intent creat → en curs → pagat, fallit, caducat, abandonat o a revisar; mentre n'hi ha un en curs no se'n comença cap altre (una targeta es continua; no se n'obre una de nova).
- **Ajustos i interruptors:** `payments.provider.card_enabled` i `payments.provider.bizum_enabled` (encesos); `payments.bizum_ui_timeout_minutes` (15); `PAYMENTS_LIVE_CHARGES_ALLOWED` (B-11).
- **Avisos i correus:** el de pagament confirmat surt a B-06.
- **Registre d'activitat:** `payments.attempt_created`, `payments.attempt_status_changed`, `payments.order_created`.
- **Estat:** fictícia (proveïdor de pagaments de proves).
- **Depèn de:** B-01; B-11; A (Quotes); C (Inscripcions; Llicències); B-57 (l'alternativa reenviada); B-32; B-59 (la quota d'una remesa anul·lada); B-13 (tancat com a «Fallit», es pot tornar a pagar).
- **Alimenta:** B-07; B-08; B-09; B-06.

<a id="b-04"></a>
### B-04 · Pagar per transferència amb referència

- **Qui:** El soci o el no soci amb compte, a la seva àrea (i el convidat, a B-05).
- **On:** Pantalla de pagament → «Paga per transferència» (`/socis/pagaments/<càrrec>/transferencia/`).
- **Entra i surt:** surt l'IBAN del club, l'import i la referència única del càrrec (B-44), amb botons per copiar-los; l'intent queda «en curs» esperant l'extracte. «Pagat» només arriba en conciliar l'extracte (B-47, B-48). Triar després targeta o Bizum abandona la transferència; donar per «Pagat» un pagament «a revisar» del mateix càrrec (B-13), també, des de la #1119, i registrar-ne el pagament a mà (B-16), des de la #1128. Com a B-03, no surt si el càrrec té un pagament «a revisar» o ja no s'ha de pagar. Des de la #1062, el segon pas de la pantalla diu «Arriba al banc del club» (P-138 = C). Si la transferència arriba mentre hi ha una targeta o un Bizum en curs, el càrrec queda pagat i el rebut surt sol quan aquell intent acaba (B-06).
- **Estats:** intent en curs → pagat (conciliació) o caducat (B-10) o abandonat.
- **Ajustos i interruptors:** `CLUB_IBAN_TRANSFERENCIES` (variable de l'entorn; buida, la transferència no s'ofereix); `TRANSFER_REFERENCE_PREFIX` («CRIS»).
- **Avisos i correus:** el recordatori surt a B-10.
- **Registre d'activitat:** `payments.attempt_created`, `payments.attempt_status_changed`, `treasury.transfer_reference_created`.
- **Estat:** funciona.
- **Depèn de:** B-01; B-44; B-11; B-59 (la quota d'una remesa anul·lada); B-13.
- **Alimenta:** B-06; B-10; B-46; B-47; B-16 (una transferència només anunciada queda abandonada).

<a id="b-05"></a>
### B-05 · Pagar com a convidat (sense compte)

- **Qui:** El convidat, amb l'enllaç segur que li han enviat (rutes públiques declarades; la credencial és l'enllaç obert al navegador).
- **On:** Pàgina del convidat → «Paga» (`/pagaments/convidat/`, `…/targeta/`, `…/bizum/`, `…/transferencia/`, `…/estat/`, `…/rebut/`).
- **Entra i surt:** les mateixes regles que B-03 i B-04; el càrrec surt sempre de l'enllaç, mai de l'adreça. També pot continuar una targeta deixada a mitges (#1062). Des de les #1114 i #1115, tampoc no pot pagar un càrrec amb un pagament «a revisar» ni un que ja no s'ha de pagar. Sense enllaç vàlid, torna a la pàgina del convidat sense dir per què.
- **Estats:** com B-03 i B-04.
- **Ajustos i interruptors:** com B-03 i B-04.
- **Avisos i correus:** el rebut, a B-06.
- **Registre d'activitat:** com B-03.
- **Estat:** fictícia (proveïdor de pagaments de proves); la transferència, com B-04.
- **Depèn de:** A (Pagaments de persones sense compte i pàgina del convidat); B-01; B-57 (l'enllaç reenviat); B-11; B-13 (l'enllaç nou després d'un «Fallit»).
- **Alimenta:** B-07; B-06.

<a id="b-06"></a>
### B-06 · Rebut del pagament i correu de confirmació

- **Qui:** El sistema l'emet; el pagador (soci, no soci o convidat) el consulta.
- **On:** Pantalla de pagament → «Veure el rebut» (`/socis/pagaments/<intent>/rebut/`; convidat: `/pagaments/convidat/rebut/`). El PDF el fa el navegador.
- **Entra i surt:** surt el rebut numerat `R-AAAA-NNNNNN` (correlatiu per any, sense forats), a la mateixa transacció que el pagament; per a transferències i pagaments a mà, en desar el pagament. Si una transferència arriba mentre hi ha una targeta o un Bizum en curs, el rebut espera i, des de la #1062 (P-137 = B), surt sol quan aquell intent acaba. El d'una transferència porta la referència del càrrec. Una devolució total l'anul·la amb una nota, i anul·lar un pagament a mà (B-56), també; no s'esborra. Des de la #1068 (P-229 = A), el rebut ensenya les devolucions fetes, amb la data i l'import. Des de la #1227 (P-1294 = B), el tresorer i l'administrador obren el mateix document des de la fitxa del pagament (B-61); sense P4, sense la nota d'una anul·lació.
- **Estats:** rebut vigent → anul·lat (devolució total, retornat, transferència desfeta o pagament a mà anul·lat).
- **Ajustos i interruptors:** —
- **Avisos i correus:** plantilla `pagament-confirmat` al pagador.
- **Registre d'activitat:** `payments.receipt_cancelled`; `payments.transfer_receipt_pending` si el càrrec queda pagat i el rebut ha d'esperar.
- **Estat:** funciona.
- **Depèn de:** B-04; B-07; B-33 (les devolucions que s'hi anoten); B-16; B-29; B-47; B-56 (l'anul·la); F-18 (text dels correus); B-13; B-48; B-03; B-05.
- **Alimenta:** B-12 (transferències sense rebut); B-61 (el número).

<a id="b-07"></a>
### B-07 · Rebre i processar les notificacions del proveïdor

- **Qui:** El sistema (ruta pública declarada, autenticada per la firma del proveïdor; la cua la processa).
- **On:** Sense pantalla (`/pagaments/notificacions/<proveïdor>`; tasca `payments.process_notification`).
- **Entra i surt:** entra la notificació firmada; es verifica, es desa i es posa a la cua. En processar-la: intent pagat, pagament, càrrec pagat, ingrés a la tresoreria (B-42), rebut (B-06) i, si és quota, el soci (B-02), tot o res. Si l'import no quadra, és duplicada, el càrrec està anul·lat o retornat, o hi ha un altre intent en curs: «a revisar» i avís al tresorer. Des de la #1128 (ENC-118), també un cobrament que arriba tard i d'un altre import, quan l'intent ja era fallit, caducat o abandonat, tret que el tresorer ja l'hagués decidit. Una denegació que portés un altre import es llegiria igual; no se sap si el proveïdor de veritat n'envia mai cap ([MAN-79](../mancances.md#millora), P-45). També tanca les targetes guardades (B-18).
- **Estats:** notificació rebuda → processada, repetida, rebutjada per firma, a revisar o error; intent en curs → pagat, fallit, caducat o a revisar; fallit, caducat o abandonat → a revisar (un cobrament tardà d'un altre import).
- **Ajustos i interruptors:** —
- **Avisos i correus:** plantilla `avis-pagament-revisar` a qui té T1 (Tresorer i Administrador).
- **Registre d'activitat:** `payments.notification_to_review`, `payments.notification_error`, `payments.attempt_status_changed`.
- **Estat:** fictícia (proveïdor de pagaments de proves).
- **Depèn de:** B-03; B-05; B-18; B-26; F-18 (text dels correus); B-08.
- **Alimenta:** B-01; B-02; B-06; B-12; B-42; B-14; B-34; B-18; B-61 (els passos).

<a id="b-08"></a>
### B-08 · Xarxa de seguretat dels pagaments

- **Qui:** El sistema (tasca diària `payments.safety_net`, 04:30).
- **On:** Sense pantalla.
- **Entra i surt:** processa les notificacions que s'han quedat «rebudes» i pregunta al proveïdor l'estat de les ordres en curs sense notificació i de les targetes per guardar; si no es poden tancar passades les hores de l'ajust, van «a revisar».
- **Estats:** com B-07; autenticació de targeta en curs → guardada, no guardada o abandonada.
- **Ajustos i interruptors:** `payments.safety_net_age_minutes` (60); `payments.safety_net_give_up_hours` (24).
- **Avisos i correus:** `avis-pagament-revisar` a qui té T1; `quota-targeta-revisar` si és una targeta guardada.
- **Registre d'activitat:** `payments.notification_to_review`, `payments.attempt_status_changed`.
- **Estat:** fictícia (proveïdor de pagaments de proves).
- **Depèn de:** B-03; B-18; B-26; F-18 (text dels correus).
- **Alimenta:** B-07; B-12; B-18.

<a id="b-09"></a>
### B-09 · Targeta sense confirmació del banc: «no tornis a pagar»

- **Qui:** El sistema (tasca `payments.review_unconfirmed_cards`, cada 5 minuts); el pagador veu el missatge.
- **On:** Sense pantalla per a la tasca; el pagador ho veu a la pantalla de pagament i a l'Inici.
- **Entra i surt:** l'intent amb targeta en curs de fa més minuts dels de l'ajust passa a «a revisar», sense reintent ni moure diners. Des de la #1114 (ENC-102), el missatge «No tornis a pagar: ho revisem» ja no depèn d'aquest interruptor: surt sempre que hi ha un pagament «a revisar», vingui d'on vingui (B-03). L'interruptor només encén aquesta tasca.
- **Estats:** intent en curs → a revisar.
- **Ajustos i interruptors:** `payments.card_unconfirmed_review_enabled` (apagat); `payments.card_unconfirmed_minutes` (30).
- **Avisos i correus:** `avis-pagament-revisar` a qui té T1.
- **Registre d'activitat:** `payments.attempt_status_changed`.
- **Estat:** apagada (interruptor `payments.card_unconfirmed_review_enabled`, espera el sí del propietari a P-982).
- **Depèn de:** B-03; F-18 (text dels correus).
- **Alimenta:** B-12; B-13.

<a id="b-10"></a>
### B-10 · Recordatori i caducitat d'una transferència que no arriba

- **Qui:** El sistema (tasca diària `payments.transfer_reminders`, 09:15).
- **On:** Sense pantalla.
- **Entra i surt:** la transferència esperada que no ha arribat en els dies de l'ajust es tanca com a «caducada» i el pagador rep un recordatori amb la referència i l'enllaç per pagar (sense IBAN). Des de les #1119 i #1121 (ENC-112), el recordatori no surt si el càrrec és anul·lat, ja no s'ha de pagar o té un altre pagament en curs o «a revisar». Si arriba després, la conciliació la paga igualment, també si mentrestant ha canviat el prefix de les referències (B-44).
- **Estats:** intent de transferència en curs → caducat (→ pagat si arriba tard).
- **Ajustos i interruptors:** `payments.transfer_reminder_days` (30).
- **Avisos i correus:** plantilla `recordatori-transferencia` al pagador (text provisional, [A validar: tresorer]; es canvia a Ajustos des de la #1035).
- **Registre d'activitat:** `payments.transfer_reminder_sent`, `payments.attempt_status_changed`.
- **Estat:** funciona.
- **Depèn de:** B-04; B-13 (un altre pagament «a revisar» l'atura); B-44; F-18 (text dels correus).
- **Alimenta:** B-47.

<a id="b-11"></a>
### B-11 · Salvaguarda: cap cobrament real sense autorització (nivell 1)

- **Qui:** El sistema (abans de cada camí que cobra).
- **On:** Sense pantalla (`apps/payments/guards.py`, i comprovacions d'arrencada a `checks.py`).
- **Entra i surt:** amb l'entorn real del proveïdor i sense autorització, rebutja començar un pagament, cobrar una targeta guardada, crear o liquidar una remesa i generar el fitxer pain.008. No atura el que només registra el que ja ha passat (notificacions, liquidacions, conciliació, devolucions). El proveïdor de proves amb l'entorn real o a producció no deixa arrencar l'aplicació.
- **Estats:** —
- **Ajustos i interruptors:** `PAYMENTS_LIVE_CHARGES_ALLOWED` (apagat); `PAYMENTS_ENVIRONMENT` («sandbox»); `PAYMENTS_PROVIDER` («fake» en local, proves i servidor de proves; buit a la base).
- **Avisos i correus:** —
- **Registre d'activitat:** `payments.live_charge_refused` (i el registre de seguretat).
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** B-03; B-04; B-05; B-26; B-27; B-28; B-29.

## Revisar pagaments

<a id="b-12"></a>
### B-12 · Llistat de pagaments i «a revisar»

- **Qui:** Tresorer i Administrador (B6, veure i editar). El nom del pagador, només a qui té P4 (llistat de socis).
- **On:** Cobraments → Pagaments (`/gestio/pagaments/`).
- **Entra i surt:** llista dels intents (en curs, fallits, pagats) i «a revisar»: intents a revisar, notificacions sense intent, transferències conciliades sense rebut (des de la #1062 el rebut surt sol quan acaba l'altre intent; des de la #1077 no tenen comptador a l'Inici) i càrrecs a revisar sense intent (targeta guardada). Una notificació sense intent hi té «Revisa», que des de la #1067 la deixa tancar amb una nota (B-14); passa a «Tancats». Des d'aquí, «Revisa», «Revisada» i «Registra un pagament a mà» (des de la #1128, també amb una transferència només anunciada); i, a la fila d'un intent pagat, «Torna els diners» (B-33, només amb B5; des de la #895) i, si es va registrar a mà, «Anul·la el pagament a mà» (B-56, només amb M14 i amb l'interruptor encès; des de la #953). Qui té B7 hi troba «Reenvia un enllaç de pagament» (B-57, des de la #978). Des de la #1145 (ENC-122), el nom del pagador porta a la seva fitxa, si és soci. Des de la #1167, el concepte porta a la fitxa del pagament (B-61). Des de les #1171 i #1173 (ENC-120, ENC-121), es busca pel concepte, l'import i la referència (la de la transferència, amb T1, amb guions o sense) i, amb P4, pel pagador; hi ha dates i s'ordena per data, càrrec o import. Des de la #1313 (decisió 141), un pagament també es troba des de la cerca global amb B6 sol, i qui el paga, només amb P4 (F-38). Des de la #1182, un pagament tornat sencer hi diu «Diners tornats», no «Pagat».
- **Estats:** només lectura.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona (les dades d'intents i notificacions, del proveïdor de proves).
- **Depèn de:** B-07; B-08; B-09; B-06; B-26.
- **Alimenta:** B-13; B-14; B-16; B-15; B-33; B-56; B-57; B-61 (el concepte hi porta); F-38 (la cerca global).

<a id="b-13"></a>
### B-13 · Decidir un pagament o un càrrec «a revisar»

- **Qui:** Tresorer i Administrador (B6, veure i editar); donar-lo per «Pagat» demana també M14 (el Tresorer i, des de la #1139, l'Administrador).
- **On:** Cobraments → Pagaments → «Revisa» (`/gestio/pagaments/revisar/<intent>/tanca/`) o «Revisada» (`/gestio/pagaments/revisar/carrec/<entrada>/tanca/`).
- **Entra i surt:** entra el resultat (Pagat, Fallit o Sense decisió) i una nota obligatòria. «Pagat» registra el pagament com una notificació (pagament, ingrés, rebut i soci), només si el càrrec és pendent, no és seu, no hi ha cap altre intent i l'import quadra. Un càrrec a revisar sense intent es tanca amb una nota. Des de la #1119 (ENC-112), «Pagat» deixa abandonada la transferència que el pagador havia anunciat; si l'extracte ja la porta, abans s'ha de decidir a «Conciliació». «Fallit» torna a deixar pagar el càrrec i ho diu a qui paga; si és una inscripció, el termini de pagament torna a comptar sencer. Des de la #1121, no s'avisa ningú si el càrrec té un altre cobrament en curs (un Bizum, una remesa) o «a revisar» o si ja no s'ha de pagar. Des de la #1128 (ENC-118), si s'ha cobrat un import diferent, «Pagat» no s'ofereix: la pantalla diu al tresorer que, abans de «Fallit», torni els diners des del panell del proveïdor o els apunti a «Altres ingressos» (tipus «Un altre»), i en tancar-ho s'avisa qui paga. Mentre es revisa, cap pantalla de qui paga no ensenya «Paga ara» (#1127).
- **Estats:** intent a revisar → pagat o fallit; càrrec pendent → pagat (amb «Pagat»).
- **Ajustos i interruptors:** —
- **Avisos i correus:** `pagament-confirmat` al pagador, si es dona per pagat. Si es tanca com a «Fallit», avís «Ja pots tornar a pagar» a la safata i, a més, `termini-pagament` si és una inscripció, `alternativa-pagament` si era la targeta guardada, o un `enllac-convidat` nou a qui no té compte. Des de la #1128 (P-1267 = A), una quota, una llicència o un reforç tenen el correu nou `torna-a-pagar`, amb dos textos editables (no s'ha cobrat, o s'havia cobrat un altre import); una targeta guardada també el fa servir, si l'import era un altre.
- **Registre d'activitat:** `payments.review_closed`, `payments.charge_review_closed`.
- **Estat:** funciona.
- **Depèn de:** B-12; F-18 (text dels correus); B-09; B-46 (la transferència que l'extracte ja porta); B-61 (el botó de la fitxa).
- **Alimenta:** B-01; B-02; B-06; B-42; B-10; B-03, B-04 i B-05 (es pot tornar a pagar o no); A-33 (un enllaç de convidat nou); A-89 (l'avís a la safata); C-27 (el termini de pagament); A-34, A-59, A-76, C-21, C-34, C-61 i F-31 (el text «No tornis a pagar» en lloc del botó); B-61 (la revisió).

<a id="b-14"></a>
### B-14 · Tancar una notificació del proveïdor sense intent (lligar-la a un càrrec, apagat)

- **Qui:** Tresorer i Administrador (B6, veure i editar) la tanquen; lligar-la demana també M14 (el Tresorer i, des de la #1139, l'Administrador).
- **On:** Cobraments → Pagaments → «Revisa», a la notificació (`/gestio/pagaments/revisar/notificacio/<id>/`).
- **Entra i surt:** des de la #1067 (ENC-070, P-378 = B), «Tanca-la» amb una nota obligatòria: no mou diners i la notificació passa a «Tancats». Amb l'interruptor encès, també es pot lligar a un càrrec pendent del mateix import (el tresorer tria si era targeta o Bizum): s'obre l'intent i es paga com una notificació, amb l'ingrés al compte de trànsit del proveïdor. Una decisió per notificació. Des de la #1128, si l'extracte ja porta la transferència d'aquell càrrec, abans s'ha de decidir a «Conciliació».
- **Estats:** notificació a revisar → tancada o lligada; càrrec pendent → pagat.
- **Ajustos i interruptors:** `payments.unmatched_notification_actions_enabled` (apagat): només per lligar-la.
- **Avisos i correus:** `pagament-confirmat` al pagador, si es lliga.
- **Registre d'activitat:** `payments.unmatched_event_linked`, `payments.unmatched_event_discarded`.
- **Estat:** funciona (tancar-la, des de la #1067). Lligar-la a un càrrec continua apagat (interruptor `payments.unmatched_notification_actions_enabled`, espera P-935 i P-1001).
- **Depèn de:** B-07; B-12; F-18 (text dels correus); B-46 (la transferència que l'extracte ja porta).
- **Alimenta:** B-01; B-02; B-35.

<a id="b-15"></a>
### B-15 · Comptadors «Per revisar» dels cobraments

- **Qui:** des de la #881, segons el perfil del rol: el Tresorer veu els de cobraments (B6: pagaments i notificacions; B4: retornats per decidir) i, des de la #887 i la #892, també remeses per enviar (B3) i línies del banc sense conciliar (T1); l'Administrador, els dos de B6 (des de la #1139 també té B4, B5 i T1, però la seva cua no n'ensenya els recomptes, [MAN-21](../mancances.md#millora)). Des de la #1077 (ENC-080), «transferències sense rebut» ja no hi surt: el rebut surt sol (B-06) i la llista continua a Pagaments. Un altre rol amb aquests permisos no els veu a l'Inici.
- **On:** Inici de l'administració → «Per fer ara», la cua de feina (F-29; abans, la safata «Per revisar»). La pantalla és de l'àrea F; els comptadors, d'aquí.
- **Entra i surt:** surten només xifres (cap nom ni import), cadascuna amb l'enllaç a la seva pantalla. Remeses per enviar: les remeses en esborrany o avisades (porta a «Remeses»). Línies sense conciliar: les pendents o proposades, el mateix nombre que diu la conciliació. Cada comptador torna 0 a qui no té el permís de la llista. Des de la #970 (ENC-029) també hi ha el recompte de devolucions per decidir (B5: propostes, pendents i, des de la #1115, càrrecs que ja no s'han de pagar), però encara no surt a l'Inici: falta que DISSENY l'hi posi (MAN-21).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** B-12; B-32; B-27; B-47; B-33; B-60.
- **Alimenta:** F-29 (cua de feina de l'Inici).

<a id="b-16"></a>
### B-16 · Registrar un pagament a mà (efectiu o presencial)

- **Qui:** Tresorer i, des de la #1139, Administrador (M14, veure i editar); si és una quota, també P10.
- **On:** Persones → Llistat de socis → fitxa → quota → «Registra un pagament a mà», o Cobraments → Quotes i impagats, o Cobraments → Pagaments. Des de la #967 (ENC-027), també a la fila d'una inscripció (Participants, C-57) i d'una llicència (Llistat, C-67), si el càrrec és pendent i no és seu; i des de la #1211, a la fitxa d'un no soci (A-93) (`/gestio/tresoreria/carrecs/<càrrec>/pagament-a-ma/`).
- **Entra i surt:** entra el compte on entra (caixa o banc actiu), el motiu, la data (mai futura) i un comprovant opcional (privat; passat el termini legal es destrueix, D-53, apagada); es confirma en dos passos. Surt el pagament «manual», l'ingrés a la tresoreria, el rebut i, si és quota, el soci actiu i el carnet. Ningú no registra el pagament d'un càrrec seu ni amb un altre intent en curs o «a revisar». Des de la #1128 (ENC-118, P-1266 = A), una transferència que el soci només ha anunciat ja no l'atura: queda abandonada. Però si l'extracte en porta la línia, o una de dubtosa (la referència amb un altre import, una conciliació desfeta o el mateix import sense cap proposta), primer s'ha de decidir a «Conciliació». Des de la #1227 (ENC-179, MAN-76), l'extracte es mira sempre, encara que ningú no hagi anunciat cap transferència: llavors l'atura una línia per decidir amb la referència d'aquell càrrec o d'una conciliació seva desfeta, però no una del mateix import sense referència. Una transferència que paga dos càrrecs amb la referència d'un de sol no es veu per a l'altre ([MAN-78](../mancances.md#millora)). Des de la #1190, el nom del pagador porta a la seva fitxa, amb P4 (o amb P24, si no és soci, des de la #1211).
- **Estats:** càrrec pendent → pagat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `pagament-confirmat` al pagador.
- **Registre d'activitat:** `charges.status_changed`, `treasury.income_recorded`.
- **Estat:** funciona.
- **Depèn de:** B-01; B-55 (comptes); A (Fitxa del soci; Quotes); B-12; C-57 i C-67 (l'enllaç a la fila, des de la #967); F-18 (text dels correus); B-04 (la transferència anunciada); B-46 (la que l'extracte ja porta); A-93 (l'enllaç de la fitxa d'un no soci).
- **Alimenta:** B-02; B-06; B-37; B-56 (corregir-lo); B-42; D-53 (el comprovant, passat el termini).

<a id="b-56"></a>
### B-56 · Anul·lar amb motiu un pagament registrat a mà

- **Qui:** Tresorer i, des de la #1139, Administrador (M14, veure i editar); si és una quota, també P10. Ningú no anul·la el pagament d'un càrrec seu.
- **On:** Cobraments → Pagaments, a la fila d'un pagament a mà pagat → «Anul·la el pagament a mà» (`/gestio/pagaments/<intent>/anulla/`).
- **Entra i surt:** entra el motiu (obligatori); surt tot alhora o res: el càrrec torna a estar pendent, el pagament i el rebut queden anul·lats i l'ingrés es compensa amb un contramoviment. No s'edita ni s'esborra res. No es pot si el pagament té una devolució viva. Si és una quota, el soci i el carnet no canvien sols: qui edita les quotes rep un correu. Si és una inscripció o una llicència, tampoc no canvien soles (continuen confirmada o pagada), però des de la #1067 (ENC-070, P-1087 = A) s'avisa qui les gestiona (AC5 o LC5), que decideix; des de la #1098, també si el pagament era d'una classe de reforç. D'un lloguer no s'avisa ningú ([MAN-70](../mancances.md#millora)). Des de la #1115, si la inscripció o la llicència ja era cancel·lada, el càrrec que torna a pendent no el pot pagar ningú i el tresorer l'anul·la (B-60). Des de la #988, la pantalla té l'enllaç «Torna als pagaments». Des de la #1255, l'avís d'una inscripció arriba només a qui té AC5 en aquella activitat.
- **Estats:** càrrec pagat → pendent; pagament i rebut vigents → anul·lats.
- **Ajustos i interruptors:** `payments.manual_payment_correction_enabled` (apagat; l'encenen el Tresorer o l'Administrador, AJ5b-17).
- **Avisos i correus:** `avis-quota-tresorer`, amb un text propi, si és una quota; `avis-pagament-anullat`, i un avís a la safata, a qui té AC5 (inscripcions) o LC5 (llicències), si és d'una d'elles. Cap correu al pagador.
- **Registre d'activitat:** `charges.payment_cancelled`, `charges.status_changed`, `treasury.movement_reversed`, `payments.receipt_cancelled` i, si és una quota, `members.fee.treasurer_notified`.
- **Estat:** apagada (interruptor `payments.manual_payment_correction_enabled`, espera el sí per encendre'l; la P-1087 ja és feta).
- **Depèn de:** B-12; B-16.
- **Alimenta:** B-60; B-01; B-06; B-37; A-78 (avís al tresorer); A-89 (l'avís a la safata); C-57 i C-67 (la inscripció o la llicència que cal decidir).

<a id="b-57"></a>
### B-57 · Reenviar un enllaç de pagament

- **Qui:** Tresorer i Administrador (B7, veure i editar). La Secretaria comença sense (P-244). El nom del pagador, només amb P4. Des de la #978 (ENC-032 d).
- **On:** Cobraments → Pagaments → «Reenvia un enllaç de pagament» (`/gestio/pagaments/reenviar/`). Des de la #1068 (ENC-070, P-310 = A), també a la fitxa del soci (A-49) → «Quotes» → «Reenvia l'alternativa», a la fila d'una quota pendent que ja la va rebre (cal veure les quotes i B7 amb edició); després torna a la fitxa.
- **Entra i surt:** la llista dels càrrecs pendents que ja tenien un enllaç de convidat viu o una alternativa de pagament enviada (rebut retornat, o targeta guardada que no ha pogut cobrar) → «Reenvia» torna a enviar el mateix correu a l'adreça de sempre (la del representant, si té menys de 14 anys), que no s'ensenya ni es pot canviar. L'enllaç de convidat d'abans deixa de funcionar; un de revocat no es torna a obrir des d'aquí (A-33). Des de la #1115, un càrrec que ja no s'ha de pagar no hi surt. L'alternativa no surt mentre hi ha un pagament que potser ja la cobra. Dos clics en menys d'un minut envien un sol correu. Des de la #1227 (ENC-179, MAN-80), un càrrec amb un pagament «a revisar» no hi surt i el servidor tampoc no en reenvia l'enllaç de convidat. Des de la #1190, el nom porta a la fitxa del soci, amb P4 i, des de la #1211, a la d'un no soci (A-93), amb P24.
- **Estats:** enllaç de convidat viu → substituït pel nou.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `enllac-convidat` o `alternativa-pagament`, al pagador.
- **Registre d'activitat:** `payments.link_resent` (qui ho ha fet i quina mena d'enllaç); `guest_links.created` (el sistema), si és de convidat.
- **Estat:** funciona.
- **Depèn de:** B-12; B-26, B-30 i B-32 (l'alternativa ja enviada); A-33 (l'enllaç de convidat); F-18 (text dels correus); A-49; B-61 (el botó de la fitxa).
- **Alimenta:** A-34; A-49 (el botó de la fitxa); B-03; B-05.

<a id="b-62"></a>
### B-62 · Pendents per antiguitat

- **Qui:** Tresorer i Administrador (T1, veure i editar; només es mira). El nom de qui ha de pagar surt, es busca i s'ordena només amb P4.
- **On:** Cobraments → Pendents per antiguitat, després de «Pagaments» (`/gestio/tresoreria/pendents/`). Des de les #1317 i #1337 (ENC-166).
- **Entra i surt:** surten els càrrecs pendents i retornats, agrupats segons quant fa que s'haurien d'haver pagat: «Encara no ha vençut», de 0 a 30 dies, de 31 a 60 i més de 60, amb l'import i el nombre de cada tram. Els dies es compten des del venciment de la quota o del termini, des del dia límit per pagar una inscripció o, si no en té cap, des del dia que es va crear el càrrec (P-1382, oberta; val aquesta opció). Es busca pel concepte i, amb P4, per la persona; es filtra per tram i per estat, i s'ordena per antiguitat, concepte, import o persona. També hi surt el càrrec d'una inscripció cancel·lada que el tresorer encara no ha anul·lat (B-60).
- **Estats:** només lectura.
- **Ajustos i interruptors:** `treasury.aging_buckets` (30 i 60 dies; fins a cinc valors, d'1 a 365, de menys a més; VC-94, AJ5b-19, Tresorer i Administrador, a l'apartat Pagaments).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** B-01 (els càrrecs i els venciments); F-13 (els trams); F-42 (l'enllaç des del dashboard).
- **Alimenta:** —

## Mètode de pagament i mandats

<a id="b-17"></a>
### B-17 · Triar com pago la quota

- **Qui:** El soci actiu o impagat amb número, a la seva àrea (cap rol tria per ell).
- **On:** Àrea del soci → Com pago la quota (`/socis/pagaments/metode/`).
- **Entra i surt:** entra l'opció: domiciliació (només amb mandat actiu), targeta guardada (només amb targeta activa i si el proveïdor en guarda) o pagar cada vegada. Sense mandat o targeta, porta a signar-lo (B-19) o a guardar-la (B-18). Respon la campanya de mandats: el correu porta aquí i, des de la #1074, també qui encara no té compte hi arriba, després de crear-lo.
- **Estats:** preferència de quota → domiciliació, targeta guardada o pagar cada vegada.
- **Ajustos i interruptors:** `payments.provider.saved_card_enabled` (encès); `MANDATE_SIGNING_ENABLED` (enllaç al mandat).
- **Avisos i correus:** —
- **Registre d'activitat:** `payments.fee_preference.set`.
- **Estat:** funciona.
- **Depèn de:** B-18; B-19; B-20; B-22; B-23 i B-24 (l'enllaç del correu); A-13 (crear el compte); A-96 (el botó de pagar de «Com va»).
- **Alimenta:** B-23 (resposta de la campanya); B-26; B-27; B-19; B-21.

<a id="b-18"></a>
### B-18 · Guardar o esborrar la targeta per a les quotes

- **Qui:** El soci, a la seva àrea, amb la sessió recent (contrasenya i codi si en té). Des de la #1073 (ENC-071), també el sistema, quan una baixa té efecte.
- **On:** Àrea del soci → Com pago la quota → Targeta (`/socis/pagaments/targeta/`, `…/targeta/esborra/`).
- **Entra i surt:** la targeta s'escriu a la pàgina del proveïdor; aquí només arriben els quatre darrers dígits i la caducitat. Es dona per guardada amb la notificació o la xarxa de seguretat. Una targeta nova substitueix l'anterior i passa la preferència a «targeta guardada». Esborrar-la només la marca a la plataforma (al proveïdor continua, P-299). **En una baixa** (P-1224 = A), el dia que té efecte la targeta queda esborrada amb el motiu «baixa» i una autenticació a mitges es tanca.
- **Estats:** autenticació en curs → guardada o no guardada; targeta activa → esborrada o caducada.
- **Ajustos i interruptors:** `payments.provider.saved_card_enabled` (encès); guardar-la no cobra res.
- **Avisos i correus:** —
- **Registre d'activitat:** `payments.card_setup.started`, `payments.card_setup.failed`, `payments.saved_card.saved`, `payments.saved_card.replaced`, `payments.saved_card.removed`.
- **Estat:** fictícia (proveïdor de pagaments de proves).
- **Depèn de:** B-07; B-08; A-61, A-64 i A-88 (la baixa l'esborra).
- **Alimenta:** B-17; B-26; B-07; B-08; B-21.

<a id="b-19"></a>
### B-19 · Signar el mandat de domiciliació SEPA

- **Qui:** El soci amb número, a la seva àrea, amb la sessió recent (contrasenya i codi si en té, passats 15 minuts).
- **On:** Àrea del soci → Mandat de domiciliació (`/socis/pagaments/mandat/`).
- **Entra i surt:** entra l'IBAN (només de països admesos), el titular i si és el soci; surt el mandat amb referència, l'IBAN xifrat (mai es torna a mostrar sencer) i la preferència passa a domiciliació. Sense text del mandat publicat o sense identificador de creditor, no es pot signar.
- **Estats:** mandat → actiu (un de nou substitueix l'anterior).
- **Ajustos i interruptors:** `MANDATE_SIGNING_ENABLED` (apagat a la base; encès en local i al servidor de proves); `payments.sepa_creditor_identifier` (buit; o la variable `SEPA_CREDITOR_IDENTIFIER`); `payments.mandate_countries` (països SEPA); `MANDATE_ENCRYPTION_KEYS`; `MANDATE_REAUTH_MINUTES` (15).
- **Avisos i correus:** plantilla `mandat-signat` (G3) al soci.
- **Registre d'activitat:** `payments.mandate.created`, `payments.fee_preference.set`.
- **Estat:** apagada (interruptor `MANDATE_SIGNING_ENABLED`, espera que la junta aprovi el text del mandat i el correu G3, T-M05a-01).
- **Depèn de:** F (Textos legals: text del mandat); B-17; F-18 (text dels correus); B-23; B-24.
- **Alimenta:** B-17; B-21; B-27; B-58; B-20; B-25.

<a id="b-20"></a>
### B-20 · Revocar el mandat (el soci, o la seva baixa)

- **Qui:** El soci, a la seva àrea, amb la sessió recent. Funciona encara que la signatura estigui apagada. Des de la #1044 (ENC-061), també el sistema, quan una baixa té efecte.
- **On:** Àrea del soci → Mandat de domiciliació → «Revoca el mandat» (`/socis/pagaments/mandat/revoca/`).
- **Entra i surt:** confirmació (i contrasenya si cal); el mandat queda revocat amb data i motiu, i la preferència passa a «pagar cada vegada». Si un rebut del mandat ja pot ser al banc, s'avisa el tresorer. **En una baixa** (validada, programada o la importació de Cluber desfeta: A-61, A-64, A-88), el mandat actiu es revoca amb el motiu «baixa» el dia que té efecte i a la mateixa operació: o tot o res. Una quota pendent es continua devent, però no entra a cap remesa («Sense mandat actiu», B-27). Qui torna a ser soci n'ha de signar un de nou. L'esborrat RGPD el bloqueja en lloc de revocar-lo.
- **Estats:** mandat actiu → revocat.
- **Ajustos i interruptors:** `MANDATE_REAUTH_MINUTES` (15).
- **Avisos i correus:** `mandat-revocat` al soci (des de la #1046, amb un text que val també si el revoca la tresoreria; en una baixa no s'envia: el soci ja rep `baixa-efectiva`); `avis-mandat-revocat-remesa` a qui té T1, si hi ha remesa al banc.
- **Registre d'activitat:** `payments.mandate.revoked`, `payments.mandate.revoked_in_remittance`, `payments.fee_preference.set`.
- **Estat:** funciona.
- **Depèn de:** B-19; A-61, A-64 i A-88 (la baixa el revoca); F-18 (text dels correus).
- **Alimenta:** B-17; B-27; B-58 (apagada: destruir-ne les dades passat el termini); B-21.

<a id="b-21"></a>
### B-21 · Consultar els mètodes de pagament i els mandats dels socis

- **Qui:** Tresorer i Administrador (A4, veure i editar: mandats amb l'IBAN emmascarat); Secretaria (A4, veure: només «té mètode: sí/no»).
- **On:** Cobraments → Mandats i campanya → pestanya «Mètodes i mandats» (`/gestio/pagaments/mandats/`).
- **Entra i surt:** cerca i filtres; surt la llista de socis amb el mètode, la referència del mandat, l'estat i l'IBAN emmascarat (país i quatre darrers; mai es desxifra). Des de la #1074 (ENC-072, P-305 = B), si el soci no té cap mandat actiu ensenya el darrer que ha tingut, amb l'estat (caducat, bloquejat, revocat…); l'IBAN, només el de l'actiu. Des de la #1145, el nom porta a la fitxa del soci. Des de la #1186 (ENC-121), es busca pel soci (amb P4), pel número de soci i per la referència del mandat, hi ha la data de signatura (columna i filtre) i s'ordena per soci o per signatura; buscar un IBAN no troba mai res. Qui només té A4 «veure» no pot buscar pel mandat ni filtrar pel mètode. Des de la #1193 (ENC-132), la fitxa del soci hi porta directament (`?soci=<fitxa>`).
- **Estats:** només lectura.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** B-17; B-18; B-19; B-20, B-22, B-25 i B-30 (l'estat del mandat); A-49 (la línia «Mètode de pagament» de la fitxa).
- **Alimenta:** B-22.

<a id="b-22"></a>
### B-22 · Revocar un mandat a petició escrita del soci

- **Qui:** Tresorer i Administrador (A6, veure i editar). Un administrador no revoca el seu propi mandat des d'aquí.
- **On:** Cobraments → Mandats i campanya → pestanya «Mètodes i mandats» → «Revoca» (`/gestio/pagaments/mandats/<id>/revoca/`).
- **Entra i surt:** entra el motiu (la petició escrita del soci) i una confirmació; surt el mateix que B-20. En esborrar la persona (A-25), el motiu escrit passa a la seva referència, al mandat i al registre (des de la #1055, P-1222 = A).
- **Estats:** mandat actiu → revocat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `mandat-revocat` al soci (des de la #1046, el text ja no diu que l'ha revocat ell; P-1225 = A); `avis-mandat-revocat-remesa` a qui té T1, si cal.
- **Registre d'activitat:** `payments.mandate.revoked`, `payments.mandate.revoked_in_remittance`.
- **Estat:** funciona.
- **Depèn de:** B-21; F-18 (text dels correus); A-25.
- **Alimenta:** B-17; B-21; B-27; B-58.

<a id="b-23"></a>
### B-23 · Campanya de mandats nous

- **Qui:** Tresorer i Administrador (A4 per veure-la; A5 per obrir, enviar i tancar); Secretaria la veu (A4, veure).
- **On:** Cobraments → Mandats i campanya → pestanya «Campanya de mandats» (`/gestio/pagaments/campanya/`).
- **Entra i surt:** obrir-la amb un nom (una sola oberta alhora); enviar les invitacions (per la cua) als socis actius sense mètode i amb adreça; tornar-ho a fer només convida els que falten; recompte de respostes; tancar-la. Des de la #1074 (ENC-072, P-198 = B), a qui encara no té compte el correu li porta un enllaç per crear-lo (un sol ús, 48 hores) que, en entrar, el deixa a «Com pago la quota»; cap pantalla de la campanya no diu qui en té i qui no. El recompte separa «Domiciliació sense mandat actiu» (caducat o bloquejat: no entra a cap remesa). El darrer recordatori surt quan es crea una remesa (B-27).
- **Estats:** campanya oberta → tancada; destinatari convidat → ha respost.
- **Ajustos i interruptors:** `MANDATE_SIGNING_ENABLED` (sense, no s'obre ni s'envia res); `payments.sepa_creditor_identifier`; text de la invitació publicat.
- **Avisos i correus:** `campanya-mandats-invitacio` i `campanya-mandats-darrer-recordatori` als socis. Des de la #923, el darrer recordatori també deixa l'avís «Tria com vols pagar la quota» a la safata del soci amb compte (A-89).
- **Registre d'activitat:** la invitació a crear el compte, si n'hi ha (A-13); `payments.campaign.opened`, `payments.campaign.invitations_sent`, `payments.campaign.final_reminders_sent`, `payments.campaign.closed` (només recomptes).
- **Estat:** apagada (interruptor `MANDATE_SIGNING_ENABLED`, espera T-M05a-01; funciona al servidor de proves).
- **Depèn de:** A (Socis actius); A-13 (l'enllaç per crear el compte); F (Textos legals: text de la invitació); B-17; B-27; F-18 (text dels correus).
- **Alimenta:** A-13; B-17; B-19; B-24; A-89.

<a id="b-24"></a>
### B-24 · Recordatoris de la campanya de mandats

- **Qui:** El sistema (tasca diària `payments.campaign_reminders`, 09:30).
- **On:** Sense pantalla.
- **Entra i surt:** als convidats que no han triat mètode, el dia de l'ajust des de la invitació. A qui encara no té compte, amb un enllaç nou per crear-lo (l'anterior deixa de valer; #1074).
- **Estats:** —
- **Ajustos i interruptors:** `payments.mandate_campaign_reminder_days` (7 i 14); `MANDATE_SIGNING_ENABLED`.
- **Avisos i correus:** `campanya-mandats-recordatori` als socis.
- **Registre d'activitat:** `payments.campaign.reminders_sent`.
- **Estat:** apagada (interruptor `MANDATE_SIGNING_ENABLED`, espera T-M05a-01).
- **Depèn de:** B-23; A-13; F-18 (text dels correus).
- **Alimenta:** A-13; B-17; B-19.

<a id="b-25"></a>
### B-25 · Caducitat dels mandats sense cobraments

- **Qui:** El sistema (tasca diària `payments.expire_mandates`, 04:40).
- **On:** Sense pantalla.
- **Entra i surt:** un mandat actiu caduca 36 mesos després de l'últim cobrament (o de la signatura si no n'ha tingut cap); la preferència del soci no es toca.
- **Estats:** mandat actiu → caducat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `mandat-caducat` al soci.
- **Registre d'activitat:** `payments.mandate.expired`.
- **Estat:** funciona.
- **Depèn de:** B-19; B-29 (data de l'últim cobrament); F-18 (text dels correus).
- **Alimenta:** B-27; B-58; B-21.

<a id="b-58"></a>
### B-58 · Passat el termini, destruir l'IBAN i el titular d'un mandat que ja no val

- **Qui:** El sistema (tasca diària `payments.destroy_expired_mandate_data`, 04:45; des de la #1041, ENC-053, P-1077 = A).
- **On:** Sense pantalla.
- **Entra i surt:** els mandats que ja no valen (revocats, substituïts, caducats o bloquejats), quan han passat els anys de l'ajust des del 31/12 de l'any que van deixar de valer o, si és posterior, de l'últim rebut o retorn. Es destrueixen l'IBAN xifrat, el país, els quatre darrers dígits i el nom del titular; el mandat es queda amb la referència i les dates, i les pantalles i les remeses antigues continuen obrint-se. Mai un mandat actiu. Un que encara té un rebut en una remesa oberta, o del qual no se sap quan va deixar de valer, no es toca i es compta en un avís. Un que falla no atura els altres (#1050). No es pot desfer.
- **Estats:** mandat que ja no val → sense compte ni titular.
- **Ajustos i interruptors:** variable `EXPIRED_MANDATE_DATA_DESTROY_ENABLED` (apagada); `core.locked_data_retention_years` (6).
- **Avisos i correus:** cap correu. Un avís a la safata (A-89) de qui pot revocar mandats (A6), si n'hi ha cap de vençut que no s'ha tocat; un de sol encara que l'anterior ja s'hagi esborrat de la safata (#1147); l'enllaç, només amb A4.
- **Registre d'activitat:** `payments.mandate.data_destroyed` (amb la referència; mai l'IBAN ni el nom); `locked_data.kept_notified` (que ja s'ha avisat).
- **Estat:** apagada (interruptor `EXPIRED_MANDATE_DATA_DESTROY_ENABLED`, espera el sí escrit del propietari i que el banc confirmi que en té prou amb sis anys [A verificar], H8 de la checklist).
- **Depèn de:** B-19; B-20; B-22; B-25; B-27; B-30.
- **Alimenta:** B-27 («Ja no es conserva»); A-23 (l'exportació); A-89 (l'avís).

<a id="b-26"></a>
### B-26 · Cobrar les quotes amb la targeta guardada

- **Qui:** El sistema (tasques diàries `payments.saved_card_prenotices`, 09:45, i `payments.charge_saved_cards`, 05:00).
- **On:** Sense pantalla.
- **Entra i surt:** cada quota vençuda i pendent d'un soci actiu o impagat que ha triat la targeta guardada es cobra una sola vegada, sense el soci; «pagat» arriba amb la notificació. Des de la #1073 (ENC-071, P-302 = B), uns dies abans surt un avís previ amb l'import, el dia i els quatre darrers dígits de la targeta: sense aquest avís enviat no es cobra, i un canvi d'import o de targeta en demana un de nou. Des de la #1091 (ENC-091), tampoc avisa ni cobra una quota que ja té un altre pagament en curs o per revisar, o una transferència que l'extracte ja proposa. Si no es pot (targeta caducada, autenticació del banc, import canviat, arreus massa vells…), el soci rep l'alternativa i el tresorer un avís, i el càrrec pot quedar «a revisar».
- **Estats:** intent targeta guardada en curs → pagat, abandonat o a revisar.
- **Ajustos i interruptors:** `SAVED_CARD_AUTO_CHARGE_ENABLED` (apagat); `payments.provider.saved_card_enabled`; `payments.saved_card_charge_window_days` (7); `payments.saved_card_notice_days` (5, d'1 a 30; Tresorer i Administrador, AJ5b-18; P-1246 = A); `PAYMENTS_LIVE_CHARGES_ALLOWED`.
- **Avisos i correus:** `avis-previ-targeta` al soci (text editable; apagat el cobrament, no surt); `alternativa-pagament` al soci; `quota-targeta-revisar` a qui té T1.
- **Registre d'activitat:** `payments.saved_card.prenotice`, `payments.order_created`, `payments.saved_card.outcome`.
- **Estat:** apagada (interruptor `SAVED_CARD_AUTO_CHARGE_ENABLED`, espera P-44 i P-45).
- **Depèn de:** B-17; B-18; B-46 (les transferències proposades); A (Generació de quotes); F-18 (text dels correus); B-11.
- **Alimenta:** B-07; B-12; B-57 (l'alternativa ja enviada es pot reenviar); B-08.

## Remeses i retornats

<a id="b-27"></a>
### B-27 · Preparar i confirmar una remesa de quotes domiciliades (amb l'avís previ)

- **Qui:** Tresorer (B3, protegit; ningú més el pot tenir).
- **On:** Cobraments → Remeses i retornats → pestanya «Remeses» (`/gestio/pagaments/remeses/`, `…/remeses/<id>/`, «Torna a enviar els avisos que falten»: `…/<id>/avisos/`).
- **Entra i surt:** entra el període i la data de cobrament (amb prou antelació per a l'avís previ); primer surt la previsualització amb les quotes incloses i les excloses amb el motiu (sense mandat actiu, també el d'un soci de baixa des de la #1044; mandat bloquejat, intent en curs, intents esgotats… i, des de la #1091, ENC-091, «Té un pagament per revisar» o «Té una transferència per confirmar»), i en confirmar-la es crea la remesa amb un rebut per quota. Si no hi ha cap quota per incloure, la pantalla diu quants socis tenen la domiciliació activa. Cada deutor rep l'avís previ (IBAN emmascarat). Surt també el darrer recordatori de la campanya. En una remesa antiga amb les dades del mandat destruïdes (B-58), l'IBAN hi surt com «Ja no es conserva». Des de la #1186 (ENC-121), les remeses fetes es busquen pel període o l'import, es filtren per la data de cobrament i s'ordenen; buscar o filtrar no en crea cap. Des de la #1190, dins d'una remesa el nom porta a la fitxa del soci, amb P4. Des de la #1339 (ENC-170), la data té el calendari del club, i la previsualització avisa si cau en un dia festiu o tancat (A-91).
- **Estats:** remesa esborrany → avisada (tots avisats); intent → enviat al banc; rebut inclòs.
- **Ajustos i interruptors:** `payments.prenotification_days` (14); `payments.max_direct_debit_attempts` (2); `PAYMENTS_LIVE_CHARGES_ALLOWED`.
- **Avisos i correus:** `avis-previ-remesa` a cada deutor; `campanya-mandats-darrer-recordatori`.
- **Registre d'activitat:** `payments.remittance.created`, `payments.remittance.prenotified`.
- **Estat:** fictícia (banc de proves).
- **Depèn de:** A (Generació de quotes); B-17; B-19; B-25; F-18 (text dels correus); B-20 i B-22 (un mandat revocat no hi entra); B-58 (apagada); B-32; B-46 (les transferències proposades); B-59 (les quotes d'una remesa anul·lada hi tornen a entrar); B-11; A-91 (l'avís d'un dia festiu o tancat).
- **Alimenta:** B-28; B-59; B-23; B-15 (xifra «remeses per enviar»); B-58 (la data de l'últim rebut).

<a id="b-28"></a>
### B-28 · Descarregar el fitxer de la remesa i marcar-la enviada

- **Qui:** Tresorer (B3, veure i editar).
- **On:** Cobraments → Remeses i retornats → pestanya «Remeses» → remesa → «Descarrega el fitxer pain.008» (`…/<id>/fitxer/`) i «Marca com a enviada al banc» (`…/<id>/enviada/`).
- **Entra i surt:** surt el fitxer pain.008 (l'únic lloc on surten els IBAN; es genera a cada descàrrega i no es desa). La pantalla avisa «A verificar: versió del banc» (P-233, oberta; des de la #1020, sense el codi de la pregunta). Marcar-la enviada demana la casella «He esborrat el fitxer del dispositiu».
- **Estats:** remesa avisada → enviada al banc.
- **Ajustos i interruptors:** `payments.sepa_creditor_identifier`; `PAYMENTS_LIVE_CHARGES_ALLOWED`.
- **Avisos i correus:** —
- **Registre d'activitat:** `payments.remittance.file_generated`, `payments.remittance.sent`.
- **Estat:** fictícia (banc de proves; el format real espera P-233).
- **Depèn de:** B-27; B-11.
- **Alimenta:** B-29; B-59.

<a id="b-29"></a>
### B-29 · Liquidar la remesa amb l'abonament del banc

- **Qui:** Tresorer (B3 i T4, veure i editar).
- **On:** Cobraments → Remeses i retornats → pestanya «Remeses» → remesa → «Casa l'abonament del banc» (`…/<id>/abonament/`).
- **Entra i surt:** entra la comissió del banc (si n'hi ha) i la línia de l'extracte que és l'abonament (de les candidates); en dos passos. Surt: cada quota pagada per domiciliació, l'ingrés al trànsit «Remeses SEPA», el rebut al soci, el soci actiu, la data d'últim cobrament del mandat, i la liquidació a la tresoreria conciliada amb la línia (comissions i traspàs al banc). Si no es pot casar, la pantalla en diu el motiu (des de la #1081).
- **Estats:** remesa enviada → liquidada; rebut inclòs → cobrat; càrrec pendent → pagat; línia de l'extracte → conciliada.
- **Ajustos i interruptors:** `PAYMENTS_LIVE_CHARGES_ALLOWED`.
- **Avisos i correus:** `pagament-confirmat` a cada soci.
- **Registre d'activitat:** `payments.remittance.settled`, `treasury.settlement_recorded`, `treasury.settlement_confirmed`, `treasury.income_recorded`.
- **Estat:** fictícia (banc de proves; com abona el banc, P-237).
- **Depèn de:** B-28; B-45; B-47 (una quota que és en una remesa enviada no es pot conciliar sola, des de la #1077); F-18 (text dels correus); B-11.
- **Alimenta:** B-02; B-06; B-25; B-37; B-30; B-31; B-42.

<a id="b-59"></a>
### B-59 · Anul·lar una remesa, amb motiu

- **Qui:** Tresorer (B3, veure i editar).
- **On:** des de la #1080 (ENC-081): Cobraments → Remeses i retornats → pestanya «Remeses» → remesa → «Anul·la la remesa» (`/gestio/pagaments/remeses/<id>/anulla/`).
- **Entra i surt:** entra el motiu (obligatori) i, si ja se n'ha descarregat el fitxer, la casella que diu que s'ha mirat al banc que no n'ha abonat cap part. Tot o res: la remesa queda anul·lada i cada quota continua pendent, es pot tornar a pagar o entrar en una remesa nova, i no gasta cap dels intents de domiciliació. La quota posterior d'un soci que mentrestant és de baixa s'anul·la (A-61). No es pot si el banc ja l'ha abonada, si algun rebut ja és cobrat o retornat, o si l'extracte té una línia oberta amb el seu import, que potser és l'abonament (una transferència proposada amb la seva referència no hi compta, des de la #1091). No mou cap diner: el fitxer que ja és al banc s'ha d'anul·lar allà. No es pot desfer.
- **Estats:** remesa esborrany, avisada o enviada → anul·lada; intent → fallit; rebut inclòs → exclòs; el càrrec continua pendent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** cap. Els avisos previs que encara eren a la cua ja no surten (#1091); qui ja l'ha rebut no rep res més, i la pantalla diu quants són.
- **Registre d'activitat:** `payments.remittance.cancelled` (amb el motiu, els rebuts i si s'ha mirat el banc).
- **Estat:** fictícia (banc de proves, com B-27 a B-29).
- **Depèn de:** B-27; B-28; B-45 (les línies de l'extracte).
- **Alimenta:** B-27; B-03; B-04; A-61 (la quota posterior d'una baixa).

<a id="b-30"></a>
### B-30 · Registrar un rebut retornat

- **Qui:** Tresorer i, des de la #1139, Administrador (B4, veure i editar).
- **On:** Cobraments → Remeses i retornats → pestanya «Retornats» (`/gestio/pagaments/retornats/`; abans s'hi entrava des de les remeses).
- **Entra i surt:** entra la referència del rebut, el codi de motiu del banc i la comissió. Tot o res: càrrec retornat, pagament anul·lat, sortida i comissió de retorn a la tresoreria, rebut anul·lat, avís a qui edita les quotes i, segons el codi, mandat bloquejat. Torna la proposta (reintent o alternativa); si no queda cap reintent, l'alternativa ja s'envia. Des de la #1081 (ENC-082), si el soci ja és de baixa i la quota és posterior, la quota s'anul·la i no se li envia res.
- **Estats:** càrrec pagat → retornat; rebut cobrat → retornat; mandat actiu → bloquejat (amb certs codis).
- **Ajustos i interruptors:** `payments.return_codes_retry` («AM04»); `payments.return_codes_block_mandate` («AC04, MD01»); `payments.max_direct_debit_attempts` (2). Els codis són provisionals fins que ho confirmi el banc (P-291).
- **Avisos i correus:** `alternativa-pagament` al soci, si no queda reintent; avís de quota retornada a qui edita les quotes (àrea A).
- **Registre d'activitat:** `payments.return.registered`, `charges.status_changed`, `treasury.return_recorded`, `payments.mandate.blocked`.
- **Estat:** funciona.
- **Depèn de:** B-29; A-61 (una baixa); F-18 (text dels correus); B-31.
- **Alimenta:** B-32; B-57 (l'alternativa ja enviada es pot reenviar); A (Quota retornada: avís; l'impagat és a mà); B-37; B-58 (un mandat bloquejat); B-21; B-42.

<a id="b-31"></a>
### B-31 · Importar el fitxer de retornats del banc

- **Qui:** Tresorer i, des de la #1139, Administrador (B4, veure i editar).
- **On:** Cobraments → Remeses i retornats → pestanya «Retornats» → «Importa el fitxer de retornats del banc» (`/gestio/pagaments/retornats/fitxer/`, `…/fitxer/confirma/`).
- **Entra i surt:** entra el fitxer pain.002 (fins a 1 MB, en memòria, no es desa); surt la previsualització (nous, ja registrats, amb error, sense codi conegut) i, en confirmar, cada rebut rebutjat es registra com a B-30. Tot o res. Des de la #1090, el missatge també diu què passa amb la quota de qui ja és de baixa.
- **Estats:** com B-30.
- **Ajustos i interruptors:** com B-30.
- **Avisos i correus:** com B-30.
- **Registre d'activitat:** `payments.returns_file.imported` (empremta i recompte).
- **Estat:** fictícia (banc de proves; el format real espera P-45 punt 5).
- **Depèn de:** B-29.
- **Alimenta:** B-30.

<a id="b-32"></a>
### B-32 · Decidir el reintent o l'alternativa d'un retornat

- **Qui:** Tresorer i, des de la #1139, Administrador (B4, veure i editar).
- **On:** Cobraments → Remeses i retornats → pestanya «Retornats» → «Per decidir» (`/gestio/pagaments/retornats/<rebut>/decisio/`).
- **Entra i surt:** el tresorer o l'administrador confirma o canvia la proposta, amb nota. Reintent: la quota torna a entrar a la remesa següent. Alternativa: el soci rep l'enllaç per pagar i, si el mandat s'ha bloquejat, el de signar-ne un de nou. Des de la #1081, si el soci ja és de baixa i la quota és posterior, queda anul·lada i no surt cap enllaç. Des de la #1188 (ENC-121), «Per decidir» té cerca (rebut, concepte, import, motiu, número de soci i, amb P4, el nom), dates del retorn i ordre; d'entrada, el retorn més recent primer. El nom, que abans no hi sortia, hi surt amb P4 i, des de la #1190, porta a la fitxa del soci.
- **Estats:** càrrec retornat → pendent, o anul·lat (la quota posterior d'una baixa).
- **Ajustos i interruptors:** `payments.max_direct_debit_attempts` (2).
- **Avisos i correus:** `alternativa-pagament` al soci (amb alternativa).
- **Registre d'activitat:** `payments.return.confirmed`, `charges.status_changed`.
- **Estat:** funciona.
- **Depèn de:** B-30; A-61 (una baixa); F-18 (text dels correus).
- **Alimenta:** B-27; B-03; B-15; B-57 (l'alternativa ja enviada es pot reenviar).

## Devolucions

<a id="b-33"></a>
### B-33 · Fer o descartar una devolució

- **Qui:** Tresorer i, des de la #1139, Administrador (B5, veure i editar). Des de la #1151 (decisió 096, P-1274), ningú no torna, descarta ni anul·la un càrrec seu: ho ha de fer una altra persona amb permís. Les propostes demanen també AC18 (activitats) o LC7 (llicències). El nom del pagador, només amb P4.
- **On:** des de la #895 (ENC-002): Cobraments → Pagaments → «Torna els diners» a la fila d'un intent pagat (`/gestio/pagaments/<pagament>/devolucio/`); i Cobraments → Devolucions (`/gestio/pagaments/devolucions/`), amb les propostes pendents del 02 (C-32; des de la #1098, el curs i cada reforç per separat) i del 06 (C-73), les devolucions que s'han quedat pendents i, des de la #1115, els càrrecs que ja no s'han de pagar, que aquí mateix s'anul·len (B-60); «Revisa» (`/gestio/pagaments/devolucions/<tipus>/<id>/`) porta a «Fes la devolució» i, en un formulari a part amb botó de perill i el seu propi motiu, «Descarta-la» (no es desfà; #897). Una devolució pendent avisa que cal comprovar al proveïdor o al banc que no s'ha fet.
- **Entra i surt:** entra el pagament, l'import (total o part, mai més del cobrat; des de la #905 no ve omplert), el motiu i una clau única (repetir-la no torna dues vegades). Abans de tornar res, «Torna els diners» ensenya el resum «Tornaràs X d'un pagament de Y» i només «Sí, torna els diners» la fa (#905). Des de la #1151 (decisió 096), «Sí, torna els diners» i «Fes la devolució» demanen cada vegada un codi TOTP nou, també en tornar a provar una devolució pendent; descartar-la, no. A «Revisa», l'error de motiu buit diu «Motiu de la devolució» o «Motiu per descartar-la», com el camp. Targeta, i Bizum si el proveïdor ho admet: pel proveïdor; la resta (transferència, domiciliació): qui fa la devolució torna els diners des del banc i aquí la registra. Surt la sortida a la tresoreria i, si és total, el càrrec anul·lat i el rebut anul·lat amb nota. Una devolució encallada es pot descartar amb motiu; si venia d'una proposta (C-32, C-73), des de la #1102 (ENC-099) la proposta es pot tornar a fer. Des de la #1115 (ENC-103), una proposta descartada es torna a obrir sola, amb el que queda per tornar, si després entra el pagament bo. Des de la #1117 (ENC-106, P-531 = B), també hi surt el lloguer pagat que es cancel·la, un per càrrec (C-85, apagada). Una que algú descarta mentre una altra persona la torna a provar no s'envia al proveïdor (#1102). La fitxa del pagament ensenya el pagat, el que queda per tornar i les devolucions fetes; no deixa tornar més del pagat. Des de la #988, la pantalla té l'enllaç «Torna als pagaments». Des de la #1188 (ENC-121), «Devolucions» és una sola taula, amb un filtre «Tipus» (activitat, llicència, pendent o càrrec que ja no s'ha de pagar), cerca (concepte, import; el nom amb P4; la referència amb T1), dates i ordre, i diu «N de M per decidir». Des de la #1190, el nom porta a la fitxa del soci. Des de la #1301 (P-1396 = D), hi surt també «Material d'una inscripció cancel·lada»: el càrrec sense pagar d'un material ja lliurat, que el tresorer anul·la amb un motiu (B-60; apagat, C-85).
- **Estats:** devolució pendent → feta o descartada; càrrec pagat → anul·lat (devolució total; la parcial el deixa pagat).
- **Ajustos i interruptors:** —
- **Avisos i correus:** des de la #1068 (ENC-070, P-229 = A), `devolucio-feta` al pagador, sense el motiu (text editable), i la devolució queda anotada al rebut (B-06). Des de la #1067 (P-251 = C), si es torna tota una quota, un avís i `avis-quota-tresorer` a qui edita les quotes: el soci i el carnet no canvien sols.
- **Registre d'activitat:** `payments.refunded`, `payments.refund_discarded`, `payments.refund_proposed_again`, `payments.own_charge_rejected` (l'intent amb un càrrec propi), `treasury.refund_recorded` i, si es torna tota una quota, `members.fee.treasurer_notified`.
- **Estat:** fictícia (proveïdor de pagaments de proves); la devolució d'una transferència o d'una domiciliació es fa al banc i aquí només es registra.
- **Depèn de:** F-18 (text dels correus); C-32 i C-73 (propostes de devolució d'activitats i de llicències); C-85 (les del material, apagada); A-71 (pagament d'un exsoci, a mà); B-01; B-12; B-61 (el botó de la fitxa).
- **Alimenta:** B-06 (l'anotació al rebut); A-78 (avís de quota tornada); B-37; B-15 (recompte de devolucions per decidir, des de la #970); B-60 (la taula dels càrrecs que ja no s'han de pagar); D-47 (factura rectificativa: la devolució no la crida; es fa a mà des de «Rectificatives», des de la #934, i és apagada amb la facturació); B-42; B-61 (els diners tornats).

<a id="b-60"></a>
### B-60 · Anul·lar un càrrec que ja no s'ha de pagar o un reforç sense pagar

- **Qui:** Tresorer i, des de la #1139, Administrador (B5, veure i editar). El nom del pagador, només amb P4. Ningú no anul·la un càrrec seu.
- **On:** des de la #1115 (ENC-103), Cobraments → Devolucions → la fila d'un càrrec que ja no s'ha de pagar (des de la #1188, a la mateixa taula que les altres) → «Revisa» (`/gestio/pagaments/devolucions/carrec/<càrrec>/`). Des de la #1116 (ENC-104), Cursos o Activitats → fitxa → Marge → «Reforços sense pagar» → «Anul·la'l» (`/gestio/pagaments/devolucions/reforc/<càrrec>/`), que des de la #1143 (ENC-169) s'obre en una finestra i després torna al marge; des de la #1125, aquesta pàgina marca «Cursos» al menú (abans, «Cursos i sortides»). Des de la #1301, «Material d'una inscripció cancel·lada», a la mateixa taula de «Devolucions» (`/gestio/pagaments/devolucions/material/<càrrec>/`; apagat, C-85).
- **Entra i surt:** entra el motiu, obligatori; el càrrec pendent queda anul·lat i no es mou cap diner. A «Devolucions» hi ha els que han tornat a pendent quan la inscripció, el reforç, la llicència o el lloguer ja era cancel·lat (P-1258 = A); en lloc d'anul·lar-lo, el tresorer hi pot casar la transferència bona (B-48) i en surt una proposta de devolució (B-33). Al marge, el d'un reforç confirmat que l'alumne no paga (P-1256 = A): després, el curs es pot tancar, i la inscripció i les classes no canvien. No es pot si hi ha un pagament en curs, «a revisar», una transferència per confirmar o el càrrec és en una remesa. El d'un material ja lliurat, quan la inscripció s'ha cancel·lat (P-1396 = D, decisió 140): només si és pendent i no hi ha cap pagament en curs.
- **Estats:** càrrec pendent → anul·lat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `charges.status_changed`, amb el motiu; `payments.own_charge_rejected`, si el càrrec és propi (des de la #1151).
- **Estat:** funciona.
- **Depèn de:** B-33; B-46 (una transferència per confirmar); B-50 i B-56 (el càrrec que torna a pendent); C-32, C-39, C-73 i C-85 (què s'ha cancel·lat, el reforç sense pagar o el material lliurat); D-10 (la pantalla del marge).
- **Alimenta:** B-01; B-15; C-17, C-91 i D-14 (el reforç o el material ja no impedeix tancar).

<a id="b-61"></a>
### B-61 · Fitxa d'un pagament

- **Qui:** Tresorer i Administrador (B6, veure i editar). El nom del pagador, qui l'ha registrat i la nota, només amb P4.
- **On:** des de la #1167 (ENC-131): Cobraments → Pagaments → el concepte (`/gestio/pagaments/<intent>/`); també des de l'apartat «Pagaments» de la fitxa del soci (A-49).
- **Entra i surt:** només lectura, en tres blocs. «Què i qui»: import, concepte, activitat o quota, persona, referència i número de rebut. «Què ha passat»: els passos amb la data i l'hora desades (creat, enviat, notificació rebuda, pagat, fallit o caducat, revisat, conciliat, diners tornats). «Altres intents»: els del mateix càrrec. Hi ha els botons que ja existien, amb els seus permisos: «Revisa» (B-13), «Reenvia l'enllaç» (B-57) i «Torna els diners» (B-33; mai en un càrrec propi). No hi surten dades de la targeta ni de l'IBAN, ni el contingut de les notificacions, ni els motius escrits a mà. Des de la #1227 (P-1294 = B), el rebut hi surt amb el número i «Veure el rebut» (`/gestio/pagaments/<intent>/rebut/`), que obre el mateix document que té qui paga, només de lectura (B-06). Des de la #1200, l'hora de cada pas surt en una columna, amb els segons.
- **Estats:** només lectura.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona (els intents i les notificacions, del proveïdor de proves).
- **Depèn de:** B-12; B-01; B-06 (el número de rebut); B-07 (les notificacions); B-13; B-33; B-47 (conciliat); A-49 (l'apartat «Pagaments» de la fitxa); A-93 (la fitxa d'un no soci).
- **Alimenta:** B-13; B-33; B-57 (els botons).

## Liquidacions del proveïdor

<a id="b-34"></a>
### B-34 · Importar les liquidacions del proveïdor

- **Qui:** El sistema (tasca diària `payments.import_settlements`, 04:50).
- **On:** Sense pantalla.
- **Entra i surt:** demana al proveïdor els abonaments dels últims 7 dies i els desa a la tresoreria (els repetits es descarten). Una operació que no és de cap cobrament conegut deixa la liquidació «a revisar»; una que no quadra no es desa i s'avisa.
- **Estats:** liquidació → rebuda o a revisar.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-liquidacio-rebutjada` a qui té T1 (un sol cop per liquidació).
- **Registre d'activitat:** `treasury.settlement_recorded`, `payments.settlement_rejected`.
- **Estat:** fictícia (proveïdor de pagaments de proves; com arriben, P-226).
- **Depèn de:** B-07 (els pagaments que liquida); F-18 (text dels correus).
- **Alimenta:** B-35; B-46; B-52.

<a id="b-35"></a>
### B-35 · Consultar les liquidacions del proveïdor

- **Qui:** Tresorer i Administrador (T1, veure). Des de la #1058 (ENC-068), confirmar-les ja no es fa aquí: només a Conciliació (B-47, B-49).
- **On:** Tresoreria → Comptes i saldos → «Mira les liquidacions» (`/gestio/tresoreria/liquidacions/`).
- **Entra i surt:** llista amb brut, comissions i net, i els problemes de les «a revisar» (sense noms). Una de rebuda porta l'enllaç «Ves a Conciliació»: es confirma amb la seva línia del banc (P-366 = B), i llavors s'apunten les comissions repartides per cobrament i el traspàs del net del trànsit al banc. Si el net del banc no hi coincideix, o si n'hi ha dues juntes, encara no es pot casar: es decidirà quan se sàpiga com paga el proveïdor (P-1237 = D, espera P-45).
- **Estats:** només lectura (la liquidació passa de rebuda a conciliada a B-47 o B-49).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (`treasury.settlement_confirmed`, en conciliar-la).
- **Estat:** fictícia (proveïdor de pagaments de proves).
- **Depèn de:** B-34; B-14; B-43.
- **Alimenta:** B-47; B-49.

## Tresoreria

<a id="b-36"></a>
### B-36 · Comptes i saldos

- **Qui:** Tresorer i Administrador (T1, veure i editar).
- **On:** Tresoreria → Comptes i saldos (`/gestio/tresoreria/`).
- **Entra i surt:** surt cada compte (banc, caixa, trànsit) amb el saldo calculat (no es desa enlloc) i, del banc, només els quatre darrers dígits. Accessos a traspàs, arqueig i liquidacions.
- **Estats:** només lectura.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** B-37; B-55; B-47; B-49.
- **Alimenta:** F (Dashboard: saldos de tresoreria).

<a id="b-37"></a>
### B-37 · Moviments

- **Qui:** Tresorer i Administrador (T1, veure i editar).
- **On:** Tresoreria → Moviments (`/gestio/tresoreria/moviments/`).
- **Entra i surt:** filtres (dates, compte, departament, centre de cost); surt la llista de moviments (ingressos, comissions, devolucions, retorns, traspassos, ajustos, contramoviments, despeses i altres ingressos), sense noms; un anul·lat hi continua, marcat. Qui pot registrar pagaments a mà hi obre el comprovant; si s'ha destruït passat el termini (D-53, apagada), hi diu «Document destruït» (#1130). Des de la #1176 (ENC-121), es busca pel concepte, l'import i la referència (la del proveïdor, només amb T9) i s'ordena per data, concepte o import.
- **Estats:** només lectura.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** B-42; B-40; B-41; B-39; B-56 (contramoviment); D (Despeses; Altres ingressos); B-33; B-16; B-29; B-30; B-47; B-49; D-53 (el document destruït; apagada).
- **Alimenta:** B-36; B-38; B-49; D (Marge real; Informes per departament; Factures); F-38 (la cerca global).

<a id="b-38"></a>
### B-38 · Exportar els moviments en CSV

- **Qui:** Tresorer i Administrador (T9, veure i editar).
- **On:** Tresoreria → Moviments → «Exporta» (`/gestio/tresoreria/moviments/exporta/`).
- **Entra i surt:** els mateixos filtres; surt un CSV per a la gestoria (data, compte, concepte, departament, centre de cost, entrada, sortida, referència), sense IBAN ni dades personals. Des de la #1176, el fitxer porta també el que s'ha buscat, i si un filtre no és vàlid torna l'error en lloc de baixar-ho tot. El registre diu quins filtres s'han fet servir, però no el text buscat.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.movements_exported` (filtres i files).
- **Estat:** funciona.
- **Depèn de:** B-37.
- **Alimenta:** —

<a id="b-39"></a>
### B-39 · Anul·lar un moviment amb motiu

- **Qui:** Tresorer i Administrador (T5, veure i editar).
- **On:** Tresoreria → Moviments → moviment → «Anul·la» (`/gestio/tresoreria/moviments/<id>/anulla/`).
- **Entra i surt:** entra el motiu; en dos passos. Surt un contramoviment de sentit contrari; l'original no es toca. Els ingressos de cobrament no s'anul·len així (es corregeixen amb una devolució, desfent la conciliació o, si es van registrar a mà, amb B-56, apagada); un període tancat no admet moviments.
- **Estats:** moviment vigent → anul·lat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.movement_reversed`.
- **Estat:** funciona.
- **Depèn de:** B-37; D (Tancament de períodes).
- **Alimenta:** B-36; B-37.

<a id="b-40"></a>
### B-40 · Traspàs entre comptes propis

- **Qui:** Tresorer i Administrador (T6, veure i editar).
- **On:** Tresoreria → Comptes i saldos → «Registra un traspàs» (`/gestio/tresoreria/traspas/`).
- **Entra i surt:** entra el compte d'origen i de destí, l'import, la data i el concepte; en dos passos (mostra els saldos). Surten dos moviments.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.transfer_recorded`.
- **Estat:** funciona.
- **Depèn de:** B-55.
- **Alimenta:** B-36; B-37; B-49.

<a id="b-41"></a>
### B-41 · Arqueig de caixa

- **Qui:** Tresorer i Administrador (T7, veure i editar).
- **On:** Tresoreria → Comptes i saldos → «Fes un arqueig de caixa» (`/gestio/tresoreria/arqueig/`).
- **Entra i surt:** entra el compte de caixa i l'import comptat; en dos passos mostra la diferència amb el saldo calculat i, si cal, l'ajust (a «General / Ajustos de caixa»).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.cash_counted`.
- **Estat:** funciona.
- **Depèn de:** B-55.
- **Alimenta:** B-36; B-37.

<a id="b-42"></a>
### B-42 · Apunts automàtics a la tresoreria

- **Qui:** El sistema (cap ruta del navegador hi arriba; els criden els cobraments, les devolucions, els retorns, les liquidacions i el mòdul 09).
- **On:** Sense pantalla (`apps/treasury/services.py`).
- **Entra i surt:** l'ingrés de cada cobrament confirmat (un sol cop per pagament), amb el departament i el centre de cost del càrrec, al compte que toca segons el mètode (trànsit del proveïdor, banc o caixa); la comissió coneguda; la devolució i el retorn com a sortides; i les despeses i els altres ingressos que registra el 09. Mai dins d'un període tancat.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.income_recorded`, `treasury.income_repeated`, `treasury.fee_recorded`, `treasury.fee_repeated`, `treasury.refund_recorded`, `treasury.return_recorded`, `treasury.expense_recorded`, `treasury.other_income_recorded`.
- **Estat:** funciona.
- **Depèn de:** B-07; B-13; B-16; B-29; B-30; B-33; B-47; D (Despeses; Altres ingressos; Tancament de períodes); B-48.
- **Alimenta:** B-37; D (Marge real).

<a id="b-43"></a>
### B-43 · Compte de trànsit del proveïdor

- **Qui:** El sistema (en cada `migrate`, amb el proveïdor configurat; el de «Remeses SEPA», en liquidar la primera remesa).
- **On:** Sense pantalla.
- **Entra i surt:** crea, si no existeix, el compte de trànsit on entren els cobraments del proveïdor fins que es liquiden.
- **Estats:** —
- **Ajustos i interruptors:** `PAYMENTS_PROVIDER`.
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.transit_account_created`.
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** B-42; B-35.

<a id="b-44"></a>
### B-44 · Referència de transferència d'un càrrec

- **Qui:** El sistema (la primera vegada que es demana).
- **On:** Sense pantalla pròpia; surt a la pantalla de pagament i als recordatoris.
- **Entra i surt:** una referència única per càrrec, `PREFIX-XXXXX-C`, amb un caràcter de control que detecta errors en copiar-la; no canvia mai. Si es canvia el prefix, les ja donades continuen valent: des de la #1058 (ENC-068, P-100 = B), la conciliació reconeix qualsevol prefix que s'hagi fet servir. Des de la #1176, amb el prefix buit la cerca ja no falla.
- **Estats:** —
- **Ajustos i interruptors:** `TRANSFER_REFERENCE_PREFIX` («CRIS»).
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.transfer_reference_created`.
- **Estat:** funciona.
- **Depèn de:** B-01.
- **Alimenta:** B-04; B-10; B-46.

## Extracte bancari i conciliació

<a id="b-45"></a>
### B-45 · Importar l'extracte bancari (i desfer-lo)

- **Qui:** Tresorer i, des de la #1139, Administrador (M9, veure i editar).
- **On:** Tresoreria → Extracte bancari (`/gestio/importacions/extracte/`, `…/confirma/`, `…/<lot>/desfes/`).
- **Entra i surt:** entra un fitxer CSV o Norma 43 (fins a 1 MB, en memòria; no es desa, només l'empremta). Primer, la previsualització (noves, duplicades, amb error); després confirmar (es poden excloure les errònies). Es tapa del concepte tot el que sembla un IBAN o un número de compte o targeta. Una línia que ja té el concepte buidat, passat el termini legal (D-53, apagada), surt amb «—» i, si es torna a importar, es reconeix igualment com a duplicada (#1112). Desfer, amb motiu, només si cap línia no està conciliada. Els últims 20 lots surten a la mateixa pantalla.
- **Estats:** lot confirmat → desfet.
- **Ajustos i interruptors:** `BANK_STATEMENT_CSV_PROFILE` (columnes «Data;Concepte;Import;Saldo», data dd/mm/aaaa, coma decimal; provisional fins que el banc doni el format, P-89, P-103).
- **Avisos i correus:** —
- **Registre d'activitat:** `core.bank_statement.preview`, `core.bank_statement.confirmed`, `core.bank_statement.undone`.
- **Estat:** funciona.
- **Depèn de:** D-53 (el concepte destruït; apagada).
- **Alimenta:** B-59 (una línia oberta amb l'import de la remesa n'atura l'anul·lació); B-46; B-29; B-48; B-49; D-53 (el concepte, passat el termini).

<a id="b-46"></a>
### B-46 · Propostes de conciliació

- **Qui:** El sistema (en confirmar o desfer un extracte, en confirmar una conciliació i abans de mostrar la conciliació).
- **On:** Sense pantalla pròpia; el resultat surt a B-47.
- **Entra i surt:** cada línia d'entrada amb referències vàlides (de qualsevol prefix que s'hagi donat, des de la #1058) de càrrecs pendents que en sumen l'import queda «proposada»; amb l'import net d'una sola liquidació del proveïdor, proposada amb la liquidació; les que no quadren (import diferent, càrrec no pendent, referència desconeguda o repetida, sense referència amb un sol càrrec del mateix import) van «a revisar». Una conciliació desfeta (B-50) deixa la línia «a revisar» i ja no es torna a proposar sola. Des de la #1227 (MAN-76), una línia per decidir d'un càrrec atura el pagament a mà encara que ningú no l'hagi anunciada (B-16).
- **Estats:** línia pendent → proposada o pendent a revisar.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.statement_line_state_changed`.
- **Estat:** funciona.
- **Depèn de:** B-45; B-44; B-34; B-50; B-04; B-51.
- **Alimenta:** B-14 i B-16 (el que l'extracte ja porta s'ha de decidir abans, des de la #1128); B-26 i B-27 (no tornen a cobrar el que ja té una transferència proposada, des de la #1091); B-13 i B-60 (una transferència per confirmar s'ha de decidir abans); B-47; B-49; B-52; B-51.

<a id="b-47"></a>
### B-47 · Confirmar una conciliació proposada

- **Qui:** Tresorer i, des de la #1139, Administrador la confirmen (T4, veure i editar) i la veuen (T1).
- **On:** Tresoreria → Conciliació → línia → «Confirma» (`/gestio/tresoreria/conciliacio/<línia>/confirma/`); amb una liquidació, «Revisa i confirma» (`…/<línia>/liquidacio/`).
- **Entra i surt:** cada càrrec passa a pagat amb un pagament per transferència (data de valor de la línia), l'ingrés al banc, el rebut i, si és quota, el soci actiu i el carnet. Amb una liquidació: comissions i traspàs del net (des de la #1058 és, amb B-49, l'únic lloc on es confirma). Des de la #1077 (ENC-080), si un dels càrrecs és en una remesa enviada al banc no es deixa confirmar: abans cal casar l'abonament de la remesa (B-29) o, des de la #1080, anul·lar-la (B-59). Des de la #1176 (ENC-121), les línies de «Conciliació» es busquen pel concepte, l'import, la referència i, amb P4, la persona; es filtren per dates i per estat, i s'ordenen. Des de la #1193 (ENC-132), qui pot conciliar hi té el bloc «Com es fa», que es plega, amb els tres passos: el que diu el banc, el que proposa la plataforma i el que confirma el tresorer. El navegador recorda si és plegat (E-19, a la política de galetes). Una línia sense proposta diu «Cap coincidència».
- **Estats:** línia proposada → conciliada; càrrec pendent → pagat; intent de transferència → pagat; liquidació rebuda → conciliada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `pagament-confirmat` al pagador.
- **Registre d'activitat:** `treasury.reconciliation_confirmed`, `charges.status_changed`, `treasury.income_recorded`; amb una liquidació, `treasury.settlement_confirmed`.
- **Estat:** funciona.
- **Depèn de:** B-46; B-35 (la liquidació); F-18 (text dels correus); B-10; B-04.
- **Alimenta:** B-29; B-36; B-37; B-02; B-06; B-42; B-50; B-15 (xifra «línies bancàries sense conciliar», des de la #892); B-61 (conciliat).

<a id="b-48"></a>
### B-48 · Casar a mà una línia amb càrrecs

- **Qui:** Tresorer i, des de la #1139, Administrador (T4, veure i editar).
- **On:** Tresoreria → Conciliació → línia → «Casa a mà» (`/gestio/tresoreria/conciliacio/<línia>/casa/`).
- **Entra i surt:** cerca de càrrecs pendents per referència o número de soci; es trien els que sumen exactament l'import de la línia i es confirma, amb un motiu obligatori des de la #1058 (P-337 = B), que queda al registre. Passa el mateix que a B-47, també el límit de les quotes que són en una remesa enviada al banc (des de la #1091). Dins d'aquest panell, el nom no porta a la fitxa del soci (#1190).
- **Estats:** línia pendent → conciliada; càrrec pendent → pagat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `pagament-confirmat` al pagador.
- **Registre d'activitat:** `treasury.reconciliation_confirmed`, `charges.status_changed`, `treasury.income_recorded`.
- **Estat:** funciona.
- **Depèn de:** B-45; B-52 (també des de «A revisar»); F-18 (text dels correus).
- **Alimenta:** B-02; B-06; B-42; B-50.

<a id="b-49"></a>
### B-49 · Casar una línia amb moviments o amb una liquidació

- **Qui:** Tresorer i, des de la #1139, Administrador (T4, veure i editar).
- **On:** Tresoreria → Conciliació → línia → «Casa amb moviments», i des de la #1058 també a «A revisar» (`/gestio/tresoreria/conciliacio/<línia>/moviments/`).
- **Entra i surt:** es trien moviments del banc que ja hi són (traspassos, despeses…) o una liquidació rebuda amb el net exacte; amb moviments no es mou cap diner i no es demana cap motiu (P-1238 = A); amb una liquidació, s'apunten les comissions i el traspàs, com a B-47.
- **Estats:** línia pendent → conciliada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.reconciliation_confirmed`.
- **Estat:** funciona.
- **Depèn de:** B-45; B-37; B-35; B-52; B-40; B-46.
- **Alimenta:** B-36; B-37; B-50; D (Tancament de períodes: les línies conciliades).

<a id="b-50"></a>
### B-50 · Desfer una conciliació

- **Qui:** Tresorer i, des de la #1139, Administrador (T4, veure i editar).
- **On:** Tresoreria → Conciliació → «Desfés» (`/gestio/tresoreria/conciliacio/desfes/<id>/`).
- **Entra i surt:** entra el motiu. Els càrrecs tornen a pendent, el pagament queda anul·lat, l'ingrés es compensa amb un contramoviment, l'intent de transferència es cancel·la i el rebut s'anul·la; amb una liquidació, torna a «rebuda». Des de la #1058 (P-113 = C), la línia queda «a revisar» amb el motiu «Conciliació desfeta» i no es torna a proposar sola: s'ha de casar a mà o excloure. No es toca el soci ni el carnet, però s'avisa qui edita les quotes i, des de la #1115 (ENC-103, P-1242 = A), qui gestiona la inscripció (també d'un reforç) o la llicència, com a B-56 (des de la #1255, només qui té AC5 en aquella activitat); d'un lloguer no s'avisa ningú ([MAN-70](../mancances.md#millora)). Si allò que pagava ja és cancel·lat, el càrrec que torna a pendent no el pot pagar ningú: el tresorer l'anul·la (B-60) o hi casa la transferència bona, i en surt una proposta de devolució. No s'esborra res.
- **Estats:** línia conciliada → pendent, a revisar; càrrec pagat → pendent (només transferència); rebut → anul·lat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** avís de transferència desfeta a qui edita les quotes (àrea A); `avis-pagament-anullat`, i un avís a la safata, a qui té AC5 (inscripcions i reforços) o LC5 (llicències).
- **Registre d'activitat:** `treasury.reconciliation_undone`, `charges.payment_cancelled`, `charges.status_changed`, `treasury.movement_reversed`, `payments.receipt_cancelled`.
- **Estat:** funciona.
- **Depèn de:** B-47; B-48; B-49.
- **Alimenta:** A (Quotes: avís de transferència desfeta); B-46; B-52; B-60; A-89 (l'avís a la safata); C-57 i C-67 (la inscripció o la llicència que cal decidir).

<a id="b-51"></a>
### B-51 · Excloure una línia de l'extracte (i desfer l'exclusió)

- **Qui:** Tresorer i, des de la #1139, Administrador (T8, veure i editar).
- **On:** Tresoreria → Conciliació → A revisar → «Exclou» (`/gestio/tresoreria/revisar/<línia>/excloure/`); desfer: `/gestio/tresoreria/conciliacio/<línia>/desfer-exclusio/`.
- **Entra i surt:** entra el motiu obligatori; la línia surt de la conciliació i de «a revisar» sense crear cap moviment ni tocar cap càrrec. Desfer-ho la torna a pendent. Passat el termini legal, el motiu es buida amb el concepte (D-53, apagada; #1130, P-1263 = A) i, des de la #1223 (MAN-83), també el que s'escriu en desfer l'exclusió.
- **Estats:** línia pendent o proposada → exclosa → pendent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.statement_line_excluded`, `treasury.statement_line_exclusion_undone`.
- **Estat:** funciona.
- **Depèn de:** B-46; B-52.
- **Alimenta:** B-52; B-46; D-53 (el concepte i el motiu, passat el termini).

<a id="b-52"></a>
### B-52 · Llista «a revisar» de la tresoreria

- **Qui:** Tresorer i Administrador (T10: veure-la; veure i editar per tancar una liquidació).
- **On:** Tresoreria → Conciliació → A revisar (`/gestio/tresoreria/revisar/`; tancar: `…/revisar/liquidacio/<id>/tanca/`).
- **Entra i surt:** les línies de l'extracte a revisar amb el motiu (sense el concepte; des de la #1058, també «Conciliació desfeta»), amb «Casa a mà», «Casa amb moviments» o «Exclou»; les liquidacions a revisar amb el problema i un enllaç als intents a revisar del 05b (B-12). Tancar una liquidació a revisar demana una nota; cap diner no es mou.
- **Estats:** liquidació a revisar → tancada (passa a «Tancades»).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.settlement_review_closed`.
- **Estat:** funciona.
- **Depèn de:** B-46; B-34; B-50; B-51.
- **Alimenta:** B-48; B-49; B-51.

## Estructura de la tresoreria

<a id="b-53"></a>
### B-53 · Departaments

- **Qui:** Administrador (M7, veure i editar).
- **On:** Tresoreria → Departaments, centres de cost i comptes (`/gestio/tresoreria/estructura/`, `…/departament/nou/`, `…/departament/<id>/`).
- **Entra i surt:** crear, reanomenar i desactivar departaments (centres de cost de tots els ingressos i despeses); «General» és del sistema i no es toca. Res no s'esborra. Una activitat conserva el departament i el centre de cost que ja tenia, encara que després es desactivin (C-10, #1228).
- **Estats:** departament actiu → desactivat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `departments.created`, `departments.renamed`, `departments.deactivated`.
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** B-01; B-54; D (Despeses; Altres ingressos; Informes per departament); A-92 (se'n pot crear un des del desplegable d'un formulari); C-10 (el departament que conserva); C-55 (el departament d'un document).

<a id="b-54"></a>
### B-54 · Centres de cost

- **Qui:** Administrador (T3, veure i editar; el Tresorer comença sense).
- **On:** Tresoreria → Departaments, centres de cost i comptes (`…/estructura/centre/nou/`, `…/centre/<id>/`).
- **Entra i surt:** crear (dins un departament actiu), reanomenar i desactivar. «General / Quotes de socis» i «General / Ajustos de caixa» són del sistema i no es toquen.
- **Estats:** centre actiu → desactivat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.cost_centre_created`, `treasury.cost_centre_renamed`, `treasury.cost_centre_deactivated`.
- **Estat:** funciona.
- **Depèn de:** B-53.
- **Alimenta:** B-01; B-42; D (Despeses; Ajuts); C-55.

<a id="b-55"></a>
### B-55 · Comptes de banc i de caixa

- **Qui:** Tresorer i Administrador (T2, veure i editar).
- **On:** Tresoreria → Departaments, centres de cost i comptes (`…/estructura/compte/nou/`, `…/compte/<id>/`).
- **Entra i surt:** crear (banc o caixa; del banc, només els quatre darrers dígits, mai l'IBAN), reanomenar i desactivar. Els de trànsit els crea el sistema (B-43).
- **Estats:** compte actiu → desactivat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `treasury.account_created`, `treasury.account_renamed`, `treasury.account_deactivated`.
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** B-16; B-36; B-40; B-41; D (Despeses; Altres ingressos; Ajuts: compte d'ingrés).

## Notes

- **Devolucions.** Des de la #895 (ENC-002) tenen pantalla: «Torna els diners» d'un pagament i la llista «Devolucions», que crida les decisions de devolució de les activitats (`activities.cancellation.decide_refund`, AC18) i de les llicències (`licences.services.decide_refund`, LC7). Només amb el proveïdor de proves. Des de la #1068, el pagador rep un correu i el rebut ensenya les devolucions fetes (P-229 = A). La devolució no crida la factura rectificativa del 09 (`invoicing.issue_rectification`): el tresorer la fa a mà des de «Rectificatives» ([D-47](d-despeses-marge-ajuts.md#d-47), #934), apagada amb la facturació.
- **Carnet físic i noms.** El concepte del càrrec d'un carnet físic porta el número de soci. Des de la #1227 (P-1295 = B), qui no té P4 hi llegeix només «Carnet físic» als pagaments, les devolucions, els enllaços per reenviar, les factures i els càrrecs de la conciliació, i no el pot buscar pel número. A «Moviments», al CSV i a la conciliació dels moviments, el número hi continua sortint (P-1286 = A, decisió 140; ho ha de confirmar el tresorer).
- **Permís B7.** «Reenviar l'alternativa de pagament o l'enllaç de pagament de qui no té compte» ja té pantalla ([B-57](#b-57)), des de la #978, i des de la #1068 un botó a la fitxa del soci. La Secretaria continua sense B7.
- **Quota pagada: dues vies.** L'activació del soci i el carnet en pagar una quota no passen per `charge.paid` sinó per una crida directa a `members.on_fee_paid` des de quatre punts del codi (`processing.pay`, que fan servir la notificació i les decisions del tresorer; el pagament a mà; la conciliació; i la remesa). Funciona, però si s'afegeix un camí de pagament nou s'ha de recordar de cridar-la.
- **Els esdeveniments `enrolment.cancelled` i `activity.cancelled`** existeixen però cap app no s'hi subscriu; les propostes de devolució es creen directament a les activitats. Es queda així (P-1082 = B, decisió 130).
- **Pagament a mà d'una inscripció o una llicència.** Des de la #967 (ENC-027), la fila de Participants (C-57) i la del llistat de llicències (C-67) hi porten, si el càrrec és pendent i qui mira té M14 (el tresorer i, des de la #1139, l'administrador); la pantalla és la de sempre ([B-16](#b-16)). La MAN-38 és resolta.
- **Corregir un pagament a mà.** Des de la #953 (ENC-017) es pot anul·lar amb motiu ([B-56](#b-56)), però és apagat fins que el propietari digui que sí. Mentrestant, un pagament registrat a mà per error només es pot corregir amb una devolució ([MAN-18](../mancances.md#important)). La P-333 ja té resposta (A, decisió 130: el càrrec torna a pendent). La P-1087 també (A, decisió 131): la inscripció o la llicència no canvien soles, i des de la #1067 en rep l'avís qui les gestiona. Des de la #1115 (P-1242 = A), desfer una transferència ja conciliada d'una inscripció o una llicència ([B-50](#b-50)) les avisa igual. I si la inscripció o la llicència ja era cancel·lada, el càrrec que torna a pendent no el pot pagar ningú (P-1258 = A): el tresorer l'anul·la amb motiu ([B-60](#b-60)) o hi casa la transferència bona.
- **Un pagament «a revisar» ho atura tot** (P-1249 = A, #1114): ni el soci, ni el convidat, ni el cobrament automàtic, ni el pagament a mà poden tornar a cobrar aquell càrrec fins que el tresorer el tanca ([B-13](#b-13)).
- **El rebut de la transferència i del pagament a mà** surt d'un senyal en desar el pagament, no de `charge.paid` (P-246, resposta A: es queda així).
- **Menú.** Des de la #1139 (ENC-130), l'Administrador té d'inici els mateixos permisos de diners que el Tresorer (retornats, devolucions, extracte, conciliació, pagaments a mà), menys les remeses: B3 és protegit i no es pot donar a ningú més que al Tresorer. Si el tresorer falta, ningú no pot fer remeses.
- **Interruptors i entorn de proves.** `MANDATE_SIGNING_ENABLED` és encès en local i al servidor de proves (`dev.py`, `staging.py`), de manera que a la demo la signatura i la campanya funcionen encara que a producció estiguin apagades. La transferència només s'ofereix si hi ha `CLUB_IBAN_TRANSFERENCIES`, que no té cap valor per defecte.
- **Pantalla amb tots els pagaments propis** (P-1123 A, #882): l'inici d'un no soci amb compte té «Els meus pagaments» (A-40); el soci hi té els pagaments recents. No hi ha cap altra pantalla amb tots els pagaments d'una persona: només la de cada càrrec i el seu rebut.
- **Mandats que ja no valen.** El titular i l'IBAN xifrat d'un mandat revocat, substituït o caducat ([B-20](#b-20), [B-25](#b-25)) es queden desats: la destrucció, sis anys després, és feta des de la #1041 ([B-58](#b-58), P-1077 = A) però apagada, i encendre-la demana el sí escrit del propietari i la confirmació del banc ([MAN-58](../mancances.md#millora)). El motiu que l'administració escriu en revocar un mandat el substitueix l'esborrat de la persona, des de la #1055 (P-1222 = A).
- **Càrrecs dins una remesa.** Des de la #1081 (ENC-082), un càrrec que és en una remesa no es pot anul·lar des de cap pantalla: primer s'anul·la la remesa ([B-59](#b-59)) o es decideix el retorn ([B-32](#b-32)).
- **Baixa i mètode de pagament.** Des de la #1044, la baixa revoca el mandat ([B-20](#b-20)). Des de la #1073, també esborra la targeta guardada (B-18; P-1224 = A); al proveïdor encara hi queda (P-299).
- **Textos dels correus.** Des de les #1035 i #1036 (ENC-018 c, P-383 = B), els textos de pagaments es canvien a Ajustos (F-18; el de l'avís previ de la targeta i el de la devolució feta, des de les #1073 i #1068); totes les dades que porten són obligatòries i no es poden treure. Es queden al codi l'enllaç de convidat i l'avís que ha canviat un mètode de pagament (F-16).
- **Imports a pantalla.** Des de les #1140 i #1158 (ENC-163), cada import s'escriu en un camp amb el símbol «€» a la vista: val «45», «45,5», «45.50», «1.234,50» o «45 €», i es veu com «1.234,50 €». Les dades continuen en cèntims, i els CSV i els fitxers del banc no canvien.
- **Qui torna diners.** Cap devolució no la fa qui en cobra: amb una sola persona amb B5, la d'un càrrec seu queda encallada fins que l'administrador dona el permís a algú més (P-1274 = A, resposta provisional del propietari, decisió 135; l'han de confirmar la junta i el tresorer).
- **Formats de banc provisionals.** L'extracte (CSV i Norma 43), el pain.008 i el pain.002 segueixen l'estàndard; el format del banc real és pendent (P-45, P-89, P-103, P-233, P-237, P-291).
