# Lot A. Llistats, fitxes i enllaços

**Què s'hi guanya:** qualsevol llista es busca, es filtra per dates i s'ordena igual; les fitxes llargues es pleguen, i tot nom porta a la seva fitxa.
**Peticions:** A1 a A9 i els imports en euros (26/12/2026) · **Respostes:** cap de pendent · **Depèn de:** res. És el primer lot, perquè el B, el C, el G i l'H el fan servir.

![Proposta: el llistat de socis amb el patró comú](../../../design/wireframes/millores-2026-12/a1.png)

## Regles del lot

1. **Filtres i ordre, a l'adreça; el text buscat, no.** `?ordre=-data&des_de=2026-12-01&fins_a=2026-12-31&estat=…` es pot copiar i desar com a drecera (lot H). La cerca de text va per `POST` amb CSRF i torna un fragment (HTMX), com el selector de persones (P-895): un nom no ha de quedar als registres del servidor ni a l'historial. El text viu mentre s'és a la pantalla; en canviar de pàgina, d'ordre o de filtre s'hi torna a enviar.
2. **Només es busca, es filtra i s'ordena pel que el compte veu.** Sense C2 no es busca per document; sense C1 no s'ordena per data de naixement; sense P4 no es busca pel pagador. Mai no es diu que hi ha resultats amagats.
3. **Llistes tancades.** Cada llistat declara els camps on busca, les columnes que ordenen i l'ordre per defecte. Un valor desconegut a l'adreça torna a l'ordre per defecte, sense error.
4. **Dates.** «Des del» i «Fins al», totes dues incloses. Una de sola val. Si estan girades, un missatge al camp i cap filtre. Si el llistat té dues dates, un selector «Data de…».
5. **Tot al servidor**, amb la paginació d'ara. Sense JavaScript, el formulari i les capçaleres continuen funcionant.

<a id="enc-119"></a>
## ENC-119 · Les peces comunes del llistat i de la fitxa · DISSENY · M · `risc:baix`

- **Què cal fer:** a `docs/design-system.md` i al CSS, cinc peces: (a) **barra de llistat** (cercador, filtres, dates i «Treu els filtres»); (b) **capçalera que ordena** (enllaç amb `aria-sort` a la `th`; fletxa i fons a la que mana); (c) **secció plegable amb càrrega** (`details`, amb el resum a la línia plegada); (d) **etiqueta «Mode consulta»** per a les pantalles que el compte mira però no toca; (e) la llista `dades-soci` en dues o tres columnes quan el cos és ample.
- **On:** `design-system.md` (secció nova al §6), `static/css/disposicio.css` i `comptes.css`. Els paràgrafs continuen a 68 caràcters; només canvia l'amplada de les dades (avui, 40rem).
- **També (A7):** es retira la convenció dels punts suspensius als botons. «Vigent…» passa a «Marca-la vigent» i «Cancel·la…» a «Cancel·la la llicència»; la resta de botons de l'administració, igual, amb l'acció sencera.
- **Criteris d'acceptació:** (1) cada peça és al document amb un exemple i els estats buit, carregant i error; (2) es fan servir només amb teclat i un lector de pantalla diu quina columna ordena i en quin sentit; (3) a 390 px la barra s'apila i la taula no surt de la pantalla; (4) no queda cap botó amb «…» a l'administració.

<a id="enc-120"></a>
## ENC-120 · El servei comú de llistats, als socis i als pagaments · PILOT · M · `risc:alt` (migració)

- **Què cal fer:** un mòdul `apps/core/listing.py` que rep la consulta, la declaració del llistat i la petició, i torna la pàgina filtrada i ordenada. La cerca no distingeix accents ni majúscules (extensió `unaccent` de PostgreSQL). S'estrena a «Llistat de socis» i a «Pagaments».
- **On:** `apps/core/`; `apps/members/roster.py` (`filtered_members` conserva les regles de C1 i C2) i `views/admin.py`; `apps/payments/payment_admin_views.py`.
- **Dades:** migració amb `UnaccentExtension`. Mateixa condició a producció que `btree_gist` (P-474): s'afegeix a aquella fila de `pendents.md`.
- **Llistats:** socis (nom, número i, amb C2, document; ordre per número de menys a més; també per nom, tipus, estat i data d'alta) i pagaments (concepte, import, referència i, amb P4, pagador; el més recent primer).
- **Criteris d'acceptació:** (1) «garcia» troba «García»; (2) sense C2, un document escrit a la cerca no troba ningú, i sense P4, un nom no troba cap pagament; (3) el text buscat no surt a cap adreça ni al registre d'accés; (4) des del dia X fins al dia X torna només aquell dia; (5) una columna inventada a `?ordre=` dona l'ordre per defecte; (6) en passar de pàgina es conserven filtres, ordre i text; (7) el nombre de consultes no creix amb les files.
- **Com s'ha fet (27/12/2026):** la barra és un sol formulari per `POST` amb un botó «Filtra» sempre a la vista; les capçaleres i les pàgines són botons d'aquest formulari, perquè el text també hi vagi sense JavaScript. El servidor posa els filtres, l'ordre i la pàgina a l'adreça; la pàgina, només si no hi ha text buscat (sense el text seria una altra). HTMX demana la pantalla i només n'agafa la barra, el resum i els resultats. A socis, el número passa a columna pròpia, per poder-lo ordenar, i la data d'alta (filtre i ordre) només hi és amb P4 sencer. A pagaments, la «referència» és l'ordre del proveïdor i, amb T1, la de la transferència sencera; s'ordena per data, càrrec i import. El text es busca paraula per paraula, en qualsevol ordre: cada paraula ha de sortir en algun dels camps que el compte pot veure. Una exportació amb un filtre no vàlid torna al llistat, amb l'error.

<a id="enc-121"></a>
## ENC-121 · La resta de llistats · PILOT · L, en tres PR · `risc:mitja`

- **Què cal fer:** aplicar l'ENC-120 a cada llistat, sense canviar qui el veu.

| PR | Llistats | Hi busca | Data del filtre | Ordre per defecte |
|---|---|---|---|---|
| a | Moviments, conciliació, mandats, remeses, retornats i devolucions | concepte, import, referència; persona, amb P4 | valor, signatura o enviament | més recent primer |
| b | Llicències, activitats, homologacions i sol·licituds de baixa | persona, número, títol, lloc | caducitat, inici o petició | llicències: la que caduca abans; activitats: data d'inici |
| c | Inventari, revisions, registre d'activitat, missatges de contacte i subscriptors | codi, tipus, acció, assumpte, correu | alta, revisió o data | més recent primer; revisions obertes: la que toca abans primer |

- **Criteris d'acceptació:** (1) cada llistat té una prova de cerca, una de dates i una d'ordre; (2) els filtres que ja hi havia continuen; (3) l'IBAN no és mai un camp de cerca; (4) al registre d'activitat, cada compte només troba el que ja podia veure (M6, P20 o AJ11).
- **Com s'ha fet, a (27/12/2026), moviments i conciliació:** la data és la de valor i es busca pel concepte, l'import i les referències. L'identificador que un pagament té al proveïdor només s'hi busca amb el permís d'exportar (T9), que és qui el veu. Els moviments no ensenyen cap nom i tampoc no en troben. A la conciliació, el nom de qui deu el càrrec proposat es busca amb P4. El concepte del banc es desa amb els IBAN ja tapats: cap cerca no en troba cap. El panell i les tecles de la conciliació (§6.22 del sistema de disseny) són els mateixos; per això la seva barra recarrega la pàgina.
- **Com s'ha fet, a (27/12/2026), mandats i remeses:** als mandats, la data és la de signatura del mandat que es veu a la fila (el darrer) i es busca pel soci, el número i la referència del mandat. Amb «Cons.» no hi ha ni dates, ni filtre, ni ordre per signatura, ni cerca per referència: dirien qui té mandat. Una remesa no desa quin dia s'ha enviat al banc: la data del filtre és la de cobrament.
- **Com s'ha fet, a (27/12/2026), retornats i devolucions:** als retornats, «Per decidir» es busca pel rebut, el concepte, l'import, el motiu del banc i el número de soci (el nom, amb P4), i la data és la del retorn, en columna pròpia. Les devolucions eren tres taules i ara són una de sola amb el filtre «Tipus» (inscripció, llicència, devolució pendent i càrrec que ja no s'ha de pagar), perquè la cerca, l'ordre i les pàgines siguin de tot el llistat; la referència d'una transferència s'hi busca amb T1.
- **Com s'ha fet la b (27/12/2026):** els filtres d'abans continuen i passen a la barra comuna. **Llicències:** s'hi busca pel titular i, amb C6, pel número federatiu; el filtre i l'ordre per caducitat demanen C6, i sense, l'ordre és pel titular. Primer surten les vigents que caduquen abans i, al final, les ja caducades, les cancel·lades i les no tramitades ([P-1303](../../decisions/pendents.md)). Una caducitat sense confirmar no filtra ni ordena, perquè tampoc no es veu. **Activitats:** s'hi busca pel títol i el lloc; sense triar cap estat surten les que estan en preparació o en marxa, com abans, i «Totes» és una opció. **Homologacions:** s'hi busca pel nom i pel número de la titulació d'origen; l'ordre és el de petició, i `?espera=1` (ENC-135) és un desplegable. Una persona anonimitzada no es troba amb la cerca.
- **Com s'ha fet la (c) (27/12/2026), material i web:** l'inventari ensenya també la data d'alta, que és la que filtra i ordena; les peces de baixa ja no van al final, però s'ordena per estat. A revisions, una sola barra per a les dues taules («Peces que vencen» i «Revisions obertes»); les obertes surten amb la que toca abans primer, com fins ara, perquè són una llista de feina; la data és la de la revisió i «Només les vençudes» hi és com a filtre, amb la mateixa adreça. Els missatges es busquen per motiu, nom i correu (no pel text) i els subscriptors, pel correu. El fitxer dels subscriptors els porta tots, com abans. Inventari, revisions i subscriptors ja tenien un altre formulari: el servidor en distingeix la barra perquè sempre envia l'ordre.
- **Com s'ha fet la (c) (27/12/2026), registre d'activitat:** la cerca mira el nom de l'acció, tal com es llegeix, i el compte, sempre dins de l'abast de qui mira. Mai els valors, el motiu, l'adreça IP ni el nom de la persona. El filtre «Compte» passa a la cerca, perquè un correu d'entrada no surti a l'adreça: ara també val un tros, i un `?account=` antic no filtra. Els altres filtres (acció, tipus i identificador de l'objecte) continuen a l'adreça amb el mateix nom; les dates passen a dir-se `des_de` i `fins_a`. S'ordena per data i per acció. Al servei comú, un camp que sempre té valor s'ordena sense `NULLS LAST`, que no deixava fer servir l'índex de la data.

<a id="enc-122"></a>
## ENC-122 · Tot nom porta a la seva fitxa · PILOT · S · `risc:mitja`

- **Què cal fer:** una etiqueta de plantilla `{% persona p %}` que pinta l'enllaç a la fitxa de soci (o d'usuari, quan hi hagi l'ENC-138) si el compte la pot obrir, i si no, el nom en text. El mateix per a les activitats, amb `{% activitat a %}` i la seva fitxa (AC7). Els càrrecs i els moviments no tenen fitxa pròpia a l'administració (un càrrec només té la pantalla de pagament de qui el paga, i els moviments, el llistat): no s'hi enllaça res fins que n'hi hagi.
- **On:** `apps/members/templatetags/fitxes.py` (`{% load fitxes %}`); les plantilles de mandats, pagaments, llicències (el llistat i «per confirmar»), sol·licituds de baixa d'activitats i «Persones sense fitxa de soci». Quotes ja ho feia: passa a l'etiqueta comuna. El llistat de moviments no ensenya cap nom. A participants, el nom obre la fitxa resumida (R18-03, P-1114), que ja porta «Obre la fitxa del soci» només amb P4: es queda com és. Homologacions, quan DISSENY en refaci la plantilla.
- **P-1293 = B ([135](../../decisions/135-respostes-del-propietari-del-27-12-2026.md)):** el nom també porta a la fitxa a les remeses (els socis d'una remesa i les quotes excloses de la previsualització), els retornats (on fins ara només sortia el número: el nom hi surt amb P4), les devolucions (el llistat, «Revisa» i «Torna els diners»), «Reenvia l'enllaç», el llistat de la conciliació i «Registra un pagament a mà». «Casa la línia a mà», que és al panell de la conciliació (§6.22 del sistema de disseny), es queda en text: allà el nom és l'etiqueta de la casella que tria el càrrec.
- **Criteris d'acceptació:** (1) amb P4, el nom enllaça; sense, és text i l'HTML no porta l'identificador; (2) una persona anonimitzada surt amb la referència i sense enllaç; (3) els permisos es calculen una vegada per petició; (4) la fitxa torna a comprovar el permís.

<a id="enc-123"></a>
## ENC-123 · Seccions plegables a la fitxa del soci · PILOT · M · `risc:mitja`

![Proposta: la fitxa del soci amb les seccions plegades](../../../design/wireframes/millores-2026-12/a4.png)

- **Què cal fer:** quotes, activitats, llicència, pagaments, historial d'estats i tipus, correccions de la data d'alta i consentiments surten plegats amb una línia de resum («Quota 2027 · Pagada · 3 més»). En obrir-la, les 5 més recents; «Carrega'n 5 més» n'afegeix 5. «Activitats» diu les inscripcions de la persona (activitat, data i estat), també les cancel·lades i les caducades, sense el motiu (P-1276, decisió [137](../../decisions/137-respostes-del-propietari-del-28-12-2026.md)); «Pagaments», cada intent de pagament, també els fallits (data, concepte, mètode, estat i import), amb l'enllaç a la fitxa del pagament. Són només de lectura (P-1275 B, decisió [135](../../decisions/135-respostes-del-propietari-del-27-12-2026.md)).
- **On:** `apps/members/views/admin_member_sections.py` (nou), `templates/members/member_detail.html` i un fragment per secció.
- **Permís de cada secció:** quotes, P10; activitats, AC7 i AC8, amb l'abast d'AC8 («les seves sessions»: només les confirmades d'on la persona fa classe); llicència, P19; pagaments, B6; historial, P4 (també amb «dades mínimes»); correccions de la data d'alta, P4 sencer; consentiments, C2.
- **Configurable:** `members.detail_rows` (5; d'1 a 50; [VC-80](../../planning.md#valors-configurables), AJ01-21), a «Ajustos > Socis».
- **Criteris d'acceptació:** (1) la línia plegada diu l'estat vigent sense obrir-la; (2) sense JavaScript, la secció s'obre i «Carrega'n més» és un enllaç; (3) cada fragment torna a comprovar el permís de la secció; (4) si no queda res per carregar, el botó no hi és; (5) amb 40 quotes, la fitxa no fa més consultes que amb 2.
- **Com s'ha fet (27/12/2026):** la línia plegada també diu les quotes antigues sense pagar («6 més (1 sense pagar)») i les llicències per confirmar («2 més (1 per confirmar)»), perquè no quedin amagades. El «des del» de l'historial no surt en un soci importat de Cluber: seria la seva data d'alta, que «dades mínimes» no veu. `?obre=<secció>` deixa una secció oberta: és on es torna després d'un formulari o d'un error, i on porta «Carrega'n més» sense JavaScript.

<a id="enc-124"></a>
## ENC-124 · «Altes pendents» a tota l'amplada · DISSENY · S · `risc:baix`

![Proposta: les altes pendents en una taula ampla](../../../design/wireframes/millores-2026-12/a6.png)

- **Què cal fer:** a l'escriptori, una taula (persona, tipus, data, canal, avís de duplicat, «Aprova» i «Rebutja») i el text d'ajuda plegat a «Com funciona». Al mòbil, les targetes d'ara. Després, repassar les pantalles que fan servir `dades-soci`.
- **On:** `templates/members/join_requests.html`; cap canvi de servei ni de permís (P3).
- **Criteris d'acceptació:** (1) a 1280 px es veuen vuit altes sense baixar; (2) aprovar i rebutjar fan el mateix que ara, amb el motiu obligatori en rebutjar; (3) el nom obre la fitxa de l'alta.

<a id="enc-125"></a>
## ENC-125 · Duplicar des del llistat d'activitats · PILOT · S · `risc:baix`

- **Què cal fer:** a cada fila, «Duplica» obre un diàleg amb la data d'inici de la còpia i porta a l'esborrany nou. És el mateix servei (`apps/activities/duplicate.py`) i el mateix permís.
- **Criteris d'acceptació:** (1) la còpia és idèntica a la que surt des de la fitxa; (2) sense permís, el botó no hi és i la ruta respon «no trobat»; (3) sense JavaScript, el botó porta al formulari de la fitxa; (4) un error de data es diu dins del diàleg.
- **Com s'ha fet (27/12/2026):** «Duplica» és un enllaç al formulari de la fitxa (`?duplica=1#duplica`), que la finestra comuna de l'ENC-169 porta al llistat. No hi ha cap formulari ni cap ruta nova. El formulari de la fitxa s'envia amb HTMX perquè l'error surti al mateix lloc, també dins de la finestra; sense JavaScript s'envia com sempre. La fila continua portant a la fitxa.

<a id="enc-126"></a>
## ENC-126 · «Afegeix-ne un de nou» als desplegables de catàleg · PILOT · M · `risc:mitja`

![Proposta: afegir un element sense sortir del formulari](../../../design/wireframes/millores-2026-12/a9.png)

- **Què cal fer:** una peça comuna: al final del desplegable, «Afegeix-ne un de nou» obre un diàleg amb els camps mínims, desa l'element i el deixa triat, sense perdre el que ja s'havia escrit.
- **On:** tipus de material, centres, llocs, tipus d'activitat, subtipus i projectes de medi ambient, tipus de llicència, nivells i departaments. Cada un amb el servei i el permís que ja té el seu catàleg.
- **Comprovat al codi (27/12/2026):** els nou catàlegs tenen servei i permís propis, i tots caben en un diàleg curt.
  - «Tipus d'activitat» vol dir, avui, tipus de sortida: el tipus d'activitat com a dada arriba amb l'ENC-142.
  - El tipus de llicència es crea sense preu. L'únic desplegable on fa falta és el de «Registra la llicència que algú ja té»; als preus, el formulari de crear-ne un ja és a la mateixa pantalla.
  - Hi entra tot formulari que tria un element del catàleg per desar-lo. No hi entren els filtres, els formularis de l'àrea del soci ni els desplegables que només ofereixen una part del catàleg (el nivell oficial i el de destinació d'una homologació, que són els d'una agència; el departament d'un document de recerca). El tipus de la primera llicència d'un alumne, tampoc: sense preu no es pot demanar.
  - El centre habitual d'un lloc ja en pot crear un al mateix formulari (R18-05): es queda com és.
  - Els centres ja no deixaven crear dos noms idèntics, però sí variants amb altres majúscules, accents o espais. Des d'un desplegable, ara tampoc, com a tots els altres; la pantalla de «Centres» encara les deixa crear. Si ja hi ha dues variants, s'ofereix l'activa.
- **Fora d'abast:** tarifes i preus. Són diners: porten data d'entrada en vigor i avís al tresorer (RN-AJ-04).
- **Criteris d'acceptació:** (1) l'opció només surt amb el permís d'editar aquell catàleg; (2) un nom repetit s'avisa i ofereix triar el que ja hi és; (3) queda al registre d'activitat; (4) en tancar el diàleg, el focus torna al desplegable; (5) sense JavaScript, hi ha un enllaç al catàleg.

<a id="enc-163"></a>
## ENC-163 · Els imports es veuen i s'escriuen com a euros · DISSENY i PILOT · M, en dues PR · `risc:alt` (diners)

![Proposta: el camp d'import, avui i com quedaria](../../../design/wireframes/millores-2026-12/a_euro.png)

- **Què passa avui:** cada pantalla té el seu camp. S'hi escriu «45» i es queda «45»; que són euros ho diu un text a part. A més, la majoria rebutgen «45 €», i cap no accepta «1.234,50». Als llistats, un import de més de mil surt sense el punt («1234,56 €»).
- **Què cal fer:** un sol camp d'import i una sola manera d'ensenyar-los, a tota la plataforma.
  1. **El camp:** el símbol «€» sempre a la vista, dins del camp i a la dreta; els números alineats a la dreta i del mateix ample. En sortir del camp, «45» passa a «45,00» i «1234,5», a «1.234,50». Al mòbil surt el teclat de números.
  2. **Què accepta:** «45», «45,5», «45.50», «1.234,50» i «45 €», també enganxat. Un sol punt amb tres xifres al darrere («1.234») són milers, i la persona ho veu escrit abans de desar.
  3. **Com es veu:** «1.234,50 €» a tot arreu, amb el punt dels milers, dos decimals i el símbol sempre a la mateixa línia. A les taules, alineat a la dreta. Els negatius, amb el signe davant. Un preu de zero que vol dir gratuït, «Gratuït».
- **On:** `apps/core/money.py`, nou, amb `EuroField` (avui a `activities/forms.py`) i `euros()` (avui a `core/charges.py`, amb una altra versió a `members/fees.py`); `templates/core/_camp_import.html` i `static/js/import.js`. El fan servir tots els formularis amb imports (avui, en una vintena de fitxers), i també els «Ajustos» de tipus diners. Marxen els «En euros.» i els «(€)» de les etiquetes.
- **El que no canvia:** es desa en cèntims (enter) i qui valida és el servidor. El navegador només dona format.
- **Moneda:** euro, en un sol lloc del codi. No hi ha cap altra moneda al pla.
- **PR:** (a) el camp, el format i les pantalles de preus (activitats, tarifes, llicències, quotes i ajustos); (b) tresoreria, despeses, ajuts, remeses i la resta.
- **Criteris d'acceptació:** (1) les cinc maneres d'escriure donen els mateixos cèntims que diu la taula de proves; (2) tres decimals o un text es rebutgen, i el que s'havia escrit es queda al camp; (3) mai no es fa servir un número amb coma flotant; (4) sense JavaScript, el camp funciona i ensenya el «€»; (5) el format no mou el cursor mentre s'escriu; (6) un lector de pantalla diu «import en euros»; (7) una prova recorre els formularis i falla si algun import no fa servir aquest camp; (8) les exportacions CSV i els fitxers del banc no canvien.

<a id="enc-169"></a>
## ENC-169 · Finestres emergents i reconfirmacions (Hojaldre) · DISSENY i PILOT · M · `risc:mitja`

![Proposta: la reconfirmació en desapuntar-se](../../../design/wireframes/millores-2026-12/a_dialeg.png)

- **Què passa avui:** només hi ha una finestra, la fitxa d'un participant. Cada reconfirmació és una pàgina, una casella o res.
- **Què cal fer:** una sola peça (`templates/core/_dialeg.html`, amb l'element `<dialog>`) per a avisos, formularis curts i reconfirmacions. Si se n'obre una a sobre d'una altra, la de sota s'enfonsa una mica; Esc tanca només la de dalt, i el focus torna al botó que l'havia obert. Com a màxim, dues capes.
- **Una reconfirmació sempre diu:** què passarà, què costa o què es torna, si es pot desfer, i dos botons amb el verb («Desapunta'm» i «M'hi quedo»), mai «D'acord» i «Cancel·la».
- **On va primer:** desapuntar-se d'una activitat, demanar la baixa de soci, cancel·lar una activitat amb inscrits, anul·lar un càrrec, treure un avís o un document, retirar un permís i sortir amb canvis sense desar.
- **El que no canvia:** les regles, els motius obligatoris i el doble factor. L'import a tornar el calcula el servidor amb les regles de cancel·lació que ja hi ha, i es torna a comprovar en confirmar.
- **Criteris d'acceptació:** (1) amb Tab no se surt de la finestra, i el fons no es mou; (2) si l'import ha canviat entre obrir i confirmar, s'avisa i no es fa res; (3) sense JavaScript, el mateix botó porta a una pàgina de confirmació; (4) l'acció destructiva mai no és la que té el focus en obrir; (5) dos clics seguits fan una sola acció; (6) al mòbil surt de baix i els botons no queden tapats pel teclat.
