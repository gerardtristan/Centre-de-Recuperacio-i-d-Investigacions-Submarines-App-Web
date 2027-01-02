# C. Activitats, llicències i material

Part del [catàleg de funcionalitats](../cataleg.md). Llegit del codi de `master` 61874b39 (02/01/2027). Mòduls: 02 Activitats (cursos i sortides), 06 Llicències i 03 Material. Apps: `activities`, `licences`, `equipment`.

Des de la #1237, el menú té dos grups: **Cursos** (Cursos, Catàleg de cursos, Passar llista, Reforços, Homologacions i Importació de titulacions) i **Activitats** (Activitats, Calendari, Medi ambient, Llocs, Sol·licituds de baixa i Informes).

Totes les rutes d'administració són sota `/gestio/` (sessió d'administració amb doble factor). «Responsables d'activitats» vol dir els quatre rols que la matriu inicial tracta igual al 02: Responsable de cursos i sortides, Tresorer, Administrador i President.

## Catàleg i llocs

<a id="c-01"></a>
### C-01 · Fitxes del catàleg de cursos i especialitats

- **Qui:** Responsables d'activitats (AC6, veure i editar).
- **On:** Cursos → Catàleg de cursos (`/gestio/activitats/cataleg/`, fitxa nova `/gestio/activitats/cataleg/nova/`, fitxa `/gestio/activitats/cataleg/<id>/`)
- **Entra i surt:** nom, tipus (curs o especialitat), requisits per defecte (nivell mínim, especialitats, edat, llicència, mode de requisits), preu de reforç; surt la fitxa, que es fa servir en crear un curs. Si no es tria cap mode de requisits, val l'ajust general, i des de la #1018 (ENC-049) l'opció ho diu: «El de l'ajust general (Avís)». Res no s'esborra: s'activa o es desactiva. Des de la #1003 (ENC-047) s'hi tria també el «Nivell oficial que es tramita»: quan s'emet el certificat d'un apte (C-41), s'obre la tramitació de primera estrella (C-47), també als cursos ja creats de la fitxa; amb «Cap», no es tramita res. Només s'hi trien nivells actius de l'agència de destinació; el que la fitxa ja tenia s'hi queda encara que es desactivi. D'inici no hi ha cap nivell: primer s'han de crear a C-03 amb aquella agència. Des de la #1361 (P-1384 = B, decisió 142), la fitxa pot dir també la «titulació d'instructor que demana»: neix buida a totes i, buida, no es comprova res. Només la mira el quadrant (C-112). Quins cursos porten nivell oficial [A verificar: responsable de cursos i sortides].
- **Estats:** fitxa activa ↔ desactivada.
- **Ajustos i interruptors:** `activities.default_requirements_mode` (mode de requisits general, «avís» d'inici; la pantalla en mostra el valor i l'enllaç a l'ajust); `activities.homologation_target_agency` (FECDAS: de quina agència són els nivells oficials).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.catalogue.entry_created`, `activities.catalogue.entry_updated`, `activities.catalogue.active_changed`.
- **Estat:** funciona.
- **Depèn de:** C-03 (nivells i agències); A-92 («Afegeix-ne un de nou»: nivell i departament).
- **Alimenta:** C-02; C-09; C-24 (requisits copiats); C-39 (preu de reforç); C-41; C-47 (nivell oficial); C-80; C-112 (la titulació d'instructor).

<a id="c-02"></a>
### C-02 · Preus de les fitxes del catàleg (i «inclou la primera llicència»)

- **Qui:** Responsables d'activitats (AC6, veure i editar). «Inclou la primera llicència»: Secretaria, Resp. cursos, Tresorer, Administrador i President (AC27, veure); Responsables d'activitats (AC28, veure i editar).
- **On:** Cursos → Catàleg de cursos → fitxa → «Preu nou» (`/gestio/activitats/cataleg/<id>/`)
- **Entra i surt:** preu de soci i preu no soci (el nom, des de la #1185; la #1159, del mateix dia, en deia «preu general»), en euros (#1140); un preu 0 es veu com a «Gratuït», data d'entrada en vigor, si inclou la primera llicència (la casella surt marcada si la fitxa té nivell oficial, C-01); surt una versió nova del preu. Les activitats ja creades no canvien.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** avís de canvi de diners (plantilla comuna de F) al tresorer i a la junta.
- **Registre d'activitat:** `activities.catalogue.price_changed`.
- **Estat:** funciona.
- **Depèn de:** C-01; F (Avís de canvi d'un valor de diners).
- **Alimenta:** C-09 (preu estàndard copiat); C-48 (curs que inclou la primera llicència).

<a id="c-03"></a>
### C-03 · Tipus d'activitat, subtipus de medi ambient, projectes, nivells i agències de titulació

- **Qui:** Responsables d'activitats (AC6, veure i editar).
- **On:** Cursos → Catàleg de cursos, a la mateixa pàgina (`/gestio/activitats/cataleg/`)
- **Entra i surt:** nom; per al tipus d'activitat (abans «tipus de sortida»), el mode de requisits propi i les seves cinc característiques; per al projecte, objectiu i departament; per al nivell, l'ordre (rang) i l'agència; per a l'agència, el nom (des de la #1001, ENC-045; la instal·lació ja porta FECDAS, PADI, SSI, CMAS i NAUI). Res no s'esborra: s'activa o es desactiva. Una agència desactivada ja no es tria per a un nivell o una titulació nous, i les titulacions que la tenen no canvien; la de destinació de les homologacions no es pot desactivar sense canviar abans l'ajust. El nom d'un projecte només és un enllaç per a qui té AC14 (des de la #1015). Des de la #1109 (ENC-108, P-1248 = A), a la taula «Projectes de medi ambient» hi ha «Dona'l per acabat» i «Torna'l a obrir»: un projecte acabat ja no es tria per a cap sortida nova, i les que ja el tenen el conserven, amb els seus resultats. **Característiques d'un tipus** (des de les #1232, #1235 i #1246; ENC-142, RN-M02-70): de busseig, amb inscripció, amb preu, de medi ambient i surt a la web. Decideixen quins camps demana el formulari (C-09) i què ensenya cada pantalla; un curs les té totes menys medi ambient. Es canvien a la mateixa pàgina, amb AC6. No es pot si alguna activitat d'aquell tipus ja té inscripcions o càrrecs, ni si una de publicada deixaria de complir el que demana publicar-la (el missatge en diu el nom); tampoc es pot treure «medi ambient» si alguna hi té subtipus, projecte, resultats o documents (P-1281), ni posar «surt a la web» si n'hi ha de publicades o fetes (P-1283). Treure la inscripció torna a «oberta» les tancades a inscripcions. Tipus nous d'inici: Conferència (inscripció i web), Reunió (cap), Assemblea (inscripció) i Fira (web); «Immersió» es diu «Sortida de busseig», i «Medi ambient», «Sortida de medi ambient».
- **Estats:** actiu ↔ desactivat; projecte actiu ↔ acabat (#1109).
- **Ajustos i interruptors:** `activities.homologation_target_agency` (FECDAS; la que no es pot desactivar).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.catalogue.type_created` (també una agència), `activities.catalogue.default_mode_changed`, `activities.catalogue.entry_updated` (les característiques), `activities.catalogue.level_created`, `activities.catalogue.active_changed`, `activities.catalogue.project_status_changed`.
- **Estat:** funciona.
- **Depèn de:** B (Departaments, centres de cost i comptes) per al departament del projecte; A-92 («Afegeix-ne un de nou»: departament del projecte).
- **Alimenta:** C-01; C-09; C-10 i C-14 (un projecte acabat no es tria ni es copia); C-24 (nivells i mode); C-43, C-49 i C-50 (nivells i agències); C-51 i C-54 (projectes); C-80; A-92 (se'n pot crear un des del desplegable d'un formulari); C-20 (el tipus que surt a la web); C-106 (a quins tipus surt un camp).

<a id="c-04"></a>
### C-04 · Llocs i centre habitual

- **Qui:** Resp. cursos, Resp. material, Tresorer, Administrador i President (AC21, veure); Responsables d'activitats (AC22, veure i editar). Crear un centre de busseig nou des del lloc (també es pot fer a C-07): qui té MT8 (Resp. material, Tresorer, Administrador, President).
- **On:** Activitats → Llocs (`/gestio/activitats/llocs/`, nou `/gestio/activitats/llocs/nou/`, fitxa `/gestio/activitats/llocs/<id>/`)
- **Entra i surt:** nom, notes, coordenades (enllaç «Obre al mapa», al servei de mapes de l'ajust, des de la #1075), centre habitual (o un centre nou al moment); surt el lloc que es tria a les activitats i a les sessions.
- **Estats:** actiu ↔ desactivat (un lloc desactivat no es tria per a res nou).
- **Ajustos i interruptors:** `activities.map_service_url` (OpenStreetMap d'inici; adreça `https` amb `{latitud}` i `{longitud}`; Administrador, AJ02-30; P-1119 = B).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.place.created`, `activities.place.updated`, `activities.catalogue.active_changed`, `equipment.usual_centre_changed`, `equipment.centre_created`; intent d'editar sense AC22: `activities.place.edit_denied`.
- **Estat:** funciona.
- **Depèn de:** C-07.
- **Alimenta:** C-05; C-06; C-09; C-11; C-82 (centre proposat per al lloguer); A-92 (se'n pot crear un des del desplegable d'un formulari); C-99 (el lloc); C-15 (el centre habitual); F-38 (la cerca global).

<a id="c-05"></a>
### C-05 · Preu estàndard d'un lloc

- **Qui:** Responsables d'activitats (AC22, veure i editar); la resta amb AC21, veure.
- **On:** Activitats → Llocs → fitxa del lloc (`/gestio/activitats/llocs/<id>/`)
- **Entra i surt:** preu de soci i preu no soci, data d'entrada en vigor, nota; surt una versió nova. Les activitats ja creades no canvien.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** avís de canvi de diners al tresorer i a la junta.
- **Registre d'activitat:** `activities.place.price_changed`.
- **Estat:** funciona.
- **Depèn de:** C-04; F (Avís de canvi d'un valor de diners).
- **Alimenta:** C-09 (preu d'una sortida, segon nivell).

<a id="c-06"></a>
### C-06 · Preu base per sortida d'un centre de busseig

- **Qui:** Resp. cursos, Resp. material, Tresorer, Administrador i President (AC21, veure); Responsables d'activitats (AC22, veure i editar).
- **On:** Activitats → Llocs → «Preu base dels centres» (`/gestio/material/centres/preu-base/`)
- **Entra i surt:** centre actiu, preu de soci i preu no soci, data d'entrada en vigor, nota; surt una versió nova i l'historial.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** avís de canvi de diners al tresorer i a la junta.
- **Registre d'activitat:** `equipment.centre_price_changed`; intent sense AC22: `equipment.centre_price_edit_denied`.
- **Estat:** funciona.
- **Depèn de:** C-07; C-04 (centre habitual del lloc); F (Avís de canvi d'un valor de diners); A-92 («Afegeix-ne un de nou»: centre).
- **Alimenta:** C-09 (preu d'una sortida, tercer nivell, si ni l'activitat ni el lloc no en tenen); C-07 (el preu base a la fitxa del centre).

<a id="c-07"></a>
### C-07 · Centres de busseig i tarifes de lloguer

- **Qui:** Resp. material, Tresorer, Administrador i President (MT8, veure i editar); Resp. cursos (MT8, veure).
- **On:** des de la #928 (ENC-022 a): Material → Centres de busseig (`/gestio/material/centres/`; entrada pròpia del menú des de la #1276; fitxa `/gestio/material/centres/<id>/`). Un centre també es pot crear, només amb el nom, des del formulari d'un lloc (C-04).
- **Entra i surt:** nom i dades del centre (crear-lo, editar-lo i desactivar-lo); tarifa nova per tipus de material (etiqueta, cost, preu de soci i preu no soci, des de quan —mai abans d'avui— i motiu), que és una versió nova i no canvia l'anterior; retirar una línia amb motiu; l'historial de tarifes. Des de la #1276 (ENC-152), la tarifa nova s'escriu a la fila de sota de la taula («Desa la fila»); si hi ha un error, el que s'havia escrit s'hi queda. La capçalera diu el preu base per sortida (C-06) a qui té AC21. Qui només té «veure» no veu els formularis. Des de la #1180, un nom de centre repetit surt com un error del formulari; abans la pantalla fallava.
- **Estats:** centre actiu ↔ desactivat; tarifa vigent → retirada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** avís de canvi de diners al tresorer i a la junta en una tarifa nova (F-15).
- **Registre d'activitat:** `equipment.centre_created`, `equipment.centre_changed`, `equipment.rate_created`, `equipment.rate_retired`.
- **Estat:** funciona.
- **Depèn de:** C-96 (els tipus de material de les tarifes); A-92 («Afegeix-ne un de nou»: tipus de material de la tarifa); C-06 (el preu base que surt a la capçalera).
- **Alimenta:** C-04; C-06; C-82 (preu del material llogat); C-84; C-90; F-15 (l'avís de canvi de diners); A-92 (se'n pot crear un des del desplegable d'un formulari); C-15 (la tarifa del centre habitual); C-107 (els imports predeterminats); F-38 (la cerca global).

## Cursos i sortides

<a id="c-08"></a>
### C-08 · Llistats de cursos i d'activitats (abans «Cursos i sortides»)

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** des de les #1237 i #1241 (ENC-143), dos llistats: Cursos → Cursos (`/gestio/activitats/cursos/`) i Activitats → Activitats (`/gestio/activitats/`). Les adreces d'abans amb la classe o amb els reforços hi redirigeixen.
- **Entra i surt:** filtres per estat (per defecte, en preparació o en marxa) i, a «Activitats», per tipus; surt la llista paginada, amb enllaços a Llocs i al Catàleg si hi té permís. Els cursos amb reforços per decidir tenen, des de la #1241, el seu propi llistat, «Reforços» (C-39); de la #970 a llavors eren un filtre d'aquí. Des de la #1150 (ENC-125), «Duplica» a cada fila, amb AC7 d'edició (C-14). Des de la #1177 (ENC-121), es busca pel títol o el lloc (des de la #1249, també el que s'ha escrit a mà), es filtra per dates d'inici, tipus i estat, i s'ordena per inici, títol, tipus, lloc o estat. Des de la #1199 (ENC-129), el filtre «Places a les properes» ensenya les que tenen places lliures (amb el total) o poca ocupació, com les xifres del dashboard.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-09; C-39 (els reforços per decidir); F-01 (la xifra hi porta, ja filtrat).
- **Alimenta:** C-10 a C-17 (C-14, des de la fila); F-38 (la cerca global).

<a id="c-09"></a>
### C-09 · Crear un curs o una activitat

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** Cursos → Cursos → «Curs nou» (`/gestio/activitats/curs/nou/`) i Activitats → Activitats → «Activitat nova» (abans «Sortida nova»; `/gestio/activitats/sortida/nova/`)
- **Entra i surt:** fitxa del catàleg (curs) o tipus, subtipus i projecte no acabat (sortida), títol, descripció, dates, data límit d'inscripció, lloc, punt de trobada, places, preus (amb motiu si no són els estàndard), termini de pagament, «Oberta a no socis» (el nom, des de la #1185), requisits (nivell, especialitats, edat, llicència, mode), responsable, departament i centre de cost, enllaç a la previsió; surt l'activitat en esborrany amb el preu estàndard copiat, el material de la seva llista copiat (C-80). El cost de material previst surt sol (C-15). Des de les #1191 i #1192 (ENC-170), a sota de cada data es llegeix el dia de la setmana i si és festiu o tancat (A-91), i «Obre el calendari» (`/gestio/calendari/`) ensenya el mes amb els caps de setmana, els dies del calendari del club i el que ja hi ha programat i el compte pot veure; des de la #1201, en caselles, amb una «F» o una «T» als festius i als dies tancats i el nom de l'activitat. Si es desa un dia festiu o tancat, un missatge ho diu, però es desa igualment. Si en triar el dia l'hora s'ha quedat a les 00:00, també ho avisa. Sota la data límit d'inscripció es llegeix quants dies abans de l'inici és; el camp continua sent una data (P-1277, opció per defecte). Des de la #1249 (ENC-142), en una activitat primer es tria el tipus i el formulari només demana els camps que li toquen (C-03): sense inscripció no hi ha places, data límit ni requisits; sense preu, cap preu; el lloc, si no és de busseig, es pot escriure a mà. Canviar de tipus a mig fer no perd el que ja s'havia escrit. Una activitat amb preu que no és de busseig no té preu estàndard: cal escriure els dos. «Cal llicència vigent» surt marcat d'entrada només en les de busseig (P-1282 = A, decisió 140). Des de la #1261 (ENC-164), demana també les dades pròpies de la fitxa que toquen al tipus i al subtipus triats (C-106); cap no és obligatòria.
- **Estats:** activitat nova en «esborrany».
- **Ajustos i interruptors:** `activities.default_payment_window_hours` (72 h), `activities.default_requirements_mode` («avís»).
- **Avisos i correus:** des de la #1087 (ENC-087), `avis-canvi-diners` al Tresorer i a la Junta, i l'avís a la safata, si el preu és diferent de l'estàndard, també en un esborrany (F-15). Amb el preu estàndard, o si no n'hi ha cap, no surt.
- **Registre d'activitat:** `activities.activity.created`.
- **Estat:** funciona.
- **Depèn de:** C-01; C-02; C-03; C-04; C-05; C-06; C-80; B (Departaments, centres de cost i comptes); A-92 («Afegeix-ne un de nou»: tipus, lloc i departament); A-91 (l'avís d'un dia festiu o tancat); C-106 (les dades pròpies de la fitxa).
- **Alimenta:** C-10; C-11; C-12; C-15; C-20; C-21; C-80; C-13; C-14; F-15 (l'avís d'un preu diferent); C-08; C-102 (el calendari).

<a id="c-10"></a>
### C-10 · Editar una activitat

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** Cursos o Activitats → fitxa → «Edita» (`/gestio/activitats/<id>/edita/`)
- **Entra i surt:** els mateixos camps que en crear-la; un preu diferent de l'estàndard demana motiu. Només mentre és editable (abans de feta). Des de la #1279 (ENC-148, P-1350 = B), en canviar el tipus, un avís diu si el material s'ha canviat o s'ha conservat, amb l'enllaç per mirar-lo (C-80). Des de la #1082 (ENC-083), les places no poden baixar de les ocupades (confirmades, pendents de pagament i ofertes): la pantalla diu quantes n'hi ha i que abans s'han de cancel·lar inscripcions. Des de la #1096 (ENC-095), en canviar les dates, les peces del club assignades, previstes o ja lliurades, passen als dies nous (C-82) i, si n'hi ha que no hi caben, la pantalla ho diu en desar, amb un avís per a les previstes («Cal tornar a assignar N peces del club…») i un altre per a les lliurades («Hi ha N peces ja lliurades…»). Des de la #1110 (ENC-105, P-1254 = A), els lloguers també passen als dies nous, amb el mateix cost, preu i càrrec, i un tercer avís diu quants se n'han de revisar amb el centre («Cal revisar N lloguers amb el centre…»). El projecte de medi ambient acabat que la sortida ja tenia s'hi conserva; un altre d'acabat no s'hi pot posar (#1109). Des de la #1125 (ENC-114), una sortida també conserva el tipus i el subtipus que ja tenia, encara que després s'hagin desactivat. Des de la #1228 (ENC-179, MAN-85), també el departament i el centre de cost. Les dates tenen el mateix calendari i els mateixos avisos que en crear-la (C-09; #1191 i #1192). Des de la #1249, demana els camps del tipus, com en crear-la. Des de la #1261 (ENC-164), també les dades pròpies de la fitxa (C-106), que es llegeixen a la fitxa de l'activitat. Un camp que ja no es demana conserva el valor i s'hi continua veient. Si algú el desactiva mentre un altre l'omple, la pantalla diu que aquella dada no s'ha desat (#1262). Des de la #1293, si algú altre ha canviat les dades pròpies mentre s'omplia el formulari, no es desa res: surt el valor d'ara i es conserva el que s'havia escrit (P-1346 = B, decisió 140).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `canvi-programa`, i l'avís a la safata, a cada inscrit amb plaça, si canvien les dates, el lloc o el punt de trobada (des de la #1082; un per desat). `avis-canvi-diners` al Tresorer i a la Junta, i l'avís a la safata, si canvia el preu o l'estàndard i el preu queda diferent de l'estàndard (des de la #1087; F-15).
- **Registre d'activitat:** `activities.activity.updated` (una entrada per camp, amb el valor anterior).
- **Estat:** funciona.
- **Depèn de:** C-03 (els projectes i els tipus que es poden triar); C-09; C-14; C-08; F-18 (text dels correus); A-92 («Afegeix-ne un de nou»: tipus, lloc i departament); A-91 (l'avís d'un dia festiu o tancat); B-53 (el departament i el centre de cost que conserva); C-104 (les dates canviades des del calendari); C-106 (les dades pròpies de la fitxa); C-80 (si el material canvia amb el tipus).
- **Alimenta:** C-20; C-24; C-80 (el botó «Llista de material» de la fitxa, amb MT5, i el canvi de tipus); C-15 (les places, el lloc i els dies); A-89 (l'avís a la safata de l'alumne); C-82 (els dies del material); F-15 (l'avís d'un preu diferent); C-99 (només si es pot editar).

<a id="c-11"></a>
### C-11 · Sessions, instructors i programa del dia

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** Cursos o Activitats → fitxa (`/gestio/activitats/<id>/`)
- **Entra i surt:** sessió (teoria, piscina o mar; data, hora, lloc actiu, quants instructors calen i quins), canviar-la o cancel·lar-la amb motiu; blocs del programa d'una sortida (hora, activitat, funció de qui se n'encarrega, lloc). Els instructors han de ser soci actiu amb llicència tècnica vigent el dia (un soci impagat no compta com a actiu, #904). Des de la #1096 (ENC-095), en canviar el dia d'una sessió, les seves peces de material la segueixen, com a C-10, des de la #1110 també els lloguers i, des de la #1126, el material propi. Cancel·lar una sessió deixa lliure el material que tenia previst i no se n'hi pot assignar de nou (C-91; #1110, P-1255 = A). La data d'una sessió té el mateix calendari i l'avís de dia festiu o tancat que C-09 (#1191 i #1192). Des de la #1361 (P-1383 = B, decisió 142), cada sessió diu quants instructors calen, d'1 a 99; d'inici 1, també a les que ja hi havia. Si en falten, la fitxa diu «Falta 1 instructor» o «Falten 2 instructors». Per publicar un curs n'hi continua havent prou amb un per sessió. Des de la #1329 (ENC-171), els que falten també es poden posar tots alhora des del quadrant de la setmana (C-112).
- **Estats:** sessió viva → cancel·lada.
- **Ajustos i interruptors:** `activities.instructor_requirements_mode` («bloqueig» d'inici: qui no compleix no s'assigna; amb «avís», s'assigna marcat).
- **Avisos i correus:** `canvi-programa` als inscrits amb plaça quan s'afegeix, canvia o es cancel·la una sessió i, des de la #1082 (ENC-083), quan canvia el programa del dia. Un correu per desat; en un esborrany, cap. Canviar quins instructors té o quants en calen no avisa els inscrits. Qui és a la llista d'espera no en rep.
- **Registre d'activitat:** `activities.session.added`, `activities.session.updated`, `activities.session.cancelled`, `activities.session.instructors_changed`, `activities.programme.changed`.
- **Estat:** funciona.
- **Depèn de:** C-04; C-77; A (Soci actiu; un impagat no compta, A-70); A (Comptes d'administrador i rols, rol d'instructor); F-18 (text dels correus); C-09; C-19; C-08; A-92 («Afegeix-ne un de nou»: lloc); A-91 (l'avís d'un dia festiu o tancat); C-99 (les sessions d'una sèrie); C-103 (l'instructor canviat des del calendari); C-104 (les sessions mogudes des del calendari); C-112 (els instructors confirmats al quadrant).
- **Alimenta:** C-82 (els dies del material); C-91 (cancel·lar-la allibera el material previst); C-12 (publicar demana sessions, si és un curs, i instructors); C-15 (els dies); C-35; C-36; C-42; C-58; A (Elements sense responsable); A-89 (l'avís a la safata de l'alumne); C-39; C-102 (el calendari); C-111 (les sessions assignades); C-112 (les sessions on falten instructors).

<a id="c-99"></a>
### C-99 · Sessions que es repeteixen

- **Qui:** Responsables d'activitats (AC7, veure i editar), com per afegir una sessió.
- **On:** des de la #1197 (ENC-170): Cursos o Activitats → fitxa → «Afegeix sessions que es repeteixen» (`/gestio/activitats/<id>/sessions/serie/`). Només mentre l'activitat es pot editar.
- **Entra i surt:** dia de la setmana, a partir de quin dia, quantes sessions (d'1 a 52) i l'hora de començar i d'acabar → les dates proposades, que se salten els dies festius i tancats del calendari del club (A-91) i diuen quins i per què. Cada data es pot canviar o treure; la classe, el lloc, quants instructors calen (#1361) i quins són els mateixos per a totes. Es desen totes o cap, amb les regles de C-11. Si ja hi són totes iguals, no se'n repeteix cap; si n'hi ha alguna, ho diu i no en desa cap. Una data fora de les de l'activitat surt amb un avís, però es pot desar (P-1278, opció per defecte). Després són sessions com les altres: un festiu nou no en mou cap.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `canvi-programa` als inscrits amb plaça: un sol correu per tota la sèrie; en un esborrany, cap.
- **Registre d'activitat:** `activities.session.added`, una entrada per sessió.
- **Estat:** funciona.
- **Depèn de:** C-10 (que es pugui editar); C-04 (el lloc); A-91 (els dies que se salta); A-92 («Afegeix-ne un de nou»: lloc); F-18 (text del correu).
- **Alimenta:** C-11 (les sessions); C-12; C-35; C-42; C-58; A-89 (l'avís a la safata); C-102 (el calendari).

<a id="c-12"></a>
### C-12 · Publicar, tancar i reobrir inscripcions, marcar feta

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** Cursos o Activitats → fitxa → botons d'estat (`/gestio/activitats/<id>/`)
- **Entra i surt:** l'acció; per reobrir, una data límit nova opcional. Publicar demana data límit futura, llocs actius i (curs) alguna sessió i totes amb instructor. Des de la #1059 (ENC-074, P-1116 = B), un curs sense cap sessió no es pot publicar, i la fitxa ho diu. Des de la #1249 (ENC-142), una activitat d'un tipus sense inscripció es publica sense data límit i no té el pas de tancar ni reobrir inscripcions. Des de la #1339, la data per reobrir té el calendari del club (A-91). Des de la #1313 (P-1397 = B, decisió 141), en tancar inscripcions es torna a mirar el marge previst (D-12). Des de la #1362, si es tanquen sense cap inscrit i l'activitat té costos, l'avís diu això. Des de la #1367, si l'avís no es pot posar a la cua, les inscripcions es tanquen igualment i l'avís es torna a provar (D-12). Si el que falla és el càlcul del marge, no es tanquen.
- **Estats:** esborrany → oberta; oberta → tancada a inscripcions; tancada → oberta (reobrir); oberta, tancada o en curs → finalitzada. Omplir les places no tanca: s'entra a la llista d'espera.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.activity.status_changed`.
- **Estat:** funciona.
- **Depèn de:** C-09; C-11; C-99 (les sessions d'una sèrie); A-91 (l'avís d'un dia festiu o tancat).
- **Alimenta:** C-20; C-21; C-17; C-27 (amb les inscripcions tancades no s'ofereix cap plaça); D (Tancament d'activitat); C-18; C-51; D-12 (l'avís de marge baix o de tancada sense inscrits).

<a id="c-13"></a>
### C-13 · Cancel·lar una activitat

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** Cursos o Activitats → fitxa → «Cancel·la» amb motiu, en una finestra des de la #1143 (`/gestio/activitats/<id>/`)
- **Entra i surt:** motiu (també meteorologia); totes les inscripcions vives queden cancel·lades, els càrrecs pendents s'anul·len i els pagats tenen una proposta de devolució del 100 %. Des de la #1092 (ENC-092), també queda cancel·lada la inscripció de qui s'hi apuntava en aquell mateix moment, i un pagament que arriba mentre es cancel·la deixa la proposta de devolució. Des de la #1098 (ENC-097), les classes de reforç també: el càrrec pendent s'anul·la i el pagat té la seva proposta, a part de la del curs. Si el tresorer ja n'havia tornat una part, la proposta és del que queda (C-32).
- **Estats:** activitat (qualsevol abans de feta) → cancel·lada; inscripcions vives → cancel·lades.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `cancellacio-inscripcio` a cada inscrit, amb el motiu.
- **Registre d'activitat:** `activities.activity.status_changed`, `activities.enrolment.status_changed`; esdeveniments `enrolment.cancelled` i `activity.cancelled` (cap mòdul no s'hi subscriu: el material reacciona en desar l'activitat, C-91; es queda així, P-1082 = B).
- **Estat:** funciona.
- **Depèn de:** C-09; B (Anul·lar un càrrec); F-18 (text dels correus); C-08.
- **Alimenta:** D-14 (es tanca econòmicament amb la pèrdua, des de la #1083); C-26; C-32; C-91 (allibera el material previst); C-84 («Avisa el centre», si ja se li havia enviat la llista); B (Devolucions, a través de C-32); A-89 (l'avís a la safata de l'alumne); C-33.

<a id="c-14"></a>
### C-14 · Duplicar una activitat

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** Cursos o Activitats → fitxa → «Duplica» amb la data d'inici nova (`/gestio/activitats/<id>/`); des de la #1150 (ENC-125), també a la fila del llistat, en una finestra. En acabar, obre l'esborrany nou
- **Entra i surt:** data d'inici; surt una còpia en esborrany amb dates desplaçades, preus, requisits, programa, sessions (des de la #1361, amb quants instructors calen) i instructors (sense els que ja no poden fer classe ni els llocs desactivats), i el material de l'original (C-80). El cost de material previst no es copia: surt sol (C-15). Des de la #1109, la còpia d'una sortida d'un projecte ja acabat surt sense projecte, i un avís ho diu (P-1260 = A, provisional). Des de la #1261 (ENC-164), copia les dades pròpies de la fitxa que encara es demanen (C-106); les dels resultats, no. Des de la #1339, la data nova té el calendari del club, i s'avisa si l'activitat o alguna sessió de la còpia cau en un dia festiu o tancat (A-91).
- **Estats:** còpia en «esborrany».
- **Ajustos i interruptors:** —
- **Avisos i correus:** des de la #1087 (ENC-087), `avis-canvi-diners` al Tresorer i a la Junta, i l'avís a la safata, si la còpia porta un preu diferent de l'estàndard (F-15).
- **Registre d'activitat:** `activities.activity.duplicated`.
- **Estat:** funciona.
- **Depèn de:** C-09; C-08; C-03 (si el projecte és acabat); C-106 (les dades pròpies de la fitxa); A-91 (l'avís d'un dia festiu o tancat).
- **Alimenta:** C-10; C-80 (copia el material de l'original); F-15 (l'avís d'un preu diferent).

<a id="c-15"></a>
### C-15 · Cost de material previst d'una activitat

- **Qui:** Resp. material, Tresorer, Administrador i President (C7, veure i editar), Junta (C7, veure), Resp. cursos (C7, només les seves). Ningú no l'escriu a mà: el permís AC23 ja no existeix (decisió 138).
- **On:** Cursos o Activitats → fitxa → «Cost de material previst» (`/gestio/activitats/<id>/`), i al marge (D-10).
- **Entra i surt:** des de les #1274 i #1275 (ENC-149, decisió 138) surt sol, per a tota l'activitat, i es torna a calcular cada vegada que es mira. De cada inscripció compta el material que té assignat, amb el seu cost, i, del que encara no, el que ha dit que necessita. Un obligatori sense resposta compta com si el necessités (P-1365 = A). Des de la #1294, sense cap inscripció i abans que es faci, el marge és «Marge previst si s'omple»: el cost i els ingressos de totes les places, al preu de soci (P-1364 = B); ho diuen el títol, l'avís i la línia dels ingressos. El que no és assignat val la tarifa del centre habitual del lloc o, si no n'hi ha, els dies pel cost d'ús del club. D'un curs, només els dies amb alguna pràctica programada; si no n'hi ha cap, els del calendari (P-1366 = B, #1294). Si algun import no se sap, no l'inventa: diu «Falta el cost de…» o «Assignat sense cost: …», i quants inscrits no han respost. No crea cap càrrec. D'una activitat tancada o cancel·lada no surt. Ja no hi ha el camp per escriure'l, l'avís que havia quedat antic ni el botó de recalcular; els imports que s'havien escrit a mà són al registre d'activitat. Des de la #1294, d'un curs que assigna sessió per sessió compta el més alt entre el que es va demanar i el que ja és assignat (P-1368 = B), i, quan l'activitat ja és feta, només el que es va assignar (P-1369 = B; decisió 140). De qui té la marca «No li cal res més» (C-82, #1300 i #1301), només compta l'assignat. El marge real no ha canviat.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (`activities.activity.material_cost_changed` és d'abans de la #1275: ja no se'n desa cap de nou).
- **Estat:** funciona.
- **Depèn de:** C-80 (els materials obligatoris); C-81 (el que cadascú necessita); C-109 (el que ha canviat); C-82 (el que té assignat); C-107 (el cost canviat); C-89 (el cost d'ús); C-07 (la tarifa del centre); C-04 (el centre habitual); C-09, C-10 i C-11 (les places, el lloc i els dies).
- **Alimenta:** D-10 (el marge previst); D-12 (el marge «si s'omple»).

<a id="c-16"></a>
### C-16 · Missatge als inscrits

- **Qui:** Responsables d'activitats (AC15, veure i editar).
- **On:** Cursos o Activitats → fitxa → «Envia un missatge» (`/gestio/activitats/<id>/missatge/`)
- **Entra i surt:** assumpte (120 caràcters) i text (4000); surt un correu a cada inscrit viu. Des de la #1077 (ENC-080), l'enllaç per tornar a la fitxa només surt a qui la pot obrir (AC7).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `missatge-activitat` als inscrits vius (al representant si és menor).
- **Registre d'activitat:** `activities.message.sent` (sense el text).
- **Estat:** funciona.
- **Depèn de:** C-21; C-23; F-18 (text dels correus).
- **Alimenta:** A-89 (l'avís a la safata de l'alumne).

<a id="c-17"></a>
### C-17 · Què falta per tancar una activitat

- **Qui:** Responsables d'activitats (AC7, veure).
- **On:** Cursos o Activitats → fitxa d'una activitat feta (`/gestio/activitats/<id>/`); qui tanca la veu també a la fitxa del marge (D-14). D'una activitat cancel·lada, que des de la #1083 (ENC-084) també es tanca econòmicament, els motius només surten a la fitxa del marge.
- **Entra i surt:** surten els motius sense noms: inscripcions pendents de pagament o amb plaça oferta, propostes de devolució sense decidir, càrrecs de reforç sense pagar (des de la #1116, el tresorer els pot anul·lar des del marge, B-60) i el material pendent del 03 (C-91; des de la #1300, també les unitats que falten). El tancament el fa el 09.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-32; C-39; C-91; C-12; C-08; B-60 (anul·lar un reforç sense pagar).
- **Alimenta:** D (Tancament d'activitat).

<a id="c-18"></a>
### C-18 · Pas automàtic d'estats

- **Qui:** El sistema (tasca cada 10 minuts, `activities.advance_by_clock`).
- **On:** —
- **Entra i surt:** tanca les inscripcions de les activitats que han arribat a la data límit i posa «en curs» els cursos que han començat. Una activitat sense inscripció no es tanca sola (#1249). Des de la #1313, en tancar-les també es mira el marge previst i, des de la #1362, si no hi ha cap inscrit (D-12). Des de la #1367, si aquell avís no es pot posar a la cua, l'activitat es tanca igualment i l'avís surt més tard (D-12). Si el que falla és el càlcul del marge, l'activitat no es tanca i les que venen darrere tampoc, fins que s'arregli ([MAN-92](../mancances.md#millora)); mentrestant ningú no s'hi pot apuntar, perquè la data límit ja ha passat.
- **Estats:** oberta → tancada a inscripcions; tancada → en curs.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.activity.status_changed` (actor «sistema»).
- **Estat:** funciona.
- **Depèn de:** C-12.
- **Alimenta:** C-21; C-27; D-12 (l'avís de marge baix o de tancada sense inscrits).

<a id="c-102"></a>
### C-102 · Calendari de l'administració: setmana, dia i quatre setmanes

- **Qui:** Responsables d'activitats (AC7): totes les sessions i activitats. Instructor (AC9, només les seves sessions): només les sessions on fa classe. Els xocs i el material demanen, a més, MT7; el nombre d'inscrits, AC8.
- **On:** des de les #1238, #1239 i #1244 (ENC-165; l'entrada del menú, des de la #1253): Activitats → Calendari (`/gestio/activitats/calendari/`); un dia, `/gestio/activitats/calendari/dia/`; quatre setmanes, `/gestio/activitats/calendari/mes/`.
- **Entra i surt:** només lectura. **Setmana:** les sessions de cada dia, amb l'hora, el lloc i qui les dona, i els dies d'una activitat sense sessions; qui té AC7 hi veu també els esborranys. El que és cancel·lat no hi surt mai. **Xocs:** un mateix instructor, un mateix lloc a la mateixa hora en dues activitats (P-1330 = A, decisió 140) o una peça de material que fa falta a dos llocs; avisen, no impedeixen res. **Dia:** a més, quants inscrits confirmats hi ha (cap nom), quin material surt i quin torna, i si és festiu o el club tanca (A-91). **Quatre setmanes:** cada activitat un sol cop, amb el tipus i l'estat.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-11 (les sessions i qui les dona); C-09 (les activitats); C-99 (les sessions d'una sèrie); C-82 (el material del dia i els xocs); A-91 (els dies festius i tancats); C-26 (els inscrits confirmats); F-30 (l'entrada del menú).
- **Alimenta:** C-103 («Canvia qui la dona»); C-104 («Canvia de data»).

<a id="c-103"></a>
### C-103 · Canviar qui dona les sessions quan falta un instructor

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** des de la #1243 (ENC-165): Activitats → Calendari → un dia → «Canvia qui la dona» (`/gestio/activitats/calendari/reassigna/<sessió>/`).
- **Entra i surt:** surten totes les sessions d'aquell dia que encara no han començat i que dona la persona que falta; per a cadascuna es tria un altre instructor. Només es proposen els que tenen aquella hora lliure i compleixen els requisits d'instructor (soci actiu amb llicència tècnica vigent), també si l'ajust general només avisa. Es desa tot o res; si algú ha canviat una sessió mentrestant, no es desa i ho diu.
- **Estats:** —
- **Ajustos i interruptors:** `activities.instructor_requirements_mode` (C-11) no l'afluixa.
- **Avisos i correus:** un avís a la safata del compte d'administrador de qui en surt i de qui hi entra (A-89). Als inscrits amb plaça, `canvi-programa`, un per activitat, que no diu cap nom (P-1331 = A, decisió 140). D'un esborrany no se n'avisa ningú.
- **Registre d'activitat:** `activities.session.instructors_changed`.
- **Estat:** funciona.
- **Depèn de:** C-102 (el dia del calendari); C-77 (la llicència tècnica vigent); F-18 (text del correu).
- **Alimenta:** C-11 (l'instructor nou); A-89 (l'avís als instructors i als inscrits); C-112 (que desa amb el mateix servei).

<a id="c-104"></a>
### C-104 · Canviar una activitat de data des del calendari

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** des de la #1245 (ENC-165): Activitats → Calendari → «Quatre setmanes» → arrossegar l'activitat a un altre dia o «Canvia de data» (`/gestio/activitats/calendari/moure/<activitat>/`).
- **Entra i surt:** el dia nou → «Mira què passarà» ensenya, abans de desar, quines sessions es mouen, quants inscrits rebran un avís, els xocs, si és festiu o tancat i què passa amb el material. Cal un motiu si hi ha inscrits. Es mouen els mateixos dies totes les sessions pendents, amb la mateixa hora; les que ja s'han fet es queden. No es pot posar en un dia passat, i la data límit d'inscripció no es toca. Arrossegar no desa res: sempre es confirma.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `canvi-programa`, un de sol, i l'avís a la safata, a cada inscrit amb plaça. Els instructors no en reben cap.
- **Registre d'activitat:** `activities.activity.updated` i `activities.session.updated`.
- **Estat:** funciona.
- **Depèn de:** C-102 (les quatre setmanes); A-91 (l'avís d'un dia festiu o tancat); F-18 (text del correu).
- **Alimenta:** C-10 (les dates); C-11 (les sessions); C-82 (els dies del material); A-89 (l'avís als inscrits).

<a id="c-19"></a>
### C-19 · Treure de les sessions qui ja no és instructor

- **Qui:** El sistema (tasca cada 10 minuts, `activities.release_former_instructors`, i a l'acte quan l'administrador retira el rol d'instructor).
- **On:** —
- **Entra i surt:** treu de les sessions futures la persona que ha perdut el rol, té el compte desactivat o és anonimitzada; la sessió surt amb «Falta 1 instructor» si es queda amb menys dels que calen (C-11).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.session.instructor_released`.
- **Estat:** funciona.
- **Depèn de:** A (Rols d'un compte d'administrador); A (Esborrar les dades d'una persona).
- **Alimenta:** C-11; A (Elements sense responsable).

<a id="c-20"></a>
### C-20 · Llistat i fitxa públics de les activitats

- **Qui:** Qualsevol persona (pública).
- **On:** web → Activitats (`/activitats/`, fitxa `/activitats/<id>/`)
- **Entra i surt:** filtre per classe; sense cap activitat, diu «Ara no hi ha cap activitat oberta.» i, si el butlletí és encès, enllaça a subscriure-s'hi (des de la #1082, ENC-083); surten les activitats publicades i no acabades: dates, lloc (només el nom), preu, places lliures, programa (sense noms), enllaç a la previsió marítima i el text de cancel·lació del tipus. Amb sessió i inscripcions obertes, la fitxa diu si la persona compleix els requisits i si és sòcia. Des de la #1254 (ENC-142), només hi surten els tipus que «surten a la web», amb el nom del tipus; sense inscripció hi diu «Sense inscripció» i no hi ha places ni cancel·lació; sense preu, cap preu, i la previsió marítima només en les de busseig. Des de la #1255, qui ja hi té plaça hi veu «Com va» (A-96) en lloc d'«Inscriu-te». Des de les #1325 i #1352 (ENC-167), el catàleg i la fitxa tenen «Guarda» (C-110). Des de la #1335 (ENC-178), la fitxa ensenya la foto de la biblioteca que s'hi ha posat, amb el crèdit (E-51), si les fotos de la web són enceses.
- **Estats:** —
- **Ajustos i interruptors:** `activities.cancellation_text.course` i `.outing` (buits d'inici); `activities.marine_forecast_url` (https://www.meteo.cat/); `website.public_images_enabled` (apagat: sense foto).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-10; C-12; C-24; C-09; A-96 («Com va»); C-03 (el tipus i què ensenya); E-51 (la foto de la biblioteca).
- **Alimenta:** C-21; C-22; E-34 (l'enllaç al butlletí, apagat); E (Activitats destacades); E (Portada i blocs de la web); C-110 (el botó «Guarda»).

<a id="c-111"></a>
### C-111 · Disponibilitat dels instructors

- **Qui:** l'Instructor, la seva (AC9). Responsables d'activitats (AC7, veure i editar), la de tothom. La resta, «no trobat».
- **On:** Activitats → Disponibilitat (`/gestio/activitats/disponibilitat/`; la d'una persona, `…/<persona>/`). Des de les #1326, #1327 i #1354 (ENC-171).
- **Entra i surt:** cada instructor diu quan pot i quan no pot fer classe: un dia, uns quants dies seguits, unes hores o el mateix dia cada setmana. El que ningú no diu surt com «No ho ha dit». No hi ha cap camp per dir per què (decisió 141). Hi surten també les sessions que ja té assignades i si quadren amb el que ha dit. Si en canviar-la una sessió assignada deixa de quadrar, l'app avisa qui gestiona les activitats, però no treu ningú. Hi caben 200 files per persona. Les files d'un dia que ja ha passat s'esborren soles, cada nit, al cap dels dies de l'ajust.
- **Estats:** —
- **Ajustos i interruptors:** `activities.availability_keep_days` (90, de 7 a 365; VC-97, AJ02-36, Responsable de cursos i sortides i Administrador).
- **Avisos i correus:** un avís a la safata de qui té AC7 (A-89), que no diu de quin instructor és. Cap correu.
- **Registre d'activitat:** `activities.instructor_availability.changed`, només quan ho canvia una altra persona.
- **Estat:** funciona.
- **Depèn de:** C-11 (les sessions assignades); F-13 (quants dies es guarda).
- **Alimenta:** C-112; C-60 (surt a les dades de la persona i s'esborra amb ella); A-89 (l'avís).

<a id="c-112"></a>
### C-112 · Quadrant de la setmana: proposar qui dona les sessions on falten instructors

- **Qui:** Responsables d'activitats (AC7, veure i editar).
- **On:** Activitats → Quadrant (`/gestio/activitats/quadrant/`). Des de les #1328, #1329 i #1354 (ENC-171); quants en calen, la titulació i a qui s'avisa, des de la #1361 (ENC-182).
- **Entra i surt:** la setmana, amb una fila per instructor i, a dalt, «Falta algú», amb les sessions que tenen menys instructors dels que calen (C-11; P-1383 = B, decisió 142) i quants en falten. «Proposa» busca només els que falten i no desa res: no treu els que ja hi són ni posa ningú dues vegades a la mateixa sessió, i mira primer que cap sessió no es quedi sense ningú. Només hi posa qui compleix els requisits (soci actiu amb llicència tècnica vigent, també si l'ajust general només avisa), té la titulació d'instructor que demana la fitxa del curs, si en demana cap (C-01; P-1384 = B), o una de més alta, verificada o d'un curs del club (P-1422 = A, resposta provisional del propietari, decisió 143), ha dit que pot (C-111), no té cap altra sessió a la mateixa hora i respecta el descans i el màxim de la setmana; primer, qui té menys sessions aquell mes. Amb les mateixes dades surt sempre la mateixa proposta. Si no les pot cobrir del tot, diu quants en falten, per quina regla i què ho arreglaria; si la sessió ja té algú, un botó porta a la fitxa de l'activitat per afegir-n'hi un altre. «Confirma i avisa» ho torna a comprovar i ho desa tot o res. La titulació, el descans i el màxim només valen aquí: assignar algú a mà no canvia.
- **Estats:** —
- **Ajustos i interruptors:** `activities.instructor_rest_hours` (0, de 0 a 48; VC-95, AJ02-34) i `activities.instructor_max_sessions_week` (0 = sense límit, fins a 50; VC-96, AJ02-35): Responsable de cursos i sortides i Administrador.
- **Avisos i correus:** en confirmar, un avís a la safata de cada instructor (A-89). Des de la #1361, els inscrits no en reben cap (P-1385 = B, decisió 142). D'un esborrany no se n'avisa ningú.
- **Registre d'activitat:** `activities.session.instructors_changed`.
- **Estat:** funciona.
- **Depèn de:** C-111 (qui ha dit que pot); C-11 (les sessions on falten instructors); C-01 (la titulació que demana el curs); C-41 i C-49 (la que té cada instructor); C-77 (la llicència tècnica); C-103 (el mateix servei per desar); F-13 (el descans i el màxim).
- **Alimenta:** C-11 (l'instructor de cada sessió); A-89 (l'avís).

## Inscripcions

<a id="c-21"></a>
### C-21 · Inscriure's des de l'àrea personal

- **Qui:** El soci o el no soci amb compte personal, a la seva àrea.
- **On:** fitxa pública → «Inscriu-t'hi» (`/socis/activitats/<id>/inscripcio/`)
- **Entra i surt:** veu el preu que li toca (de soci o de no soci, segons si és soci actiu el dia; des de la #904, decisió 125, un soci impagat paga el preu de no soci, o no s'hi pot inscriure si l'activitat és només per a socis; el preu ja copiat a una inscripció no canvia), els requisits i les preguntes de material (els obligatoris s'han de respondre, #1273; des de la #1295, amb «Ho porto tot» es responen de cop); si no és soci i no té data de naixement, la hi demana. Si no és soci i té menys de 14 anys, no s'hi pot inscriure (#959, P-1052 = B): «Aquesta inscripció no es pot fer des del web. Posa't en contacte amb el club i t'ajudarem.», sense desar res. Un altre menor s'inscriu com sempre, i el club registra després l'autorització del representant (C-97). Des de la #1032, marcar «No vull rebre informació d'activitats» també atura el butlletí (E-41). Surt la inscripció: amb càrrec, pendent de pagament i porta a pagar; gratuïta, confirmada; plena, a la llista d'espera. Si el pagament és «a revisar», des de la #1127 la pantalla no deixa pagar: diu que no es torni a pagar.
- **Estats:** inscripció nova: pendent de pagament, confirmada o en llista d'espera.
- **Ajustos i interruptors:** `activities.default_payment_window_hours` (copiat a l'activitat).
- **Avisos i correus:** `termini-pagament` (amb l'enllaç per pagar); `confirmacio-inscripcio` si és gratuïta.
- **Registre d'activitat:** `activities.enrolment.created`.
- **Estat:** funciona.
- **Depèn de:** C-20; C-24; C-81; A (Soci actiu; un impagat no compta, A-70); A (Data de naixement); B (Càrrecs i pagaments); F-18 (text dels correus); C-12; C-09; B-13 (un pagament «a revisar» treu el botó).
- **Alimenta:** C-26; C-27; C-34; B (Pagar un càrrec); D (Marge previst i real); C-29; C-57; A-89 (l'avís a la safata de l'alumne); C-81; C-97; E-41 (el «no»); C-56; C-16; B-01 (el càrrec); A-49 (l'apartat «Activitats»); A-93 (l'apartat «Activitats i cursos»); A-96 («Com va»).

<a id="c-22"></a>
### C-22 · Inscriure's com a no soci des del web

- **Qui:** Qualsevol persona (pública), però cal entrar amb un compte personal.
- **On:** fitxa pública → «Inscriu-te sense ser soci» (`/activitats/<id>/inscripcio/`)
- **Entra i surt:** sense sessió porta a l'entrada i torna; amb sessió porta a C-21 amb el preu de no soci. Només si l'activitat és «Oberta a no socis», i mai per a un menor de 14 anys (vegeu C-21). Fins al compte ràpid, qui no té compte no s'hi pot inscriure (P-692).
- **Estats:** com C-21.
- **Ajustos i interruptors:** —
- **Avisos i correus:** com C-21.
- **Registre d'activitat:** com C-21.
- **Estat:** funciona.
- **Depèn de:** C-20; A (Entrar al compte personal).
- **Alimenta:** C-21.

<a id="c-23"></a>
### C-23 · Inscripció presencial, per passos (abans «d'un convidat»)

- **Qui:** Responsables d'activitats (AC5, veure i editar). Des de la #1250, AC5 es pot donar també només per a «les seves activitats»; cap rol no ho té així d'inici, i qui no tingués també AC7 no tindria cap enllaç per arribar-hi (P-1336 = A, decisió 140: es queda així).
- **On:** Cursos o Activitats → fitxa, amb les inscripcions obertes → «Inscripció presencial» (`/gestio/activitats/<id>/inscripcio-presencial/`, i `material/`, `opcions/` i `resum/`), des de les #1240 i #1242 (ENC-144). Substitueix els dos formularis que hi havia a la fitxa (el de la #914, ENC-013, i el d'un convidat).
- **Entra i surt:** quatre passos: **Persona**, **Material**, **Opcions** i **Resum**. No es desa res fins a «Confirma la inscripció»; dues pulsacions fan una sola inscripció, i «Descarta-la i comença de nou» ho buida. **Persona que ja existeix** (P-1203 = A): es busca pel nom (3 lletres) o el número de soci (A-39), també en una activitat només per a socis, i paga el preu que li toca; el seu correu surt emmascarat al resum. **«Crea un no soci»**, només si és «Oberta a no socis»: nom, cognoms, correu, telèfon, data de naixement, oposició a correus comercials i el dia que va signar en paper la política de privacitat (ni posterior a avui ni anterior a la versió vigent; P-1306 = A, decisió 140); es crea una persona nova, que mai es fusiona amb una altra. **Material:** el mateix que en inscriure's des de l'àrea del soci (C-81), també amb «Ho porto tot» (#1295). Des de la #1363 (P-1421 = C, decisió 142), el resum del costat s'omple mentre es tria, amb cada material i la seva talla o els litres; no toca cap import. Sense JavaScript, surt com abans. Si l'activitat és plena, el botó diu «Apunta-la a la llista d'espera». Si queda pendent de pagament i no té compte actiu, rep l'enllaç per pagar i, si no és soci, a part, la invitació per crear el compte (A-95). **Menor de 14 anys que no és soci**, nou o que ja existeix (#959, P-1052 = B): cal també el representant i la seva autorització (C-94), i del menor no es desa ni correu ni telèfon. Des de la #1250, l'edat mínima val també per a un no soci que ja té fitxa i, si no hi consta la data de naixement, es demana i es desa. Si s'ha lliurat la declaració de salut no s'apunta enlloc (P-1305 = A, decisió 140). L'oposició a correus comercials també atura el butlletí d'aquella adreça (#1032; amb un menor de 14 anys, la del representant: #1045).
- **Estats:** com C-21.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `enllac-convidat` (enllaç segur per pagar), amb l'avís RGPD de tercers; si la persona té menys de 14 anys, va al representant (des de la #938; el d'un convidat, des de la #959). `invitacio-no-soci` (A-95).
- **Registre d'activitat:** `activities.enrolment.created`; `persons.birth_date_set`, si s'hi posa la data de naixement; consentiment desat amb el compte que atén i el dia de la signatura.
- **Estat:** funciona.
- **Depèn de:** C-24; A-39 (selector de persones); A (Pagaments de persones sense compte); A (Consentiments); E (Excepció de client); C-81 (el pas «Material»).
- **Alimenta:** C-26; C-27; C-94; C-97; E-41 (el «no»); B (Pagar un càrrec com a convidat); C-16; B-01 (el càrrec); A-49 (l'apartat «Activitats»); A-93 (l'apartat «Activitats i cursos»); A-95 (la invitació al compte); A-14 (les sessions a mig fer que s'esborren).

<a id="c-94"></a>
### C-94 · Representant d'un convidat menor de 14 anys

- **Qui:** Responsables d'activitats (AC5, veure i editar).
- **On:** al pas «Persona» de la inscripció presencial (C-23); per registrar-lo o corregir-lo després, Activitats → Informes → Participants → fila (hi surt «Falta el representant» si no en té) → «Gestiona» (`/gestio/activitats/<id>/participants/<inscripció>/gestiona/`).
- **Entra i surt:** nom, correu i telèfon del pare, la mare o el tutor legal i la seva autorització per a aquella activitat (cap document ni dada de salut) → tots els correus del menor van al representant més recent. Si encara s'ha de pagar i l'adreça és nova, el representant rep l'enllaç per pagar i l'anterior deixa de funcionar. Des de la #1059, es pot desfer amb motiu (C-97): se n'esborren les dades i l'enllaç per pagar que tenia deixa de funcionar. Mentre hi falta (inscripcions d'abans de la #959): cap correu, cap plaça oferta ni acceptada, i la plaça passa al següent sense que el menor perdi la posició. Per als menors de 14 a 17 anys i els socis de menys de 14, vegeu C-97 (P-1053 = B).
- **Estats:** inscripció sense representant → amb representant.
- **Ajustos i interruptors:** — (els 14 anys són al codi).
- **Avisos i correus:** `enllac-convidat` al representant.
- **Registre d'activitat:** `activities.guardian.recorded`, `activities.guardian.changed` (amb el valor anterior), `activities.guardian.undone`.
- **Estat:** funciona.
- **Depèn de:** C-23; C-57; C-97 (desfer l'autorització).
- **Alimenta:** C-27; C-28; C-29; C-60; A-33 i A-34 (l'enllaç de convidat del representant); C-35.

<a id="c-97"></a>
### C-97 · Autorització del representant de la resta de menors

- **Qui:** Responsables d'activitats (AC5, veure i editar) i el responsable de l'activitat, si en pot veure els participants (AC8). La marca «Falta l'autorització» la veu tothom qui veu la llista.
- **On:** des de la #1030 (ENC-054, P-1053 = B): Activitats → Informes → Participants → fila → «Gestiona» → «Registra l'autorització» (`/gestio/activitats/<id>/participants/<inscripció>/gestiona/`). La marca surt a Participants (C-57) i a Passar llista (C-35), amb l'enllaç a Participants per a qui la pot registrar.
- **Entra i surt:** una casella: el club té l'autorització del pare, la mare o el tutor legal per a aquella activitat. Val per als menors de 14 a 17 anys, socis o no, i per als socis de menys de 14; tots s'inscriuen com sempre. Només es desa qui ho registra i quan: cap document, cap nom i cap edat. L'edat és la del dia que comença l'activitat; sense data de naixement no surt res. Fins que es registra, no se'l pot marcar com a assistent. Des de la #1059 (ENC-074, P-1221 = B), «Desfés l'autorització», amb motiu, mentre la persona no consti com a assistent; la d'un convidat de menys de 14 anys, o la que porta les dades d'un representant (C-94), només amb AC5, i se n'esborren les dades. Es demana a totes les activitats (P-1220 = A, decisió 131).
- **Estats:** inscripció d'un menor sense autorització → amb autorització → sense (desfeta).
- **Ajustos i interruptors:** — (les edats són al codi).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.guardian.authorised`, `activities.guardian.undone`.
- **Estat:** funciona.
- **Depèn de:** C-21; C-23; C-57; A (Data de naixement).
- **Alimenta:** C-94 (desfer-la); C-35 (es pot marcar com a assistent); C-60 (exportació i esborrat).

<a id="c-24"></a>
### C-24 · Comprovar els requisits d'una activitat

- **Qui:** El sistema (en inscriure's i a la fitxa pública).
- **On:** —
- **Entra i surt:** per a una persona i una activitat: nivell mínim (titulació d'igual o més rang), especialitats (totes o alguna), llicència vigent el dia d'inici i edat mínima. En mode «bloqueig» el que no es compleix impedeix inscriure's i només compten titulacions verificades o del club; en mode «avís» s'inscriu i queda marcat per revisar (llicència en tràmit, titulació sense verificar, edat desconeguda). Una titulació declarada que s'ha rebutjat no compta mai i, si se'n retira o se'n rebutja una, els requisits de les activitats on la persona és inscrita es tornen a mirar (des de la #1063, C-25).
- **Estats:** —
- **Ajustos i interruptors:** `activities.default_requirements_mode` («avís»); mode del tipus de sortida o de la fitxa.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-03 (nivells i mode); C-01 (requisits copiats); C-10; C-43; C-49; C-77; A (Data de naixement); C-46; C-76 (les llicències passades de la fitxa); C-50.
- **Alimenta:** C-20; C-21; C-23; C-25; C-57.

<a id="c-25"></a>
### C-25 · Acceptar els requisits que falten

- **Qui:** Resp. cursos i Administrador (AC30, veure i editar).
- **On:** Activitats → Informes → Participants → fila → «Accepta els requisits» (`/gestio/activitats/<id>/participants/<inscripció>/accepta-requisits/`)
- **Entra i surt:** motiu obligatori (sense dades de salut); queda a la inscripció qui, quan i per què. No canvia cap titulació ni l'estat ni el preu. Des de la #1063 (P-1236 = A), si després es retira o es rebutja una titulació i hi falta alguna cosa més, l'acceptació cau i la inscripció torna a sortir per revisar; la plaça no es perd.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.enrolment.requirements_accepted`, `activities.enrolment.requirements_rechecked`.
- **Estat:** funciona.
- **Depèn de:** C-24; C-43; C-49; C-57.
- **Alimenta:** C-57.

<a id="c-26"></a>
### C-26 · Confirmar la inscripció quan es paga

- **Qui:** El sistema (subscriptor de `charge.paid`).
- **On:** —
- **Entra i surt:** quan el càrrec d'una inscripció es paga, la inscripció pendent passa a confirmada. Si ja estava cancel·lada mentre es pagava, crea la proposta de devolució; si havia caducat, ho deixa al registre per revisar. Des de la #1115 (ENC-103), si el tresorer casa la transferència bona d'una inscripció cancel·lada, en surt una proposta de devolució, també si l'anterior s'havia descartat. Des de la #1092 (ENC-092), si l'activitat ja és cancel·lada, la inscripció no es confirma: es cancel·la amb el motiu del club, s'avisa la persona i en queda la proposta de devolució del 100 %.
- **Estats:** pendent de pagament → confirmada, o cancel·lada si l'activitat ja ho és.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `confirmacio-inscripcio` al participant (un sol cop); `cancellacio-inscripcio`, si l'activitat ja és cancel·lada.
- **Registre d'activitat:** `activities.enrolment.confirmed`, `activities.enrolment.paid_not_confirmed`.
- **Estat:** funciona.
- **Depèn de:** B (Pagar un càrrec; esdeveniment `charge.paid`); C-21; C-23; C-28; C-13; F-18 (text dels correus).
- **Alimenta:** C-32; C-34; C-35; D (Marge previst i real); A-89 (l'avís a la safata de l'alumne); C-42; A-96 («Com va»); C-102 (els inscrits confirmats).

<a id="c-27"></a>
### C-27 · Terminis de pagament, caducitat i ofertes de plaça

- **Qui:** El sistema (tasca cada 10 minuts, `activities.run_deadlines`).
- **On:** —
- **Entra i surt:** una inscripció sense pagar quan passa el termini caduca i se n'anul·la el càrrec (un pagament en curs l'allarga i, des de la #1092, un que arriba just quan caduca la confirma); un pagament «a revisar» atura el termini i, si el tresorer el tanca com a «Fallit», torna a comptar sencer (#1114 i #1119, B-13); una oferta sense acceptar caduca; la plaça lliure s'ofereix al primer de la llista d'espera, amb un termini. Amb les inscripcions tancades no s'ofereix res, i un menor de 14 anys sense representant se salta i conserva la posició (#960, C-94).
- **Estats:** pendent de pagament → caducada; en llista d'espera → plaça oferta; plaça oferta → caducada.
- **Ajustos i interruptors:** `activities.offer_accept_hours` (48 h).
- **Avisos i correus:** `oferta-placa` a qui rep la plaça.
- **Registre d'activitat:** `activities.enrolment.status_changed` (actor del sistema).
- **Estat:** funciona.
- **Depèn de:** C-21; C-23; C-30; C-31; C-94; C-98; B (Anul·lar un càrrec); F-18 (text dels correus); C-12; C-18; B-13 (el termini que torna a comptar).
- **Alimenta:** C-28; C-91; A-89 (l'avís a la safata de l'alumne).

<a id="c-28"></a>
### C-28 · Acceptar o rebutjar una plaça oferta

- **Qui:** El soci o el no soci amb compte, a la seva àrea; per un convidat sense compte personal actiu, Responsables d'activitats (AC5, veure i editar).
- **On:** des de la #918 (ENC-005): Les meves activitats → «Accepta la plaça» o «No la vull» (`/socis/activitats/inscripcions/<id>/oferta/`), com diu el correu `oferta-placa`; la d'un convidat, Activitats → Informes → Participants → fila → «Gestiona» (`/gestio/activitats/<id>/participants/<inscripció>/gestiona/`).
- **Entra i surt:** acceptar-la crea el càrrec i el termini (o la confirma si és gratuïta); un convidat rep l'enllaç per pagar. Rebutjar-la la fa caducar. La d'un menor de 14 anys que no és soci no s'accepta fins que hi ha el representant (C-94).
- **Estats:** plaça oferta → pendent de pagament o confirmada; plaça oferta → caducada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `termini-pagament`, `confirmacio-inscripcio` o `enllac-convidat`.
- **Registre d'activitat:** `activities.enrolment.status_changed`.
- **Estat:** funciona.
- **Depèn de:** C-27; C-29; C-34; C-57; C-94; F-18 (text dels correus).
- **Alimenta:** C-26; B (Pagar un càrrec); A-89 (l'avís a la safata de l'alumne).

<a id="c-29"></a>
### C-29 · Gestionar la llista d'espera a mà

- **Qui:** Responsables d'activitats (AC16, veure i editar).
- **On:** des de la #918 (ENC-005): Activitats → Informes → Participants → fila en llista d'espera → «Gestiona» (`/gestio/activitats/<id>/participants/<inscripció>/gestiona/`).
- **Entra i surt:** «Mou»: la posició nova, amb motiu; «Ofereix la plaça»: motiu si no és el primer, i només surt amb una plaça lliure i les inscripcions obertes (el servei ho torna a comprovar). A un menor de 14 anys sense representant no se li pot oferir (C-94).
- **Estats:** en llista d'espera → plaça oferta.
- **Ajustos i interruptors:** `activities.offer_accept_hours`.
- **Avisos i correus:** `oferta-placa`.
- **Registre d'activitat:** `activities.waitlist.moved`, `activities.enrolment.status_changed`.
- **Estat:** funciona.
- **Depèn de:** C-21; C-57; C-94; F-18 (text dels correus).
- **Alimenta:** C-28; A-89 (l'avís a la safata de l'alumne).

<a id="c-30"></a>
### C-30 · El soci cancel·la o demana la baixa d'una activitat

- **Qui:** El titular de la inscripció amb compte personal, a la seva àrea (no un convidat).
- **On:** Les meves activitats → «Cancel·la» (`/socis/activitats/inscripcions/<id>/cancella/`); des de la #1143 (ENC-169) s'obre en una finestra, amb «Desapunta'm» i «M'hi quedo»
- **Entra i surt:** motiu (sense dades de salut). Sense cap pagament i abans de començar, o fins als dies de l'ajust abans de l'inici: cancel·la (s'anul·la el càrrec pendent; si havia pagat, proposta de devolució). Des de la #1098 (ENC-097), el reforç segueix la mateixa regla, amb una proposta a part; si l'alumne ja n'ha fet alguna classe i no l'ha pagat, el continua devent (P-1253 = A). Des de la #1118 (ENC-110), es mira proposta per proposta: amb dos reforços i només un de començat, només deu aquell, i l'altre s'anul·la (abans els devia tots dos). Les classes d'abans, que no diuen de quina proposta són, compten per a totes. Els lloguers pagats encara no surten en aquest import ([MAN-70](../mancances.md#millora)). Si l'import pagat ha canviat mentre ho mirava, no cancel·la i ho torna a ensenyar (#1143). La pantalla diu tot el que ha pagat, curs i reforços, i un curs gratuït amb un reforç pagat compta com a pagat. Fora de termini o començada: sol·licitud de baixa, que des de la #1069 (ENC-076, P-1136 = C) queda desada i pendent de resposta (C-98); només n'hi pot haver una de pendent per inscripció, i si no l'accepten en pot tornar a demanar una.
- **Estats:** confirmada, pendent o en llista d'espera → cancel·lada; o cap canvi a la inscripció i sol·licitud de baixa → pendent.
- **Ajustos i interruptors:** `activities.member_cancel_deadline_days` (0: només sense pagament).
- **Avisos i correus:** `cancellacio-inscripcio` al soci; `sollicitud-baixa-activitat` a qui les pot respondre (AC31, també la secretaria), amb l'enllaç a la pantalla i sense el motiu.
- **Registre d'activitat:** `activities.enrolment.status_changed` o `activities.enrolment.leave_requested`.
- **Estat:** funciona.
- **Depèn de:** C-34; C-98 (la resposta); B (Anul·lar un càrrec); F-18 (text dels correus).
- **Alimenta:** C-27 (la plaça s'ofereix); C-98 (la sol·licitud); C-32; C-33; C-91; A-89 (l'avís a la safata de l'alumne).

<a id="c-31"></a>
### C-31 · Cancel·lar una inscripció en nom del participant

- **Qui:** Responsables d'activitats (AC5, veure i editar).
- **On:** des de la #918 (ENC-005): Activitats → Informes → Participants → fila → «Gestiona» → «Cancel·la» (`/gestio/activitats/<id>/participants/<inscripció>/gestiona/`). Des de la #1070, les baixes que demana el soci es responen a C-98; si algú cancel·la la inscripció des d'aquí, la sol·licitud queda tancada sola.
- **Entra i surt:** motiu; abans de la data límit d'inscripció (després, l'acció no surt). Com C-30: anul·la el càrrec pendent o crea la proposta de devolució, també del reforç, descomptant el que ja s'ha tornat (#1098). El reforç ja començat i sense pagar es continua devent, com a C-30.
- **Estats:** inscripció viva → cancel·lada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `cancellacio-inscripcio`.
- **Registre d'activitat:** `activities.enrolment.status_changed`; esdeveniment `enrolment.cancelled`.
- **Estat:** funciona.
- **Depèn de:** C-57; F-18 (text dels correus).
- **Alimenta:** C-98 (la tanca); C-32; C-27; C-33; C-91; A-89 (l'avís a la safata de l'alumne).

<a id="c-98"></a>
### C-98 · Respondre les baixes d'activitat que demanen els socis

- **Qui:** Responsables d'activitats i Secretaria (AC31, veure i editar). La Secretaria continua sense AC5: només respon aquestes sol·licituds. Ningú no respon la seva.
- **On:** des de la #1070 (ENC-076, P-1136 = C): Activitats → Sol·licituds de baixa (`/gestio/activitats/baixes/`), que des de la #1177 (ENC-145) té dues pestanyes: «Per respondre», amb el nombre, i «Historial» (`/gestio/activitats/baixes/historial/`); i Inici → «Per fer ara» → «baixes d'activitat demanades» (F-29), per a Secretaria, Tresorer, Administrador i President (el Responsable de cursos i sortides no la té a l'Inici fins que tingui cua pròpia: li arriben el correu i l'entrada del menú, P-1244 = A).
- **Entra i surt:** les pendents, la més antiga primer, amb el motiu del soci; «Accepta» o «No accepta», sempre amb motiu (500 caràcters). Acceptar cancel·la la inscripció: anul·la el càrrec pendent, avança la llista d'espera i, si era pagada, crea la proposta de devolució que decideix el tresorer (C-32), i fa el mateix amb el reforç (#1098); la marca de pagada també compta els reforços. Cap diner no torna sol. Si l'activitat ja és tancada no es pot acceptar, només no acceptar. No acceptar no canvia res. A l'«Historial» (abans, a sota) hi ha les acceptades, les no acceptades i les que ja no cal respondre perquè la inscripció s'ha cancel·lat per un altre camí; es busca per la persona o l'activitat, es filtra per dates i s'ordena. Des de la #1145, el nom porta a la fitxa del soci (P4) i el títol, a la de l'activitat (AC7).
- **Estats:** sol·licitud pendent → acceptada o no acceptada; inscripció viva → cancel·lada (si s'accepta).
- **Ajustos i interruptors:** —
- **Avisos i correus:** `resposta-baixa-activitat` al soci, amb el motiu (dos textos editables: acceptada i no acceptada), i avís a la safata.
- **Registre d'activitat:** `activities.leave_request.decided`; en acceptar, també `activities.enrolment.status_changed`.
- **Estat:** funciona.
- **Depèn de:** C-30 (el soci la demana); C-31 (cancel·lar des de «Gestiona» la tanca); F-18 (text dels correus).
- **Alimenta:** C-30; C-32; C-27; C-33; C-34 (l'estat i la resposta); C-60; C-91; A-89 (l'avís a la safata); F-29 (la xifra); F-30 (l'entrada del menú); F-42 (quant triga cada tràmit).

<a id="c-32"></a>
### C-32 · Proposta de devolució d'una inscripció i decisió del tresorer

- **Qui:** El sistema crea la proposta (en cancel·lar una inscripció pagada, C-13, C-26, C-30, C-31, C-98); el Tresorer i, des de la #1139, l'Administrador (AC18 i B5, veure i editar) la fan o la descarten amb motiu, mai la d'un càrrec seu (#1151). No la proposa ningú a mà: el permís AC17 va sortir de la matriu a la #1026 (P-1081 = B).
- **On:** des de la #895: Cobraments → Devolucions → «Revisa» (`/gestio/pagaments/devolucions/<tipus>/<id>/`), amb «Fes la devolució» o, en un formulari a part, «Descarta-la» (B-33).
- **Entra i surt:** l'import pagat, menys el que ja s'ha tornat (des de la #1098; una devolució pendent no compta com a tornada, perquè es pot descartar); la decisió amb motiu. Des de la #1098 (ENC-097) n'hi ha una per càrrec: el curs i cada reforç es decideixen per separat. Fer-la crida la devolució del 05b (amb un codi TOTP nou cada vegada, des de la #1151; idempotent per la clau de la proposta; mai més del cobrat). Si aquella devolució es descarta (B-33), la proposta continua oberta i, des de la #1102 (ENC-099), es pot tornar a fer. Si després de la proposta se n'ha tornat una part, en fer-la només es torna la resta, i la proposta en guarda l'import (#1102). Des de la #1115 (ENC-103, P-1258 = A), si es desfà la conciliació d'una inscripció o un reforç ja cancel·lats, el càrrec torna a pendent però no el pot pagar ningú: el tresorer l'anul·la (B-60) o hi casa la transferència bona, i la proposta torna a sortir, també si s'havia descartat. Des de la #1125 (ENC-114), un reforç ja començat que l'alumne devia en donar-se de baixa i paga després no en fa sortir cap, tret que ja s'estigués pagant amb targeta o Bizum. Una transferència que ja era a l'extracte abans de la baixa i es confirma després tampoc no en deixa cap ([MAN-81](../mancances.md#millora)). Si ja s'ha tornat tot o el pagament s'ha desfet, la pantalla diu «El pagament d'aquest càrrec ja s'ha tornat o s'ha desfet: no hi ha res per tornar. Descarta la proposta.»
- **Estats:** proposada → feta o rebutjada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.refund_decided`; en tornar-se a obrir, `payments.refund_proposed_again`.
- **Estat:** fictícia (la devolució, amb el proveïdor de pagaments de proves; B-33).
- **Depèn de:** C-13; C-39 (el reforç pagat); C-26; C-30; C-31; C-98; C-33.
- **Alimenta:** B-33 (Devolucions); B-60 (el càrrec que ja no s'ha de pagar); C-17 (una proposta sense decidir impedeix tancar fins que el tresorer la decideix).

<a id="c-33"></a>
### C-33 · Anul·lar el càrrec quan acaba un pagament en curs

- **Qui:** El sistema (tasca cada 10 minuts, `activities.retry_pending_voids`).
- **On:** —
- **Entra i surt:** una inscripció cancel·lada mentre es pagava: quan l'intent acaba sense pagar, s'anul·la el càrrec; si acaba pagat, C-26 en crea la proposta de devolució. Des de la #1098, també amb un reforç que s'estava pagant, encara que l'alumne ja n'hagués fet alguna classe. Des de la #1119, mai el d'un càrrec que ja s'havia pagat i se n'ha desfet el pagament: el decideix el tresorer (B-60). Els lloguers tenen la seva pròpia tasca (C-85).
- **Estats:** càrrec pendent → anul·lat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** el de l'anul·lació del càrrec (B).
- **Estat:** funciona.
- **Depèn de:** C-30; C-31; C-98; C-13; B (Pagar un càrrec).
- **Alimenta:** B (Anul·lar un càrrec); C-32.

<a id="c-34"></a>
### C-34 · Les meves activitats

- **Qui:** El soci o el no soci amb compte, a la seva àrea.
- **On:** menú del soci → Activitats (`/socis/activitats/`); calendari `/socis/activitats/inscripcions/<id>/calendari.ics`; certificat `/socis/activitats/inscripcions/<id>/certificat/`
- **Entra i surt:** surten les seves inscripcions (estat, posició a la llista d'espera; una plaça oferta, amb «Accepta la plaça» i «No la vull», des de la #918), l'agenda de les properes sessions per dia, el material assignat (del 03, sense preus), el que va demanar, amb l'enllaç per canviar-lo (C-109, #1281), els enllaços al progrés, al certificat emès i a cancel·lar; des de la #1070, també la baixa demanada i la resposta del club, amb el motiu (C-98); el fitxer .ics de les seves sessions (cap persona). Des de la #1127, una inscripció amb un pagament «a revisar» no té «Paga-la»: hi diu que no es torni a pagar. Amb els càrrecs del material encesos, també la pregunta d'un preu que puja (C-108, apagada).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-21; C-41; C-82; C-98; C-26; B-13 (un pagament «a revisar» treu el botó).
- **Alimenta:** C-28; C-30; C-37; C-109 (l'enllaç); C-108 (on surt la pregunta).

<a id="c-110"></a>
### C-110 · Guardar una activitat per mirar-la després

- **Qui:** El soci o el no soci amb compte, a la seva àrea. També qualsevol persona sense compte (pública), només en aquell navegador.
- **On:** el botó «Guarda» del catàleg i de la fitxa pública (C-20). La llista: El meu compte → Activitats guardades (`/socis/activitats/guardades/`). Des de les #1325, #1352 i #1356 (ENC-167).
- **Entra i surt:** es guarda o es deixa de guardar una activitat que surt a la web. La llista diu com està cadascuna: inscripcions obertes o tancades, feta, cancel·lada, ja ha passat o ja no surt a la web. Sense compte, el navegador recorda els números de les activitats (cal JavaScript) i, en entrar, passen al compte, fins a 200; mentrestant, es proposa crear el compte i, a la fitxa i només amb el butlletí encès, subscriure-s'hi. Ningú més no sap qui ha guardat què: no hi ha cap recompte ni cap pantalla d'administració.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (guardar-ne una no hi deixa res).
- **Estat:** funciona.
- **Depèn de:** C-20 (el botó i les activitats que surten a la web).
- **Alimenta:** F-31 (l'entrada del menú); C-60 (surten a les dades de la persona i s'esborren amb ella).

## Durant l'activitat

<a id="c-35"></a>
### C-35 · Passar llista i incidències

- **Qui:** Instructor (AC9, només les seves sessions); Resp. cursos, Administrador i President (AC9, veure i editar).
- **On:** Cursos → Passar llista (`/gestio/activitats/llista/`, llista `/gestio/activitats/<id>/llista/<sessió>/`)
- **Entra i surt:** present o absent per sessió (curs) o pel dia (sortida), idempotent des del mòbil; incidències operatives (retard, embarcació, material, meteorologia, una altra), mai dades de salut. Es veuen els confirmats amb nom, titulacions i la llicència que permet LC10 (C-77, des de la #976): l'instructor, vigent sí o no; un responsable, «Vigent», «En tràmit», «Pendent de confirmar» o «No»; un Resp. cursos que no porta aquella activitat, cap columna. Qui té l'abast «tot» veu també els pendents de pagament. Des de la #970, «Sessions passades sense llista» (`?estat=sense-llista`) ensenya les que falten. Des de la #1030 (ENC-054, P-1053 = B), un menor sense l'autorització del representant registrada (C-97) hi surt amb «Falta l'autorització» i sense el botó «Hi és»; el servidor també ho rebutja, també el que s'ha marcat sense connexió, i diu per què. Absent sí que es pot marcar. Des de la #1045 surt també a «Pendents de pagament».
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.attendance.marked` (correccions), `activities.incident.added`; fora d'abast: `activities.out_of_scope`.
- **Estat:** funciona.
- **Depèn de:** C-49 (titulacions a la llista); C-11; C-26; C-77; C-97 (l'autorització d'un menor); C-94 (el representant d'un convidat de menys de 14 anys); C-99 (les sessions d'una sèrie).
- **Alimenta:** C-36; C-40; C-59; D (Repartiment de despeses); D (Marge previst i real).

<a id="c-36"></a>
### C-36 · Avaluar pràctiques

- **Qui:** Instructor que fa classe a la sessió (AC10a, només les seves sessions).
- **On:** Passar llista → sessió pràctica → «Full d'avaluació» (`/gestio/activitats/<id>/avaluacio/<sessió>/`)
- **Entra i surt:** per alumne confirmat: assolit, no assolit o necessita reforç, i observació curta (sense salut). Ningú no s'avalua a si mateix.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.assessment.recorded`, `activities.assessment.own_rejected`.
- **Estat:** funciona.
- **Depèn de:** C-35; C-11.
- **Alimenta:** C-37; C-38.

<a id="c-37"></a>
### C-37 · El meu progrés

- **Qui:** El soci o el no soci amb compte, a la seva àrea.
- **On:** Les meves activitats → «El meu progrés» (`/socis/activitats/inscripcions/<id>/progres/`)
- **Entra i surt:** les avaluacions de les seves pràctiques; cap dada d'altres alumnes.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-36; C-34.
- **Alimenta:** —

<a id="c-38"></a>
### C-38 · Proposar classes de reforç

- **Qui:** Instructor que fa classe a l'activitat (AC10b, només les seves sessions).
- **On:** Passar llista → «Reforç» → «Proposa» (`/gestio/activitats/<id>/reforc/proposa/<inscripció>/`)
- **Entra i surt:** nombre de classes (1 a 10) i motiu pedagògic (sense salut); una proposta oberta per inscripció.
- **Estats:** proposta nova «proposada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.reinforcement.proposed`.
- **Estat:** funciona.
- **Depèn de:** C-36.
- **Alimenta:** C-39.

<a id="c-39"></a>
### C-39 · Confirmar o rebutjar el reforç

- **Qui:** Resp. cursos, Administrador i President (AC11, veure i editar).
- **On:** Passar llista → «Reforç» (`/gestio/activitats/<id>/reforc/`); des de la #1241 (ENC-143), els cursos que en tenen per decidir surten junts a Cursos → Reforços (`/gestio/activitats/reforc/`, amb AC11 o AC10b), amb quants n'hi ha, cerca i ordre
- **Entra i surt:** confirmar: una sessió per classe (data, lloc actiu, instructor), només per a aquell alumne, i un càrrec «inscripció» amb el preu de reforç de la fitxa (sense preu a la fitxa no es pot confirmar; 0 = sense càrrec). Rebutjar: motiu. Si la inscripció es cancel·la mentrestant, no es crea el càrrec (#1092). Si es cancel·la després, el càrrec segueix la inscripció (C-13, C-30; #1098). Cada classe diu de quina proposta és (#1118). Si l'alumne no el paga, des de la #1116 (P-1256 = A) el tresorer l'anul·la, amb un motiu, des del marge (B-60); les classes no canvien. Des de la #1339, la data de cada classe té el calendari del club (A-91).
- **Estats:** proposada → confirmada o rebutjada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `reforc-confirmat` a l'alumne (dates, hores, lloc i preu).
- **Registre d'activitat:** `activities.reinforcement.confirmed`, `activities.reinforcement.rejected`.
- **Estat:** funciona.
- **Depèn de:** C-38; C-01 (preu de reforç); C-11 (requisits dels instructors); F-18 (text dels correus); A-91 (l'avís d'un dia festiu o tancat).
- **Alimenta:** C-32 (la devolució del reforç pagat); C-08 (el filtre); C-17 (càrrec sense pagar); C-42; B (Pagar un càrrec); A-89 (l'avís a la safata de l'alumne); B-01; D-10 (el reforç pagat); B-60 (un de sense pagar).

<a id="c-40"></a>
### C-40 · Resultat apte o no apte

- **Qui:** Instructor que fa classe a l'activitat (AC12, només les seves sessions).
- **On:** Passar llista → «Resultats» (`/gestio/activitats/<id>/resultats/`)
- **Entra i surt:** apte o no apte (no apte amb motiu); es pot corregir fins que s'emet el certificat. Ningú no es posa apte a si mateix.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `resultat-curs` a l'alumne (sense el motiu).
- **Registre d'activitat:** `activities.outcome.recorded`.
- **Estat:** funciona.
- **Depèn de:** C-35; F-18 (text dels correus).
- **Alimenta:** C-41; A-89 (l'avís a la safata de l'alumne); A-96 («Com va»).

<a id="c-41"></a>
### C-41 · Emetre el certificat

- **Qui:** Resp. cursos, Administrador i President (AC13, veure i editar).
- **On:** Passar llista → «Resultats» → «Emet el certificat» (`/gestio/activitats/<id>/resultats/`; certificat `/gestio/activitats/<id>/certificat/<inscripció>/`)
- **Entra i surt:** només per a un apte; el nivell que dona el curs. Surt el número `C-AAAA-NNNN`, la pàgina per imprimir o desar en PDF, la titulació del club de la persona i, si la fitxa té nivell oficial, la tramitació de primera estrella.
- **Estats:** tramitació de curs nova «demanada».
- **Ajustos i interruptors:** —
- **Avisos i correus:** `certificat-emes` a l'alumne.
- **Registre d'activitat:** `activities.certificate.issued`, `activities.filing.requested`.
- **Estat:** funciona.
- **Depèn de:** C-40; C-01; F-18 (text dels correus).
- **Alimenta:** C-34; C-43; C-47; C-48; A-89 (l'avís a la safata de l'alumne); A-96 («Com va»); C-112 (la titulació, si és la que demana el curs).

<a id="c-42"></a>
### C-42 · Recordatoris de les sessions

- **Qui:** El sistema (tasca diària a les 8:00, `activities.send_reminders`).
- **On:** —
- **Entra i surt:** als inscrits confirmats, els dies de l'ajust abans de cada sessió (curs) o de la sortida; una sessió de reforç només a aquell alumne. Un sol cop per inscripció i sessió.
- **Estats:** —
- **Ajustos i interruptors:** `activities.reminder_days_before` (2).
- **Avisos i correus:** `recordatori-activitat`.
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-11; C-26; C-39; F-18 (text dels correus); C-99 (les sessions d'una sèrie).
- **Alimenta:** A-89 (l'avís a la safata de l'alumne).

## Titulacions i homologacions

<a id="c-43"></a>
### C-43 · Les meves titulacions i declarar-ne una

- **Qui:** El soci o el no soci amb compte, a la seva àrea.
- **On:** menú del soci → Les meves titulacions (`/socis/titulacions/`)
- **Entra i surt:** surten les seves titulacions (agència, nivell, any, estat de verificació i d'homologació). Declarar-ne una: agència, nivell i any, sense foto; queda «pendent de verificar». Des de la #1063 (ENC-075, P-1117 = C), «Retira» esborra una declaració que encara ningú no ha verificat ni rebutjat (si no té cap homologació ni foto), i una de rebutjada hi surt amb el motiu: no compta i es pot tornar a declarar. Amb l'ajust apagat no se'n poden declarar de noves; les que hi ha es queden. Des de la #1212, amb l'ajust encès, un avís demana la còpia del DNI d'una homologació oberta (C-101).
- **Estats:** titulació nova «declarada», sense verificar → verificada o rebutjada (C-49) o retirada (s'esborra).
- **Ajustos i interruptors:** `activities.declared_certifications_enabled` (encès; Administrador, AJ02-29).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.certification.declared`, `activities.certification.withdrawn`.
- **Estat:** funciona.
- **Depèn de:** C-03; C-41; C-46; C-49 (el rebuig); C-101 (l'avís que falta la còpia del DNI).
- **Alimenta:** C-44; C-45; C-49 (verificar o rebutjar); C-24; C-25.

<a id="c-44"></a>
### C-44 · Demanar una homologació

- **Qui:** El titular, a la seva àrea; o la Secretaria i, des de la #1139, l'Administrador en nom seu (AC25, veure i editar).
- **On:** Les meves titulacions → «Demana l'homologació» (`/socis/titulacions/`); Homologacions → «Demana» (`/gestio/homologacions/demana/`)
- **Entra i surt:** una titulació d'una agència que no és la de destinació, sense cap homologació oberta ni rebutjada per l'administració (C-49); amb les fotos enceses, cal l'anvers. Surt la tramitació «demanada».
- **Estats:** tramitació nova «demanada».
- **Ajustos i interruptors:** `activities.homologation_target_agency` (FECDAS); `activities.homologation_fee_cents` (0) i `activities.filing_fees_enabled` (apagat, espera P-427: encès amb preu més gran que 0, la petició es rebutja).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.filing.requested`.
- **Estat:** funciona.
- **Depèn de:** C-43; C-45.
- **Alimenta:** C-46; C-101 (una homologació oberta).

<a id="c-45"></a>
### C-45 · Fotos dels carnets de titulació

- **Qui:** El titular, a la seva àrea; Secretaria i, des de la #1139, Administrador (AC25, veure i editar; AC24, veure); Junta (AC24, veure). El sistema esborra les vençudes (tasca diària de matinada, `activities.purge_card_photos`).
- **On:** `/socis/titulacions/<id>/foto/`; Homologacions → fitxa → foto (`/gestio/homologacions/titulacions/<id>/foto/`)
- **Entra i surt:** una imatge o PDF per cara; es treuen les metadades, es redueix i es desa xifrada. Es pot esborrar. Passats els mesos de l'ajust, s'esborra sola.
- **Estats:** —
- **Ajustos i interruptors:** `activities.card_photos_enabled` (apagat: cap pantalla ni servei no accepta ni mostra fotos); `activities.card_photo_retention_months` (3).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.card_photo.uploaded`, `activities.card_photo.deleted`, `activities.card_photo.expired`.
- **Estat:** apagada (interruptor `activities.card_photos_enabled`; P-425 ja és resposta, espera el sí del propietari).
- **Depèn de:** C-43; A (Fitxers privats).
- **Alimenta:** C-44; C-46.

<a id="c-46"></a>
### C-46 · Homologacions a la federació

- **Qui:** Secretaria, Administrador i President (AC26, veure i editar).
- **On:** Cursos → Homologacions (`/gestio/homologacions/`, fitxa `/gestio/homologacions/<id>/`, CSV `/gestio/homologacions/csv/`). Des de la #1001, hi ha l'enllaç a C-47. Des de la #1154 (ENC-135), el filtre «A la federació des de fa més de N dies» (`?espera=1`).
- **Entra i surt:** la llista de les demanades; el CSV per a la federació (sense fotos ni document; no es desa; des de la #938, la data de naixement només hi surt per a qui té C1: la Secretaria i l'Administrador, no el President); i, a la fitxa, des de la #1154, els tres passos (Demanada → Enviada a la federació → Resolta) amb qui i quan, i només els botons del pas on és: «He enviat la sol·licitud a la federació» o «Rebutja-la sense enviar-la»; després, «Registra la titulació nova», amb el nivell de destinació, el número i la data (crea la titulació de la federació verificada i verifica la d'origen), o «La federació l'ha rebutjada», amb motiu. Una que només és demanada no es pot donar per feta (RN-M02-51, #1148). El CSV només porta les demanades. El nom porta a la fitxa del soci, amb P4. Des de la #1177 (ENC-121), es busca per la persona o el número de la titulació, hi ha la data en què es va demanar i s'ordena; el filtre d'espera és ara un desplegable. També s'ha arreglat l'enllaç del nom, que quedava tapat. Des de la #1212 (ENC-134), amb l'ajust encès, la fitxa diu si falta la còpia del DNI i hi porta, amb LC12 i C2 (C-101).
- **Estats:** demanada → tramitada («Enviada a la federació») → feta; demanada o tramitada → rebutjada.
- **Ajustos i interruptors:** `activities.homologation_target_agency` (FECDAS); `activities.filing_waiting_days` (VC-79, 30, d'1 a 365: els dies del filtre d'espera).
- **Avisos i correus:** cap correu. Des de la #951 (ENC-026), un avís a la safata del titular quan és tramitada («enviada», #1155), feta o rebutjada; el de rebuig no en diu el motiu i porta a «Les meves titulacions». Qui no té compte personal no el rep ([MAN-53](../mancances.md#millora)).
- **Registre d'activitat:** `activities.filing.status_changed`, `activities.filing.exported`.
- **Estat:** funciona.
- **Depèn de:** C-44; C-45; C-101 (l'avís que falta la còpia del DNI).
- **Alimenta:** A-89 (l'avís a la safata del titular); C-43; C-24 (la titulació nova compta); F-29 (xifra «homologacions pendents» de la secretaria: les demanades o tramitades; des de la #887 i la #890); C-47 (l'enllaç); C-101 (en resoldre-la, s'esborra la còpia); A-96 («Com va»); F-42 (quant triga cada tràmit).

<a id="c-47"></a>
### C-47 · Titulacions i llicències per tramitar (primera estrella)

- **Qui:** Secretaria, Administrador i President (AC26, veure i editar). «Demana la primera llicència»: qui té LC5 (Secretaria, Administrador i President).
- **On:** Cursos → Homologacions → «Titulacions i llicències per tramitar» (`/gestio/homologacions/curs/`). L'enllaç hi és des de la #1001 (ENC-045); abans, cap pantalla no hi portava.
- **Entra i surt:** les tramitacions de curs obertes, amb «Cal llicència» si la persona no en té cap de vigent. Si el curs no inclou la llicència, «Demana la primera llicència» (es tria el tipus) crea la llicència sol·licitada amb el seu càrrec; per a un curs que la inclou, es rebutja. Es tramita com C-46, amb la mateixa fitxa per passos des de la #1154 («He demanat la titulació a la federació»). Una tramitació de curs només es crea si la fitxa del catàleg té nivell oficial, que es tria a C-01 des de la #1003 (MAN-57, resolta).
- **Estats:** com C-46; llicència nova «sol·licitada».
- **Ajustos i interruptors:** `licences.first_licence_type` (buit).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.filing.status_changed`, `licences.first_requested`.
- **Estat:** funciona.
- **Depèn de:** C-01 (nivell oficial); C-41; C-46 (l'enllaç); C-68 (desapareix «Cal llicència»); C-77; C-48.
- **Alimenta:** B-01 (el càrrec); C-61 (la llicència apareix al titular); C-66; C-68; B (Pagar un càrrec).

<a id="c-48"></a>
### C-48 · Primera llicència inclosa al curs

- **Qui:** El sistema (en emetre el certificat, C-41, d'un curs que inclou la primera llicència).
- **On:** —
- **Entra i surt:** crea la llicència «pagada» a preu 0, sense càrrec, del tipus de l'ajust; i el 09 suma el cost de la federació al cost previst del curs (si no pot, ho deixa al registre per avisar el tresorer). Només passa amb una tramitació de curs (C-47), que des de la #1003 es crea si la fitxa té nivell oficial.
- **Estats:** llicència nova «pagada» (inclosa al curs).
- **Ajustos i interruptors:** `licences.first_licence_type` (buit: mentre ho sigui no es crea res i la llista diu «falta triar el tipus»); `activities.included_licence_expense_category` (buit); `activities.homologation_department` (buit).
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.first_included`; `activities.filing.licence_cost_not_planned` (si el 09 no hi pot sumar el cost).
- **Estat:** apagada (ajust `licences.first_licence_type` buit, espera P-530).
- **Depèn de:** C-41; C-02; C-71.
- **Alimenta:** C-47; C-68; D (Costos previstos); D (Marge previst i real).

<a id="c-49"></a>
### C-49 · Titulacions d'una persona: carregar, verificar i rebutjar

- **Qui:** Secretaria, Resp. cursos i Administrador (AC29, veure i editar); Junta (AC29, veure).
- **On:** Persones → fitxa del soci → «Titulacions» (`/gestio/titulacions/persona/<id>/`). Des de la #1001 (ENC-045), també «Titulacions» a la fila d'un soci a Participants (C-57), amb AC29 d'edició: és el camí del Responsable de cursos i sortides, que no pot obrir la fitxa del soci. Des de la #1211, també des de la fitxa d'un no soci (A-93), per a la Secretaria i l'Administrador; a Participants, «Titulacions» continua sortint només a la fila d'un soci (P-572 = A).
- **Entra i surt:** carregar una titulació (nivell o especialitat, agència, data, número; declarada o importada), també verificada en el mateix pas (homologació a mà); verificar una de declarada o importada. Des de la #1063 (ENC-075, P-1117 = C), rebutjar amb motiu (500 caràcters) una que el soci ha declarat, si no té cap homologació oberta: ja no compta i el soci veu el motiu. Ningú no carrega, verifica ni rebutja les seves.
- **Estats:** sense verificar → verificada o rebutjada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** cap correu; si es rebutja, un avís a la safata del titular (A-89), sense el motiu.
- **Registre d'activitat:** `activities.certification.loaded`, `activities.certification.verified`, `activities.certification.rejected`.
- **Estat:** funciona.
- **Depèn de:** C-03; C-43 (les que declara el soci); C-50 (les importades); C-57 (l'enllaç); A (Fitxa del soci); A-92 («Afegeix-ne un de nou»: nivell); A-93 (la fitxa d'un no soci).
- **Alimenta:** A-89 (l'avís); C-24; C-25; C-43; C-35 (titulacions a la llista); C-57; C-60; C-112 (la titulació de l'instructor, verificada).

<a id="c-50"></a>
### C-50 · Importar titulacions de Cluber

- **Qui:** Secretaria, Resp. cursos i Administrador (AC29, veure i editar).
- **On:** Cursos → Importació de titulacions (`/gestio/titulacions/importacio-cluber/`; desfer `/gestio/titulacions/importacio-cluber/<lot>/desfes/`)
- **Entra i surt:** l'exportació de socis de Cluber (no es desa ni es llegeix l'IBAN); surt la vista prèvia (nova, ja hi és, a revisar) i, en confirmar amb la mateixa empremta, un lot de titulacions importades sense verificar. Es pot desfer amb motiu si cap no s'ha verificat.
- **Estats:** —
- **Ajustos i interruptors:** `CLUBER_CERTIFICATIONS_IMPORT_ALLOWED` (variable d'entorn; sense, la vista prèvia funciona però confirmar no).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.certification.import_previewed`, `activities.certification.imported`, `activities.certification.import_undone`.
- **Estat:** apagada (interruptor `CLUBER_CERTIFICATIONS_IMPORT_ALLOWED`, només a producció; la prova funciona).
- **Depèn de:** C-03; A (Importació de Cluber, persones).
- **Alimenta:** C-49; C-24.

## Medi ambient

<a id="c-51"></a>
### C-51 · Impacte ambiental d'una activitat (abans «Resultats ambientals d'una sortida»)

- **Qui:** Resp. cursos, Administrador i President (AC14, veure i editar); Junta (AC14, veure).
- **On:** des de la #1248 (ENC-146): Cursos o Activitats → fitxa d'una activitat de medi ambient → pestanya «Impacte ambiental» (`/gestio/activitats/<id>/medi-ambient/`, la mateixa adreça d'abans)
- **Entra i surt:** quilos de residus, espècies observades (una per línia) i observacions, quan la sortida ja s'ha fet. Un registre per sortida, que es pot corregir. Res no es publica. Des de la #1248, abans del dia la pestanya ja s'obre i diu des de quan s'hi podran posar els resultats. Des de la #1258 hi ha també el fil de comentaris amb fitxers (C-105); qui només té AC7 hi veu el fil i cap resultat. Des de la #1261 (ENC-164), hi ha també les dades pròpies del club que toquen a l'activitat (C-106); si en falta una d'obligatòria, els resultats no es poden desar. Des de la #1262, el punt de milers s'entén: «1.250» són 1.250 kg (abans es desava 1,25 kg) i «12.5» continua sent dotze i mig. Els resultats que es van desar abans no es corregeixen sols. Des de la #1293, si algú altre els ha canviat des que es va obrir el formulari, no es desa res: surten els valors d'ara i es conserva el que s'havia escrit (P-1346 = B, decisió 140; abans, valia l'última).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.environment.results_recorded`, `activities.environment.results_updated` (una entrada per dada pròpia, amb el nom i el valor d'aquell dia).
- **Estat:** funciona.
- **Depèn de:** C-12; C-03; C-106 (les dades pròpies dels resultats).
- **Alimenta:** C-52; C-53; C-54; C-105 (el fil de comentaris).

<a id="c-52"></a>
### C-52 · Fotos de les sortides de medi ambient

- **Qui:** Resp. cursos, Administrador i President (AC14, veure i editar); Junta (AC14, veure).
- **On:** Impacte ambiental → fotos (`/gestio/activitats/<id>/medi-ambient/fotos/`; autor, retirar, permís web; des de la #958, persones que hi surten, `…/fotos/<foto>/persones/`)
- **Entra i surt:** JPEG o PNG sense metadades, xifrat; autor (persona de la plataforma o text; si no se sap, l'ajust del 07), permís d'ús obligatori i permís per a la web; retirar amb motiu; registrar que l'autor ha tornat a autoritzar el text nou. Des de la #958 (P-1050 = B), qui la puja diu si hi surten menors d'edat: llavors només es pot publicar si diu qui hi surt i totes les persones tenen el consentiment d'imatges registrat a la plataforma (el de Cluber no hi compta). Canviar les persones treu la marca de publicable, i si algú retira el consentiment (al perfil o, des de la #995, a la secretaria: A-90) o se n'esborren les dades, la foto es retira sola. Una foto amb persones d'abans de la #958 no es publica. Els noms només els veu qui té AC14 per editar; la Junta veu si en falta cap. Des de la #1333 (ENC-178), les fotos es veuen també des de la biblioteca de la web (E-52), i una de publicable es pot posar en una pàgina (E-51).
- **Estats:** foto activa → retirada.
- **Ajustos i interruptors:** `activities.environment_photos_enabled` (apagat); `website.unknown_author` (de E).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.environment_photo.uploaded`, `activities.environment_photo.retired`, `activities.environment_photo.web_permission`, `activities.environment_photo.people`, `activities.environment_photo.publishable`, `activities.environment_photo.person_removed`.
- **Estat:** apagada (interruptor `activities.environment_photos_enabled`; P-41 ja és resposta, espera que l'encengui qui té AJ02-26, l'Administrador, per decisió de la junta).
- **Depèn de:** C-51; A (Fitxers privats); A (Cerca de persones); A-31 i A-90 (consentiment d'imatges).
- **Alimenta:** C-60 (les fotos on surt una persona); E (Fotos i mitjans de la web); E-52 (les fotos, a la biblioteca).

<a id="c-53"></a>
### C-53 · Documents adjunts d'abans (PDF) d'una activitat de medi ambient

- **Qui:** Resp. cursos, Administrador i President (AC14, veure i editar).
- **On:** Impacte ambiental → al fil de comentaris, amb els altres fitxers (retirar, `/gestio/activitats/<id>/medi-ambient/adjunts/<document>/retira/`)
- **Entra i surt:** els PDF que s'havien pujat fins a la #1258 (un permís, un projecte), xifrats; no es publiquen. Des de la #1258 ja no se'n pugen de nous per aquí: un fitxer nou es posa com a adjunt d'un comentari (C-105). «Retira el document», amb motiu i en una finestra des de la #1156, el treu de la llista i ningú no el pot tornar a obrir; el fitxer no s'esborra.
- **Estats:** adjunt → retirat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.research_document.uploaded`, `activities.research_document.withdrawn`.
- **Estat:** funciona.
- **Depèn de:** C-51; A (Fitxers privats).
- **Alimenta:** A-35 (un de retirat no s'obre); C-105 (els PDF d'abans).

<a id="c-105"></a>
### C-105 · Comentaris amb fitxers d'una activitat de medi ambient

- **Qui:** llegir: Resp. cursos, Administrador i President (AC14, veure i editar), Junta (AC14, veure) i Tresorer (AC7, veure i editar). Escriure i adjuntar: els mateixos menys la Junta. Retirar: AC14 amb edició. Qui hi entra només amb AC7 no veu els resultats ni els documents d'abans.
- **On:** des de les #1257 i #1258 (ENC-146): Cursos o Activitats → fitxa → «Impacte ambiental» → «Comentaris» (`/gestio/activitats/<id>/medi-ambient/`).
- **Entra i surt:** un comentari de fins a 2.000 caràcters amb fins a 10 fitxers (documents, fulls de càlcul, presentacions, PDF, imatges i text), abans o després del dia, mai si l'activitat és cancel·lada. Cada fitxer es comprova per dins: es rebutja si porta macros o contrasenya, si el contingut no és el que diu el nom o si és una foto HEIC (P-1304 = A, decisió 140). De les imatges se'n treu la ubicació, i dels documents d'Office i LibreOffice es desa una còpia sense el nom de qui l'ha fet. Es desen xifrats i sempre es descarreguen. «Retira», amb motiu, el treu del fil i ningú més no n'obre els fitxers; no s'esborren. Encara no s'ha provat amb documents reals de Word ni de LibreOffice: cal fer-ho abans de producció. Des de la #1333, les imatges dels comentaris també surten a la biblioteca de fotos (E-52), només a qui pot obrir el fil, i no es poden publicar mai.
- **Estats:** publicat → retirat.
- **Ajustos i interruptors:** `activities.comment_file_types` (quins formats s'admeten; tots d'inici i com a mínim un; VC-87, AJ02-33, Administrador).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.comment.published`, `activities.comment.withdrawn`; `files.opened`.
- **Estat:** funciona.
- **Depèn de:** C-51 (la pestanya «Impacte ambiental»); C-53 (els PDF d'abans, al mateix fil); F-13 (els formats que s'admeten).
- **Alimenta:** A-35 (els fitxers del fil); C-60 (els comentaris d'una persona i, a l'exportació amb notes, el text); E-52 (les imatges, a la biblioteca).

<a id="c-106"></a>
### C-106 · Dades pròpies: els camps que afegeix el club

- **Qui:** Responsables d'activitats (AC6, veure i editar; sense edició, la pàgina no s'obre).
- **On:** des de la #1260 (ENC-164): Cursos → Catàleg de cursos → «Dades pròpies» (`/gestio/activitats/cataleg/dades-propies/`)
- **Entra i surt:** nom del camp, ajuda, tipus de dada (nombre amb unitat, import en euros, text curt o llarg, sí o no, data, una opció d'una llista, o una o més), ordre, si és obligatori, on surt (als resultats d'«Impacte ambiental» o a la fitxa de l'activitat) i a quins tipus d'activitat o subtipus de medi ambient; si no se'n marca cap, surt a totes, i un curs només té els que surten a totes. Un camp no s'esborra: es desactiva, ja no es demana, i els valors es continuen veient i sumant. Canviar-ne el nom no toca cap valor. Amb algun valor desat, no se'n pot canviar el tipus de dada, la unitat ni on surt (P-1343 = A, decisió 140), i mai no es pot treure una opció que alguna activitat ja té. Només pot ser obligatori un camp dels resultats (P-1344 = A, decisió 140). Són dades internes: no surten a la web, als correus ni al dashboard. La pàgina avisa que no s'hi posen dades de salut ni de persones; el sistema no ho pot comprovar.
- **Estats:** actiu ↔ desactivat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.catalogue.type_created`, `activities.catalogue.entry_updated` (cada canvi, amb el valor anterior), `activities.catalogue.active_changed`.
- **Estat:** funciona.
- **Depèn de:** C-03 (els tipus i els subtipus).
- **Alimenta:** C-09 i C-10 (els camps de la fitxa); C-14 (els que es copien); C-51 (els camps dels resultats); C-54 (les sumes i el fitxer).

<a id="c-107"></a>
### C-107 · «Costos i preus» del material d'una activitat

- **Qui:** qui veu el cost (MT12) i el preu del participant (C4) d'aquella activitat i en pot canviar algun: el del material llogat, Resp. material, Tresorer, Administrador i President (MT8, veure i editar); el del material del club, Tresorer i Administrador (AJ03-3, veure i editar) (P-1392 = A, decisió 140).
- **On:** des de la #1285 (ENC-151 b): Cursos o Activitats → fitxa → pestanya «Material» → «Costos i preus» (`/gestio/material/assignacions/<id>/?costos=`); «Un a un», una pàgina per participant.
- **Entra i surt:** una fila per tipus de material, origen (centre o club) i preu de soci o de no soci → el cost per al club i el preu del participant, per a tots de cop o d'un en un. Diu què hi guanya o què hi perd el club i, si hi perd, ho fa confirmar. Cal un motiu si l'import no és el predeterminat. Es desa tot o res: si mentrestant alguna cosa ha canviat, no es desa. No toca el que ja és pagat, el que té un pagament en curs ni un càrrec que ja no és pendent (ho porta el tresorer), ni una activitat cancel·lada o tancada. El cost nou substitueix l'estimat, no s'hi suma. Amb els càrrecs apagats (C-85), el preu del material del club no es pot canviar. Si el preu baixa, canvia el càrrec pendent, i amb 0 € queda anul·lat; si puja, l'ha d'acceptar el participant (C-108). Un cost posat a mà no es torna a calcular quan canvien les dates, i la pantalla ho avisa. D'un curs, el material del club no té preu per al participant: va inclòs en el del curs (P-1371 = B, #1301).
- **Estats:** —
- **Ajustos i interruptors:** `equipment.rental_charges_enabled` (vegeu C-85).
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.assignment_money_changed` (els imports d'abans i de després, i el motiu).
- **Estat:** funciona.
- **Depèn de:** C-82 (el material assignat); C-07 i C-89 (els imports predeterminats).
- **Alimenta:** C-15 i C-90 (el cost); D-10 (el cost i el preu); C-85 (el càrrec pendent); C-108 (un preu que puja).

<a id="c-108"></a>
### C-108 · Un preu del material que puja: l'accepta el participant

- **Qui:** El soci o el no soci amb compte, del seu material; un convidat, amb el seu enllaç de pagament (si té menys de 14 anys, el representant).
- **On:** Activitats → Les meves activitats (`/socis/activitats/`; la resposta, a `/socis/material/<id>/preu/`). Sense compte, a la pàgina de l'enllaç (`/convidat/`; la resposta, a `/material/convidat/preu/`). Des de les #1286 i #1287 (ENC-151 b).
- **Entra i surt:** quan qui porta el material puja un preu (C-107), el preu nou queda proposat i val el d'abans fins que el participant respon. Si l'accepta, el càrrec passa al preu nou, o neix si encara no n'hi havia cap (P-1395 = A). Si no el vol i encara no té el material ni ha començat l'activitat, l'assignació es treu i queda com a «Ja no el vol»; si l'activitat ja ha començat, es queda amb el preu d'abans. Si el preu torna a canviar mentre s'ho mira, no es desa res. No es pot pujar el preu d'un material ja lliurat (P-1393 = A) ni el de qui no té com respondre. No hi ha cap termini (P-1394 = A).
- **Estats:** preu proposat → acceptat o rebutjat.
- **Ajustos i interruptors:** `equipment.rental_charges_enabled` (apagat: la pregunta no surt i la resposta no existeix).
- **Avisos i correus:** amb compte, l'avís a la safata i `avis-preu-material` («Preu del material que puja», editable a F-18); sense compte, `enllac-convidat`.
- **Registre d'activitat:** `equipment.assignment_money_changed`.
- **Estat:** apagada (interruptor `equipment.rental_charges_enabled`, espera el mateix que C-85; les P-1393 a P-1395 tenen resposta provisional, A, que ha de confirmar la junta: decisió 140).
- **Depèn de:** C-107 (la pujada); C-85 (l'interruptor i el càrrec); A-33 i A-34 (l'enllaç del convidat); C-34 (on surt la pregunta); F-18 (text del correu).
- **Alimenta:** C-85 (el càrrec amb el preu nou); C-83 (el material que ja no vol); A-89 (l'avís a la safata); C-93 (el preu per acceptar).

<a id="c-109"></a>
### C-109 · Canviar el material que es va demanar

- **Qui:** El soci o el no soci amb compte personal, de la seva inscripció; un convidat o el representant d'un menor, no (P-1360 = A, decisió 140). Per a un altre: Instructor (MT6, només les seves sessions); Resp. cursos, Resp. material, Tresorer, Administrador i President (MT6, veure i editar).
- **On:** des de la #1281 (ENC-150 c): Activitats → Les meves activitats → l'enllaç de la inscripció (`/socis/activitats/inscripcions/<id>/material/`). Qui porta el material, des de la casella de la graella (C-82; `/gestio/material/assignacions/<id>/?casella=<inscripció>-<tipus>`).
- **Entra i surt:** les mateixes preguntes que en inscriure's (C-81), amb el que es va respondre. El participant ho pot canviar fins als dies de l'ajust abans de l'inici; després, la pantalla diu que escrigui al club. El que ja té assignat no el pot canviar (P-1359 = A, decisió 140). Qui porta el material ho pot canviar també passat el termini, mentre l'activitat no és tancada ni cancel·lada i només a una inscripció confirmada (P-1362 = A, decisió 140); si ja hi ha material assignat, la pantalla avisa que cap peça ni cap càrrec no canvien sols. Si algú altre ho ha canviat entremig, no es desa. També hi ha «Ho porto tot» (#1295). Si es canvia el que es va demanar, la marca «No li cal res més» (C-82) cau.
- **Estats:** —
- **Ajustos i interruptors:** `equipment.needs_edit_until_days` (VC-88, AJ03-5; 2 dies d'inici, de 0 a 30; Resp. material i Administrador).
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.need_changed`.
- **Estat:** funciona.
- **Depèn de:** C-81 (el que es va respondre); C-80 (la llista de l'activitat); C-82 (la casella); C-34 (l'enllaç); F-13 (l'ajust).
- **Alimenta:** C-82 (el que cal assignar); C-15 (el cost previst); C-91 (el que falta per assignar).

<a id="c-54"></a>
### C-54 · Medi ambient: resultats i projectes (abans «Resultats de totes les sortides»)

- **Qui:** Resp. cursos, Administrador i President (AC14, veure i editar); Junta (AC14, veure).
- **On:** des de la #1237, Activitats → Medi ambient; des de les #1251 i #1252 (ENC-147), amb tres pestanyes: Resultats (`/gestio/medi-ambient/`), Projectes (`/gestio/medi-ambient/projectes/`; fitxa `/gestio/activitats/projectes/<id>/`) i Documents (C-55)
- **Entra i surt:** **Resultats:** es busca per activitat, lloc o espècie i es filtra per dates, subtipus i projecte; surten les activitats, els quilos de residus i les espècies, amb els totals del que hi ha filtrat per projecte o per subtipus, i un CSV de la taula que es veu (sense fila al registre). **Projectes:** l'estat, quantes activitats i quants quilos porta cadascun, amb cerca; la fitxa té, des de la #1293, els «Documents del projecte» (C-55), que des de la #1313 s'hi poden canviar de projecte. Cap persona. Des de la #1262 (ENC-164), cada dada pròpia dels resultats que és un nombre o un import (C-106) té la seva suma del que hi ha filtrat, també per projecte i per subtipus, i mai barrejada amb una altra. El CSV té una columna per camp, amb la unitat al títol, també dels desactivats que tenen algun valor; un nombre negatiu hi porta un apòstrof al davant, com a tots els fitxers, i el full de càlcul no el suma. Les dades de la fitxa no surten ni a les sumes ni al CSV (P-1345 = A, decisió 140).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-51; C-55; C-03; C-106 (les dades pròpies que se sumen).
- **Alimenta:** D (Sol·licituds d'ajut, justificació d'un projecte; no hi ha cap enllaç automàtic).

<a id="c-55"></a>
### C-55 · Documents de recerca del departament

- **Qui:** Resp. cursos, Administrador i President (AC14, veure i editar); Junta (AC14, veure a la consulta).
- **On:** des de la #1251 (ENC-147): Activitats → Medi ambient → pestanya «Documents» (`/gestio/medi-ambient/documents/`); també des de la fitxa d'un projecte, amb el departament ja triat. Ja no té entrada pròpia al menú, i l'adreça d'abans (`/gestio/medi-ambient/documents/nou/`) hi porta.
- **Entra i surt:** un PDF amb títol i departament actiu; es desa xifrat i s'obre per la vista de fitxers privats. Res no es publica. Des de la #1251 es busquen i es filtren per dates. Des de la #1293 (P-1332 = B, decisió 140), en pujar-lo es pot triar un projecte actiu, si es vol: surt en una columna de «Documents», s'hi busca i s'hi ordena, i també a la fitxa del projecte (C-54). Des de la #1313 (P-1373 = B, decisió 141), «Canvia el projecte», a «Documents» i a la fitxa del projecte, el canvia o l'hi treu, amb AC14 d'edició (`/gestio/medi-ambient/documents/<id>/projecte/`). Els fitxers d'una activitat no hi surten (P-1333 = A).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.research_document.uploaded`; `activities.research_document.project_changed` (el projecte d'abans i el nou).
- **Estat:** funciona.
- **Depèn de:** A-35 (fitxers privats); A-39 (cercar una persona); B-53 i B-54 (departaments i centres de cost).
- **Alimenta:** C-54.

## Informes

<a id="c-56"></a>
### C-56 · Ocupació de les activitats

- **Qui:** Instructor (AC20, només les seves sessions); Resp. material i Junta (AC20, veure); Responsables d'activitats (AC20, veure i editar).
- **On:** Activitats → Informes (abans «Informes d'activitats»; `/gestio/activitats/informes/`)
- **Entra i surt:** recomptes de places i inscrits per activitat; CSV i impressió. L'enllaç «Participants» de cada fila, només amb AC8 (C-57; la Junta no el té, des de la #1026).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-21; F-01 (la xifra hi porta).
- **Alimenta:** C-57 (l'enllaç).

<a id="c-57"></a>
### C-57 · Participants d'una activitat

- **Qui:** des de la #1026 (ENC-055, P-1080 = B), qui té AC8: Instructor (només les seves sessions), Resp. material (veure) i Responsables d'activitats (veure i editar). La Junta ja no hi entra: veu l'ocupació i l'horari (C-56, C-58), sense cap nom. La fitxa resumida, des de la #1071 (ENC-077, P-1137 = C), té permís propi (AC32: Resp. cursos, a totes; Instructor, a les seves sessions; i, des de la #1139, l'Administrador), i qui ja veu el llistat de socis (P4) també l'obre; el preu, només amb AC19 (Tresorer i Administrador, veure i editar; Resp. cursos, veure).
- **On:** Activitats → Informes → activitat → «Participants» (`/gestio/activitats/<id>/participants/`; fitxa resumida `/gestio/activitats/<id>/participants/<inscripció>/fitxa/`)
- **Entra i surt:** l'instructor veu els confirmats amb nom, titulacions i llicència sí o no; la resta, també l'estat, la posició a la llista d'espera, el canal i els requisits per revisar. Des de la #976, la columna de la llicència (a la pantalla i al CSV) la decideix LC10 (C-77): Resp. cursos a les seves activitats, Administrador i President hi veuen l'estat; Tresorer i Resp. material no la tenen. Des de la #967, «Registra un pagament a mà» a la fila, si el càrrec és pendent, qui mira té M14 (el tresorer i, des de la #1139, l'administrador) i no és el seu (B-16). Des de la #1001, «Titulacions» a la fila d'un soci, només amb AC29 d'edició i mai a la pròpia (C-49). CSV amb noms (cada descàrrega al registre) i fitxa resumida en un diàleg (nom, tipus de soci, titulacions i requisits; l'enllaç a la fitxa del soci, només per a qui la pot obrir). Des de la #918, «Gestiona» a la fila, només si el compte hi pot fer alguna cosa (C-28, C-29, C-31, des de la #960, C-94 i, des de la #1030, C-97). Si s'anul·la un pagament a mà (B-56, apagada) o, des de la #1115, es desfà la conciliació d'una transferència (B-50), la inscripció no canvia sola i se n'avisa qui té AC5 en aquella activitat (#1255). «Falta el representant» només surt a qui el pot registrar (AC5); «Falta l'autorització», a tothom qui veu la llista (C-97, des de la #1030). Des de la #1211, el nom d'un no soci porta a la seva fitxa (A-93) a qui té P24, o al Responsable de cursos si l'activitat és seva. Cap correu, telèfon ni document.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.participants.exported`; fora d'abast: `activities.out_of_scope`.
- **Estat:** funciona.
- **Depèn de:** B-50 i B-56 (l'avís); C-21; C-24; C-25; C-77; C-49; C-56 (l'enllaç).
- **Alimenta:** B-16 (l'enllaç per pagar a mà); C-25; C-28; C-29; C-31; C-49 (l'enllaç a les titulacions); C-94; C-97; A (Fitxa del soci, enllaç); A-93 (el nom d'un no soci); F-38 (la cerca global).

<a id="c-58"></a>
### C-58 · Horari per imprimir

- **Qui:** com C-56 (AC20).
- **On:** Activitats → Informes → activitat → «Horari» (`/gestio/activitats/<id>/horari/`)
- **Entra i surt:** sessions (curs) o blocs del programa (sortida) amb hora i lloc; cap nom de persona.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-11; C-99 (les sessions d'una sèrie).
- **Alimenta:** —

<a id="c-59"></a>
### C-59 · Xifres d'activitats per al dashboard

- **Qui:** El sistema (el dashboard les demana).
- **On:** —
- **Entra i surt:** recomptes sense persones: activitats del període, ocupació, assistència, inscripcions per setmana o mes, places lliures i activitats amb poca ocupació.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-21; C-35.
- **Alimenta:** F (Dashboard i panells).

<a id="c-60"></a>
### C-60 · Dades del 02 per al RGPD i «Sense responsable»

- **Qui:** El sistema (el nucli crida el 02).
- **On:** —
- **Entra i surt:** a l'exportació d'una persona, les seves titulacions, fotos de carnet (només les dades), inscripcions, assistència, sessions on fa classe, activitats de què és responsable, fotos de què és autora i, des de les #958 i #959, fotos on surt i, des de la #1069, les baixes que ha demanat i la resposta, i la data de l'autorització del representant, també la de C-97 (no les dades del representant); en anonimitzar, esborra el número de titulació i les fotos, neutralitza els motius de text lliure (des de la #1055, també els de les devolucions, els reforços, el resultat, les tramitacions, les titulacions rebutjades, les baixes i les fotos retirades; al registre, i al del càrrec, passen a «A-NNNN») i passa el crèdit de les fotos a l'autor desconegut, retira les fotos amb menors on surt i esborra les dades del representant. També llista les activitats i sessions sense responsable. Des de la #1257 (ENC-146), l'exportació porta els comentaris que ha escrit en activitats de medi ambient: l'activitat, la data i quants fitxers, sense el text; el text només surt a l'exportació amb notes (A-26, apagada), si algú l'ha revisat (P-1335 = C, #1293), també el d'un comentari retirat (P-1372 = B, #1313). Des de les #1325 i #1326, l'exportació porta les activitats guardades i la disponibilitat com a instructor, i l'esborrat les treu.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.certification.anonymised`, `activities.environment_photo.author_anonymised`, `activities.environment_photo.person_removed`.
- **Estat:** funciona.
- **Depèn de:** A-25 (l'esborrat el crida); C-52; C-94; C-97; C-98; C-49 (el motiu d'un rebuig); C-105 (els comentaris); C-110 (les activitats guardades); C-111 (la disponibilitat).
- **Alimenta:** A-23 (la part del 02 de l'exportació); A (Elements sense responsable); A-26 (el text dels comentaris).

## Llicències

<a id="c-61"></a>
### C-61 · La meva llicència: veure-la i demanar-la

- **Qui:** El soci, a la seva àrea (LC1, acció pròpia); un no soci amb compte, només amb l'opció de no socis encesa.
- **On:** El meu perfil → «La meva llicència» (`/socis/llicencia/`)
- **Entra i surt:** surten les seves llicències amb l'estat (vigent, per renovar, caducada, en tràmit…) o, sense cap, el registre mínim del 01; i els tipus que pot demanar amb el preu (de soci, només si és soci actiu; un impagat, el general, des de la #904; o el general). Demanar-la (aquest any o, a partir del dia de l'ajust, l'any vinent) crea la llicència i el càrrec, i porta a pagar. Des de la #1032, marcar «No vull rebre informació d'activitats» també atura el butlletí (E-41). Des de la #1127, una llicència amb un pagament «a revisar» no té «Paga-la»: hi diu que no es torni a pagar. Des de la #1210 (ENC-134), cada llicència té «Puja'ls o mira'ls» (C-100) i, si el tràmit la demana, un avís diu que hi falta la còpia del DNI (C-101).
- **Estats:** llicència nova «sol·licitada»; càrrec pendent.
- **Ajustos i interruptors:** `licences.non_members_enabled` (apagat); `licences.day_enabled` (apagat; amaga els tipus d'un dia); `licences.next_year_opens_on` (1 de desembre); `licences.to_renew_days` (60).
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.requested`.
- **Estat:** funciona.
- **Depèn de:** C-47 (la primera llicència d'un curs); C-71; A (Soci actiu; un impagat no compta, A-70); A (Registre mínim de llicència de la fitxa); E (Excepció de client); B-13 (un pagament «a revisar» treu el botó); C-101 (l'avís que falta la còpia del DNI).
- **Alimenta:** C-66; C-67; B (Pagar un càrrec); C-65; E-41 (el «no»); B-01 (el càrrec); C-100 (l'enllaç); A-96 («Com va»).

<a id="c-62"></a>
### C-62 · «Ja en tinc una»: registrar una llicència que ja es té

- **Qui:** El titular, a la seva àrea (LC3 propi). Per a una altra persona: Secretaria, Resp. cursos, Tresorer, Administrador i President (LC3, veure i editar), des de la #1001 (ENC-045).
- **On:** El meu perfil → «La meva llicència» → «Registra-la» (`/socis/llicencia/`). Per a una altra persona: Persones → Llicències → pestanya «Llistat» → «Registra la llicència que algú ja té» (`/gestio/llicencies/ja-en-te/`); des de la #1137 (ENC-133), també des de la fitxa del soci, amb «Afegeix una llicència» (A-55) i el soci ja posat, si té P4.
- **Entra i surt:** tipus, número de la llicència i data de caducitat; surt una llicència vigent d'origen extern, sense càrrec ni tramitació. Des de la #969 no es pot registrar si ja n'hi ha una del mateix tipus que encara espera la data: s'ha de dir la data d'aquella (C-63). Comença el dia que es registra (P-443). Per a una altra persona, primer es tria amb la cerca (A-39), i només val una que hi ha sortit; la pantalla no diu si ja en té cap. Des de la #1137 el tipus es tria del catàleg actiu, la caducitat no pot haver passat ni, des de la #1228 (P-1285 = B), ser d'aquí a més de 10 anys; i, si s'hi ha entrat des de la fitxa, en desar hi torna i la llicència ja hi surt; qui té LC8 hi troba «Afegeix-ne un de nou» (C-71). Ningú no registra la seva des de l'administració.
- **Estats:** llicència nova «vigent».
- **Ajustos i interruptors:** `licences.day_enabled` (apagat). `licences.expiry_max_years` (10, de 2 a 30; VC-86, AJ06-8, Administrador).
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.declared_existing` (qui ho ha fet, sense el número); esdeveniment `licence.issued` o `licence.renewed`.
- **Estat:** funciona.
- **Depèn de:** C-67 (l'enllaç); C-71; A-39 (la cerca de la persona); A-49 (des de la fitxa); A-92 («Afegeix-ne un de nou»: tipus de llicència).
- **Alimenta:** C-75 (esdeveniments cap al 01); C-77; A-55 i A-58 (la llicència a la fitxa); C-67; C-100 (la caducitat declarada).

<a id="c-63"></a>
### C-63 · Declarar la caducitat d'una llicència pendent de confirmar

- **Qui:** El titular, a la seva àrea.
- **On:** «La meva llicència» → llicència «pendent de confirmar» → «Caduca el» (`/socis/llicencia/`). És la mateixa pantalla on es diu la data d'un registre de la fitxa (A-56, des de la #968)
- **Entra i surt:** la data de caducitat; es desa sense confirmar i no la veu cap altre mòdul fins que la secretaria la confirma. Des de la #1228, com a màxim d'aquí a 10 anys.
- **Estats:** —
- **Ajustos i interruptors:** `licences.expiry_max_years` (10, de 2 a 30; VC-86, AJ06-8, Administrador).
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.expiry_declared`.
- **Estat:** funciona.
- **Depèn de:** C-76 (una data ja declarada a la fitxa passa amb la llicència).
- **Alimenta:** C-70.

<a id="c-64"></a>
### C-64 · Llicència per a no socis (pàgina pública i formulari)

- **Qui:** Qualsevol persona (pública), major d'edat.
- **On:** web → `/llicencies/` (comparació de preus i quota de soci) i `/llicencies/demana/`
- **Entra i surt:** tipus, dia (si és d'un dia), nom, cognoms, correu, telèfon, data de naixement, política de privacitat; es crea la persona (convidat, mai fusionada) i la llicència sol·licitada al preu de no soci. La resposta no diu si el correu ja existia; límit de peticions per IP. La casella «No vull rebre informació d'activitats» també atura el butlletí d'aquella adreça (E-41, des de la #1032) i, des de la #1064, li ho diu per correu. Des de la #1213, també rep la invitació per crear el compte (A-95).
- **Estats:** llicència nova «sol·licitada».
- **Ajustos i interruptors:** `licences.non_members_enabled` (apagat: les dues pàgines responen «no trobat»).
- **Avisos i correus:** `enllac-convidat` (enllaç segur per pagar el càrrec); `butlleti-aturat`, si toca (E-41).
- **Registre d'activitat:** `licences.requested`; consentiment desat.
- **Estat:** apagada (interruptor `licences.non_members_enabled`, espera la decisió de la junta, S-M06-01).
- **Depèn de:** C-71; A (Pagaments de persones sense compte); A (Consentiments); A (Quotes, preu de soci); E (Excepció de client).
- **Alimenta:** C-66; B (Pagar un càrrec com a convidat); C-65; E-41 (el «no»); B-01; A-95 (la invitació al compte).

<a id="c-65"></a>
### C-65 · Llicència d'un dia

- **Qui:** Qui la demana per C-61 o C-64; el sistema (tasca diària de matinada, `licences.lapse_overdue`).
- **On:** com C-61 i C-64, amb el dia triat.
- **Entra i surt:** una per persona i dia; si en acabar el dia no és vigent, passa a «no tramitada a temps» i, si es va pagar, proposta de devolució, descomptant el que ja s'ha tornat (C-73).
- **Estats:** pagada o tramitada → no tramitada a temps.
- **Ajustos i interruptors:** `licences.day_enabled` (apagat; un tipus d'un dia no es pot crear ni activar). Des de la #911 la instal·lació ja porta els dos tipus d'un dia (Aficionat i Tècnic), desactivats: per encendre-la, qui té el permís encén l'ajust i després activa els dos tipus a C-71.
- **Avisos i correus:** `avis-llicencia-no-tramitada` a qui tramita (LC5); `avis-devolucio-llicencia` a qui fa devolucions (LC7).
- **Registre d'activitat:** `licences.lapsed`.
- **Estat:** apagada (interruptor `licences.day_enabled`; P-1201 = A, decisió 123: queda apagada a les dades inicials i l'encén qui té el permís quan el club ho decideixi).
- **Depèn de:** C-61; C-64; C-68.
- **Alimenta:** C-73; C-101 (s'esborra la còpia).

<a id="c-66"></a>
### C-66 · Llicència pagada

- **Qui:** El sistema (subscriptor de `charge.paid`).
- **On:** —
- **Entra i surt:** quan el càrrec d'una llicència sol·licitada es paga, passa a pagada (un sol cop). Des de la #975, si quan arriba l'avís el càrrec ja no és pagat (s'ha anul·lat o s'ha tornat), la llicència no hi passa. Si el tresorer casa la transferència bona d'una llicència ja cancel·lada o no tramitada, no hi passa tampoc: en surt una proposta de devolució (#1115, C-73).
- **Estats:** sol·licitada → pagada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-llicencia-pagada` a qui tramita (LC5).
- **Registre d'activitat:** `licences.paid`.
- **Estat:** funciona.
- **Depèn de:** C-61; C-64; C-47; B (Pagar un càrrec; esdeveniment `charge.paid`).
- **Alimenta:** C-67; C-68; C-73; A-96 («Com va»).

<a id="c-67"></a>
### C-67 · Llistat de llicències

- **Qui:** Secretaria, Resp. cursos, Tresorer, Administrador i President (LC4, veure i editar). Número federatiu, categoria i venciment: amb el camp C6 (els mateixos).
- **On:** Persones → Llicències → pestanya «Llistat» (`/gestio/llicencies/`)
- **Entra i surt:** filtres per tipus, estat, categoria i «caduca d'aquí a» (els trams de l'ajust); surt una fila per llicència amb l'estat que es veu i els recomptes de pagades i pendents de confirmar. Qui té LC11 hi troba «Passa els registres de la fitxa a llicències» (C-76, des de la #927), i qui té LC3, «Registra la llicència que algú ja té» (C-62, des de la #1001). Des de la #967, «Registra un pagament a mà» a la fila d'una llicència amb el càrrec pendent, si qui mira té M14 (el tresorer i, des de la #1139, l'administrador) i no és la seva (B-16). Si s'anul·la un pagament a mà (B-56, apagada) o, des de la #1115, es desfà la conciliació d'una transferència (B-50), la llicència no canvia sola i se n'avisa qui té LC5. Des de la #1145 (ENC-122), el nom porta a la fitxa del soci, amb P4 (des de la #1211, a la d'un no soci, amb P24). Des de la #1210, «Documents» a cada fila, amb LC12 (C-100), i «Falta la còpia del DNI» a qui la podria obrir (C-101). Des de la #1179 (ENC-121), es busca pel titular i, amb C6, pel número; també amb C6, hi ha dates de caducitat i s'ordena per caducitat. D'entrada surten primer les vigents que caduquen abans, i les tancades, al final (P-1303, opció per defecte).
- **Estats:** —
- **Ajustos i interruptors:** `licences.reminder_days` (60, 30 i 7); `licences.to_renew_days` (60).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** B-50 i B-56 (l'avís); C-61; C-62; C-66; C-101 (l'avís que falta la còpia del DNI).
- **Alimenta:** B-16 (l'enllaç per pagar a mà); C-62 (l'enllaç); C-68; C-69; C-70; C-72; C-76; A-93 (l'apartat «Llicències» i el nom); C-100 (l'enllaç); F-38 (la cerca global); F-42 (quant triga cada tràmit).

<a id="c-68"></a>
### C-68 · Marcar una llicència tramitada o vigent

- **Qui:** Secretaria, Administrador i President (LC5, veure i editar).
- **On:** Persones → Llicències → pestanya «Llistat» → fila → «Tramitada» (`/gestio/llicencies/<id>/tramita/`) i «Vigent» (`/gestio/llicencies/<id>/vigent/`)
- **Entra i surt:** tramitar (una anual comença el dia que es tramita); vigent amb el número federatiu obligatori.
- **Estats:** pagada → tramitada; pagada o tramitada → vigent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.filed`, `licences.activated`; esdeveniment `licence.issued` o `licence.renewed`.
- **Estat:** funciona.
- **Depèn de:** C-47; C-48; C-66; C-69; C-67.
- **Alimenta:** C-75; C-77; C-47 (desapareix «Cal llicència»); A (Registre mínim de llicència de la fitxa); C-65; C-101 (en ser vigent, s'esborra la còpia); A-96 («Com va»).

<a id="c-69"></a>
### C-69 · Exportar per a la federació

- **Qui:** Secretaria, Administrador i President (LC5, veure i editar).
- **On:** Persones → Llicències → pestanya «Llistat» → «Exporta» (`/gestio/llicencies/exporta/`)
- **Entra i surt:** un CSV provisional (cognoms, nom, data de naixement només amb C1, tipus, categoria, inici); no es desa.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.exported` (amb l'empremta).
- **Estat:** funciona.
- **Depèn de:** C-67.
- **Alimenta:** C-68 (es tramita fora, a la federació).

<a id="c-70"></a>
### C-70 · Llicències pendents de confirmar

- **Qui:** Secretaria, Administrador i President (LC5, veure i editar). Els registres de la fitxa, només a qui té també P19 i P4 (Secretaria i Administrador).
- **On:** Persones → Llicències → pestanya «Per confirmar» (`/gestio/llicencies/per-confirmar/`; una `/gestio/llicencies/<id>/confirma/`)
- **Entra i surt:** les llicències vigents sense caducitat confirmada; confirmar-ne la data una a una o, les d'any natural sense cap data declarada, en bloc amb el 31/12 d'un any. Des de la #947 hi surt també la data que el soci havia declarat a la fitxa. Des de la #968 és la **llista única** (ENC-028, MAN-41): a sota hi ha els registres de la fitxa que encara no són llicències: els que no tenen data es confirmen en bloc (A-57) i, des de la #969, els que porten la data del soci surten amb «Confirma la llicència», que porta a la fitxa (A-55). Qui té LC11 hi troba també el pas (C-76). Des de la #1145, el nom porta a la fitxa del soci, amb P4. Des de la #1228, la data que es confirma no pot ser d'aquí a més de 10 anys.
- **Estats:** vigent sense confirmar → vigent confirmada.
- **Ajustos i interruptors:** `licences.expiry_max_years` (10, de 2 a 30; VC-86, AJ06-8, Administrador).
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.expiry_confirmed`.
- **Estat:** funciona.
- **Depèn de:** C-63; C-76; C-67; A-55 i A-56 (els registres de la fitxa).
- **Alimenta:** A-57; C-74; C-75; C-77; F-29 (la xifra única «llicències per confirmar», amb els registres de la fitxa inclosos).

<a id="c-71"></a>
### C-71 · Tipus i preus de llicència

- **Qui:** Tresorer, Administrador i President (LC8, veure i editar); Junta (LC8, veure).
- **On:** Configuració → Tipus i preus de llicència (`/gestio/llicencies/preus/`)
- **Entra i surt:** tipus nou (nom, categoria, durada), activar o desactivar; versió de preu nova (preu de la federació = preu de soci, recàrrec de no soci, des de, fins a opcional, nota). Les llicències ja demanades no canvien. Des de la #911 (ENC-008, T-M06-21) una instal·lació nova ja porta els sis tipus inicials (Aficionat i Tècnic; d'un dia, d'any natural i de 365 dies), sense cap preu; els d'un dia, desactivats (C-65). El recàrrec de 20 € s'entra amb la primera versió de preu de cada tipus (P-1042, configurable: opció per defecte B). Des de la #1158 (ENC-163), els preus s'escriuen en euros, com a màxim 999.999,99 €. Des de la #1212 (ENC-134), cada tipus té la casella «Demana còpia del DNI» (ara, cap marcat; si es desmarca, les còpies que hi havia s'esborren) i a sota hi ha els tipus de document que es poden pujar: crear-ne, canviar-ne el nom i desactivar-los (el d'identitat no es toca). D'inici n'hi ha quatre: foto de la llicència, carnet d'una altra agència, justificant de la federació i document d'identitat.
- **Estats:** tipus actiu ↔ desactivat.
- **Ajustos i interruptors:** `licences.day_enabled` (un tipus d'un dia no es crea ni s'activa apagat).
- **Avisos i correus:** avís de canvi de diners al tresorer, la junta i la secretaria.
- **Registre d'activitat:** `licences.type_created`, `licences.type_active_changed`, `licences.price_added`; `licences.type_identity_copy_changed`, `licences.document_type_created`, `licences.document_type_renamed`, `licences.document_type_active_changed`.
- **Estat:** funciona.
- **Depèn de:** F (Avís de canvi d'un valor de diners).
- **Alimenta:** C-61; C-62; C-64; C-48 (cost de la federació); D (Costos previstos); C-76; A-92 (se'n pot crear un des del desplegable d'un formulari); C-100 (els tipus de document); C-101 (la casella «Demana còpia del DNI»).

<a id="c-72"></a>
### C-72 · Cancel·lar una llicència

- **Qui:** Secretaria, Administrador i President (LC6, veure i editar).
- **On:** des de la #912 (ENC-007): Persones → Llicències → Llistat → «Cancel·la la llicència» a la fila d'una sol·licitada, pagada o tramitada (`/gestio/llicencies/<id>/cancella/`), amb el resum i «Sí, cancel·la la llicència».
- **Entra i surt:** motiu (obligatori); una sol·licitada, pagada o tramitada (una de vigent es deixa caducar: la pantalla no ho deixa fer). Càrrec pendent: s'anul·la; pagat: proposta de devolució, també si el pagament acaba d'entrar (#1092); des de la #1102 (ENC-099), descomptant el que ja s'ha tornat (C-73).
- **Estats:** sol·licitada, pagada o tramitada → cancel·lada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-devolucio-llicencia` a qui fa devolucions (LC7), si hi ha proposta, amb el seu import.
- **Registre d'activitat:** `licences.cancelled` (amb l'estat anterior i el motiu); esdeveniment `licence.cancelled`.
- **Estat:** funciona.
- **Depèn de:** C-67; B (Anul·lar un càrrec).
- **Alimenta:** C-73; C-75; C-101 (s'esborra la còpia).

<a id="c-73"></a>
### C-73 · Devolució d'una llicència: proposta i decisió

- **Qui:** El sistema crea la proposta (C-72, C-65); el Tresorer i, des de la #1139, l'Administrador (LC7 i B5, veure i editar) la fan o la descarten amb motiu, mai la d'un càrrec seu (#1151).
- **On:** des de la #895: Cobraments → Devolucions → «Revisa» (`/gestio/pagaments/devolucions/<tipus>/<id>/`), amb «Fes la devolució» o, en un formulari a part amb el seu motiu (#897), «Descarta-la» (B-33); a més, arriba el correu.
- **Entra i surt:** l'import pagat, menys el que ja s'ha tornat (des de la #1102, ENC-099; una devolució pendent no compta com a tornada, com a C-32); motiu; fer-la crida la devolució del 05b (amb un codi TOTP nou cada vegada, des de la #1151; idempotent per la clau; mai més del cobrat). Si aquella devolució es descarta (B-33), la proposta es pot tornar a fer (#1102). Si mentrestant se n'ha tornat una part, només es torna la resta; si ja s'ha tornat tot o el pagament s'ha desfet, la pantalla diu el mateix que a C-32 i només es pot descartar. Des de la #1115 (ENC-103), el càrrec d'una llicència cancel·lada o no tramitada a temps que torna a pendent no el pot pagar ningú, i la proposta torna a sortir si després entra el pagament bo, com a C-32. La d'una llicència no tramitada a temps en diu el motiu (#1119).
- **Estats:** proposada → feta o rebutjada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.refund_decided`; en tornar-se a obrir, `payments.refund_proposed_again`.
- **Estat:** fictícia (la devolució, amb el proveïdor de pagaments de proves; B-33). Des de la #912, les propostes arriben en cancel·lar una llicència pagada (C-72).
- **Depèn de:** C-72; C-65; C-66 (el pagament que entra tard).
- **Alimenta:** B-33 (Devolucions); B-60 (el càrrec que ja no s'ha de pagar).

<a id="c-74"></a>
### C-74 · Avisos de venciment

- **Qui:** El sistema (tasca diària a les 8:00, `licences.send_reminders`, en lots).
- **On:** —
- **Entra i surt:** per a cada tram de l'ajust, les vigents (no d'un dia, amb caducitat confirmada) que caduquen just aquell dia i sense renovació en curs: un avís al titular (enllaç a «La meva llicència» o, sense compte, a la pàgina pública) i un resum per tram a qui tramita. Un sol cop per llicència i tram.
- **Estats:** —
- **Ajustos i interruptors:** `licences.reminder_days` (60, 30 i 7).
- **Avisos i correus:** `avis-venciment-llicencia` al titular; `resum-venciments-llicencies` a qui té LC5.
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-68; C-70; F-18 (text dels correus).
- **Alimenta:** C-61 (renovar).

<a id="c-75"></a>
### C-75 · Caducitat i esdeveniments de llicència

- **Qui:** El sistema (tasca diària de matinada, `licences.expire_due`, i cada canvi de C-62, C-68, C-70 i C-72).
- **On:** —
- **Entra i surt:** l'endemà del venciment, `licence.expired`; en activar, `licence.issued` o `licence.renewed`; en cancel·lar, `licence.cancelled`; amb la persona, el tipus, les dates i la versió. El 01 hi escolta i també llegeix la llista de vigents cada dia.
- **Estats:** vigent → caducada (es veu així).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-62; C-68; C-70; C-72; C-76.
- **Alimenta:** A (Registre mínim de llicència de la fitxa).

<a id="c-76"></a>
### C-76 · Passar els registres mínims del 01 al 06

- **Qui:** Administrador (LC11, veure i editar).
- **On:** des de la #927 (ENC-012): Persones → Llicències → pestanya «Llistat» → «Passa els registres de la fitxa a llicències» (`/gestio/llicencies/pas-de-la-fitxa/`); des de la #968, també des de la pestanya «Per confirmar» (C-70), mentre hi quedin registres.
- **Entra i surt:** la prova, que no escriu res: quants registres són nous, ja passats, sense caducitat o de tipus desconegut (amb el nom dels tipus) → «Sí, passa-les a llicències», amb motiu: un lot de llicències vigents d'origen 01, sense càrrec (les sense caducitat, «per confirmar»). Des de la #947 (ENC-028 a), la caducitat que el soci havia declarat a la fitxa passa amb la llicència, també «per confirmar», i desfer el pas deixa els registres com eren. Des de la #1369, el pas no agafa les còpies que el mateix mòdul de llicències deixa a la fitxa (A-58): abans hauria creat la mateixa llicència dues vegades. Confirmar dues vegades no fa dos lots. «Desfés el pas», amb motiu, només per a l'últim lot i si cap llicència no ha canviat.
- **Estats:** llicència nova «vigent» (confirmada o no).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.import_m01_confirmed`, `licences.import_m01_undone`; esdeveniment `licence.issued`.
- **Estat:** funciona. Els registres de tipus desconegut no passen: cal crear abans el tipus (C-71). Un registre afegit després a la fitxa (A-55) no passa sol: cal tornar a fer el pas.
- **Depèn de:** A-55 (registre mínim de llicència de la fitxa); A-56 (la data que ha declarat el soci); C-67; C-71.
- **Alimenta:** C-24 (la llicència passada ja compta per als requisits); C-63; C-70; C-75.

<a id="c-77"></a>
### C-77 · Llicència vigent d'una persona (consulta per a altres funcions)

- **Qui:** El sistema (els requisits, la llista, les sessions i els informes ho demanen). El que en veu una persona ho decideix LC10 (Instructor, només les seves sessions; Resp. cursos, només les seves activitats; Secretaria, Administrador i President, tot); des de la #976 el fan servir Participants, el seu CSV i Passar llista (C-57, C-35).
- **On:** —
- **Entra i surt:** per a una persona i un dia: vigent, pendent de confirmar, en tràmit o cap; l'instructor només en veu sí o no, i a cap d'aquestes pantalles no surten el número, la categoria ni el venciment. Sense LC10, cap columna.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-62; C-68; C-70.
- **Alimenta:** C-11; C-24; C-35; C-47; C-57; C-103 (la llicència de l'instructor); C-112 (la llicència de l'instructor).

<a id="c-92"></a>
### C-92 · Dades del 06 per al RGPD

- **Qui:** El sistema (el nucli crida el 06; des de la #898, ENC-011).
- **On:** —
- **Entra i surt:** a l'exportació d'una persona (A-23), totes les seves llicències, també les sol·licitades (tipus, estat, origen, dates, número federatiu, preu i data de la sol·licitud), i les seves propostes de devolució (import, estat i dates); res d'una altra persona. Els motius de la cancel·lació i de la decisió de la devolució, que escriu l'administració, van a l'exportació amb notes (A-26). En anonimitzar (A-25), la llicència es conserva amb el mateix estat, lligada a la persona anonimitzada, sense el número federatiu i amb els motius «Esborrat RGPD de la persona.»; el càrrec i el cobrament no es toquen (la 00 en bloqueja la identitat, A-28) i el registre d'activitat de les llicències passa a la referència «A-NNNN»; des de la #1055, també el motiu al registre del càrrec. **Atura l'esborrat** (des de la #1055, ENC-063, P-1041 = A) mentre la persona té una llicència pagada o tramitada que la federació encara no ha emès: cal que s'emeti o es cancel·li abans. Val també per a l'esborrat automàtic d'exsocis (A-30). Des de la #1207 (ENC-134), l'exportació porta la llista dels documents de cada llicència i de la còpia del DNI (quin, quan, si el va pujar el club, i quan i per què es va esborrar), també dels que ja no hi són; en anonimitzar, tots els fitxers s'esborren i el motiu escrit de la retirada passa a un text neutre.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (els esdeveniments de l'esborrat són de la 00).
- **Estat:** funciona.
- **Depèn de:** A-25 (l'esborrat el crida); C-100 (els documents); C-101 (la còpia del DNI).
- **Alimenta:** A-25 i A-30 (l'atura si hi ha una llicència sense emetre); A-23 (la part del 06 de l'exportació); A-26 (els motius de l'administració).

<a id="c-100"></a>
### C-100 · Documents d'una llicència

- **Qui:** El titular, a la seva àrea (acció pròpia); Secretaria i Administrador (LC12, veure i editar). El representant d'un menor no hi té accés: els puja la secretaria. L'esborrat, el sistema (tasca diària de matinada, `licences.purge_documents`).
- **On:** des de la #1210 (ENC-134). Soci: «La meva llicència» → «Puja'ls o mira'ls» (`/socis/llicencia/<llicència>/documents/`). Administració: Persones → Llicències → Llistat → «Documents» a la fila (`/gestio/llicencies/<llicència>/documents/`), i, des de la #1212, la fitxa del soci → «Documents de les llicències» (A-49).
- **Entra i surt:** es tria el tipus de document i un fitxer (JPG, PNG, WebP o PDF; una foto HEIC es rebutja i diu què fer) → queda desat xifrat, amb qui i quan el va pujar. Una foto es desa sense les dades ocultes (lloc, aparell); un PDF, tal com és. Fins a 10 per llicència (P-1284, opció per defecte). «Obre» i «Retira», amb motiu: el titular només retira els que ha pujat ell. Cada fitxer s'esborra sol 12 mesos després que caduqui la llicència (o de la pujada, si no té data o ja era caducada); queda apuntat que hi era, i quan i per què es va esborrar. Des de la #1228, la caducitat que algú escriu té un màxim de 10 anys (MAN-88, resolta). A l'administració, la data en què caduca la llicència demana C6.
- **Estats:** document pujat → retirat o esborrat pel termini.
- **Ajustos i interruptors:** `licences.document_retention_months` (12, d'1 a 72; VC-82; Administrador, AJ06-6).
- **Avisos i correus:** —
- **Registre d'activitat:** `licences.document_uploaded`, `licences.document_removed`, `files.opened` (cada obertura), `files.deleted`.
- **Estat:** funciona.
- **Depèn de:** C-71 (els tipus de document); C-61 (l'enllaç); C-67 (l'enllaç); C-62 (la caducitat declarada).
- **Alimenta:** A-49 (l'apartat «Documents de les llicències»); C-92 (els documents); C-101 (la mateixa pàgina).

<a id="c-101"></a>
### C-101 · Còpia del DNI per a un tràmit de la federació

- **Qui:** El titular, a la seva àrea (acció pròpia); Secretaria i Administrador (LC12, veure i editar, i C2). Qui té LC8 (Tresorer, President i Administrador) diu quins tipus de llicència la demanen (C-71); l'Administrador, si la demanen les homologacions. L'esborrat, el sistema.
- **On:** des de les #1210 i #1212 (ENC-134). D'una llicència: a la pàgina dels seus documents (C-100). D'una homologació: «Les meves titulacions» → «Puja la còpia del DNI» (`/socis/llicencia/homologacions/<id>/dni/`) i, a l'administració, la fitxa de l'homologació (`/gestio/llicencies/homologacions/<id>/dni/`).
- **Entra i surt:** una o dues fotos (el davant i el darrere), mai un PDF, i només mentre el tràmit és obert i la demana → desada xifrada. La pantalla diu que falta, per a què serveix i quan s'esborra. S'obre sempre amb una marca d'aigua («Només per a la tramitació de la llicència» o «…de l'homologació»). S'esborra sola en acabar, cancel·lar o rebutjar el tràmit, o si es deixa de demanar; i, en tot cas, passats els dies de l'ajust. «Falta la còpia del DNI» deixa de sortir quan el tràmit ja és a la federació, i a l'administració només ho veu qui la podria obrir.
- **Estats:** còpia pujada → esborrada (tràmit acabat, termini passat o retirada).
- **Ajustos i interruptors:** la casella «Demana còpia del DNI» de cada tipus de llicència (cap marcat); `activities.filing_identity_copy` (homologacions; apagat; VC-84; Administrador, AJ02-32); `licences.identity_copy_days` (30, d'1 a 90; VC-83; Administrador, AJ06-7).
- **Avisos i correus:** —
- **Registre d'activitat:** els de C-100; `licences.type_identity_copy_changed`.
- **Estat:** apagada (cap tipus de llicència marcat i interruptor `activities.filing_identity_copy`, espera la P-1272).
- **Depèn de:** C-71 (la casella de cada tipus); C-100 (la mateixa pàgina); C-44 (una homologació oberta); C-68 (en ser vigent, s'esborra); C-72 (en cancel·lar-la, s'esborra); C-65 (si no es tramita a temps, s'esborra); C-46 (en resoldre-la, s'esborra).
- **Alimenta:** C-43 (l'avís que falta); C-46 (l'avís que falta); C-61 (l'avís que falta); C-67 (l'avís que falta); A-49 (l'avís que falta); C-92 (la còpia).

## Material

<a id="c-78"></a>
### C-78 · Tipus i inventari de peces

- **Qui:** Resp. cursos, Resp. material, Tresorer, Administrador i President (MT3, veure i editar).
- **On:** des de la #910 (ENC-006 a): Material → Inventari (`/gestio/material/inventari/`; fitxa d'una peça `/gestio/material/inventari/<id>/`).
- **Entra i surt:** alta d'una peça (tipus, codi, talla o litres, data i cost de compra, propera revisió, notes), correcció de les dades, canvi d'estat (disponible, en revisió) i baixa amb motiu; la fitxa ensenya l'historial. Des de la #1110, una peça lliurada surt «En ús» fins que es retorna, també abans del seu primer dia. Els tipus de material es gestionen a C-96. El codi és únic, sense distingir majúscules (des de la #982); si es deixa buit, la plataforma en posa un (`MAT-0001`…). També es pot carregar tot l'inventari des d'un fitxer (C-95). Des de la #1181 (ENC-121), l'inventari es busca pel codi o el tipus, té la data d'alta (columna i filtre) i s'ordena; d'entrada, la peça més nova primer. Des de la #1339, la data de la propera revisió té el calendari del club (A-91).
- **Estats:** peça disponible ↔ en revisió; → de baixa.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.item_created`, `equipment.item_changed`, `equipment.item_status_changed`.
- **Estat:** funciona.
- **Depèn de:** C-83 (una peça lliurada és «En ús»); C-86 (una revisió fallida dona la peça de baixa); C-95 (la càrrega d'un fitxer); C-96 (els tipus); A-92 («Afegeix-ne un de nou»: tipus de material); A-91 (l'avís d'un dia festiu o tancat).
- **Alimenta:** C-79; C-82; C-86; C-89; C-95 (les peces que ja hi són); C-83 (l'estat i la revisió de la peça); F-38 (la cerca global).

<a id="c-95"></a>
### C-95 · Carregar l'inventari des d'un fitxer i desfer la càrrega

- **Qui:** Resp. material i Administrador (MT13, veure i editar).
- **On:** des de les #982 i #983 (ENC-034 a): Material → Inventari → «Carrega l'inventari des d'un fitxer» (`/gestio/material/inventari/carrega/`; la plantilla buida, `…/plantilla/`; confirmar-la, `…/confirma/`). Desfer-la, des de la #989 (ENC-034 b): a la mateixa pantalla, que ensenya les 20 últimes càrregues (`…/carrega/<id>/desfes/`).
- **Entra i surt:** un full de càlcul desat com a CSV, amb el codi, el tipus, la talla o els litres, la data de compra i la propera revisió (1 MB i 2.000 files com a màxim; el fitxer no es desa). Primer surt una previsualització, fila per fila: peça nova, ja hi és, o error amb el motiu, i el total de cada tipus. Fins que no es confirma no s'escriu res; si hi ha errors, cal marcar que aquelles files queden fora. Una peça que ja hi és no canvia; un tipus que no existeix és un error (no se'n crea cap); un codi repetit al fitxer, també; una peça sense codi en rep un d'automàtic. El mateix contingut no es carrega dues vegades. El cost i les notes no es carreguen. **Desfer** demana un motiu i esborra totes les peces d'aquella càrrega, o cap: només es pot si no se n'ha assignat, revisat ni canviat cap. Després, el mateix fitxer es pot tornar a carregar.
- **Estats:** càrrega confirmada → desfeta.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.inventory_load_previewed`, `equipment.inventory_loaded`, `equipment.item_created` (una entrada per peça), `equipment.inventory_load_undone` (amb el motiu).
- **Estat:** funciona.
- **Depèn de:** C-78 (les peces que ja hi són); C-96 (els tipus).
- **Alimenta:** C-78.

<a id="c-96"></a>
### C-96 · Catàleg de material: els tipus (abans «Tipus de material»)

- **Qui:** Resp. material, Tresorer, Administrador i President (MT8, veure i editar); Resp. cursos (MT8, veure). També l'obre qui té l'apartat «Material» dels ajustos; el cost i el preu només surten amb aquest apartat.
- **On:** des de la #1283 (ENC-152): Material → Catàleg de material (`/gestio/material/tipus/`; fitxa `/gestio/material/tipus/<id>/`). De la #990 (ENC-039) fins llavors s'hi entrava des d'Inventari.
- **Entra i surt:** afegir un tipus (nom; mida: talla, litres o cap; i si cal revisió), canviar-lo i desactivar-lo; mai s'esborra. El nom no es pot repetir, sense distingir majúscules ni accents. La mida no es canvia si el tipus ja es fa servir, i «cal revisió» no es pot marcar si hi ha peces sense la data. La taula diu, de cada tipus, la mida, si cal revisió, l'estat i, a qui els pot veure, el cost i el preu per dia (C-89). La fitxa diu quantes inscripcions encara esperen material d'un tipus desactivat.
- **Estats:** tipus actiu ↔ desactivat. Un de desactivat no es demana a les inscripcions noves (C-81; P-1085 = A, decisió 130); a les llistes de material (C-80) continua sortint, amb la marca «(desactivat)».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.type_created`, `equipment.type_changed`.
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** C-07; C-78; C-80; C-81; C-89; C-95; A-92 (se'n pot crear un des del desplegable d'un formulari); F-38 (la cerca global).

<a id="c-79"></a>
### C-79 · Stock de material

- **Qui:** Resp. cursos, Resp. material, Tresorer, Administrador i President (MT4, veure i editar); Instructor i Junta (MT4, veure).
- **On:** cap ruta; només el recompte de peces en ús surt al dashboard.
- **Entra i surt:** per tipus i talla, en una data: disponibles, assignades, en ús (lliurada i no retornada, també abans del primer dia, des de la #1110) i en revisió.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** C-78; C-82; C-83.
- **Alimenta:** F (Dashboard i panells).

<a id="c-80"></a>
### C-80 · Llistes de material (abans «Material típic»)

- **Qui:** Resp. cursos, Resp. material, Tresorer, Administrador i President (MT5, veure i editar); el sistema el copia.
- **On:** des de la #1276 (ENC-152): Material → Llistes de material (`/gestio/material/llistes/`; una llista, `…/llistes/<id>/`; les adreces d'abans hi porten). La d'una activitat concreta: el botó «Llista de material» de la seva fitxa (C-10; `/gestio/material/material-tipic-activitat/<id>/`).
- **Entra i surt:** des de les #1271 a #1273 (ENC-148), una llista amb nom («MINKA»): cada línia diu el tipus de material, si és obligatori i la quantitat. Una llista pot partir d'una altra: en rep totes les línies i tots els canvis, no en pot treure cap, i no es poden encadenar en cercle. No s'esborra: s'arxiva, i qui ja la feia servir la conserva (P-1349 = A, provisional, decisió 139). Cada fitxa del catàleg i cada tipus d'activitat de busseig poden tenir una llista per defecte. «Busseig» (12 materials obligatoris i 2 d'opcionals) es posa sola als tipus de busseig que no en tenen cap: d'inici, «Sortida de busseig», «Sortida de medi ambient», «Sèniors» i «Jornada oberta» (#1279; P-1348 = B, provisional). En crear una activitat se'n copien les línies, i ja no segueix els canvis de la llista; en duplicar-la, es copien les de l'original. A una activitat s'hi poden afegir més llistes: s'ajunten sense repetir cap tipus, obligatori si ho és en alguna i amb la quantitat més gran. En canviar el tipus d'una activitat, un avís diu si el material s'ha canviat o s'ha conservat, i per què, amb l'enllaç (#1279, P-1350 = B). Si dues persones canvien el mateix alhora, avisa i no desa. D'una activitat feta o cancel·lada només es consulta. Canviar el material d'una activitat no toca el que ja és assignat ni cap càrrec; el cost previst es torna a calcular sol (C-15).
- **Estats:** llista activa ↔ arxivada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.typical_template_changed`, `equipment.activity_typical_changed`.
- **Estat:** funciona.
- **Depèn de:** C-01; C-03 (els tipus de busseig); C-09; C-10 (el botó i el canvi de tipus); C-14; C-96 (els tipus de material); A-92 («Afegeix-ne un de nou»: tipus de material).
- **Alimenta:** C-09 (el material de l'activitat nova); C-10 (l'avís en canviar el tipus); C-15; C-81; C-109.

<a id="c-81"></a>
### C-81 · Necessitats de material a la inscripció

- **Qui:** El soci o el no soci amb compte, en inscriure's (MT1, acció pròpia); i, des de la #1240, qui l'inscriu al taulell (C-23).
- **On:** dins del formulari d'inscripció (`/socis/activitats/<id>/inscripcio/`), bloc «Material», i, des de la #1240, al pas «Material» de la inscripció presencial (`/gestio/activitats/<id>/inscripcio-presencial/material/`).
- **Entra i surt:** des de la #1273 (ENC-148), de cada material obligatori de l'activitat (C-80) s'ha de respondre «El porto» o «El necessito», amb la talla o els litres; sense resposta, la inscripció no segueix. Un d'opcional és una casella, per a qui en vol. Sense material, el bloc no surt. Si el material de l'activitat canvia mentre algú omple el formulari, la pantalla avisa i ho torna a preguntar. Si s'afegeix un obligatori quan ja hi ha inscrits, consten «sense resposta» fins que algú ho respon (C-109). Un tipus desactivat (C-96) no es demana a les inscripcions noves (P-1085 = A, decisió 130). Des de la #1295 (ENC-180), si hi ha dos obligatoris o més, el botó «Ho porto tot» els marca tots com a «El porto»; després cada un es pot canviar. No toca els opcionals ni envia res. Sense JavaScript no surt.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-80; C-21; C-96 (els tipus actius).
- **Alimenta:** C-82; C-93; C-91 (una necessitat sense assignar impedeix tancar); C-21; C-23 (el pas «Material»); C-15 (el que cadascú necessita); C-109.

<a id="c-82"></a>
### C-82 · Assignar material a un participant

- **Qui:** Instructor (MT6, només les seves sessions); Resp. cursos, Resp. material, Tresorer, Administrador i President (MT6, veure i editar). Veure la pantalla demana MT7 (els mateixos, amb el mateix abast). Lloguer puntual: MT6b (els mateixos, amb el mateix abast).
- **On:** des de la #1277 (ENC-150): Cursos o Activitats → fitxa d'una activitat de busseig → pestanya «Material» (`/gestio/material/assignacions/<id>/`); també des de Material → Material dels participants (`/gestio/material/assignacions/`, #913), que en té la llista. El participant en veu el resultat a «Les meves activitats» (C-34).
- **Entra i surt:** **La graella** (#1277): una fila per participant confirmat i una columna per tipus; cada casella diu si el porta, si és del club o d'un centre, si falta assignar-lo («1 de 2»), si no ha respost o si no en vol, i marca el que no es pot lliurar. S'hi obre per assignar, lliurar, retornar (C-83) o canviar el que es va demanar (C-109). **En bloc** (#1278): «Els que falten, del centre de l'activitat» i «Assigna peces del club per talla» (si no n'hi ha prou, primer qui es va inscriure abans; P-1356 = A, decisió 140). Diuen abans què faran i a qui, i desen exactament allò, tot o res. **D'una en una**, a una inscripció confirmada: peça del club (disponible i sense revisió vençuda; cost dies × cost d'ús), llogada a un centre (amb una tarifa vigent, que es pot entrar des de la #928, C-07; preu de soci o de no soci) o pròpia (cost 0). Amb els càrrecs encesos, diu abans quin càrrec crearà (#1282, C-85). **Lloguer puntual** (des de la #976, ENC-032 b): si el centre ha cobrat un altre import, s'escriu a «Cost del centre»; el preu per al participant continua sent el de la tarifa, i sense tarifa no es pot assignar [A validar: responsable de material; el pla preveu «sense preu per a l'alumne»]. Des de la #1086 (ENC-086), una peça ja assignada que després queda de baixa, en revisió o amb la revisió vençuda abans de l'últim dia surt marcada amb el motiu, i la llista d'activitats diu quines tenen «Material que no es pot lliurar». Des de la #1096 (ENC-095), si canvien les dates de l'activitat o de la sessió, les peces del club previstes i les ja lliurades passen als dies nous, amb el cost recalculat. Si la peça ja és en una altra activitat, una de prevista surt marcada, no ocupa cap dia i s'ha de tornar a assignar; una de lliurada conserva els dies vells, continua a «no retornat» (C-88) i s'ha de recollir i canviar per una altra. Des de la #1110 (ENC-105), una peça lliurada és «En ús» fins que es retorna i no es pot assignar a cap activitat amb dies anteriors al final dels seus (P-1257 = A); els lloguers previstos o lliurats també passen als dies nous, amb el mateix cost, preu i càrrec, i qui desa veu quants n'ha de revisar amb el centre (P-1254 = A). Des de la #1126 (ENC-116), el material propi també en segueix els dies, previst o marcat com a lliurat. El ja retornat no canvia. A una sessió cancel·lada no s'hi pot assignar res (P-1255 = A), però cap pantalla assigna encara material a una sessió concreta: espera la P-1268 ([MAN-67](../mancances.md#millora)). Des de la #1300 (P-1358 = B), qui porta el material pot marcar «No li cal res més» a un participant a qui falten unitats, i «Torna-ho a comptar» ho desfà. La marca cau sola si canvia el que es va demanar.
- **Estats:** assignació nova «prevista».
- **Ajustos i interruptors:** `equipment.rental_charges_enabled` (vegeu C-85).
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.assignment_created` (d'un lloguer puntual, també el cost escrit i el de la tarifa); `equipment.assignment_days_changed` (els dies i el cost, d'abans i de després, des de la #1096); `equipment.need_changed` (la marca «No li cal res més», #1300).
- **Estat:** funciona (el càrrec del lloguer al participant, C-85, continua apagat). El preu per al participant només surt a qui té C4; el cost i el marge, mai. Una peça ja assignada els mateixos dies la refusa la base de dades i la pantalla en diu el motiu.
- **Depèn de:** C-10 i C-11 (les dates); C-78; C-81; C-07; C-89; C-04; C-86; A-92 («Afegeix-ne un de nou»: tipus i centre); C-104 (les dates noves); C-109 (el que ha canviat).
- **Alimenta:** C-83; C-84; C-85; C-90; C-34; C-91; C-93; C-79; C-88 (els dies que compten); C-102 (què surt i què torna); C-15 (el que cadascú té assignat); C-107 (els costos i els preus); C-109 (la casella).

<a id="c-83"></a>
### C-83 · Lliurar, retornar i quantitats reals

- **Qui:** Instructor (MT6 i MT10, només les seves sessions); Resp. cursos, Resp. material, Tresorer, Administrador i President (MT6 i MT10, veure i editar).
- **On:** des de la #1277 (ENC-150), a la graella de la pestanya «Material» de l'activitat (C-82; `/gestio/material/assignacions/<id>/`): «Lliura», «Retorna» (amb la casella per enviar-la a revisió) i «No fet servir». Des de la #1126 (ENC-116), també «Treu-la» (`…/<id>/treu/<assignació>/`), només per a una de prevista. C-91 la cancel·la sola quan la inscripció deixa de ser viva, i l'activitat o la sessió es cancel·len.
- **Entra i surt:** lliurar (des de la #1086, ENC-086, no es pot si la peça és de baixa, en revisió o té la revisió vençuda abans de l'últim dia: surt sense el botó i el servidor ho refusa; acabada l'activitat, un lliurament ja fet sí que es pot apuntar; des de la #1096, tampoc es pot si aquells dies la peça és en una altra activitat; des de la #1110, tampoc abans d'hora si mentrestant és d'algú altre (P-1261 = A, provisional), però qui la té per a dues activitats o dues classes la recull un sol cop, #1118), retornar (la peça torna disponible o a revisió), no fet servir (no compta al cost; des de la #1301, amb els càrrecs encesos, el d'una peça del club s'anul·la si és pendent i, si és pagat, en surt una sola proposta de devolució, i no es pot desfer: P-1390 = B), treure-la amb un motiu obligatori (anul·la el càrrec de lloguer pendent, i un de pagat deixa una proposta de devolució, C-85): d'un lloguer, la pantalla diu si s'ha d'avisar el centre, perquè ja en té la llista, i què passa amb el càrrec. Des de la #1228 (ENC-179, MAN-86), «Avisa el centre» continua sortint a «Material dels participants» i a la llista de lloguer fins que se n'envia una de nova. El participant no en rep cap avís. Des de la #1278 (ENC-150), en treure-la es pot marcar «Ja no el vol»: les accions en bloc no l'hi tornen a posar, tret que el torni a demanar. Des de la #977, una activitat cancel·lada continua a la llista mentre hi ha material a fora, i qui l'ha cancel·lada el pot retornar.
- **Estats:** prevista → lliurada → retornada; prevista → no feta servir o cancel·lada; lliurada → no feta servir.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.assignment_status_changed`.
- **Estat:** funciona.
- **Depèn de:** C-82; C-78 i C-86 (l'estat i la revisió de la peça); C-84 (la llista que el centre ja té); C-108 (qui no vol el preu nou).
- **Alimenta:** C-78 i C-86 (la peça «En ús»); C-79; C-88; C-90; C-91; C-85 (en cancel·lar l'assignació); A-96 («Com va»).

<a id="c-84"></a>
### C-84 · Llista de lloguer per centre

- **Qui:** Instructor (MT9, només les seves sessions); Resp. cursos, Resp. material, Tresorer, Administrador i President (MT9, veure i editar).
- **On:** des de la #916 (ENC-006 d): fitxa d'una activitat → pestanya «Material» (o Material → Material dels participants) → «Llista de lloguer» (`/gestio/material/assignacions/<id>/lloguer/`); no té entrada pròpia al menú.
- **Entra i surt:** les línies dels lloguers d'una activitat en un centre per tipus i talla, amb número d'inscripció i inicials (cap nom ni preu); «Genera la llista», imprimir-la (la impressió del navegador) o descarregar el CSV per enviar pel canal del club (protegit contra fórmules; el contingut no es desa, només l'empremta, qui i quan); marcar-la enviada. Veure la pàgina no genera res. Des de la #976, si l'activitat es cancel·la i la llista ja s'havia enviat, hi surt «Avisa el centre», i també a Material dels participants; avisar-lo es fa fora de l'app. Des de la #1228 (MAN-86), hi surt també si s'ha tret un lloguer que el centre ja tenia a la llista: s'ha de generar i enviar una llista nova, encara que hagi quedat buida.
- **Estats:** llista generada → enviada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.rental_list_generated`, `equipment.rental_list_sent`.
- **Estat:** funciona. Des de la #928 es poden entrar les tarifes dels centres (C-07) i la llista ja s'omple.
- **Depèn de:** C-82; C-07; C-13 (la cancel·lació).
- **Alimenta:** C-83 (treure un lloguer que el centre ja té a la llista); C-91 (una llista sense enviar impedeix tancar, tret d'una activitat cancel·lada, des de la #1083).

<a id="c-85"></a>
### C-85 · Càrrec del material al participant (llogat i del club)

- **Qui:** El sistema (en assignar material amb preu per al participant).
- **On:** —
- **Entra i surt:** un càrrec «inscripció» a part amb el preu del lloguer i, des de la #1282 (ENC-151), també el d'una peça del club que té preu d'ús (C-89): els dies pel preu de soci o de no soci que val el primer dia (P-1370 = A, decisió 140); sense preu, cap càrrec. Porta el departament i el centre de cost de l'activitat. N'hi ha un per cosa; si s'assignen en bloc, el participant rep un sol avís, i un convidat, des de la #1300, un sol correu amb un enllaç per a cada càrrec (P-1357 = B, decisió 140). D'un curs, el material del club va inclòs en el preu i no es cobra; el llogat, sí (P-1371 = B, #1301): la graella i «Costos i preus» ho diuen. En canviar les dates, el càrrec no canvia i la pantalla ho avisa. Apagat, l'assignació d'una peça del club no guarda cap preu. El càrrec s'anul·la si es cancel·la l'assignació i encara és pendent. Des de la #1117 (ENC-106, P-531 = B, que substitueix l'A de la decisió 110), si ja és pagat en surt una proposta de devolució del que queda per tornar, una per càrrec, que decideix el tresorer (B-33); un de pendent no el pot pagar ningú. Si es cancel·la mentre es paga, en surt la proposta si el pagament entra i, si no, l'anul·la la tasca `equipment.retry_rental_voids` (cada 10 minuts). El material ja lliurat o retornat no deixa cap proposta (P-1262 = A, provisional): si cal, el tresorer torna els diners des del pagament. Una peça del club que no s'ha fet servir no es paga: el càrrec s'anul·la o, si és pagat, en surt una proposta (P-1390 = B, #1301). El càrrec encara pendent d'un material ja lliurat, si la inscripció es cancel·la, impedeix tancar l'activitat fins que el tresorer l'anul·la a «Devolucions», amb un motiu (P-1396 = D, #1301; B-60). Abans d'encendre-ho falta la [MAN-70](../mancances.md#millora).
- **Estats:** càrrec nou pendent; pendent → anul·lat; pagat → proposta de devolució.
- **Ajustos i interruptors:** `equipment.rental_charges_enabled` (apagat: cap càrrec).
- **Avisos i correus:** `avis-carrec-lloguer` («Càrrec del material», amb compte); sense compte, `enllac-convidat` o, si són més d'un càrrec, `avis-carrecs-convidat` (#1300; el text es canvia a F-18); si la persona té menys de 14 anys, al representant (des de la #975).
- **Registre d'activitat:** `equipment.rental_charged`.
- **Estat:** apagada (interruptor `equipment.rental_charges_enabled`, espera la MAN-70, que és l'H10 de la checklist, i la confirmació de la junta i el tresorer; la P-531 = B i la P-1262 = A ja són fetes). També espera resposta la P-1269 (els preus). La P-1357, la P-1371, la P-1390 i les P-1393 a P-1396 tenen resposta provisional des del 30/12/2026 (decisió 140): les han de confirmar la junta i el tresorer.
- **Depèn de:** C-82; C-91 i C-83 (l'assignació que es cancel·la); B (Càrrecs i pagaments); A (Pagaments de persones sense compte); F-18 (text dels correus); C-89 (el preu d'ús del material del club); C-107 (el preu canviat); C-108 (el preu acceptat).
- **Alimenta:** B (Pagar un càrrec); B-33 (la proposta de devolució); B-60 (el càrrec que ja no s'ha de pagar); C-91 (càrrec sense pagar impedeix tancar); B-01 (el càrrec); C-108 (l'interruptor i el càrrec).

<a id="c-86"></a>
### C-86 · Revisions del material

- **Qui:** Resp. cursos, Resp. material, Tresorer, Administrador i President (MT11, veure i editar).
- **On:** des de la #915 (ENC-006 c): Material → Revisions (`/gestio/material/revisions/`; una revisió `/gestio/material/revisions/<id>/`). Les properes surten també, només de lectura, a C-90.
- **Entra i surt:** les peces amb la revisió vençuda o dins els dies de l'ajust i les revisions obertes; programar una revisió (peça, tipus, data, proveïdor, notes), marcar-la enviada, tancar-la amb el resultat i el cost (si falla, la peça es dona de baixa amb el motiu). Des de la #970, «Només les vençudes» (`?estat=vencudes`). Des de la #1181 (ENC-121), una sola barra busca, filtra per data i ordena les dues taules, i «Només les vençudes» és un dels seus filtres. Des de la #1339, la data d'una revisió té el calendari del club (A-91).
- **Estats:** programada → enviada → tancada.
- **Ajustos i interruptors:** `equipment.review_notice_days` (30; quines peces surten «a prop»).
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.review_scheduled`, `equipment.review_sent`, `equipment.review_closed`.
- **Estat:** funciona.
- **Depèn de:** C-78; C-83 (una peça lliurada surt «En ús», també abans del primer dia, des de la #1110); F-01 (la xifra hi porta); A-91 (l'avís d'un dia festiu o tancat).
- **Alimenta:** C-78 (una revisió fallida dona la peça de baixa); C-87; C-90; C-82 (una revisió vençuda impedeix assignar); C-83 (i lliurar, des de la #1086); D (Despeses, el cost de la revisió: no hi ha cap enllaç automàtic).

<a id="c-87"></a>
### C-87 · Avís de revisions que vencen

- **Qui:** El sistema (tasca diària a les 7:00, `equipment.review_notices`).
- **On:** —
- **Entra i surt:** les peces amb la revisió dins el termini de l'ajust o vençudes; un correu a qui té MT11 i, des de la #923, l'avís «Hi ha material per revisar» a la safata de cada compte amb MT11, encara que no tingui correu de notificació (un de sol mentre no el llegeixi).
- **Estats:** —
- **Ajustos i interruptors:** `equipment.review_notice_days` (30).
- **Avisos i correus:** `avis-revisio-material` a qui té MT11.
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-86.
- **Alimenta:** F (Dashboard i panells, revisions que vencen); A-89.

<a id="c-88"></a>
### C-88 · Material no retornat a temps

- **Qui:** com C-82 (MT7): Instructor (només les seves sessions); Resp. cursos, Resp. material, Tresorer, Administrador i President.
- **On:** des de la #970 (ENC-029): Material → Material dels participants → «Material no retornat a temps» (`/gestio/material/assignacions/?estat=no-retornat`).
- **Entra i surt:** les activitats que tenen peces lliurades i no retornades passats els dies de l'ajust des de l'últim dia → s'hi entra i es retornen (C-83). Si canvien les dates, compten els dies nous, tret que la peça hi fos ocupada i conservi els vells (C-82, #1096); també en un lloguer, des de la #1110. El recompte d'activitats ja és fet, però encara no surt a l'Inici (MAN-21). Ningú no rep cap avís: cap tasca ni cap correu.
- **Estats:** —
- **Ajustos i interruptors:** `equipment.unreturned_after_days` (7).
- **Avisos i correus:** — (cap avís no surt sol).
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-83; C-82 (els dies).
- **Alimenta:** —

<a id="c-89"></a>
### C-89 · Cost i preu d'ús del material del club

- **Qui:** veure: Resp. material, Tresorer i Administrador (apartat «Material» dels ajustos, veure); canviar: Tresorer i, des de la #1139, Administrador (AJ03-3, veure i editar).
- **On:** des de la #1283 (ENC-152): Material → Catàleg de material → «Un cost o un preu nou» (`/gestio/material/tipus/`; l'adreça d'abans, `/gestio/material/cost-d-us/`, hi porta).
- **Entra i surt:** tipus de material actiu, cost per dia, vigent des de (no abans d'avui) i motiu; les assignacions ja fetes conserven el seu cost. Des de la #1280 (ENC-151), també el preu per dia que pagaria el participant, de soci i de no soci: tots dos o cap. «Sense preu» vol dir que encara no s'ha decidit i «Gratuït», que no costa res; un preu es pot treure. Cada canvi és una versió nova. Els càrrecs són apagats: aquests preus no es cobren ni surten a cap pantalla del participant (C-85).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** avís de canvi de diners al tresorer i a la junta.
- **Registre d'activitat:** `equipment.usage_rate_changed`, `equipment.usage_price_changed`.
- **Estat:** funciona.
- **Depèn de:** C-78; C-96 (els tipus actius); F (Avís de canvi d'un valor de diners); A-92 («Afegeix-ne un de nou»: tipus de material).
- **Alimenta:** C-15; C-82; C-85 (el preu d'ús); C-107 (els imports predeterminats); F-15 (l'avís de canvi de diners).

<a id="c-90"></a>
### C-90 · Informes de material i cost per activitat

- **Qui:** material més usat: MT4 (com C-79); revisions properes: MT11; activitats amb material i cost: MT12 (Resp. material, Tresorer, Administrador i President, veure i editar; Resp. cursos, només les seves; Junta, veure).
- **On:** Material → Informes (`/gestio/material/informes/`; cost d'una activitat `/gestio/material/informes/activitat/<id>/`)
- **Entra i surt:** període; surten el material més usat (CSV), les revisions properes, les 50 activitats amb material més recents i, per activitat, el cost per número d'inscripció (sense noms), l'ús del club i el marge dels lloguers (CSV).
- **Estats:** —
- **Ajustos i interruptors:** `equipment.review_notice_days`.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-82; C-83; C-86; C-07; C-107 (el cost canviat).
- **Alimenta:** D-10 (el cost de material real).

<a id="c-91"></a>
### C-91 · Material pendent i alliberar peces

- **Qui:** El sistema (en desar una inscripció o una activitat, i quan es demana què falta per tancar).
- **On:** —
- **Entra i surt:** motius sense noms: peces previstes o lliurades sense tancar, necessitats «necessito» sense assignar (des de la #1300 cal que hi siguin totes les unitats, o que algú marqui «No li cal res més», C-82; P-1358 = B, decisió 140; del material que s'assigna per sessió compta la classe que en té més, P-1352, oberta), càrrecs del lloguer i, des de la #1282, del material del club sense pagar (C-85), també, amb un motiu propi des de la #1301, el d'un material ja lliurat d'una inscripció cancel·lada (B-60) i llistes sense enviar (aquestes últimes no compten en una activitat cancel·lada, des de la #1083). Quan una inscripció deixa de ser viva o l'activitat es cancel·la, les assignacions previstes es cancel·len i les peces queden lliures, en el mateix moment de desar la cancel·lació (no per un esdeveniment: P-1082 = B, i el pla ja ho diu així des de la #1026). Les ja lliurades s'han de retornar a mà (C-83), també una que es lliurava mentre es cancel·lava (#1096). Des de la #1110 (ENC-105, P-1255 = A), cancel·lar una sessió també allibera el material que hi era previst, amb el motiu «La sessió s'ha cancel·lat.»; però si el lloguer ja s'havia enviat al centre, cap pantalla no diu «Avisa el centre», com sí que passa amb una activitat cancel·lada (C-84; espera la P-1268, [MAN-67](../mancances.md#millora)). Des de la #1117, un lloguer ja pagat deixa una proposta de devolució (C-85).
- **Estats:** assignació prevista → cancel·lada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `equipment.assignment_released`.
- **Estat:** funciona.
- **Depèn de:** C-11 (la sessió cancel·lada); C-81; C-82; C-83; C-84; C-85; C-13; C-27; C-30; C-31; C-98; C-109 (el que ha canviat); B-60 (el càrrec anul·lat).
- **Alimenta:** C-17; C-85 (el càrrec del lloguer); D (Tancament d'activitat).

<a id="c-93"></a>
### C-93 · Dades del 03 per al RGPD

- **Qui:** El sistema (el nucli crida el 03; des de la #936, ENC-021).
- **On:** —
- **Entra i surt:** a l'exportació d'una persona (A-23), les seves necessitats de material (activitat, tipus, si porta el seu, talla, litres i, des de la #1300, si no li cal res més) i les assignacions (activitat, tipus, origen, estat, preu i, amb els càrrecs encesos, el preu nou per acceptar, i dates de lliurament i retorn); res d'una altra persona. La nota d'una assignació, que escriu l'administració, va a l'exportació amb notes (A-26). En anonimitzar (A-25), les necessitats i les assignacions es queden, lligades a la persona anonimitzada, i els costos de l'activitat no canvien; la nota passa a «Esborrat RGPD de la persona.», el càrrec del lloguer no es toca (la 00 en bloqueja la identitat, A-28) i el registre d'activitat de les assignacions passa a la referència «A-NNNN».
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (els esdeveniments de l'esborrat són de la 00).
- **Estat:** funciona.
- **Depèn de:** A-25 (l'esborrat el crida); C-81; C-82 (les dades); C-108 (el preu per acceptar).
- **Alimenta:** A-23 (la part del 03 de l'exportació); A-26 (les notes de l'administració).

## Notes

- **Serveis sense pantalla que trenquen un camí de punta a punta.**
  - Plaça oferta (C-28), llista d'espera a mà (C-29) i cancel·lar en nom del participant (C-31): tenen pantalla des de la #918 (ENC-005). Les baixes que demana el soci (C-30) tenen pantalla pròpia des de la #1070 (C-98): les respon qui té AC31, també la secretaria (P-1136 = C).
  - Propostes de devolució (C-32 inscripcions, C-73 llicències): des de la #895 el tresorer les decideix a Cobraments → Devolucions, de manera que una proposta oberta ja no deixa l'activitat sense poder-se tancar (C-17). Les de llicències arriben des de la #912, quan es cancel·la una llicència pagada (C-72).
  - Passar els registres del 01 al 06 (C-76): té pantalla des de la #927 (ENC-012). El pas es fa a mà, cada vegada que hi ha registres nous a la fitxa.
  - Material: des de les #910, #913, #915 i #916 (ENC-006) l'inventari (C-78), el material dels participants (C-82, C-83), la llista de lloguer (C-84) i les revisions (C-86) tenen pantalla, i els informes de cost (C-90) ja es poden omplir. Les llistes de material (C-80, abans «material típic») en tenen des de la #930 i la d'una activitat concreta, des de la #986; els tipus de material (C-96), des de la #990, i la càrrega inicial de l'inventari (C-95), des de la #983. Treure una assignació amb motiu en té des de la #1126 (C-83). Queda sense pantalla el stock (C-79).
  - El camp «format del carnet» (físic o digital) de la llicència existeix des de la #911, buit, però cap pantalla no l'omple [A validar: secretaria].
  - Centres de busseig (C-07): des de la #928 (ENC-022) tenen pantalla per editar-los i entrar-hi les tarifes; amb una tarifa vigent, «llogat a un centre» (C-82) es pot assignar i la llista de lloguer (C-84) s'omple. El càrrec del material al participant continua apagat (C-85; la P-531 = B és feta a la #1117; ara espera la MAN-70, la P-1269 i la confirmació de la junta i el tresorer).
- **Connexions que falten o es fan a mà.**
  - El nivell oficial que dona un curs es tria a la fitxa (C-01) des de la #1003 (MAN-57, resolta), però a mà i d'inici no n'hi ha cap: fins que algú no crea els nivells de l'agència de destinació (C-03) i els posa a les fitxes, no s'obre cap tramitació de primera estrella (C-47). La primera llicència inclosa (C-48) continua apagada (P-530).
  - El 02 emet `enrolment.cancelled` i `activity.cancelled`, però cap mòdul no s'hi subscriu (el 03 reacciona en desar la inscripció o l'activitat). Es queda així (P-1082 = B, decisió 130): des de la #1026 el pla també ho diu (RN-M03-21).
  - El senyal `activity_done` (marcar feta) no té cap receptor (queda de la MAN-36).
  - Inscriure presencialment un soci ja existent: des de la #914 (ENC-013, P-1203 = A) C-23 primer busca la persona amb el selector i no la duplica.
  - Avís de material no retornat (C-88): des de la #970 hi ha la llista i el recompte, però cap tasca ni correu que avisi.
  - Cost de les revisions (C-86) i resultats ambientals (C-54): no arriben sols a les despeses ni als ajuts del 09 ([MAN-48](../mancances.md#millora)).
  - Una homologació avisa el titular des de la #951 (C-46), però només a la safata: qui no té compte personal no ho sap ([MAN-53](../mancances.md#millora)).
- **Permisos de la matriu sense cap ús al codi:** cap del 02, el 03 ni el 06. Des de la #1026 (ENC-055), AC8 governa la llista de participants i el CSV (C-57; la fitxa resumida, AC32 des de la #1071), i la Junta ja no hi veu cap nom (P-1080 = B); AC17 (proposar una devolució, que és automàtica) ha sortit de la matriu (P-1081 = B). LC10 i MT6b ja s'hi fan servir des de la #976 (C-77, C-82), i MT13 (`equipment.import.run`), des de la #982 (C-95). El nom de l'MT8 a la matriu només parla de centres i tarifes, però des de la #990 governa també els tipus de material (C-96) i, des de la #1285, el cost i el preu d'un lloguer (C-107). AC23 (canviar a mà el cost de material previst) ha sortit de la matriu a la #1275 (decisió 138). Les agències de titulació es creen i es desactiven a C-03 des de la #1001.
- **Paraules a pantalla:** des de la #1185 (decisió 136), qui no té fitxa de soci és un «no soci», i el seu preu, el «preu no soci»; «usuari» vol dir qualsevol persona amb compte. La #1159, del mateix dia, havia fet el contrari («usuari» i «preu general»). Els noms dels camps i dels permisos no han canviat. Des de les #1232 a #1254 (ENC-142), el que no és un curs es diu «activitat» i porta el nom del seu tipus; «sortida» queda per a les de busseig i de medi ambient. Moltes fitxes d'aquí encara diuen «sortida» per a qualsevol activitat que no és un curs.
- **Interruptors apagats:** `licences.non_members_enabled` (C-64), `activities.filing_identity_copy` (C-101, P-1272), `licences.day_enabled` (C-65, P-1201 = A: apagat a les dades inicials), `activities.card_photos_enabled` (C-45), `activities.filing_fees_enabled` (C-44, P-427), `activities.environment_photos_enabled` (C-52), `equipment.rental_charges_enabled` (C-85 i C-108, MAN-70), `CLUBER_CERTIFICATIONS_IMPORT_ALLOWED` (C-50). L'ajust `licences.first_licence_type` és buit (C-48, P-530).
- **Inscripció de no socis des del web (C-22):** cal compte personal; qui no en té no s'hi pot inscriure fins al compte ràpid (P-692). Un convidat de menys de 14 anys només s'inscriu al taulell, amb el representant (C-94, #959). Els de 14 a 17 anys i els socis de menys de 14 s'inscriuen com sempre, i el club registra l'autorització del representant abans que puguin assistir (C-97, #1030).
- **Còpia del DNI i documents (ENC-134):** la còpia del DNI està a punt però ningú no la demana: cap tipus de llicència la té marcada i l'ajust de les homologacions és apagat, fins que se sàpiga si la federació l'exigeix (P-1272). Pujar els altres documents sí que funciona, i des de la #1228 la caducitat que allarga el termini té un màxim de 10 anys (P-1285 = B, resposta provisional).
- **Textos dels correus:** des de les #954 i #955 (ENC-018), els d'activitats, el de venciment d'una llicència i els del material (el càrrec, des de la #1286 un preu que puja i, des de la #1300, el de diversos càrrecs a un convidat) es canvien a Ajustos (F-18). Continuen al codi `sollicitud-baixa-activitat`, `avis-llicencia-pagada`, `avis-devolucio-llicencia`, `avis-llicencia-no-tramitada`, `resum-venciments-llicencies` i `avis-revisio-material`, que van a les persones que gestionen.
