# D. Despeses, marge, ajuts i facturació

Part del [catàleg de funcionalitats](../cataleg.md). Llegit del codi de `master` 61874b39 (02/01/2027). Mòduls: 09 (marge, despeses i facturació) i el seu apartat d'ajuts (09A). Apps: `expenses`, `margins`, `grants`, `invoicing`.

Totes les pantalles d'administració d'aquesta àrea són al grup de menú **Despeses i ajuts** (Despeses, que des de la #965 és una sola entrada amb les pestanyes «Llistat», «Nova» i «Sense factura»; Altres ingressos, Factura manual —només amb la facturació encesa—, Hores de voluntariat, Informe per departament, Proveïdors i categories, Tancament de períodes, Convocatòries d'ajut, Calendari d'ajuts), excepte el marge d'una activitat, que s'obre des de la fitxa de l'activitat. Sense el permís, totes responen «no trobat». Els serveis tornen a comprovar el permís encara que la pantalla l'hagi comprovat.

## Despeses

<a id="d-01"></a>
### D-01 · Registrar una despesa

- **Qui:** Tresorer, Administrador i President (MG1, veure i editar). El Responsable de cursos i sortides té MG1 «només les seves activitats», però la pantalla i el servei demanen l'abast «tot»: no la pot fer (no li surt al menú).
- **On:** Despeses i ajuts → Despeses → pestanya «Nova» (`/gestio/despeses/nova/`), o el botó «Despesa nova» del llistat (la pestanya i el botó, des de la #965)
- **Entra i surt:** proveïdor (de la llista d'actius), número i data de la factura, categoria, descripció, import i IVA en euros (es desen en cèntims), departament. Surt una despesa «per pagar» i «sense factura»; amb MG2 torna a «Despeses sense factura» (D-02), sense, als documents de la despesa (D-03). La data pot ser d'un període tancat, però des de la #1077 (ENC-080) mai futura. Des de la #908, el número de factura és únic per proveïdor només entre les despeses vives: una de pagada es corregeix anul·lant-la i registrant-ne una de nova amb la mateixa factura (RN-M09-11).
- **Estats:** despesa nova «per pagar». No crea cap moviment a la tresoreria (això ho fa D-07).
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-despesa-sense-factura` a l'adreça de notificació de qui té MG2 amb edició (d'inici Tresorer i Administrador; P-473), només amb la referència interna.
- **Registre d'activitat:** `expenses.expense_recorded` (tots els camps).
- **Estat:** funciona.
- **Depèn de:** D-09 (cal almenys un proveïdor actiu; des de la #889 es crea des de l'app); D-50 (la còpia d'una anul·lada); B (Estructura: departaments i centres de cost); F-18 (text dels correus); A-92 («Afegeix-ne un de nou»: departament).
- **Alimenta:** D-53 (la data de l'última despesa); D-02; D-03; D-06; D-07; D-16; D-18 (llista de control); D-35; D-50.

<a id="d-02"></a>
### D-02 · Despeses sense factura

- **Qui:** Tresorer i Administrador (MG2, veure i editar). El botó «Despesa nova» (abans «Registra una despesa»; #965) només surt amb MG1.
- **On:** Despeses i ajuts → Despeses → pestanya «Sense factura» (`/gestio/despeses/sense-factura/`; la pestanya, des de la #965)
- **Entra i surt:** filtres per departament i, des de la #1199 (ENC-129), per la data de la factura; amb la data, l'import per departament continua sent el de tota la llista. Surt la llista de despeses vives (no anul·lades) sense factura o amb la factura marcada il·legible, la més antiga primer, amb el total i l'anell per departament; cada fila enllaça als documents (D-03).
- **Estats:** — (només lectura)
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** D-01; D-04; D-03.
- **Alimenta:** D-03; F (Dashboard: indicadors «Despeses sense factura» i el seu import, servei `without_invoice_totals`); F-29 (xifra «despeses sense factura» de la cua del tresorer); D-18.

<a id="d-03"></a>
### D-03 · Adjuntar la factura o el comprovant del banc d'una despesa

- **Qui:** la factura, qui té MG1 amb abast «tot» (Tresorer, Administrador, President); el comprovant del banc, qui té MG2 (Tresorer, Administrador). Obrir-los: només C5 (Tresorer i Junta, protegit per la 051; l'Administrador mai). Des de la #977, a més de C5 cal poder veure la despesa: el Tresorer, totes; la Junta, que no té MG1 ni MG2 i no arriba a aquesta pantalla, només les lligades a un ajut, des de la sol·licitud (D-35, P-1083 = A, decisió 130).
- **On:** Despeses sense factura → una despesa → Documents (`/gestio/despeses/<id>/documents/`); obrir el fitxer, la vista de fitxers privats (A).
- **Entra i surt:** un PDF, JPG o PNG. Es desa xifrat (fitxer privat «factura de despesa» o «comprovant del banc»). Si ja n'hi ha un de llegible, es rebutja; si l'anterior era il·legible, el substitueix i tanca la marca. Cada fitxer nou torna a demanar la còpia emmascarada (D-05).
- **Estats:** la despesa no canvia d'estat; surt de «sense factura» quan té factura llegible. Una despesa anul·lada no rep documents, ni tampoc una amb els documents destruïts (D-53, apagada): la pantalla hi diu «Document destruït».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.document_attached`; si substitueix un il·legible, `expenses.document_replaced`. Cada obertura del fitxer, al registre dels fitxers privats (A).
- **Estat:** funciona.
- **Depèn de:** D-53 (apagada: els destrueix); D-01; D-02 (l'enllaç de cada fila); D-50; A (Fitxers privats).
- **Alimenta:** D-53; D-02; D-35 (la columna «Documents»); D-14 (una despesa repartida sense factura bloqueja el tancament); D-18; D-36; D-04; D-05.

<a id="d-04"></a>
### D-04 · Marcar un document de despesa com a il·legible

- **Qui:** qui té MG2 i C5 alhora: d'inici, només el Tresorer.
- **On:** Documents d'una despesa (`/gestio/despeses/<id>/documents/`), acció «il·legible».
- **Entra i surt:** el motiu (obligatori). Es crea una marca d'il·legible (la despesa no es modifica); el document torna a comptar com a pendent.
- **Estats:** marca oberta fins que es puja un document nou (D-03).
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-document-illegible` a qui l'havia pujat (adreça de notificació dels seus comptes d'administrador actius), sense document ni enllaç.
- **Registre d'activitat:** `expenses.document_marked_illegible`.
- **Estat:** funciona.
- **Depèn de:** D-03; F-18 (text dels correus).
- **Alimenta:** D-02; D-36 (la despesa queda exclosa del paquet); D-44 (avís si era en un paquet enviat); D-51.

<a id="d-05"></a>
### D-05 · Còpia amb l'IBAN emmascarat o «no cal emmascarar»

- **Qui:** qui té MG2 i C5 alhora: d'inici, només el Tresorer.
- **On:** Documents d'una despesa (`/gestio/despeses/<id>/documents/`), accions «còpia emmascarada», «no cal» i «sí que cal».
- **Entra i surt:** el tresorer puja a mà la còpia amb l'IBAN tapat (la plataforma no el detecta sola, P-550), o marca que el document no porta dades bancàries de cap persona física (compte del club o d'una empresa). Estat del document: emmascarat, no cal o pendent.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.masked_copy_attached`; `expenses.masking_not_needed` (amb el valor anterior).
- **Estat:** funciona.
- **Depèn de:** D-03.
- **Alimenta:** D-36 (sense la còpia que cal, la despesa queda exclosa del paquet).

<a id="d-06"></a>
### D-06 · Corregir una despesa per pagar

- **Qui:** MG1 amb abast «tot» (Tresorer, Administrador, President).
- **On:** des de la #908: Despeses → fitxa → «Corregeix» (`/gestio/despeses/<id>/corregeix/`), només mentre és per pagar.
- **Entra i surt:** qualsevol camp de D-01 (la data, mai futura, des de la #1077); cada camp canviat queda al registre amb el valor anterior. Des de la #1223 (ENC-179, MAN-82), l'import no pot baixar del que la despesa ja té imputat a ajuts: la pantalla en diu la suma i, a qui pot veure els ajuts (AJ3), quins són.
- **Estats:** només «per pagar»; una de pagada o anul·lada no es toca (s'anul·la i se'n fa una de nova).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.expense_changed`.
- **Estat:** funciona.
- **Depèn de:** D-01; D-50; A-92 («Afegeix-ne un de nou»: departament); D-35 (el que ja té imputat a un ajut).
- **Alimenta:** D-07.

<a id="d-07"></a>
### D-07 · Pagar una despesa

- **Qui:** Tresorer i Administrador (MG2, veure i editar).
- **On:** des de la #908: Despeses → fitxa → «Paga» (`/gestio/despeses/<id>/`).
- **Entra i surt:** el compte de la tresoreria (banc o caixa actius) i la data de valor, que des de la #1080 (ENC-081) no pot ser futura. Tornar a enviar el formulari no la paga dues vegades. Surt un moviment de despesa a la tresoreria amb el mateix import, departament i centre de cost (el concepte no porta el nom del proveïdor). Dins un període tancat, la tresoreria ho rebutja i no es desa res.
- **Estats:** despesa «per pagar» → «pagada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.expense_paid`.
- **Estat:** funciona.
- **Depèn de:** D-01; D-06; D-50; D-20; B (Moviments: el servei de la tresoreria que crea el moviment de despesa).
- **Alimenta:** B (Moviments i conciliació); D-18 (despesa pagada sense conciliar); D-23 (les despeses compten per la data de valor del pagament); D-08.

<a id="d-08"></a>
### D-08 · Anul·lar una despesa

- **Qui:** Tresorer i Administrador (MG2, veure i editar).
- **On:** des de la #908: Despeses → fitxa → «Anul·la» (`/gestio/despeses/<id>/`).
- **Entra i surt:** el motiu (obligatori) i, si estava pagada, la data del contramoviment (per defecte avui; no pot ser d'un període tancat ni, des de la #1080, futura). Surt la fila d'anul·lació i, si estava pagada, el contramoviment a la tresoreria; el moviment original no canvia.
- **Estats:** «per pagar» o «pagada» → «anul·lada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** indirectament, D-44.
- **Registre d'activitat:** `expenses.expense_annulled` (amb el motiu).
- **Estat:** funciona.
- **Depèn de:** D-07; D-50; B (Anul·lar un moviment); D-20.
- **Alimenta:** B (Moviments); D-23 (es resta el dia de l'anul·lació, des de la #1095); D-44; D-10 (una despesa anul·lada deixa de comptar al marge; si s'anul·la quan el període de l'activitat ja ha acabat, es queda al marge recalculat i surt com a ajust posterior, des de la #1093).

<a id="d-09"></a>
### D-09 · Categories de despesa i proveïdors

- **Qui:** Tresorer i Administrador (MG14, veure i editar). Amb MG14 de consulta, només la llista.
- **On:** des de la #889 (ENC-009 a): Despeses i ajuts → Proveïdors i categories (`/gestio/despeses/proveidors-i-categories/`).
- **Entra i surt:** dues taules, i sota cadascuna el formulari per crear-ne un o corregir el triat; es desactiven i es reactiven, però no s'esborren (les despeses en depenen). Les categories inicials les crea la instal·lació (Embarcació, Aire, Lloguer, Instructor, Taxa, Instal·lacions, Altres); proveïdors, cap. Una categoria pot ser «lloguer de material» (és la factura del centre de lloguer al marge, D-10); només es tria en crear-la, perquè canviar-ho després canviaria el marge de despeses ja fetes (RN-M09-04). Un proveïdor amb les dades destruïdes (D-53, apagada) hi surt com «Dades destruïdes»: no es pot corregir ni tornar a activar.
- **Estats:** activa o inactiva (camp).
- **Ajustos i interruptors:** el llindar de marge baix, que MG14 també anomena, és un ajust que es canvia a Ajustos (D-12).
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.supplier_created`, `expenses.category_created`, `expenses.supplier_changed`, `expenses.category_changed` (amb el valor anterior), `expenses.catalogue_active_changed`.
- **Estat:** funciona.
- **Depèn de:** D-53 (apagada: la referència que substitueix el nom).
- **Alimenta:** D-01 (la llista de proveïdors i categories); D-11; D-13 (categoria de la llicència inclosa); D-53 (el NIF diu si és una persona).

<a id="d-50"></a>
### D-50 · Llista i fitxa de les despeses

- **Qui:** Tresorer, Administrador i President (MG1 «tot», veure i editar); Tresorer i Administrador (MG2, veure i editar; MG2 de consulta, només veure-la). Sense cap dels dos, «no trobat».
- **On:** des de la #908 (ENC-009 a2): Despeses i ajuts → Despeses → pestanya «Llistat» (`/gestio/despeses/`; la pestanya, des de la #965; fitxa `/gestio/despeses/<id>/`).
- **Entra i surt:** filtre per estat; surten totes les despeses amb el proveïdor, el departament, l'estat i l'import (sense paginar). El botó principal «Despesa nova» (D-01) només surt a qui en pot crear (MG1; #965). La fitxa ensenya les dades i porta a corregir-la (D-06, MG1), pagar-la (D-07) i anul·lar-la (D-08), amb MG2, i als documents (D-03). Des de la #925 ensenya el «Repartiment entre activitats» i què en queda al departament, i porta a repartir-la (D-16) a qui té MG3. D'una anul·lada, «Registra'n una de nova» obre D-01 amb les mateixes dades, també el número de factura.
- **Estats:** — (els canvis els fan D-06 a D-08)
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** D-01.
- **Alimenta:** D-01 (la còpia d'una anul·lada); D-03; D-06; D-07; D-08; D-16.

## Marge d'una activitat

<a id="d-10"></a>
### D-10 · Veure el marge d'una activitat (previst, real i congelat)

- **Qui:** Tresorer, Administrador i President (MG6, veure i editar); Junta (MG6, veure); Responsable de cursos i sortides (MG6, només les seves activitats).
- **On:** Cursos o Activitats → fitxa → «Marge de l'activitat» (`/gestio/marges/<id>/`). Des de la #1001 (ENC-045), també des de l'Informe per departament agrupat per activitat (D-23): és el camí de la Junta, que no pot obrir la fitxa.
- **Entra i surt:** surt, mentre l'activitat no és tancada, el marge **previst** (ingressos de les inscripcions vives, costos previstos o reals per categoria, lloguer del centre o la seva estimació, cost de material, que des de la #1275 surt sol, C-15: la línia es diu «Lloguer de material» i avisa si hi falta algun cost) i, si ja és finalitzada, el **real** que es congelaria (ingressos de la tresoreria menys devolucions i retornats, comissions, repartiments, cost d'ús del material, participants). Des de la #1088 (ENC-088), tots dos compten també els reforços (al previst, els confirmats de qui continua inscrit, #1098; al real, els pagats), les comissions que el banc ja ha cobrat i els altres ingressos de l'activitat (un patrocini, D-21; el material cobrat al participant, apagat, C-85). Des de la #1083 (ENC-084), una activitat cancel·lada ensenya el real. Tancada: el marge congelat, la data i els «ajustos posteriors», que des de la #1089 (ENC-089) inclouen el que s'ha anul·lat després de tancar. Amb el període reobert, també la llista «Moviments tardans», els que han entrat després de la fi del període i no compten al marge recalculat. Des de la #1095 (ENC-094), els ajustos posteriors surten també a l'informe per departament (D-23). Percentatge amb un decimal i marge per participant. Des de la #1116 (ENC-104, P-1256 = A), qui té B5 (el Tresorer i, des de la #1139, l'Administrador) hi veu també «Reforços sense pagar», amb «Anul·la'l» a cada càrrec (B-60), en una finestra des de la #1143; el nom de l'alumne, només amb P4. Des de la #1294 (P-1364 = B, decisió 140), una activitat sense cap inscripció ensenya el «Marge previst si s'omple»: els ingressos i els costos de totes les places, al preu de soci.
- **Estats:** — (només lectura)
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C (Inscripcions: preus i estats de les inscripcions vives); C (Passar llista: participants); C-15 (el cost de material previst); C-90 (el cost real); C-107 (els costos i els preus canviats); B (Moviments: ingressos, devolucions, retornats i comissions dels cobraments de les inscripcions); D-11; D-13; D-15 (el marge recalculat); D-16; D-08; D-21 (els ingressos de l'activitat); C-39 (els reforços); D-23 (l'enllaç).
- **Alimenta:** B-60 (anul·lar un reforç sense pagar); D-12; D-14; D-23 (els ajustos posteriors).

<a id="d-11"></a>
### D-11 · Costos previstos d'una activitat

- **Qui:** Tresorer i Administrador (MG5, veure i editar); Responsable de cursos i sortides (MG5, només les seves activitats).
- **On:** fitxa del marge (`/gestio/marges/<id>/`), formulari «Costos previstos» (desa a `/gestio/marges/<id>/previst/`).
- **Entra i surt:** categoria i import previst en euros (un per categoria; tornar-lo a desar el substitueix). Esborrar-ne un: servei fet sense botó.
- **Estats:** només mentre l'activitat no és tancada econòmicament.
- **Ajustos i interruptors:** —
- **Avisos i correus:** pot disparar D-12.
- **Registre d'activitat:** `margins.planned_cost_set` (amb el valor anterior); `margins.planned_cost_removed` (servei sense pantalla).
- **Estat:** funciona.
- **Depèn de:** D-09.
- **Alimenta:** D-10; D-12.

<a id="d-12"></a>
### D-12 · Avís de marge baix o de tancada sense inscrits

- **Qui:** El sistema, en desar un cost previst (D-11) o el de la llicència inclosa (D-13) i, des de la #1313, en tancar les inscripcions, a mà (C-12) o quan arriba la data (C-18).
- **On:** —
- **Entra i surt:** si el marge previst queda per sota del llindar i no és el mateix marge de l'últim avís, desa un avís (només afegir) i envia el correu. Des de la #1275 (ENC-149), si no se sap el cost d'algun material, l'avís ho diu: «falta el cost de…» (C-15). Des de la #1294, si encara no hi ha cap inscripció, l'avís diu «si s'omple». Des de la #1313 (P-1397 = B, decisió 141), també es mira en tancar les inscripcions; si el marge previst no ha canviat, l'avís no es repeteix. **Tancada sense inscrits:** des de la #1362 (P-1354 = B, decisió 142), si es tanquen sense cap inscripció viva, el marge no es mira. Si l'activitat ja té algun cost, previst o fet, un altre avís diu que s'ha tancat sense cap inscrit i quins costos té: un de sol per activitat, encara que es reobri i es torni a tancar. Sense cap cost, no en surt cap. El material que només es gastaria si s'omplís no hi compta (P-1425 = A, resposta provisional del propietari, decisió 143). **Si l'avís falla:** des de la #1367, si algun dels dos avisos no es pot posar a la cua, les inscripcions es tanquen igualment i l'avís es torna a provar durant unes 24 hores; surt una sola vegada. Si l'activitat s'ha reobert, es mira quan es torni a tancar; si s'ha cancel·lat o ja té el marge tancat, no s'envia. Si tampoc no surt en aquest temps, l'avís es perd i ningú no en rep cap notícia. Un error en calcular el marge sí que atura el tancament ([MAN-92](../mancances.md#millora)).
- **Estats:** —
- **Ajustos i interruptors:** `margin.low_margin_threshold_cents` (llindar; 0 € d'inici; l'editen Tresorer i Administrador a Ajustos → Marges i períodes).
- **Avisos i correus:** `avis-marge-baix` o `avis-sense-inscrits`, al responsable de l'activitat i a qui té MG2 (Tresorer i Administrador). Des de la #984 (ENC-035 a), el mateix avís, amb el marge previst i el llindar (o, sense inscrits, els costos), arriba també a la safata (A-89) dels seus comptes d'administrador, encara que no tinguin correu de notificació; hi porta l'enllaç al marge si el compte el pot veure (MG6). Un responsable sense compte d'administrador només rep el correu.
- **Registre d'activitat:** `margins.low_margin_alert_sent`, `margins.no_enrolments_alert_sent`.
- **Estat:** funciona.
- **Depèn de:** D-10; D-11; D-13; F (Ajustos); F-18 (text dels correus); C-15 (el marge «si s'omple»); C-12 i C-18 (en tancar inscripcions).
- **Alimenta:** A-89 (l'avís a la safata).

<a id="d-13"></a>
### D-13 · Cost previst de la primera llicència inclosa en un curs

- **Qui:** El sistema, quan les activitats avisen que s'ha creat una llicència inclosa al curs (esdeveniment intern `first_licence_included`).
- **On:** —
- **Entra i surt:** suma el preu de la federació de la llicència (versió vigent el dia d'inici) al cost previst de l'activitat, a la categoria de l'ajust. Si l'activitat és tancada o l'ajust no té categoria, no toca res i ho deixa al registre perquè ho vegi el tresorer.
- **Estats:** —
- **Ajustos i interruptors:** `activities.included_licence_expense_category` (quina categoria de despesa; si és buit, no se suma res).
- **Avisos i correus:** pot disparar D-12.
- **Registre d'activitat:** `margins.planned_cost_set` (motiu «llicència inclosa») o, si no es pot, l'acció «cost no previst» de les activitats.
- **Estat:** funciona.
- **Depèn de:** C (Primera llicència inclosa en un curs); C (Preus de llicència); D-09.
- **Alimenta:** D-10; D-12.

<a id="d-14"></a>
### D-14 · Tancar econòmicament una activitat (congelar el marge)

- **Qui:** Tresorer i Administrador (MG7, veure i editar).
- **On:** fitxa del marge (`/gestio/marges/<id>/`), «Tanca l'activitat» (`/gestio/marges/<id>/tanca/`)
- **Entra i surt:** cap dada. Des de la #1083 (ENC-084), també es tanca una activitat cancel·lada, amb la pèrdua. La pantalla mostra els motius que ho impedeixen: inscripcions pendents de pagament, places ofertes sense resposta, propostes de devolució pendents, reforços sense pagar (el tresorer els pot anul·lar allà mateix, B-60, des de la #1116), material pendent (C) i despeses repartides a l'activitat sense factura. Si no n'hi ha, es calcula el marge real i es congela (fila que no es modifica).
- **Estats:** activitat «feta» → «tancada econòmicament» (no es torna a obrir des d'aquí). Una de cancel·lada continua «cancel·lada», amb el marge congelat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `margins.activity_closed`, i el de les activitats en marcar-la tancada.
- **Estat:** funciona.
- **Depèn de:** D-10; B-60 (un reforç sense pagar anul·lat); D-03; C-13; C (Cancel·lacions i propostes de devolució; Material pendent; finalitzar l'activitat); D-16 (una despesa repartida sense factura el bloqueja).
- **Alimenta:** D-15; D-16 (el que arriba després s'hi reparteix com a ajust posterior, amb confirmació); D-18; D-23; F (Dashboard: «Marge de les activitats realitzades»).

<a id="d-15"></a>
### D-15 · Recalcular el marge d'una activitat d'un període reobert

- **Qui:** Tresorer i Administrador (MG7, veure i editar).
- **On:** des de la #1089 (ENC-089): fitxa del marge (`/gestio/marges/<id>/`) → «Recalcula el marge» (`/gestio/marges/<id>/recalcula/`). Només hi surt mentre el període del tancament és reobert (D-19).
- **Entra i surt:** la casella «He corregit l'error i vull substituir el marge congelat» (obligatòria). Surt un marge congelat nou que substitueix l'anterior, amb el motiu de la reobertura. Compta el que va entrar fins a l'últim dia del període; els moviments que van arribar tard surten a part, a la fitxa. El marge anterior es conserva.
- **Estats:** el marge anterior queda «substituït».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `margins.margin_recomputed`.
- **Estat:** funciona.
- **Depèn de:** D-14; D-19.
- **Alimenta:** D-10; D-23.

<a id="d-16"></a>
### D-16 · Repartir una despesa entre activitats

- **Qui:** Tresorer i Administrador (MG3, veure i editar).
- **On:** des de la #925 (ENC-009 c): Despeses i ajuts → Despeses → fitxa → «Reparteix entre activitats» (`/gestio/despeses/<id>/reparteix/`). El President veu la fitxa i el repartiment, però no el pot fer.
- **Entra i surt:** primer, les activitats (obertes, amb les inscripcions tancades, en curs o fetes i, des de la #1083, ENC-084, les cancel·lades sense tancar, marcades «cancel·lada»; mai esborranys ni tancades econòmicament, tret que el seu període sigui reobert, des de la #1093, ENC-093). Des de la #1097 (ENC-096), una factura que arriba tard també es pot repartir a una activitat ja tancada: surten a part, plegades, i cal marcar una casella, perquè el marge tancat no canvia i l'import surt com a ajust posterior. Un repartiment així ja no es pot canviar: s'anul·la la despesa i es registra de nou. També es tria el criteri: per participants (assistents o, sense llista, confirmades), a parts iguals o a mà. Després, els imports proposats, que es poden corregir (llavors queda «a mà»). Els cèntims sobrants van a les activitats amb més participants. La suma no pot passar de l'import; el que no es reparteix queda al departament. Tornar a repartir substitueix l'anterior (des de la #1095, una activitat que ja hi era conserva la data del primer repartiment), excepte si alguna part ja és d'una activitat tancada i el seu període no és reobert. Una despesa anul·lada no es reparteix.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.expense_allocated` (repartiment anterior i nou).
- **Estat:** funciona.
- **Depèn de:** D-01; D-50; D-19 (un període reobert); C (Passar llista: participants); D-14.
- **Alimenta:** D-10 (costos reals i factura del centre de lloguer); D-14 (bloqueig per factura); D-23; D-18.

## Períodes

<a id="d-17"></a>
### D-17 · Crear el període següent (o el primer)

- **Qui:** Tresorer i Administrador (MG11, veure i editar).
- **On:** Despeses i ajuts → Tancament de períodes (`/gestio/marges/periodes/`), «crea» (`/gestio/marges/periodes/nou/`)
- **Entra i surt:** el primer, el dia que comença; els següents, sols: l'endemà del darrer, amb la durada de l'ajust en aquell moment. No se'n crea cap mentre el darrer encara no ha començat.
- **Estats:** període nou «obert».
- **Ajustos i interruptors:** `margin.period_length` (mensual d'inici, o trimestral; l'editen el Tresorer i, des de la #1139, l'Administrador; només afecta els períodes nous).
- **Avisos i correus:** —
- **Registre d'activitat:** `margins.period_created`.
- **Estat:** funciona.
- **Depèn de:** F (Ajustos).
- **Alimenta:** D-18.

<a id="d-18"></a>
### D-18 · Tancar un període amb la llista de control

- **Qui:** Tresorer i Administrador (MG11, veure i editar). Veure la pantalla: MG11.
- **On:** Despeses i ajuts → Tancament de períodes (`/gestio/marges/periodes/`), «tanca» (`/gestio/marges/periodes/<id>/tanca/`)
- **Entra i surt:** la llista de control del primer període obert: línies de l'extracte sense conciliar, activitats fetes sense tancar (des de la #1107, ENC-109, P-1250 = B, també les d'un període anterior; una d'acabada que ningú no ha marcat com a feta no hi surt) i, des de les #1083 i #1093 (ENC-084 i ENC-093), les cancel·lades sense tancar que tenen algun diner propi (despesa, cobrament, devolució, comissió o ingrés), també d'un període anterior, despeses sense factura, despeses pagades sense conciliar, factures fallides (es tornen a demanar cada dia, D-48; des de la #1025 la pantalla enllaça «Factures fallides», on se'n pot tancar una, D-52) i el que el període anterior hi va portar. Cada element es resol o es porta al període següent amb un motiu; sense motiu, no es tanca. Es tanquen per ordre.
- **Estats:** període «obert» → «tancat».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `margins.period_closed` (amb les excepcions i els motius).
- **Estat:** funciona.
- **Depèn de:** D-17; D-02; D-07; D-14; D-16; D-21; D-45; B (Conciliació i extracte bancari); D-01; D-03; D-46; D-48; D-52 (una de tancada ja no hi surt).
- **Alimenta:** D-20; D-52 (l'enllaç); D-19.

<a id="d-19"></a>
### D-19 · Reobrir el darrer període tancat

- **Qui:** Administrador (MG12, protegit: no es pot donar a cap altre rol).
- **On:** Tancament de períodes (`/gestio/marges/periodes/`), «reobre» (`/gestio/marges/periodes/<id>/reobre/`)
- **Entra i surt:** el motiu (obligatori). Només el darrer tancat.
- **Estats:** període «tancat» → «obert».
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-reobertura-periode` al Tresorer i a la Junta (comptes d'administrador actius amb aquests rols), amb el període i el motiu.
- **Registre d'activitat:** `margins.period_reopened`.
- **Estat:** funciona.
- **Depèn de:** D-18; F-18 (text dels correus).
- **Alimenta:** D-15; D-16 i D-21 (les activitats del període tornen a sortir a la llista, des de la #1093); D-20.

<a id="d-20"></a>
### D-20 · Bloquejar moviments en un període tancat

- **Qui:** El sistema: la tresoreria ho pregunta abans de crear cada moviment.
- **On:** —
- **Entra i surt:** l'últim dia tancat. Els moviments del 09 (despeses, altres ingressos) i les anul·lacions manuals amb data fins aquell dia es rebutgen; els d'origen extern (proveïdor de pagaments, banc) entren al període obert amb la data original apuntada.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** D-18; D-19.
- **Alimenta:** B (Moviments: tot moviment nou); D-07; D-08; D-21; D-34.

## Altres ingressos, voluntariat i informes

<a id="d-21"></a>
### D-21 · Registrar un altre ingrés (patrocini, donatiu, ajut o un altre)

- **Qui:** Tresorer i Administrador (MG4, veure i editar).
- **On:** des de la #920 (ENC-009 b): Despeses i ajuts → Altres ingressos (`/gestio/despeses/ingressos/`; amb MG4 de consulta, només la llista). L'ingrés d'un ajut lligat a una sol·licitud es registra a la sol·licitud (D-34) i aquí no s'ofereix.
- **Entra i surt:** tipus (patrocini, donatiu o un altre), pagador, import, compte, data de valor, departament i, si cal, centre de cost. Si qui paga és una persona, el pagador és «Anònim» (cap nom de persona). Surt un moviment «altres ingressos» a la tresoreria (sense el pagador al concepte) i la fila de l'ingrés a la llista. Des de la #1088 (ENC-088), «Activitat, si és per a una» el lliga a una activitat: compta al seu marge i la llista en diu el nom. Un ajut, mai. Una activitat ja tancada econòmicament no surt a la llista, tret que el seu període sigui reobert (#1093); des de la #1097 (ENC-096), es tria a part, amb una casella, i l'import surt com a ajust posterior. Per corregir-ne un, s'anul·la el moviment (B-39) i es torna a registrar. Amb la data en un període tancat no es desa res i, des de la #1101 (ENC-098), tampoc amb una data futura. Des de la #975, dos clics al botó només registren un ingrés. Passat el termini legal, el pagador passa a ser una referència («PAG-0007») i, des de la #1130, el document de l'ingrés es destrueix (D-53, apagada).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.other_income_recorded`.
- **Estat:** funciona.
- **Depèn de:** D-20; D-19 (un període reobert); C (Activitats); B (Moviments: el servei que crea l'ingrés); A-92 («Afegeix-ne un de nou»: departament).
- **Alimenta:** B (Moviments); D-10 (el d'una activitat); D-18; D-23; D-53 (el pagador i el document, passat el termini).

<a id="d-22"></a>
### D-22 · Hores de voluntariat

- **Qui:** Tresorer i Administrador (MG13, veure i editar).
- **On:** des de la #932 (ENC-009 e): Despeses i ajuts → Hores de voluntariat (`/gestio/despeses/voluntariat/`).
- **Entra i surt:** data, hores (fins a 999,99), funció (mai el nom de la persona), departament i descripció → la fila a la llista, amb el total d'hores. Sense valor en euros.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.volunteer_hours_recorded`.
- **Estat:** funciona.
- **Depèn de:** B (Estructura: departaments); A-92 («Afegeix-ne un de nou»: departament).
- **Alimenta:** — (cap informe les llegeix; només en surt el total a la mateixa pantalla).

<a id="d-23"></a>
### D-23 · Informes per departament, subtipus i projecte

- **Qui:** Tresorer i Administrador (MG8, veure i editar); Junta (MG8, veure).
- **On:** des de la #929 (ENC-009 d): Despeses i ajuts → Informe per departament (`/gestio/marges/informe/`), amb la descàrrega en CSV. Les xifres surten també al dashboard (F), amb el seu permís.
- **Entra i surt:** departament, dates i agrupació (activitat, subtipus o projecte). Surt la suma dels marges congelats de les activitats tancades dins el període, les despeses pagades sense activitat, els ajuts i els altres ingressos, i el total; des de la #1088, un ingrés lligat a una activitat ja és al seu marge i no s'hi repeteix, i un d'anul·lat resta el dia que s'anul·la; el CSV en cèntims, protegit contra fórmules. Agrupat per activitat, des de la #1001 cada nom porta al marge d'aquella activitat (D-10), només a qui té MG6. Des de la #1095 (ENC-094), la línia «Ajustos posteriors», a la pantalla i al CSV, compta al total el que entra dins el període per a una activitat que ja era tancada: devolucions, retorns, comissions, cobraments i ingressos, per la data de valor; una factura tardana, el dia que es reparteix (P-1252 = A), i una anul·lació, el dia que es fa. Una despesa anul·lada es queda al període on es va pagar i es resta el dia que s'anul·la. La part repartida a una activitat es treu de les despeses sense activitat el dia que es reparteix, si és després de pagar-la: repartir una factura vella no canvia l'informe d'un mes tancat. Límit conegut: corregir un repartiment fet en un mes que ja és tancat, mentre l'activitat és oberta, sí que el canvia.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** D-07; D-08 (les anul·lacions); D-10 (els ajustos posteriors); D-14; D-15; D-16; D-21; D-34; F-01 (l'enllaç de cada departament).
- **Alimenta:** D-10 (l'enllaç); F (Dashboard: marge de les activitats realitzades, ingressos i despeses per departament); D-54 (els mateixos imports).

<a id="d-54"></a>
### D-54 · Finances per àmbit

- **Qui:** Tresorer i Administrador (MG8, veure i editar); Junta (MG8, veure). Ningú no hi edita res.
- **On:** Despeses i ajuts → Finances per àmbit, després d'«Informe per departament» (`/gestio/marges/finances/`). Des de les #1316 i #1337 (ENC-166).
- **Entra i surt:** entren el període, un departament si es vol, i com es reparteix: per departament, tipus, subtipus, projecte o activitat. Surten, per a cada part, els ingressos, els costos, els ajustos posteriors i el benefici de les activitats tancades, a més dels ajuts i dels imports sense activitat. Es marquen les parts que es volen sumar. Un anell reparteix els costos; si algun cost és negatiu, no surt. Són els mateixos imports que els de l'informe (D-23).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** D-23 (els mateixos imports).
- **Alimenta:** —

## Ajuts: convocatòries

<a id="d-24"></a>
### D-24 · Llista de convocatòries d'ajut

- **Qui:** Tresorer, Junta i Administrador (AJ3, veure i editar). President, no.
- **On:** Despeses i ajuts → Convocatòries d'ajut (`/gestio/ajuts/`)
- **Entra i surt:** la llista, de la que tanca més tard a la que no té tancament, amb les sol·licituds i l'estat de cadascuna; botons «Convocatòria nova» (amb AJ1) i «Calendari d'ajuts». Des de la #977, «Registre d'activitat» per a qui té AJ11 (Tresorer i Administrador): el Tresorer hi veu només les entrades dels ajuts (A-22).
- **Estats:** — (només lectura)
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** des de la #1090 (ENC-090), un intent d'obrir la pantalla sense permís (`grants.access_denied`).
- **Estat:** funciona.
- **Depèn de:** D-25.
- **Alimenta:** D-25; D-28; D-42; A-22 (el registre dels ajuts).

<a id="d-25"></a>
### D-25 · Crear o editar una convocatòria

- **Qui:** Tresorer, Junta i Administrador (AJ1, veure i editar).
- **On:** Convocatòries d'ajut → «Convocatòria nova» (`/gestio/ajuts/convocatories/nova/`) o fitxa → «Edita» (`/gestio/ajuts/convocatories/<id>/edita/`); fitxa a `/gestio/ajuts/convocatories/<id>/`.
- **Entra i surt:** organisme, nom, edició, dates d'obertura i tancament, import màxim, enllaç a les bases, requisits, dies màxims de resolució, període de despeses subvencionables, data de justificació, format, dies per esmenar, si accepta còpies emmascarades, i els documents requerits (un per línia). La còpia de les bases com a fitxer no es pot desar encara. Les sol·licituds que ja hi ha no canvien de documents.
- **Estats:** convocatòria nova amb elegibilitat «pendent de revisar».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.call_created`; `grants.call_changed` (cada camp amb el valor anterior); un intent sense permís, `grants.access_denied` (#1090).
- **Estat:** funciona.
- **Depèn de:** D-24 i D-26.
- **Alimenta:** D-26; D-27; D-28; D-36 (accepta còpies); D-42; D-43; D-24.

<a id="d-26"></a>
### D-26 · Copiar una convocatòria a l'edició següent

- **Qui:** Tresorer, Junta i Administrador (AJ1, veure i editar).
- **On:** fitxa de la convocatòria → «Copia» (`/gestio/ajuts/convocatories/<id>/copia/`); obre l'edició de la còpia.
- **Entra i surt:** una convocatòria nova amb tot menys les dates i la revisió d'elegibilitat, enllaçada a l'edició anterior, amb els mateixos documents requerits.
- **Estats:** elegibilitat «pendent de revisar».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.call_copied`.
- **Estat:** funciona.
- **Depèn de:** D-25.
- **Alimenta:** D-25; D-40.

<a id="d-27"></a>
### D-27 · Revisar l'elegibilitat d'una convocatòria

- **Qui:** Tresorer, Junta i Administrador (AJ2, veure i editar).
- **On:** fitxa de la convocatòria, formulari d'elegibilitat (`/gestio/ajuts/convocatories/<id>/elegibilitat/`)
- **Entra i surt:** elegible o no elegible, i les notes (obligatòries).
- **Estats:** convocatòria «pendent de revisar» → «elegible» o «no elegible». Si no és elegible, les sol·licituds «detectada» o «en preparació» passen a «tancada» amb el motiu.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.eligibility_reviewed`; i `grants.application_transitioned` per a cada sol·licitud tancada; un intent sense permís, `grants.access_denied` (#1090).
- **Estat:** funciona.
- **Depèn de:** D-25.
- **Alimenta:** D-29 (sense revisió, cap sol·licitud passa a «en preparació»).

## Ajuts: sol·licituds

<a id="d-28"></a>
### D-28 · Crear una sol·licitud d'ajut

- **Qui:** Tresorer i Administrador (AJ4, veure i editar); Junta (AJ4, només les seves: només es pot posar ella mateixa de responsable).
- **On:** fitxa de la convocatòria → «Sol·licitud nova» (`/gestio/ajuts/convocatories/<id>/sollicitud-nova/`); no surt si la convocatòria és no elegible.
- **Entra i surt:** responsable (persona amb rol de tresorer, junta o administrador en un compte actiu), departament, centre de cost i import demanat. Surt la sol·licitud amb els documents requerits de la convocatòria.
- **Estats:** sol·licitud «detectada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.application_created`; un intent sense permís de crear-ne una o d'obrir-ne la fitxa, `grants.access_denied` (#1090).
- **Estat:** funciona.
- **Depèn de:** D-25; B (Estructura: departaments i centres de cost); A (Rols d'un compte); D-24; A-92 («Afegeix-ne un de nou»: departament).
- **Alimenta:** D-29; D-41; D-43.

<a id="d-29"></a>
### D-29 · Preparar una sol·licitud (documents, en preparació o tancar sense presentar)

- **Qui:** Tresorer i Administrador (AJ4, veure i editar); Junta (AJ4, només les seves). Veure la fitxa: AJ3.
- **On:** Convocatòries d'ajut → sol·licitud (`/gestio/ajuts/sollicituds/<id>/`)
- **Entra i surt:** marcar cada document «a punt» o treure-li la marca, afegir un document que no era a la convocatòria, passar-la a «en preparació», o tancar-la sense presentar-la amb un motiu. Els documents de la sol·licitud són una marca, no un fitxer.
- **Estats:** «detectada» → «en preparació» (cal l'elegibilitat revisada i «elegible»); «detectada» o «en preparació» → «tancada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.document_changed`; `grants.application_transitioned`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-27; D-28.
- **Alimenta:** D-30.

<a id="d-30"></a>
### D-30 · Presentar una sol·licitud

- **Qui:** Tresorer i Administrador (AJ4, veure i editar); Junta (AJ4, només les seves).
- **On:** fitxa de la sol·licitud (`/gestio/ajuts/sollicituds/<id>/`), «Presenta-la».
- **Entra i surt:** data de presentació, número de registre d'entrada, import demanat i, si la convocatòria no té termini de resolució, la data prevista de resposta (si en té, es calcula). Tots els documents han d'estar a punt.
- **Estats:** «en preparació» → «presentada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.application_transitioned`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-29.
- **Alimenta:** D-31; D-32; D-42; D-43 (avís de resposta); D-51.

<a id="d-31"></a>
### D-31 · Resoldre una sol·licitud: concedida o denegada

- **Qui:** Tresorer i Administrador (AJ5, veure i editar); Junta (AJ5, només les seves). Obrir la resolució: AJ12 (Tresorer i Junta; l'Administrador no), opció per defecte de la P-1040.
- **On:** fitxa de la sol·licitud (`/gestio/ajuts/sollicituds/<id>/`), formularis «concedida» i «denegada».
- **Entra i surt:** la resolució de l'organisme (fitxer, desat xifrat com a «resolució d'ajut») i la data; concedida, l'import (si passa del demanat, només un avís a la pantalla); denegada, el motiu i què caldria millorar (observació que no es modifica). Si el fitxer s'ha destruït passat el termini (D-53, apagada), la fitxa hi diu «Document destruït» (#1130). Des de la #1223 (MAN-84), això val també per a la d'un ajut denegat o tancat sense cap ingrés (P-1296 = A, decisió 140). Des de la #1293 (P-1297 = B), d'un ajut amb ingrés també es destrueix la resolució que una de nova va substituir, passat el termini; la vigent, mai.
- **Estats:** «presentada» → «concedida» o «denegada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.application_transitioned`; l'obertura del fitxer, al registre dels fitxers privats (A); un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-30; A (Fitxers privats); D-53 (el document destruït; apagada).
- **Alimenta:** D-33; D-34 (la resolució és el document de l'ingrés); D-35; D-38; D-40; D-42; D-43; F (Dashboard: concedit per departament).

<a id="d-32"></a>
### D-32 · Requeriments d'esmena

- **Qui:** Tresorer i Administrador (AJ13, veure i editar); Junta (AJ13, només les seves).
- **On:** fitxa de la sol·licitud (`/gestio/ajuts/sollicituds/<id>/`), «Requeriment», «Respost» i «Canvia la data límit».
- **Entra i surt:** registrar-ne un (origen: organisme o iniciativa del club amb motiu; data de rebuda; descripció; responsable; data límit, proposada amb els dies de la convocatòria); respondre'l (data); canviar-ne la data límit amb motiu.
- **Estats:** la sol·licitud no canvia d'estat (presentada, concedida, denegada o justificada); el requeriment, obert → respost.
- **Ajustos i interruptors:** `grants.requirement_reminder_days` (dies dels avisos; 7 i 2 d'inici).
- **Avisos i correus:** `avis-ajut-requeriment` immediat al responsable i a qui té AJ10 (Tresorer i Administrador); els de 7 i 2 dies, D-43.
- **Registre d'activitat:** `grants.requirement_recorded`; `grants.requirement_answered`; `grants.requirement_due_changed`; `grants.reminder_sent`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-30; D-44 (l'avís que un paquet enviat ha canviat); F-18 (text dels correus).
- **Alimenta:** D-35; D-36; D-37 (una versió nova del paquet respon un requeriment); D-42; D-43; D-51.

<a id="d-33"></a>
### D-33 · Pròrroga de la justificació

- **Qui:** Tresorer i Administrador (AJ13, veure i editar); Junta (AJ13, només les seves).
- **On:** fitxa de la sol·licitud (`/gestio/ajuts/sollicituds/<id>/`), «Pròrroga» (concedida o justificada).
- **Entra i surt:** la data nova i el motiu; substitueix la data de justificació de la convocatòria per a aquesta sol·licitud.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** els avisos de justificació (D-43) es calculen sobre la data nova.
- **Registre d'activitat:** `grants.justification_extension_set`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-31.
- **Alimenta:** D-42; D-43.

<a id="d-34"></a>
### D-34 · Registrar l'ingrés d'un ajut

- **Qui:** Tresorer i Administrador (AJ6, que demana també MG4).
- **On:** fitxa de la sol·licitud (`/gestio/ajuts/sollicituds/<id>/`), «Ingrés» (concedida o justificada).
- **Entra i surt:** import, compte de la tresoreria, data de valor i, des de la #1084 (ENC-085), el departament, si no és el de la sol·licitud: un ajut per a dos departaments es registra en dos ingressos, i des de la #1108 justifica les despeses de tots dos (D-35). Surt un «altre ingrés» de tipus ajut, lligat a la sol·licitud i al departament (mai a una activitat), amb la resolució com a document, i un moviment «altres ingressos» a la tresoreria. Pot n'hi haver més d'un (bestreta i saldo). Dins un període tancat es rebutja i, des de la #1101 (ENC-098), amb una data futura també. Des de la #977, dos clics al botó només registren un ingrés. Des de la #1129 (ENC-117), un ingrés anul·lat (B-39) hi surt com a «Anul·lat».
- **Estats:** la sol·licitud no canvia.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `expenses.other_income_recorded`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-31; D-20; B (Comptes; Moviments); A-92 («Afegeix-ne un de nou»: departament).
- **Alimenta:** B (Moviments i conciliació); D-35 (de quins departaments s'hi poden lligar despeses); D-23; D-39; D-53 (el document de l'ingrés, passat el termini).

<a id="d-35"></a>
### D-35 · Lligar despeses a un ajut

- **Qui:** Tresorer i Administrador (AJ7, veure i editar); Junta (AJ7, veure).
- **On:** Ajuts → una sol·licitud → Despeses lligades (`/gestio/ajuts/sollicituds/<id>/`; serveis `link_expense` i `unlink_expense`).
- **Entra i surt:** la despesa i l'import imputat. Només despeses del departament de la sol·licitud o, des de la #1108 (ENC-107, P-1247 = A), de qualsevol departament amb un ingrés no anul·lat d'aquell ajut (D-34), dins el període subvencionable i no anul·lades; la suma imputada d'una despesa entre tots els ajuts no pot passar del seu import; es comprova en lligar-la i, des de la #1223, també en abaixar-ne l'import (D-06). La baixa d'un enllaç es conserva. Des de la #977, la taula té una columna «Documents» amb la factura i el comprovant de cada despesa, per a qui té C5 (Tresorer i Junta): la Junta hi obre els d'una despesa que ara és lligada a l'ajut, i només aquests (P-1083 = A, decisió 130). Si s'han destruït (D-53, apagada), hi diu «Document destruït».
- **Estats:** només en una sol·licitud concedida; en una de justificada, només amb un requeriment obert.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.expense_linked`; `grants.expense_unlinked`; un intent sense permís, `grants.access_denied` (#1101). Cada document obert, al registre dels fitxers privats (A).
- **Estat:** funciona.
- **Depèn de:** D-34 (els departaments amb ingrés); D-01; D-03 (els documents); D-53 (apagada); D-31; D-32.
- **Alimenta:** D-36; A-35 (quins documents pot obrir la junta); D-39; D-37 (es torna a comprovar en enviar); D-06 (l'import mínim).

<a id="d-36"></a>
### D-36 · Generar el paquet de justificació

- **Qui:** qui té AJ7 amb edició i AJ12 alhora: d'inici, només el Tresorer. Descarregar el ZIP: AJ12 (Tresorer i Junta). Veure la pantalla: AJ7 (Tresorer, Administrador; Junta, veure).
- **On:** Calendari d'ajuts o fitxa de la sol·licitud → «Justificació de l'ajut» (`/gestio/ajuts/<id>/justificacio/`), «Genera el paquet».
- **Entra i surt:** si la sol·licitud ja és justificada, el requeriment obert. Surt un ZIP xifrat amb la factura i el comprovant de cada despesa lligada (còpies emmascarades si la convocatòria les accepta; originals si no, o si el tresorer ha dit que no cal) i un llistat CSV; des de la #1084 (ENC-085), la pantalla diu quina part de l'import concedit queda justificada; les despeses sense factura, sense comprovant, il·legibles o sense la còpia que cal queden «excloses» amb el motiu (també «Document destruït», D-53, apagada, que un dia també destrueix el ZIP d'un ajut tancat o denegat; i, des de la #1108, «El seu departament no té cap ingrés d'aquest ajut», si se n'ha anul·lat l'ingrés). Des de la #1129 (ENC-117), en enviar-lo es torna a comprovar (D-37); des de la #1223 (ENC-179, MAN-77), un que ja no és vàlid i no s'ha enviat hi surt com a tal, amb cada despesa que ha canviat, i no es pot descarregar ni enviar. Un d'enviat s'obre sempre. Des de la #987 (ENC-037), si el paquet no ha de portar cap despesa (cap de lligada o totes excloses), la pantalla ho avisa i cal marcar una casella per generar-lo; el servidor ho torna a comprovar. No es prohibeix: es queda així (P-1084 = A, decisió 130).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** si hi ha excloses, `avis-ajut-paquet` al responsable i a qui té AJ10 i, des de la #985 (ENC-035 b), un avís a la safata dels mateixos comptes (A-89), amb l'enllaç si tenen AJ7. Un avís igual que encara no s'ha llegit no es repeteix.
- **Registre d'activitat:** `grants.package_built` (amb el motiu «Sense cap despesa, confirmat», si és buit); un intent sense permís, `grants.access_denied` (#1090); cada document llegit, al registre dels fitxers privats (A).
- **Estat:** funciona.
- **Depèn de:** D-53 (apagada); D-35 (sense despeses lligades el paquet surt buit); D-03; D-04; D-05; D-25 (accepta còpies); F-18 (text dels correus); D-32; D-42.
- **Alimenta:** D-37; D-53 (el ZIP); A-89 (l'avís de les excloses); D-39.

<a id="d-37"></a>
### D-37 · Enviar una versió del paquet (sol·licitud justificada)

- **Qui:** Tresorer i Administrador (AJ7, veure i editar).
- **On:** Justificació de l'ajut (`/gestio/ajuts/<id>/justificacio/`), «Envia'l i marca l'ajut com a justificat» o «Envia aquesta versió».
- **Entra i surt:** el paquet, la data d'enviament a l'organisme i, a partir de la versió 2, el requeriment que respon. La versió 1 queda congelada com a paquet enviat. Des de la #987, un paquet sense cap despesa demana la mateixa confirmació que en generar-lo (D-36). Des de la #1129 (ENC-117), en enviar-lo es torna a mirar cada despesa: si alguna s'ha anul·lat, ja no és lligada a l'ajut, el seu departament ja no hi té cap ingrés, li falta un document o és il·legible, o n'ha canviat l'import imputat, el document, el proveïdor, el número o la data, no s'envia; la pantalla en diu el número i el motiu i demana generar-ne un de nou. Un paquet generat abans d'aquest canvi també s'ha de tornar a generar. Des de la #1223, la pantalla ja ho diu abans de provar-ho (D-36). Una despesa nova que no hi és no l'atura, i les versions ja enviades no es toquen.
- **Estats:** versió 1: «concedida» → «justificada». Les següents: el requeriment, obert → respost.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.package_sent` (amb el motiu, si és buit); `grants.application_transitioned` o `grants.requirement_answered`.
- **Estat:** funciona.
- **Depèn de:** D-36; D-32; D-35 (les despeses lligades).
- **Alimenta:** D-38; D-44; D-39.

<a id="d-38"></a>
### D-38 · Tancar una sol·licitud denegada o justificada

- **Qui:** Tresorer i Administrador (AJ8, veure i editar).
- **On:** fitxa de la sol·licitud (`/gestio/ajuts/sollicituds/<id>/`), «Tanca-la».
- **Entra i surt:** el motiu.
- **Estats:** «denegada» o «justificada» → «tancada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.application_transitioned`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-31; D-37.
- **Alimenta:** D-41 (una tancada ja no surt a «Sense responsable»); D-53 (mentre un ajut és obert, s'espera; el termini compta des que es tanca); D-39.

<a id="d-39"></a>
### D-39 · Desfer l'últim canvi d'estat d'una sol·licitud

- **Qui:** Administrador (AJ9, veure i editar).
- **On:** fitxa de la sol·licitud (`/gestio/ajuts/sollicituds/<id>/`), «Desfés».
- **Entra i surt:** el motiu; queda com una transició nova cap a l'estat anterior. Les dades que s'hi havien posat no s'esborren.
- **Estats:** l'últim canvi, a la inversa.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.application_transitioned`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-29 a D-38.
- **Alimenta:** —

<a id="d-40"></a>
### D-40 · Copiar una sol·licitud denegada a una altra convocatòria

- **Qui:** Tresorer i Administrador (AJ4, veure i editar); Junta (AJ4, només les seves).
- **On:** fitxa d'una sol·licitud denegada (`/gestio/ajuts/sollicituds/<id>/`), «Copia-la».
- **Entra i surt:** la convocatòria de destinació. Surt una sol·licitud nova amb el mateix responsable, departament, centre de cost, import i documents (sense la marca «a punt»), que mostra les observacions de les denegacions anteriors.
- **Estats:** còpia «detectada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.application_copied`; un intent sense permís, `grants.access_denied` (#1101).
- **Estat:** funciona.
- **Depèn de:** D-31; D-26.
- **Alimenta:** D-29.

<a id="d-41"></a>
### D-41 · Canviar el responsable d'una sol·licitud

- **Qui:** Tresorer i Administrador (AJ4, veure i editar); Junta (AJ4, només les seves; en traspassar-la, la deixa de veure).
- **On:** fitxa de la sol·licitud → «Canvia'l», o des de la llista «Sense responsable» (A) (`/gestio/ajuts/<id>/responsable/`)
- **Entra i surt:** la persona nova (amb rol de tresorer, junta o administrador en un compte actiu) i una nota opcional.
- **Estats:** només sol·licituds no tancades.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `grants.responsible_changed` (amb el valor anterior i la nota); un intent sense permís, `grants.access_denied` (#1090).
- **Estat:** funciona.
- **Depèn de:** D-28; A (Rols d'un compte); D-38; D-42.
- **Alimenta:** A (Elements sense responsable: les sol·licituds el responsable de les quals ja no pot ser-ho hi surten); D-43 (a qui van els avisos).

## Ajuts: calendari i avisos

<a id="d-42"></a>
### D-42 · Calendari d'ajuts

- **Qui:** Tresorer, Junta i Administrador (AJ3, veure i editar).
- **On:** Despeses i ajuts → Calendari d'ajuts (`/gestio/ajuts/calendari/`)
- **Entra i surt:** el mes (amb l'anterior i el següent). Surten els tancaments de convocatòries, les respostes previstes de les presentades, les dates de justificació de les concedides (o la pròrroga) i les dates límit dels requeriments sense resposta; a sota, totes les dates a partir d'avui. Des de la #1084 (ENC-085), també les convocatòries sense data de tancament («Oberta tot l'any») i les sol·licituds «Sense responsable». Cap dada personal. Des del dashboard (#1199, ENC-129) s'obre només amb les dates que cauen dins dels dies d'avís (`?tram=avis`), amb un enllaç per veure-les totes.
- **Estats:** — (només lectura)
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** des de la #1090 (ENC-090), un intent d'obrir la pantalla sense permís (`grants.access_denied`).
- **Estat:** funciona.
- **Depèn de:** D-25; D-30; D-31; D-32; D-33; D-24; F-01 (l'enllaç de «Ajuts que tanquen aviat»).
- **Alimenta:** D-36 (enllaç a la justificació); D-41; F (Dashboard: panell de tancaments d'ajuts).

<a id="d-43"></a>
### D-43 · Avisos diaris dels ajuts

- **Qui:** El sistema (tasca diària a les 8 del matí, `grants.send_reminders`).
- **On:** —
- **Entra i surt:** envia un sol cop (fila d'avís única) l'avís de tancament de la convocatòria (sol·licituds detectades o en preparació), el de justificació (concedides), el de requeriment sense resposta i, el dia previst, el de resposta (presentades). Un avís que falla no atura els altres.
- **Estats:** —
- **Ajustos i interruptors:** `grants.deadline_reminder_days` (30, 14 i 7 dies d'inici; tancament i justificació); `grants.requirement_reminder_days` (7 i 2 dies d'inici). Els editen Tresorer i Administrador a Ajustos → Ajuts.
- **Avisos i correus:** `avis-ajut-tancament`, `avis-ajut-justificacio`, `avis-ajut-requeriment`, `avis-ajut-resposta` al responsable i a qui té AJ10 (Tresorer i Administrador). Des de la #984 (ENC-035 a), cadascun arriba també, el mateix dia, a la safata (A-89) dels seus comptes d'administrador, encara que no tinguin correu de notificació, amb l'enllaç a la sol·licitud si la poden veure (AJ3). Un responsable sense compte d'administrador només rep el correu. Des de la #1084 (ENC-085), a un responsable que ja no té cap rol dels ajuts no li surt cap avís: va al tresorer.
- **Registre d'activitat:** `grants.reminder_sent` (actor: sistema).
- **Estat:** funciona.
- **Depèn de:** D-25; D-30; D-31; D-32; D-33; D-41; F (Ajustos); F-18 (text dels correus); D-28.
- **Alimenta:** A-89 (els avisos a la safata).

<a id="d-44"></a>
### D-44 · Avís si canvia una despesa d'un paquet ja enviat

- **Qui:** El sistema, quan s'anul·la una despesa (D-08) o se'n marca un document il·legible (D-04).
- **On:** —
- **Entra i surt:** busca les versions enviades que porten la despesa; cap paquet no canvia.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-ajut-paquet` al responsable de la sol·licitud i a qui té AJ10. Des de la #985 (ENC-035 b), també un avís a la safata (A-89): d'una despesa anul·lada, amb l'import; d'un document il·legible, quin és. Des de la #1015, el correu també diu l'import de la despesa anul·lada, com demana la RN-M09A-18. Des de la #1084, a un responsable que ja no té cap rol dels ajuts no li surt cap avís.
- **Registre d'activitat:** —
- **Estat:** funciona, per les dues vies (D-04 i, des de la #908, D-08).
- **Depèn de:** D-04; D-08; D-37; F-18 (text dels correus).
- **Alimenta:** D-32 (el club pot obrir un requeriment per enviar una versió nova); A-89 (l'avís a la safata).

## Facturació

<a id="d-45"></a>
### D-45 · Factura automàtica d'un cobrament pagat

- **Qui:** El sistema, en rebre l'esdeveniment «càrrec pagat» (`charge.paid`).
- **On:** —
- **Entra i surt:** si el tipus del càrrec (quota, inscripció, llicència…) és a l'ajust, crea una factura ordinària (sèrie F, a nom de la persona, una per càrrec), la demana al servei de facturació, en desa el número, el QR i el PDF xifrat. Si el servei falla o torna un número repetit, queda «fallida». Si el número salta respecte a l'anterior, ho apunta i avisa. L'IVA és 0 fins que es decideixi (gestoria). Des de la #977, si quan arriba l'avís el càrrec ja no és pagat, no es fa cap factura.
- **Estats:** factura «demanada» → «emesa» o «fallida»; una de fallida es pot tancar com a «no s'emetrà» (D-52).
- **Ajustos i interruptors:** `billing.enabled_charge_kinds` (tipus de càrrec que es facturen; **buit d'inici = facturació apagada**; l'edita només l'Administrador, amb data d'entrada en vigor). Servei: `INVOICING_PROVIDER` (només el fictici, P-293).
- **Avisos i correus:** `avis-salt-serie-factures` a qui té MG2 (Tresorer i Administrador), només amb la sèrie i els números. Des de la #1084 (ENC-085), el primer cop que una factura falla, un avís a la safata (A-89) de qui té MG2 amb edició, amb l'enllaç a «Factures fallides» si té MG9.
- **Registre d'activitat:** `invoicing.invoice_issued`, `invoicing.invoice_failed`, `invoicing.pdf_not_stored`, `invoicing.series_gap` (actor: sistema).
- **Estat:** apagada (interruptor `billing.enabled_charge_kinds`, espera P-02 i P-47); si s'encén, el servei de facturació és fictici (P-293).
- **Depèn de:** B (Pagar: el càrrec pagat i el seu esdeveniment); F (Ajustos); F-18 (text dels correus).
- **Alimenta:** D-47; D-48; D-49; D-18 (factures fallides a la llista de control); D-51; D-52; A-89 (l'avís d'una factura fallida, apagat).

<a id="d-46"></a>
### D-46 · Factura manual a una empresa

- **Qui:** Tresorer i Administrador (MG9, veure i editar).
- **On:** des de la #934 (ENC-009 f): Despeses i ajuts → Factura manual (`/gestio/factures/manual/`). Amb la facturació apagada, l'entrada no surt al menú, la pantalla només ho avisa i un enviament respon «no trobat».
- **Entra i surt:** nom i NIF o CIF de l'empresa i fins a tres línies (descripció, quantitat, preu unitari). Surt la factura (sèrie F) demanada al servei, com a D-45, amb el número i el total. Des de la #966, dos clics al botó només fan una factura (el formulari porta una clau única). La pantalla no enllaça el PDF: és del club, sense persona propietària, i només el pot obrir qui té MG9 (P-592 = C, decisió 131).
- **Estats:** «demanada» → «emesa» o «fallida».
- **Ajustos i interruptors:** `billing.enabled_charge_kinds` (si és buit, es rebutja: «La facturació no està activada»).
- **Avisos i correus:** el de salt de sèrie de D-45.
- **Registre d'activitat:** `invoicing.manual_requested` i els de D-45.
- **Estat:** apagada (interruptor `billing.enabled_charge_kinds`, espera P-02 i P-47).
- **Depèn de:** F (Ajustos).
- **Alimenta:** D-18; D-48 i D-52 (si queda fallida; la pantalla enllaça «Factures fallides»); D-53 (el client).

<a id="d-47"></a>
### D-47 · Factura rectificativa d'una devolució

- **Qui:** Tresorer i Administrador (MG9, veure i editar).
- **On:** des de la #934 (ENC-009 f): Rectificatives (`/gestio/factures/rectificatives/`), des de «Factura manual». Amb la facturació apagada, com D-46.
- **Entra i surt:** la llista de devolucions d'un cobrament facturat que encara no tenen rectificativa (número de la factura, data i import; cap nom) i el motiu. Surt una factura de sèrie R per l'import de la devolució, lligada a l'original; mai més del total de la factura. Des de la #1084 (ENC-085), una altra llista, «Devolucions sense rectificativa possible», diu el motiu de cadascuna, sense botó. Es fa a mà: la devolució (B-33) no la crida. Una rectificativa tancada com a «no s'emetrà» no compta, i se'n pot fer una altra. Des de la #966, si el servei de facturació ha fallat, la pantalla ho diu en comptes de donar-la per feta.
- **Estats:** «demanada» → «emesa» o «fallida».
- **Ajustos i interruptors:** `billing.enabled_charge_kinds` (si és buit, la pantalla no deixa fer res).
- **Avisos i correus:** el de salt de sèrie de D-45.
- **Registre d'activitat:** `invoicing.rectification_requested` (amb el motiu) i els de D-45.
- **Estat:** apagada (interruptor `billing.enabled_charge_kinds`, espera P-02 i P-47).
- **Depèn de:** D-45; B-33 (la devolució).
- **Alimenta:** D-48 i D-52 (si queda fallida; la pantalla enllaça «Factures fallides»); D-49.

<a id="d-48"></a>
### D-48 · Tornar a demanar les factures fallides

- **Qui:** El sistema (tasca diària a les 05:20, `invoicing.retry_failed`, des de la #966).
- **On:** —
- **Entra i surt:** torna a enviar cada factura «fallida» al servei; si una falla, continua amb les altres. Amb la facturació apagada no fa res: si s'apaga amb una factura fallida, aquella no es torna a demanar, i el tresorer la pot tancar com a «no s'emetrà» (D-52, P-1086 = A). Una de tancada no es torna a demanar mai. El servei de facturació encara no rep cap clau que eviti fer dues vegades la mateixa factura: cal abans de connectar-ne un de real (P-293).
- **Estats:** «fallida» → «emesa» o continua «fallida».
- **Ajustos i interruptors:** `billing.enabled_charge_kinds` (si és buit, la tasca no fa res).
- **Avisos i correus:** els de D-45.
- **Registre d'activitat:** els de D-45.
- **Estat:** apagada (interruptor `billing.enabled_charge_kinds`, espera P-02 i P-47); la tasca és feta des de la #966 (MAN-45, resolta).
- **Depèn de:** D-45; D-46; D-47; D-52 (una de tancada ja no hi entra).
- **Alimenta:** D-18; D-51 (una factura fallida bloqueja l'esborrat de la persona); D-52.

<a id="d-49"></a>
### D-49 · Les meves factures

- **Qui:** El soci i el no soci amb compte, a la seva àrea (MG10, propi; només les factures emeses a nom de la seva persona).
- **On:** Més → Les meves factures (`/socis/factures/`); el PDF, per la vista de fitxers privats (A).
- **Entra i surt:** la llista de factures emeses (data, número, total, PDF) i un text que diu on és el rebut de la quota.
- **Estats:** — (només lectura)
- **Ajustos i interruptors:** `members.invoices_receipt_notice` (el text del rebut, de l'àrea A); indirectament `billing.enabled_charge_kinds`.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona (la llista surt sempre buida mentre la facturació és apagada).
- **Depèn de:** D-45; D-47; A (Fitxers privats).
- **Alimenta:** —

<a id="d-51"></a>
### D-51 · Dades de les despeses, els ajuts i les factures per al RGPD

- **Qui:** El sistema (el nucli crida les apps `expenses`, `grants` i `invoicing`; des de la #936, ENC-021).
- **On:** —
- **Entra i surt:** a l'exportació d'una persona (A-23), les sol·licituds i els requeriments d'ajut de què és responsable (convocatòria, estat i dates), els documents il·legibles de què se la va avisar i les factures a nom seu; cap import ni text del club ni dades d'una altra persona. El motiu d'un document il·legible va a l'exportació amb notes (A-26). En anonimitzar (A-25), les despeses, els ajuts i les factures no canvien ni s'esborren: queden lligats a la persona anonimitzada, la identitat de la factura la bloqueja la 00 (A-28) i el PDF només s'obre des de «Dades bloquejades» (A-28), amb M13 i un motiu (des de la #957). Passat el termini, que des de la #993 (ENC-041) compta també l'última factura, la identitat es destrueix (A-29). La destrucció del PDF és feta a la mateixa tasca, però apagada ([MAN-55](../mancances.md#millora)). El nom i el NIF d'un proveïdor o d'un client de factura manual, que no són de cap persona de la plataforma, els destrueix D-53, també apagada ([MAN-58](../mancances.md#millora)). Des de la #1113 (P-1234 = C), els motius escrits a mà d'una factura d'una persona esborrada passen a la referència quan venç el termini (A-29, també apagada), i el termini compta l'últim registre econòmic de qualsevol mòdul.
- **Estats:** —
- **Ajustos i interruptors:** variable `GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED` (apagada, com ha respost el propietari: P-1044 = A, 22/12/2026): mentre ho és, no s'esborra qui és responsable d'una sol·licitud d'ajut oberta fins que en té una altra. `EXPIRED_INVOICE_PDFS_DESTROY_ENABLED` (apagada, espera el sí escrit del propietari, H8): vegeu A-29.
- **Avisos i correus:** —. Qui aprova l'esborrat veu quantes sol·licituds, requeriments i factures té la persona.
- **Registre d'activitat:** — (els esdeveniments de l'esborrat són de la 00).
- **Estat:** funciona. Una factura demanada o fallida també bloqueja l'esborrat fins que s'emet (P-1046 = A) o, si és fallida, fins que el tresorer la tanca com a «no s'emetrà» (D-52, des de la #1025); el missatge en diu el número intern. El PDF d'una persona esborrada l'obren el Tresorer i l'Administrador (P-1045 = B, #957).
- **Depèn de:** A-25 (l'esborrat el crida); D-04; D-30; D-32; D-45; D-48; D-52.
- **Alimenta:** A-23 (la part del 09 de l'exportació); A-25 (els bloquejos); A-28 (les factures bloquejades i el seu PDF); A-29 (la data de l'última factura i els PDF); A-26 (els motius de l'administració).

<a id="d-52"></a>
### D-52 · Tancar una factura fallida que no s'emetrà

- **Qui:** Tresorer i Administrador (MG9, veure i editar).
- **On:** des de la #1025 (ENC-051, P-1086 = A): «Factures fallides» (`/gestio/factures/fallides/`). No és al menú: s'hi entra des de «Tancament de períodes», «Factura manual» i «Rectificatives». Funciona també amb la facturació apagada, que és quan una fallida es quedava sense sortida.
- **Entra i surt:** la llista de fallides i, a sota, les ja tancades (número intern, data, concepte i import; cap nom) i un motiu obligatori, sense noms. La factura es conserva, no es torna a demanar mai més (D-48), surt de la llista de control del període (D-18) i deixa d'aturar l'esborrat de la persona (D-51). No es pot desfer.
- **Estats:** factura «fallida» → «no s'emetrà».
- **Ajustos i interruptors:** — (no depèn de `billing.enabled_charge_kinds`).
- **Avisos i correus:** —
- **Registre d'activitat:** `invoicing.invoice_abandoned` (amb el motiu).
- **Estat:** funciona (la llista surt buida mentre la facturació no s'encengui).
- **Depèn de:** D-45; D-46; D-47; D-48; D-18 (l'enllaç).
- **Alimenta:** D-18; D-48; D-51; D-53.

<a id="d-53"></a>
### D-53 · Passat el termini, destruir el nom, el NIF i els documents d'un proveïdor, client o pagador

- **Qui:** El sistema (tasques diàries `expenses.destroy_expired_identities` i `invoicing.destroy_expired_identities`, 03:55, `grants.destroy_expired_packages`, 04:05, des de la #1112, `treasury.destroy_expired_concepts`, 04:10, i, des de la #1130, `payments.destroy_expired_proofs`, 04:20; des de la #1040, ENC-052, P-1075 = A, i ampliada a les #1056 i #1057, ENC-064, a la #1112, ENC-101, a la #1130, ENC-113, i a la #1223, ENC-179).
- **On:** Sense pantalla pròpia; un proveïdor destruït surt a «Proveïdors i categories» (D-09) com «Dades destruïdes», i els seus documents, com «Document destruït» a D-03, D-35 i D-36; el concepte d'una línia de l'extracte, com «—» (B-45), i el pagador d'un altre ingrés, com «PAG-0007» (D-21). El comprovant d'un pagament a mà i el document d'un altre ingrés, com «Document destruït» a «Moviments» (B-37) i a la fitxa de la sol·licitud (D-31).
- **Entra i surt:** passats els anys de l'ajust des del 31/12 de l'any de l'última despesa (proveïdor) o factura feta a mà (client), el nom i el NIF passen a ser una referència: «PROV-0007», i el proveïdor queda inactiu, o «CLI-0012» a totes les factures d'aquell client. Cap import, data ni número no canvia. Des de la #1056 (P-1210 = A), la referència substitueix també el nom i el NIF al registre d'activitat (la base de dades només deixa canviar això). Des de la #1057 (P-1211 = A), es destrueixen també les factures, els comprovants i les còpies de les seves despeses, el PDF de la factura feta a mà i el ZIP de justificació d'un ajut tancat o denegat; un document que també és d'algú amb el termini viu s'espera. Des de la #1112 (P-1235 = A), també es buida el concepte de les línies conciliades o excloses de l'extracte, o d'un extracte desfet, quan han passat els anys des de l'últim canvi (es queden la data, l'import, el saldo i una empremta que evita tornar-les a importar; una de pendent o proposada, mai), i el pagador de cada «altre ingrés», persona o entitat, passa a ser «PAG-0007». L'empremta depèn de la clau secreta: si es canvia, cal conservar l'anterior ([MAN-73](../mancances.md#millora)). Des de la #1130, el motiu d'excloure una línia passa a «Motiu destruït», també al registre d'activitat (P-1263 = A), i es destrueixen el comprovant d'un pagament a mà, quan han passat els anys des de l'últim registre econòmic de qui paga, i el document d'un «altre ingrés», comptant des de l'ingrés o de la seva anul·lació; el d'un ajut espera que la sol·licitud sigui tancada o denegada (P-1264 = A). Des de la #1223 (ENC-179, decisió 137), també el motiu de desfer una exclusió (MAN-83) i la resolució d'un ajut denegat o tancat sense cap ingrés, comptant des de l'últim canvi d'estat de la sol·licitud (MAN-84; P-1296 = A). Des de la #1293 (P-1297 = B, decisió 140), també la resolució substituïda d'un ajut amb ingrés, comptant des de l'últim canvi d'estat o de l'últim ingrés, el que sigui posterior; la vigent, mai. El nom i el NIF d'un proveïdor o client es destrueixen només si el document és el d'una persona (DNI, NIE o NIF K, L o M, amb la lletra correcta); el CIF d'una entitat no es toca. Si no n'hi ha o no es reconeix, tampoc, i surt en un avís. S'espera mentre el proveïdor té una despesa per pagar o d'un ajut que no és tancat ni denegat (i llavors el termini compta des d'aquell dia, si és posterior a l'última despesa: P-1232 = B), i el client, una factura per emetre o fallida. Una persona amb més d'una fitxa té un sol termini, i una destrucció que falla no atura les altres (#1050). No es pot desfer.
- **Estats:** proveïdor actiu o inactiu → inactiu, amb la referència; client de la factura → referència.
- **Ajustos i interruptors:** variable `EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED` (apagada; la mateixa per a totes cinc tasques); `core.locked_data_retention_years` (6).
- **Avisos i correus:** cap correu. Un avís a la safata (A-89) de qui paga les despeses (MG2), si n'hi ha de vençuts amb un NIF que no es reconeix; un de sol encara que l'anterior ja s'hagi esborrat de la safata (#1147).
- **Registre d'activitat:** `expenses.supplier_identity_destroyed`, `invoicing.customer_identity_destroyed`, `expenses.payer_destroyed` (amb la referència), `core.bank_statement.concepts_destroyed` i `treasury.exclusion_reasons_destroyed`; `locked_data.kept_notified` (que ja s'ha avisat); cada fitxer destruït, al registre dels fitxers privats (A).
- **Estat:** apagada (interruptor `EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED`, espera el sí escrit del propietari, H8 de la checklist; les P-1210, P-1211, P-1232, P-1235, P-1263 i P-1264 ja són fetes).
- **Depèn de:** B-45 i B-51 (les línies de l'extracte); D-21 (el pagador); D-01; D-03 i D-36 (els documents); D-09; D-38 (l'ajut tancat); D-46; D-52; A-22; B-16 (el comprovant); D-34 (el document de l'ingrés d'un ajut).
- **Alimenta:** A-22 (la referència al registre); B-45 («—» i la repetida que reconeix); D-03; D-09; D-35; D-36; A-89 (l'avís); B-37 i D-31 («Document destruït»).

## Notes

- **Proveïdors i categories:** des de la #889 es creen, es corregeixen i es desactiven des de l'app (D-09); una instal·lació nova ja pot desar la primera despesa.
- **El cicle de la despesa:** des de la #908 (ENC-009 a2) una despesa es paga (i el moviment arriba a la tresoreria), s'anul·la i es corregeix des de la seva fitxa (D-50), i des de la #925 (ENC-009 c) es reparteix entre activitats (D-16): el marge real ja en compta el cost, i una despesa repartida sense factura bloqueja el tancament de l'activitat (D-14). Repartir és una acció a mà: una despesa que ningú no reparteix queda al departament.
- **Justificació d'un ajut:** des de la #901 es lliguen despeses a l'ajut des de la fitxa de la sol·licitud (D-35), i el paquet (D-36) ja no surt buit. Des de la #987, generar o enviar un paquet sense cap despesa demana confirmar-ho i queda al registre (P-1084 = A). La Junta té AJ7 només en consulta i a totes les sol·licituds: veu les despeses lligades però no en lliga cap, tampoc a les sol·licituds de què és responsable (la matriu no li dona l'abast «les que en sigui responsable» a AJ7, només a AJ4, AJ5 i AJ13).
- **Sense pantalla:** només esborrar un cost previst (D-11). Recalcular el marge d'un període reobert (D-15) en té des de la #1089 (ENC-089). Des de les #920, #925, #929, #932 i #934 (ENC-009) en tenen els altres ingressos (D-21), el repartiment (D-16), l'informe per departament (D-23), les hores de voluntariat (D-22, que cap informe no llegeix) i, apagades, la factura manual (D-46) i la rectificativa (D-47).
- **Factures fallides:** des de la #966 (ENC-033) es tornen a demanar cada dia, amb la facturació encesa (D-48). Mentre una continua fallida, surt a la llista de control (D-18) i no deixa esborrar la persona (D-51); des de la #1025 el tresorer la pot tancar com a «no s'emetrà», amb un motiu, també amb la facturació apagada (D-52, P-1086 = A). Abans de connectar un servei real (P-293), cal que cada petició porti una clau, perquè un segon intent no faci una altra factura ([MAN-15](../mancances.md#important)).
- **Marge i tancament (ENC-084, ENC-088, ENC-089 i ENC-093):** una activitat cancel·lada també es tanca, amb la pèrdua (D-14), i la llista de control la demana si té diners propis (D-18). El que arriba després de tancar no canvia el marge congelat: surt com a ajust posterior a la fitxa (D-10) i, des de la #1095, a l'informe per departament (D-23). Des de la #1097, una factura o un ingrés tardà es pot lligar a l'activitat tancada (D-16, D-21).
- **Ajuts, intents sense permís:** des de la #1090 queden al registre quan algú prova d'obrir una pantalla dels ajuts. Des de la #1101 (ENC-098), també quan algú envia una acció de la fitxa d'una sol·licitud que no li toca. La persona continua veient «no trobat».
- **Permisos que no fan res:** MG1 «les seves activitats» del Responsable de cursos i sortides no dona accés a res fins que hi hagi el repartiment. Des de la #977 (ENC-032) sí que en fan AJ11 (el Tresorer veu el registre dels ajuts, A-22) i el C5 de la Junta (els documents de les despeses lligades a un ajut, D-35).
- **Cost de material d'una activitat:** des de la #1275 surt sol, del material que cadascú té assignat o necessita ([C-15](c-activitats-llicencies-material.md#c-15), decisió 138): ja no s'escriu a mà ni queda antic. Sense cap inscripció compta totes les places, i, des de la #1294, també els ingressos de totes: és el marge «si s'omple» (P-1364 = B, decisió 140).
- **Textos dels correus:** des de la #1039 (ENC-018 e, P-383 = B), els 13 textos de despeses, marges, ajuts i facturació es canvien a Ajustos ([F-18](f-dashboard-configuracio.md#f-18)).
- **Dades de tercers:** la substitució del nom i el NIF, passat el termini, és feta i apagada (D-53). Des de les #1056 i #1057 arriba també al registre d'activitat i als documents que porten el nom a dins. Des de la #1112 (P-1235 = A), també al concepte de l'extracte del banc (B-45) i al pagador d'«Altres ingressos» (D-21). Des de la #1130 (P-1263 i P-1264 = A), també al motiu d'excloure una línia, al comprovant d'un pagament a mà i al document d'un altre ingrés. Per encendre-la falta el sí escrit del propietari.
- **Qui construeix el paquet:** demana AJ7 i AJ12 alhora; d'inici només el Tresorer. L'Administrador veu la pantalla i pot enviar un paquet, però no generar-lo (coherent amb la 051).
- **Resolució d'un ajut:** qui l'obre és l'opció per defecte de la P-1040 (AJ12: Tresorer i Junta), pendent de confirmar.
- **Facturació:** tot depèn de `billing.enabled_charge_kinds` (buit) i d'un servei fictici; l'IVA és sempre 0 (pendent de la gestoria). «Les meves factures» és visible al menú del soci tot i que sempre és buida.
- **Avisos dins l'app:** des de les #984 i #985 (ENC-035), el marge baix (D-12) i els avisos dels ajuts (D-36, D-43, D-44) arriben també a la safata (A-89); des de la #1362, també el d'una activitat tancada sense inscrits. Des de la #1015, el correu d'una despesa anul·lada d'un paquet enviat en diu l'import, com l'avís de la safata.
