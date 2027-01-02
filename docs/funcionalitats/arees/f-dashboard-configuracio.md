# F. Dashboard i configuració comuna

Part del [catàleg de funcionalitats](../cataleg.md). Llegit del codi de `master` 61874b39 (02/01/2027). Mòduls: 08 Dashboard i les parts comunes de configuració de la 00 (ajustos, matriu de rols i permisos, textos legals, textos editables, inici i menús, pantalles en construcció, dades de demostració). Apps: `dashboard`, `previews`; de `core`: `business_settings.py`, `permission_matrix.py`, `permission_catalog.py` (com a font), `consents.py` (publicar textos legals), `legal_texts/`, `texts.py`, `under_construction.py`, `version.py`, ordres `seed_demo_data`, `publica_textos_junta` i `send_test_email`; `accounts/navigation.py`, `members/navigation.py` i la plantilla d'inici d'administració.

Rols amb el dashboard (DB1, `dashboard.view`, configuració inicial): Secretaria, Responsable de cursos i sortides, Responsable de material, Tresorer, Departament d'Història, Administrador, President i, des de la #886, la Junta (P-1122 A, en lectura: sense DB2). **No el tenen** l'Instructor ni el Responsable de comunicació. Veure'l no dona accés a cap dada personal: només recomptes, percentatges i imports. Des de la #1142 (ENC-128, decisió 134) les xifres són exactes, també les petites: un recompte d'una sola persona la pot identificar a ulls de qui ja la coneix.

## Dashboard

<a id="f-01"></a>
### F-01 · Consultar el dashboard (panells i període)

- **Qui:** Secretaria, Responsable de cursos i sortides, Responsable de material, Tresorer, Departament d'Història, Administrador, President i Junta (DB1, «Sí»; només es mira, no s'hi edita res; la Junta des de la #886, P-1122 A). Sense DB1, «no trobat».
- **On:** entrada solta «Dashboard» sota «Inici» (`/gestio/dashboard/`; cada panell a `/gestio/dashboard/<panell>/`, el general només a `/gestio/dashboard/`).
- **Entra i surt:** entra el panell (General, Econòmic, Activitat, Socis, Comunicació) i el període (aquest mes, aquest trimestre, aquest any, darrers 12 mesos; sempre mesos sencers que contenen avui). Surt una targeta per indicador amb la xifra o un gràfic de barres amb taula alternativa, la definició, el text d'ajuda, l'hora del càlcul i, si el compte té el permís del mòdul, l'enllaç. Des de les #1196 i #1199 (ENC-129), l'enllaç diu què s'hi trobarà («Veure els 3 impagats») i obre el llistat ja filtrat, amb el mateix nombre: socis actius, altes, impagats, llicències per renovar, material per revisar, missatges, places lliures, poca ocupació, ajuts que tanquen, cada departament i despeses sense factura; la resta porta a la pantalla sense filtrar. Si el compte hi trobaria un altre nombre, o no té el permís, la xifra surt sense enllaç. Si la xifra és d'un altre dia, hi diu «Xifra del…». A l'adreça només hi van estats, dates i departaments. Un indicador que falla surt «No s'ha pogut calcular» i la resta es calcula igual. Les xifres són exactes des de la #1142.
- **Estats:** — (només lectura; cap escriptura a la base de dades).
- **Ajustos i interruptors:** `dashboard.default_period` (període per defecte; «any»). Variable d'entorn `DASHBOARD_CACHE_SECONDS` (300 s: les xifres d'un panell i període es comparteixen entre comptes durant 5 minuts).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-02 a F-06; F-10; F-13.
- **Alimenta:** enllaços al detall: A (Llistat de socis, P4), A (Quotes i impagats, P10), C (Llicències, LC4), C-08 (AC7; places lliures i poca ocupació, amb un enllaç als cursos i un altre a les activitats des de la #1241), C-56 (Informes, AC20), C-86 (MT11; material per revisar), C (Informes de material, MT4), D-23 (MG8; cada departament), D-42 (Calendari d'ajuts, AJ3), D (Despeses sense factura, MG2), B (Comptes i saldos, T1), B (Campanya de mandats, A4), E (Missatges de contacte, WP5).

<a id="f-02"></a>
### F-02 · Panell General

- **Qui:** els rols de F-01 (DB1).
- **On:** Dashboard → pestanya «General» (`/gestio/dashboard/`).
- **Entra i surt:** 9 blocs: «Quant triga cada tràmit» (F-42, des de la #1319) i 8 indicadors: socis actius, altes del període, socis impagats, places lliures a les properes activitats, activitats obertes amb poca ocupació, llicències per renovar, material per revisar, ajuts que tanquen aviat. Des de la #1196, «llicències per renovar» ja no compta les que encara no han començat, com el llistat, i «material per revisar» porta a les revisions (abans, a l'informe). Des de la #1199, les places i la poca ocupació porten al llistat d'activitats i demanen AC7 (abans, a l'informe, amb AC20): qui no té AC7 hi veu la xifra sense enllaç.
- **Estats:** llegeix l'estat del soci (actiu, impagat) el darrer dia del període.
- **Ajustos i interruptors:** `dashboard.low_occupancy_pct` (50 %); llegeix també els dies «per renovar» de les llicències (`licences.to_renew_days`, 60), els dies d'avís de revisió del material (`equipment.review_notice_days`, 30) i el tram d'avís més llarg dels ajuts (`grants.deadline_reminder_days`, 30).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A (Estadístiques de socis, `members.stats`); C (Estadístiques d'activitats i ocupació baixa); C (Llicències que caduquen); C (Revisions del material); D (Calendari d'ajuts); F-10; F-42.
- **Alimenta:** F-01.

<a id="f-03"></a>
### F-03 · Panell Econòmic

- **Qui:** els rols de F-01 (DB1; el permís diu «amb les xifres econòmiques»: també la Secretaria, el Responsable de material, el Departament d'Història i la Junta les veuen).
- **On:** Dashboard → «Econòmic» (`/gestio/dashboard/economic/`).
- **Entra i surt:** 7 indicadors, en euros amb dos decimals (un import negatiu diu «(en negatiu)»): marge de les activitats tancades del període (el congelat: els ajustos posteriors només surten a l'informe, D-23, i l'ajuda ho diu des de la #1095), ingressos per departament (ajuts cobrats i altres ingressos sense activitat), despeses per departament (pagades sense activitat, menys les que s'hi han anul·lat o repartit més tard a una activitat, des de la #1095), ajuts concedits per departament, nombre i import de despeses sense factura, saldos de cada compte el darrer dia (un compte inactiu a zero no surt). Els imports, com tota la resta, són exactes. Des de la #1199, cada departament porta al seu informe (D-23), amb les dates del període.
- **Estats:** només activitats amb el tancament econòmic fet (marge congelat); sol·licituds d'ajut resoltes sense les denegades.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** D (Informe per departament, `margins.department_report`); D (Ajuts concedits per departament); D (Despeses sense factura); B (Saldos de tresoreria, `treasury.balance`).
- **Alimenta:** F-01.

<a id="f-04"></a>
### F-04 · Panell Activitat

- **Qui:** els rols de F-01 (DB1).
- **On:** Dashboard → «Activitat» (`/gestio/dashboard/activity/`).
- **Entra i surt:** ocupació de cursos i sortides (%), assistència (%), inscripcions per setmana (o per mes si el període té més setmanes que l'ajust) i material en ús (només per al període en curs; des de la #1110, una peça lliurada hi compta fins que es retorna, també abans del seu primer dia).
- **Estats:** inscripcions confirmades; sessions fetes.
- **Ajustos i interruptors:** `dashboard.weekly_max_weeks` (14, d'1 a 54).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C (Estadístiques d'activitats, `activities.stats`); C (Estoc del material); F-10.
- **Alimenta:** F-01.

<a id="f-05"></a>
### F-05 · Panell Socis

- **Qui:** els rols de F-01 (DB1).
- **On:** Dashboard → «Socis» (`/gestio/dashboard/members/`).
- **Entra i surt:** altes i baixes per mes, socis actius per tipus, retenció (1 − baixes / actius el primer dia), socis impagats, llicències per renovar i mandats signats (només mentre hi ha una campanya de mandats oberta; si no, el bloc no surt). «Llicències per renovar» segueix el mateix càlcul que al panell General (#1196).
- **Estats:** soci actiu, impagat i baixa.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A (Estadístiques de socis); C (Llicències que caduquen); B (Campanya de mandats: oberta ara i mandats signats).
- **Alimenta:** F-01.

<a id="f-06"></a>
### F-06 · Panell Comunicació

- **Qui:** els rols de F-01 (DB1). El Responsable de comunicació no té DB1 i no el veu.
- **On:** Dashboard → «Comunicació» (`/gestio/dashboard/communication/`).
- **Entra i surt:** subscriptors confirmats del butlletí i missatges de contacte nous (sense resposta ni tancats). L'indicador «Assistents a conferències» és al catàleg però no surt mai: el mòdul 11 no existeix.
- **Estats:** subscripció confirmada; missatge de contacte «nou».
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** E (Recomptes de la web, `website.counts`).
- **Alimenta:** F-01.

<a id="f-07"></a>
### F-07 · Amagar els grups petits (privacitat del dashboard) (retirada a la #1142)

- **Qui:** El sistema, cada vegada que es calcula un panell.
- **On:** dins de F-02 a F-06 (només als indicadors de persones; mai als imports ni a places, material o dates).
- **Entra i surt:** des de la #1142 (ENC-128) ja no s'amaga ni s'arrodoneix res: qui té DB1 veu les xifres exactes. Abans, en un desglossament de persones, una cel·la amb menys de N persones surt «menys de N»; si les cel·les petites sumen entre 1 i N−1, també s'amaga la visible més petita («amagat»). Si hi ha cap cel·la amagada, el total surt arrodonit al pas més proper amb «≈» (per exemple «≈ 45»); un total per sota del pas o del mínim surt «menys de 5», mai «≈ 0». Una xifra sola de persones per sota de N surt «menys de N». Un gràfic no dibuixa barra per a una xifra amagada. Si totes les setmanes queden amagades, una sola frase: «Massa poques inscripcions per mostrar-les».
- **Estats:** —
- **Ajustos i interruptors:** — (`dashboard.min_group_size` i `dashboard.total_rounding_step` ja no existeixen).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** retirada a la #1142.
- **Depèn de:** —
- **Alimenta:** —

<a id="f-08"></a>
### F-08 · Ordenar i amagar blocs del dashboard (preferència del compte)

- **Qui:** cada compte amb DB1, només per a ell mateix.
- **On:** no hi ha cap pantalla ni gest per fer-ho (no trobat al codi cap vista que cridi el servei de desar).
- **Entra i surt:** l'ordre dels blocs i els blocs amagats es desen per compte; el dashboard els aplica si existeixen (primer els de l'ordre desat, després la resta, sense els amagats).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (és una preferència, no passa pel registre).
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** F-01.
- **Alimenta:** F-01.

<a id="f-09"></a>
### F-09 · Escriure el text d'ajuda d'un indicador

- **Qui:** Administrador («Sí» a l'apartat «Ajustos del dashboard», AJ08, i AJ08-1). El Responsable de cursos i sortides el veu (AJ08 «Cons.») però no l'edita.
- **On:** Configuració → Ajustos → Ajustos del dashboard → «Text d'ajuda d'un indicador: <nom>» (`/gestio/ajustos/dashboard/dashboard.help_text.<codi>/`).
- **Entra i surt:** un text de fins a 300 caràcters per a cadascun dels 26 indicadors (buit d'inici); surt sota la definició del bloc i no la substitueix (la definició és al codi).
- **Estats:** —
- **Ajustos i interruptors:** família `dashboard.help_text.<codi>`.
- **Avisos i correus:** —
- **Registre d'activitat:** `settings.changed`.
- **Estat:** funciona.
- **Depèn de:** F-13.
- **Alimenta:** F-01.

<a id="f-10"></a>
### F-10 · Ajustar el dashboard (llindars i període)

- **Qui:** Administrador («Sí» a AJ08: tots els valors). Responsable de cursos i sortides: veu l'apartat i edita només el llindar d'ocupació baixa (AJ08-3).
- **On:** Configuració → Ajustos → Ajustos del dashboard (`/gestio/ajustos/dashboard/`).
- **Entra i surt:** quatre valors (els dos de privacitat, retirats a la #1142): ocupació baixa (`dashboard.low_occupancy_pct`, 50, de 0 a 100), període per defecte (`dashboard.default_period`, any) i setmanes màximes abans de passar a mesos (`dashboard.weekly_max_weeks`, 14, d'1 a 54) i, des de la #1315, quants casos calen per dir quant triga un tràmit (`dashboard.duration_min_cases`, 5, de 3 a 50; VC-93, AJ08-7, Administrador).
- **Estats:** —
- **Ajustos i interruptors:** els quatre de dalt (cap no és de diners ni té data d'entrada en vigor).
- **Avisos i correus:** —
- **Registre d'activitat:** `settings.changed`.
- **Estat:** funciona.
- **Depèn de:** F-13.
- **Alimenta:** F-01, F-02, F-04; F-42 (quants casos calen).

<a id="f-42"></a>
### F-42 · Quant triga cada tràmit

- **Qui:** els rols de F-01 (DB1).
- **On:** Dashboard → pestanya «General», el bloc «Quant triga cada tràmit» (`/gestio/dashboard/`). Des de les #1318, #1319 i #1343 (ENC-173).
- **Entra i surt:** per a l'alta, la llicència, l'homologació, el cobrament i la baixa d'una activitat: quants dies triga normalment (la mediana), quant triguen els més lents (el 10 %), en quina etapa s'encallen, i quants n'hi ha d'acabats i d'oberts. Cada etapa s'obre amb un gràfic i una taula. Si n'hi ha massa pocs per dir-ho, surt «Encara n'hi ha pocs». Cap nom. Els oberts porten a la seva llista, amb el permís de cada una (A-44, A-47, C-67, C-46, B-62 o C-98).
- **Estats:** només lectura.
- **Ajustos i interruptors:** `dashboard.duration_min_cases` (F-10).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-44; C-67; C-46; B-01; C-98 (les dates de cada tràmit); F-10.
- **Alimenta:** F-02 (el bloc); B-62 (l'enllaç als cobraments oberts).

## Ajustos

Hi ha **19 apartats** i **247 valors** (comptant els dos de la quota anual, un per tipus de soci amb preu, i els 26 textos d'ajuda del dashboard). «Veure» = `settings.section.<apartat>` amb «Cons.»; «edita tot» = la mateixa amb «Sí»; «edita un valor» = `settings.edit.<clau>` amb l'apartat a «Cons.». Des de la #1139 (ENC-130), l'Administrador té d'inici tots els apartats amb «Sí» i, per tant, n'edita tots els valors. Configuració inicial:

| Apartat (codi) | Ref. | Valors | Veuen | Editen (configuració inicial) |
|---|---|---|---|---|
| Base comuna (`core`) | AJ00 | 6 | Administrador | Administrador (anys de les dades bloquejades; des de la #1066, dies sense repetir l'avís d'una tasca interna que falla, AJ00-2; i, des de la #1147, dies que es guarda un avís llegit, AJ00-3; des de la #1298, cerques per minut, AJ00-4, i resultats per grup, AJ00-5; i, des de la #1307, sinònims de la cerca, AJ00-6) |
| Calendari del club (`calendar`) | AJ00-C | — (una llista de dies, A-91) | Secretaria, Administrador | Secretaria i Administrador («Sí»); des de la #1189 |
| Socis (`members`) | AJ01 | 27 | Secretaria, Tresorer, Administrador | Tresorer: quota anual, tipus de soci, recordatoris de quota, suplement del canvi, avís de renovació, terminis, exempt a ple dret, preu i departament del carnet físic. Administrador: tot; només ell, la invitació al compte de qui no és soci (AJ01-22, #1213) i el màxim de dreceres de l'inici (AJ01-23, #1305). Secretaria: text del carnet, avís de factures, termini del carnet físic i, des de la #1362, adreça postal del club (AJ01-24) |
| Textos dels correus i de l'ajuda: socis (`texts-members`) | AJ00-T1 | 20 | Secretaria, Administrador | Secretaria i Administrador, tot («Sí») |
| Textos dels correus: activitats (`texts-activities`) | AJ00-T2 | 28 | Administrador | Administrador, tot («Sí»); des de la #954 |
| Textos dels correus: llicències (`texts-licences`) | AJ00-T3 | 5 | Administrador | Administrador; des de la #955 |
| Textos dels correus: material (`texts-equipment`) | AJ00-T4 | 3 | Administrador | Administrador; des de la #955 (el tercer, `avis-carrecs-convidat`, des de la #1300) |
| Textos dels correus: web pública (`texts-website`) | AJ00-T5 | 4 | Administrador | Administrador; des de la #956 |
| Textos dels correus: pagaments (`texts-payments`) | AJ00-T6 | 21 | Administrador | Administrador, tot («Sí»); des de les #1035 i #1036 |
| Textos dels correus: despeses, marges, ajuts i facturació (`texts-expenses`) | AJ00-T7 | 14 | Administrador | Administrador, tot («Sí»); des de la #1039 (el catorzè, `avis-sense-inscrits`, des de la #1362) |
| Pagaments (`payments`) | AJ5b | 21 | Tresorer, Administrador | Tresorer: avís previ, recordatori de transferència, targeta no confirmada (2), notificacions sense intent, intents de domiciliació, recordatoris de la campanya, finestra de la targeta guardada, dies de l'avís previ de la targeta guardada (AJ5b-18, #1073), codis de retorn (2), països de l'IBAN, identificador de creditor, interruptor per corregir un pagament a mà (AJ5b-17, #953), trams dels pendents per antiguitat (AJ5b-19, #1315). Administrador: tot (els mètodes del proveïdor, amb doble factor) |
| Llicències (`licences`) | AJ06 | 9 | Secretaria, Tresorer, Administrador | Administrador: tot; només ell, quant de temps es guarden els documents i la còpia del DNI (AJ06-6 i AJ06-7, #1207) i el màxim d'anys d'una caducitat escrita (AJ06-8, #1228). Secretaria: dies d'avís, dies «per renovar», obertura de l'any vinent, tipus de la primera llicència. Tresorer: tipus de la primera llicència |
| Material (`equipment`) | AJ03 | 4 | Responsable de material, Tresorer, Administrador | Resp. de material: dies d'avís de revisió, dies de no retornat i, des de la #1281, fins quan es pot canviar el material demanat. Tresorer: cost i preu d'ús, càrrecs del material. Administrador: tot |
| Facturació (`billing`) | AJ09 | 1 | Administrador | Administrador (tipus de càrrec que es facturen) |
| Marges i períodes (`margin`) | AJ09-M | 2 | Tresorer, Administrador | Tresorer: llindar de marge baix, durada dels períodes. Administrador: tot |
| Ajuts (`grants`) | AJ09-A | 2 | Tresorer, Administrador | Tresorer i Administrador (dies d'avís de tancament i de requeriments) |
| Activitats (`activities`) | AJ02 | 26 | Resp. de cursos i sortides, Secretaria, Tresorer, Administrador, President | Tresorer: hores per pagar, preus i interruptor de les tramitacions, categoria de la primera llicència, departament de l'homologació. Resp. de cursos: hores de la plaça oferta, modes dels requisits (2), agència i, des de la #1315, el descans i el màxim de sessions d'un instructor i quant es guarda la disponibilitat (AJ02-34 a AJ02-36). Agència també Tresorer i President. Administrador: tot; només ell, previsió marítima, fotos de carnets, fotos de medi ambient, política de cancel·lació, dies per cancel·lar, titulacions declarades (AJ02-29, #1063), servei de mapes (AJ02-30, #1075), dies d'espera d'una homologació a la federació (AJ02-31, #1148) i demanar la còpia del DNI per a una homologació (AJ02-32, #1207). Secretaria: mesos de la foto, dies del recordatori |
| Web pública (`website`) | AJ07 | 24 | Administrador, President, Resp. de comunicació | Tots tres: activitats i notícies a la portada, contacte del club, alternatives de la baixa del butlletí. Administrador: tot; només ell, els altres 20 |
| Dashboard (`dashboard`) | AJ08 | 30 | Resp. de cursos i sortides; Administrador | Administrador, tot («Sí»). Resp. de cursos: ocupació baixa |

La Junta no veu cap apartat; rep els avisos de canvis de diners (F-15). Els valors de diners (amb data d'entrada en vigor obligatòria, nota i avís) són: quota anual de cada tipus, import i recàrrec dels terminis, preu del carnet físic, preus de l'homologació i de la tramitació, tipus de càrrec facturats i identificador de creditor SEPA.

<a id="f-11"></a>
### F-11 · Índex d'ajustos

- **Qui:** qualsevol rol amb algun apartat (vegeu la taula); també obre amb M12 (textos legals) o AC21 (llocs) sols. Sense cap, «no trobat».
- **On:** Configuració → Ajustos (`/gestio/ajustos/`).
- **Entra i surt:** surt la llista dels apartats que el compte veu (des de la #1189, també «Calendari del club», que té pantalla pròpia: A-91) i els enllaços a les altres entrades del grup «Configuració» que té (textos legals, tipus de soci, tipus i preus de llicència, importació de Cluber, llocs).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-30; F-26 (els apartats que cadascú veu).
- **Alimenta:** F-12; F-20; A (Tipus de soci); C (Tipus i preus de llicència); C (Llocs); A (Importació de Cluber, prova); A-91 (Calendari del club); F-38 (els ajustos també es troben per la cerca).

<a id="f-12"></a>
### F-12 · Consultar un apartat d'ajustos

- **Qui:** qui té l'apartat amb «Cons.» o «Sí» (taula de dalt). Sense, «no trobat» (també per a un apartat que no existeix).
- **On:** Configuració → Ajustos → <apartat> (`/gestio/ajustos/<apartat>/`).
- **Entra i surt:** surt una fila per valor: nom, valor vigent, valor inicial, rang o opcions, canvi programat (valor i data) si n'hi ha, i si el compte el pot editar. Els textos editables mostren «Text per defecte» o «Editat».
- **Estats:** —
- **Ajustos i interruptors:** tots els de l'apartat.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-11.
- **Alimenta:** F-13.

<a id="f-13"></a>
### F-13 · Canviar un valor (fitxa d'un ajust)

- **Qui:** qui té l'apartat amb «Sí», o el `settings.edit.<clau>` del valor amb l'apartat a «Cons.» (taula). El formulari només surt a qui pot; el servidor ho torna a comprovar.
- **On:** Configuració → Ajustos → <apartat> → <valor> (`/gestio/ajustos/<apartat>/<clau>/`).
- **Entra i surt:** entra el valor nou (enter, import en euros, sí/no, opció, text, adreça https, dia i mes, llista d'enters o, des de la #1234, una o més opcions d'una llista), la nota (obligatòria en els de diners i en els que demanen doble factor) i, si el valor en té, «En vigor des de». Es comprova el tipus, el rang, que la data no sigui anterior a avui i les regles pròpies d'alguns valors (països de l'IBAN, identificador de creditor). Surt una versió nova (l'anterior no es toca) i l'historial de canvis amb qui, quan, valor anterior, nou i nota. Tornar al valor inicial és un canvi més. Des de la #1307, un text de més d'una línia es veu línia per línia.
- **Estats:** —
- **Ajustos i interruptors:** qualsevol dels 247 (els últims: `core.club_postal_address` i `texts-expenses.avis-sense-inscrits`, de la #1362; els cinc de la #1315, `dashboard.duration_min_cases`, `treasury.aging_buckets`, `activities.instructor_rest_hours`, `activities.instructor_max_sessions_week` i `activities.availability_keep_days`; els tres de la cerca global, de la #1298 i la #1307, `accounts.max_shortcuts`, de la #1305, i `texts-equipment.avis-carrecs-convidat`, de la #1300).
- **Avisos i correus:** F-15 si el valor és de diners; `avis-canvi-metodes-pagament` si és un mètode del proveïdor (F-16).
- **Registre d'activitat:** `settings.changed` (valor anterior, nou, nota, data d'entrada en vigor).
- **Estat:** funciona.
- **Depèn de:** F-12; F-26 (qui hi té permís).
- **Alimenta:** totes les àrees: cada mòdul llegeix el valor vigent a la data (A, B, C, D, E i F-01); F-14; F-15; F-30 i F-31 (entrades que depenen d'un interruptor); F-18; C-105 (els formats que s'admeten); C-109 (fins quan es pot canviar el material); F-38 (els límits i els sinònims de la cerca); F-39 (el màxim de dreceres); B-62 (els trams); C-111 i C-112 (la disponibilitat i el quadrant); F-43 (l'adreça postal del club).

<a id="f-14"></a>
### F-14 · Programar un canvi amb data d'entrada en vigor

- **Qui:** els mateixos que F-13, en els valors amb data d'entrada en vigor (tots els de diners i alguns altres).
- **On:** la fitxa del valor (F-13), camp «En vigor des de».
- **Entra i surt:** la data (avui o més endavant; mai abans). El valor vigent a cada data és el de la versió amb la data més gran que no la passa; l'apartat mostra el canvi programat fins que arriba. Un valor sense data no admet el camp.
- **Estats:** —
- **Ajustos i interruptors:** els de diners (quota anual, terminis, carnet físic, preus de tramitacions, facturació, creditor SEPA).
- **Avisos i correus:** F-15.
- **Registre d'activitat:** `settings.changed` amb la data.
- **Estat:** funciona.
- **Depèn de:** F-13.
- **Alimenta:** A (Quotes: import de la quota a la data); C (Preus de tramitacions); D (Facturació); B (Mandats: identificador de creditor).

<a id="f-15"></a>
### F-15 · Avís de canvi d'un valor de diners al tresorer i a la junta

- **Qui:** El sistema, en desar un valor de diners (F-13), una fila d'un catàleg o tarifa amb diners d'un altre mòdul o, des de la #1087 (ENC-087), una activitat amb un preu diferent de l'estàndard.
- **On:** correu per la cua i, des de la #951, la safata «Avisos» de l'administració (A-89).
- **Entra i surt:** un correu a cada compte d'administrador actiu amb el rol Tresorer o Junta i adreça de notificació (una adreça, un correu) amb què ha canviat (des de la #988, sempre amb el nom de l'ajust i no amb la clau interna), el valor anterior, el nou, qui, la nota i la data d'entrada en vigor. És un avís, no demana aprovació; si el correu falla, el canvi es manté. Des de la #951 (ENC-026), el mateix canvi (què, valor anterior, nou i des de quan) surt també a la safata de cada compte d'administrador actiu amb aquests rols, encara que no tingui adreça de notificació; qui ho ha fet i la nota només són al correu. L'enllaç només hi és si el compte pot veure l'ajust. Qui és de la junta i no té compte d'administrador no se n'assabenta: per això cada persona de la junta ha de tenir un compte d'administració, encara que només miri (P-1071 = B, decisió 130; H6 de la checklist). D'una activitat, diu el preu de soci i el general, l'estàndard i el motiu, també en un esborrany; no surt si el preu és l'estàndard, si no n'hi ha cap o si en editar-la no canvia.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** plantilla `avis-canvi-diners` al Tresorer i a la Junta (qui forma la llista de la junta, S-AJ-02 [A validar]).
- **Registre d'activitat:** — (el canvi ja és a F-13).
- **Estat:** funciona.
- **Depèn de:** F-13; C (Preus del catàleg de cursos i sortides); C-09, C-10 i C-14 (el preu d'una activitat); C-07 (tarifes de lloguer dels centres, des de la #928); C (Preu base dels centres de busseig); C-89 (cost i, des de la #1280, preu d'ús del material); C (Preus de llicència).
- **Alimenta:** A-89 (l'avís a la safata).

<a id="f-16"></a>
### F-16 · Encendre o apagar els mètodes del proveïdor de pagaments (amb doble factor)

- **Qui:** Administrador (AJ5b-11, amb l'apartat Pagaments a «Sí» des de la #1139).
- **On:** Configuració → Ajustos → Ajustos de pagaments → «Mètodes actius del proveïdor: …» (`/gestio/ajustos/payments/payments.provider.<mètode>_enabled/`).
- **Entra i surt:** sí/no per a targeta, Bizum i targeta guardada, nota obligatòria i un codi TOTP nou. Una pantalla de pagament ofereix el que el proveïdor declara i, a més, el club té encès. És l'únic grup d'ajustos que demana el doble factor.
- **Estats:** —
- **Ajustos i interruptors:** `payments.provider.card_enabled`, `payments.provider.bizum_enabled`, `payments.provider.saved_card_enabled` (tots tres encesos d'inici).
- **Avisos i correus:** plantilla `avis-canvi-metodes-pagament` al Tresorer i a la Junta.
- **Registre d'activitat:** `settings.changed`.
- **Estat:** funciona (el proveïdor que hi ha és el fals de proves).
- **Depèn de:** F-13; A (Doble factor del compte d'administrador).
- **Alimenta:** B (Pagar amb targeta, Bizum o targeta guardada); B (Targeta guardada de la quota).

<a id="f-17"></a>
### F-17 · Intent d'editar un ajust sense permís

- **Qui:** El sistema, quan algú que només veu l'apartat envia un canvi.
- **On:** la fitxa del valor (F-13).
- **Entra i surt:** respon «no trobat» i no desa res; la petició queda apuntada.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `settings.change_denied`.
- **Estat:** funciona.
- **Depèn de:** F-13.
- **Alimenta:** A (Registre d'activitat).

## Textos editables

<a id="f-18"></a>
### F-18 · Editar el text d'un correu (amb vista prèvia)

- **Qui:** Administrador (AJ00-T1 a T7, «Sí»); Secretaria, només els de socis (AJ00-T1, «Sí»).
- **On:** Configuració → Ajustos → Textos dels correus: socis, activitats, llicències, material, web pública, pagaments o «despeses, marges, ajuts i facturació» → <correu> (`/gestio/ajustos/texts-<àrea>/<clau>/`; ENC-018: de la segona a la cinquena, des de les #954, #955 i #956; pagaments, des de les #1035 i #1036, i l'última, des de la #1039).
- **Entra i surt:** el text pla (primera línia l'assumpte, la resta el cos), amb les variables `{nom}` de la llista del correu; les obligatòries no es poden treure i qualsevol altra `{…}` es rebutja. «Vista prèvia» el mostra amb dades inventades sense desar. Desar-lo buit torna al text per defecte (al codi). 73 textos. **Socis** (12): baixa efectiva, recordatori de quota (abans i després del venciment), avís de renovació (3 variants), rebut de la sol·licitud d'alta, alta rebutjada, benvinguda a qui crea un compte i no és soci, invitació a crear el compte per a qui no és soci (des de la #1213; no se'n pot treure l'enllaç), seguiment per fer-se soci (només a subscrits, amb l'enllaç de baixa obligatori) i el paràgraf de protecció de dades del primer correu quan les dades les ha donat una altra persona. **Activitats** (17, dels 11 correus als participants): confirmació, termini per pagar, plaça oferta, canvi de programa (3; el de dates, lloc, punt de trobada o programa d'una activitat, des de la #1082), missatge, reforç confirmat (2), resultat (2), certificat, recordatori, cancel·lació (2) i, des de la #1070, resposta a una baixa demanada (2); al del termini per pagar no se'n poden treure l'import, el termini ni l'enllaç. **Llicències** (1): el venciment. **Material** (2): el càrrec del material i, des de la #1286, un preu del material que puja (apagats tots dos, C-85 i C-108). **Web** (4): la resposta a un contacte, el butlletí, l'enllaç de baixa i, des de la #1064, l'avís que el butlletí s'ha aturat. **Pagaments** (23): avís previ d'una remesa i, des de la #1073, d'un cobrament amb la targeta guardada, devolució feta (#1068), mandat signat, revocat i caducat, els tres de la campanya de mandats, pagament confirmat, recordatori d'una transferència, alternativa de pagament (4 casos), «Ja pots tornar a pagar» (2 casos, des de la #1128) i els avisos a la tresoreria (6). Totes les dades que porten (import, referència, enllaç, dates, compte emmascarat) són obligatòries. **Despeses, marges, ajuts i facturació** (14): despesa sense factura, document il·legible, marge baix, des de la #1362 una activitat tancada sense inscrits, reobertura d'un període, salt de la sèrie de factures i els avisos dels ajuts (8); tot obligatori, tret del nom de l'organisme. L'assumpte surt sempre en text pla. Es queden al codi (P-383 = B, decisió 130) els de compte i seguretat, els que porten un enllaç d'un sol ús (tret de la invitació a qui no és soci) o de convidat i els avisos interns de socis, activitats, llicències, material i web.
- **Estats:** —
- **Ajustos i interruptors:** les claus `texts-members.*`, `texts-activities.*`, `texts-licences.*`, `texts-equipment.*`, `texts-website.*`, `texts-payments.*` i `texts-expenses.*`. Els de benvinguda i seguiment només s'envien amb `website.join_emails_enabled` (apagat).
- **Avisos i correus:** canvia el text de les plantilles `baixa-efectiva`, `recordatori-quota`, `avis-renovacio`, `rebut-sollicitud-alta`, `alta-rebutjada`, `benvinguda-compte`, `seguiment-fer-se-soci`, `invitacio-no-soci`, `confirmacio-inscripcio`, `termini-pagament`, `oferta-placa`, `canvi-programa`, `canvi-programa-activitat`, `canvi-programa-cancellada`, `missatge-activitat`, `reforc-confirmat`, `resultat-curs`, `certificat-emes`, `recordatori-activitat`, `cancellacio-activitat`, `cancellacio-inscripcio`, `avis-venciment-llicencia`, `avis-carrec-lloguer`, `avis-preu-material`, `resposta-contacte`, `butlleti`, `enllac-baixa-butlleti`, `butlleti-aturat`, `resposta-baixa-activitat`, `avis-previ-remesa`, `avis-previ-targeta`, `devolucio-feta`, `mandat-signat`, `mandat-revocat`, `mandat-caducat`, `campanya-mandats-invitacio`, `campanya-mandats-recordatori`, `campanya-mandats-darrer-recordatori`, `pagament-confirmat`, `recordatori-transferencia`, `alternativa-pagament`, `torna-a-pagar`, `avis-pagament-revisar`, `quota-targeta-revisar`, `avis-mandat-revocat-remesa`, `avis-liquidacio-rebutjada`, `avis-despesa-sense-factura`, `avis-document-illegible`, `avis-marge-baix`, `avis-sense-inscrits`, `avis-reobertura-periode`, `avis-salt-serie-factures`, `avis-ajut-tancament`, `avis-ajut-resposta`, `avis-ajut-justificacio`, `avis-ajut-requeriment`, `avis-ajut-paquet`.
- **Registre d'activitat:** `settings.changed`.
- **Estat:** funciona; des de la #937 un enllaç llarg dins el text ja no fa sortir la pàgina d'un mòbil petit (els textos de benvinguda i seguiment són provisionals, P-771; el de la invitació, també).
- **Depèn de:** F-13.
- **Alimenta:** A (Baixa; Recordatoris de quota; Avís de renovació; Sol·licitud d'alta; Rebutjar una alta; Avís de dades d'una altra persona); E (Correus de benvinguda i seguiment per fer-se soci; E-30, E-35, E-40 i E-41); C-10, C-11, C-13, C-16, C-21, C-26, C-27, C-28, C-29, C-30, C-31, C-39, C-40, C-41, C-42, C-74, C-85, C-98 i C-108; B-06 a B-10, B-13, B-14, B-16, B-19, B-20, B-22 a B-27, B-29, B-30, B-32, B-33, B-34, B-47, B-48 i B-57; D-01, D-04, D-12, D-19, D-32, D-36, D-43, D-44 i D-45 (el text dels seus correus); C-99 (text del correu); A-95 (text del correu); C-103 (text del correu); C-104 (text del correu).

<a id="f-19"></a>
### F-19 · Editar el text d'ajuda d'una pantalla i els de «Com va»

- **Qui:** Secretaria i Administrador (AJ00-T1, «Sí»); els de «Com va» d'activitats i de llicències, l'Administrador (AJ00-T2 i AJ00-T3).
- **On:** el mateix apartat de F-18 (`/gestio/ajustos/texts-members/texts-members.ajuda-…/`).
- **Entra i surt:** la resposta d'un plafó «Ajuda» (text pla d'un bloc; la pregunta és al codi), amb vista prèvia. 3 ajudes: «Com canvio el nom o el document?» i «Qui porta el tipus i la data d'alta de la llicència?» (El meu perfil) i «Què queda registrat?» (Edita les dades del soci). Des de les #1231, #1233 i #1247 (ENC-172), també les frases de les 20 etapes de «Com va» (A-96); la vista prèvia les ensenya com a etapa.
- **Estats:** —
- **Ajustos i interruptors:** `texts-members.ajuda-perfil-nom`, `texts-members.ajuda-perfil-llicencia`, `texts-members.ajuda-edicio-soci`. `texts-members.recorregut-alta-…` (5), `texts-licences.recorregut-…` (4) i `texts-activities.recorregut-…` (11).
- **Avisos i correus:** —
- **Registre d'activitat:** `settings.changed`.
- **Estat:** funciona.
- **Depèn de:** F-13.
- **Alimenta:** A (El meu perfil); A (Editar les dades d'un soci); A-96 (les frases de cada etapa).

## Textos legals

<a id="f-20"></a>
### F-20 · Consultar els textos legals i les seves versions

- **Qui:** Administrador (M12, «Sí»); un rol amb M12 a «Cons.» veuria i revisaria sense publicar (cap rol el té d'inici).
- **On:** Configuració → Textos legals (`/gestio/textos-legals/`) → <text> (`/gestio/textos-legals/<tipus>/`).
- **Entra i surt:** 8 tipus: política de privacitat, condicions de soci, autorització del pare, la mare o el tutor, butlletí, ús d'imatges, text del mandat SEPA, invitació de la campanya de mandats, declaració «Soc major d'edat». Surt la versió vigent i totes les anteriors (número, llengua, qui, quan, nota).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-21; F-22; F-11 (l'enllaç).
- **Alimenta:** F-21.

<a id="f-21"></a>
### F-21 · Publicar una versió nova d'un text legal

- **Qui:** Administrador (M12, «Sí»).
- **On:** Textos legals → <text> (`/gestio/textos-legals/<tipus>/`).
- **Entra i surt:** el text nou (text pla) i una nota. Dos passos: «Revisa» el mostra com el veurà la persona amb una empremta; «Publica» només desa si el text i la nota són els revisats. Surt una versió nova numerada, en català, vigent des d'ara; les anteriors i els consentiments donats no canvien i no cal tornar a acceptar. Els textos importats de Cluber no es publiquen.
- **Estats:** versió anterior → històrica; nova → vigent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** cap correu. Des de la #951 (ENC-026), un avís a la safata del compte personal actiu de qui té donat el consentiment d'aquell text (privacitat, condicions de soci, butlletí o imatges), que porta al perfil a llegir-lo; no cal acceptar res. Qui no té compte no el rep, i es queda així (P-1070 = A, decisió 130).
- **Registre d'activitat:** `legal_texts.published`.
- **Estat:** funciona.
- **Depèn de:** F-20; A-31 (qui té donat el consentiment, per a l'avís).
- **Alimenta:** A (Fer-se soci i alta presencial: consentiments lligats a la versió); A (Consentiments del perfil); E (Butlletí: consentiment); B (Signar el mandat SEPA: text del mandat); B (Campanya de mandats: invitació); C (Inscripció de convidat: declaració de major d'edat); F-23; A-89 (l'avís a la safata).

<a id="f-22"></a>
### F-22 · Publicar la versió de la junta dels textos legals

- **Qui:** qui desplega, amb un compte d'administrador que tingui M12 «Sí» (ordre `publica_textos_junta <usuari>`). També la fa `seed_demo_data`.
- **On:** ordre de terminal (no té pantalla).
- **Entra i surt:** publica com a versió nova cada text de `legal_texts/` (privacitat, condicions de soci, autorització del tutor, butlletí, imatges; decisió 115) que encara no és el vigent, amb la nota de la junta. Repetir-la no publica res.
- **Estats:** com F-21.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `legal_texts.published`.
- **Estat:** funciona.
- **Depèn de:** F-21.
- **Alimenta:** F-20; F-23; F-35.

<a id="f-23"></a>
### F-23 · Llegir la política de privacitat vigent

- **Qui:** Qualsevol persona (pública).
- **On:** `/politica-de-privacitat/` (enllaç del paràgraf de protecció de dades del primer correu, F-18).
- **Entra i surt:** surt el text vigent en la llengua de la persona o en català; sense cap versió publicada, «no trobat».
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-21; F-22.
- **Alimenta:** A (Avís de dades d'una altra persona al primer correu).

## Rols i permisos

<a id="f-24"></a>
### F-24 · Consultar la matriu de rols i permisos

- **Qui:** només Administrador (M3b, protegit). Tots els altres, també el President, «no trobat».
- **On:** Accés i RGPD → Rols i permisos (`/gestio/permisos/?modul=<mòdul>&rol=<rol>`).
- **Entra i surt:** filtre per mòdul (00, 01, 02, 03, 04, 05, 06, 07, 08, 09 marge, 09 ajuts, Ajustos) i rol. Surt una fila per permís (referència, descripció) i una cel·la per rol de gestió amb l'abast: «—», «Sí», «Cons.», «Cons. (dades mínimes)», «Les seves activitats», «Les seves sessions», «Les que en sigui responsable», «Les seves pàgines». Els permisos protegits surten sense control. Des de la #1026, la fila AC17 («Proposar devolucions») ja no hi és: no feia res (P-1081 = B). Des de les #1070 i #1071 n'hi ha dues de noves: AC31 (respondre les baixes d'activitat; C-98) i AC32 (fitxa resumida d'un participant; C-57).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-27.
- **Alimenta:** F-25.

<a id="f-25"></a>
### F-25 · Preparar un canvi de permisos: resum, comptes afectats i tornar a la configuració inicial

- **Qui:** Administrador (M3b).
- **On:** la matriu (F-24), botons «Mostra el resum» i «Torna a la configuració inicial».
- **Entra i surt:** les cel·les canviades. Sense desar res, surt la matriu amb els canvis marcats, el resum (rol, permís, abans, després, si toca diners o dades personals) i els noms d'usuari dels comptes afectats. «Torna a la configuració inicial» proposa la columna inicial del catàleg només per a les cel·les que es veuen.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-24; F-27.
- **Alimenta:** F-26.

<a id="f-26"></a>
### F-26 · Desar la matriu de permisos (amb doble factor)

- **Qui:** Administrador (M3b).
- **On:** la matriu (F-24), «Desa».
- **Entra i surt:** la nota (obligatòria), la casella «He revisat el resum i els comptes afectats» i un codi TOTP nou. Abans del codi es comprova que ningú no hagi canviat la matriu des que s'ha obert, que hi hagi canvis i les regles de F-27. Surt una versió nova de la matriu (número, qui, nota, diferències, comptes afectats). Si un canvi dona més accés a diners o a dades personals, es tanquen les sessions dels comptes amb aquells rols (tret de qui desa), que han de tornar a entrar amb el doble factor.
- **Estats:** versió de la matriu N → N+1.
- **Ajustos i interruptors:** —
- **Avisos i correus:** plantilla `avis-canvi-permisos` als administradors, als comptes afectats i al President (noms d'usuari, rols i permisos; cap dada personal).
- **Registre d'activitat:** `roles.permission_changed` (una entrada per cel·la, amb abans, després i nota).
- **Estat:** funciona.
- **Depèn de:** F-25; F-27; A (Doble factor del compte d'administrador).
- **Alimenta:** tots els menús i pantalles de totes les àrees (cada vista llegeix els permisos efectius); F-30; F-11; A (Sessions dels comptes d'administrador); F-13; F-37 (els rols que hi poden fer canvis); F-38, F-39, F-40 i F-41 (què hi surt); F-34 (qui hi entra).

<a id="f-27"></a>
### F-27 · Regles protegides de la matriu

- **Qui:** El sistema (regles al codi; no s'editen).
- **On:** dins de F-25 i F-26, i a les migracions que canvien la matriu.
- **Entra i surt:** rebutja tot el canvi si toca una cel·la protegida, un abast que el permís no admet o un permís sense els que demana («requires»: per exemple, editar un valor demana veure el seu apartat). Protegits: crear comptes d'administrador i assignar rols (M3), editar permisos (M3b) i restablir credencials (M4), només l'Administrador (el President no gestiona usuaris, rols ni permisos); i dades bloquejades (M13), data de naixement (C1), remeses (B3), reobrir un període (MG12), obrir documents de justificació (C5, AJ12) i camps de l'alumne per a l'instructor (C3). Les cel·les inicials són al catàleg de permisos (`permission_catalog.py`). Que mai no quedi cap administrador operatiu es controla en assignar rols i desactivar comptes (àrea A). Des de la #1139 (ENC-130, RN-RP-23), l'Administrador té d'inici tots els permisos que es poden editar; no té els protegits d'un altre rol (remeses, B3; documents de justificació, C5 i AJ12) ni els propis de l'instructor a les seves sessions (AC10a, AC10b i AC12); A9 continua sense ningú.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** F-24; F-25; F-26; A (Rols d'un compte d'administrador).

## Inici i navegació

<a id="f-28"></a>
### F-28 · Inici de l'administració

- **Qui:** qualsevol compte d'administrador amb sessió d'administració vàlida (sense permís propi).
- **On:** `/gestio/` (entrada «Inici»).
- **Entra i surt:** des de les #1304 a #1306 (ENC-154), surten, en aquest ordre: l'avís si hi ha menys de dos comptes d'emergència a punt, el logotip, el camp gran de la cerca global (F-38), «Les teves dreceres» (F-39), la cua de feina «Per fer ara» del perfil (F-29) i la targeta «Avisos», amb els tres més nous sense llegir (A-89). «Accions habituals» (secretaria: Llistat de socis i Alta presencial; tresorer: Quotes i impagats, Pagaments i Despesa nova; cada botó només amb el permís de la pantalla) només surt mentre el compte no té cap drecera pròpia (P-1381, oberta). Ja no hi ha les targetes del menú, per a cap rol: el menú és a la barra lateral (F-30). Tampoc no hi ha «Has entrat com a <usuari>». Sense cap entrada: «Aquest compte encara no té accés a cap secció». Des de la #1306, un missatge que una pantalla no havia ensenyat surt una vegada a dalt de la següent, a tota l'administració.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-29; F-30; A-89; A (Comptes d'emergència); F-38 (el camp de cerca); F-39 (les dreceres).
- **Alimenta:** totes les pantalles d'administració (enllaços).

<a id="f-29"></a>
### F-29 · Cua de feina «Per fer ara» (abans safata «Per revisar»)

- **Qui:** des de la #881 i la #884, segons el perfil del rol (no és un permís propi): Secretaria, Tresorer, Administrador i President. Cada xifra surt només si el compte pot obrir la llista de destí (el mateix criteri que el menú): altes i sol·licituds (P3a), llicències per confirmar (LC5; des de la #968, una sola xifra que ja compta els registres de la fitxa per a qui té P19 i P4), missatges de contacte (WP5), sol·licituds RGPD (M11; #944), candidats a impagat (P10; #943), homologacions pendents (AC26; #890), pagaments (B6), retornats (B4), baixes d'activitat demanades (AC31; #1070), socis impagats (P4), línies bancàries sense conciliar (T1), remeses per enviar (B3; les tres, #892) i despeses sense factura (MG2). Un compte amb dos rols veu la unió. La resta de rols encara no té cua (tampoc el Responsable de comunicació: #884; ho farà l'[ENC-029](../encarrecs.md#enc-029)). Des de la #970 els recomptes que faltaven ja són fets, cadascun amb la seva llista: activitats per tancar (AC7), reforços per resoldre (AC7 i AC11), sessions passades sense llista (AC9), revisions vençudes (MT11), activitats amb material no retornat (MT7), devolucions per decidir (B5; des de la #1115, també els càrrecs que ja no s'han de pagar) i pàgines enviades a revisió (WP1a i WP1b). **Encara no surten a l'Inici**: els hi ha de posar DISSENY.
- **On:** Inici de l'administració (`/gestio/`), targeta «Per fer ara».
- **Entra i surt:** una xifra per cosa a atendre, que porta a la llista on s'atén; només xifres (cap nom ni import); una xifra a 0 no surt; totes a 0, «Res pendent ara.». **Secretaria:** altes pendents, sol·licituds de canvi o baixa, baixes d'activitat demanades (des de la #1070), llicències per confirmar (les de la llista única, C-70; fins a la #968 eren dues xifres), missatges de contacte nous i homologacions pendents (des de la #890). **Tresorer**, en aquest ordre: pagaments a revisar (intents «a revisar» i càrrecs en revisió), notificacions sense intent, retornats per decidir, candidats a impagat (des de la #943; porta a «Quotes i impagats» filtrat), socis impagats (porta al llistat de socis filtrat per «Impagat», que és només de consulta; on s'actua és «Quotes i impagats»), línies bancàries sense conciliar, despeses sense factura i remeses per enviar (les tres noves, des de la #892), i baixes d'activitat demanades (#1070). «Transferències sense rebut» en va sortir a la #1077: el rebut surt sol (B-06). **Administrador:** sol·licituds RGPD pendents i missatges de contacte nous dels motius dels seus rols (des de la #944), els dos primers del tresorer i baixes d'activitat demanades (#1070). La cua encara no és sencera; des de la #1306, a l'Inici ja no hi ha les targetes del menú. **President:** altes pendents, sol·licituds de canvi o baixa i baixes d'activitat demanades (#1070). El Responsable de cursos i sortides, que també les pot respondre, no té cua: fins que en tingui, li arriben pel correu i pel menú (P-1244 = A).
- **Estats:** llegeix sol·licitud pendent, llicència sense caducitat confirmada, missatge «nou», homologació demanada o tramitada, intent «a revisar», retornat pendent de decisió, candidat a impagat, soci impagat, sol·licitud RGPD pendent, línia de l'extracte pendent o proposada, remesa en esborrany o avisada i despesa sense factura.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** C-98; A-25; A-44; A-61; A-57; A-47; C-70; C-46; E-30; B-15; D-02; A-69 (candidats a impagat).
- **Alimenta:** F-28 (la targeta de l'Inici); a més, enllaça a les llistes de «Depèn de».

<a id="f-30"></a>
### F-30 · Menú d'administració

- **Qui:** El sistema, per a cada compte d'administrador amb sessió d'administració.
- **On:** barra lateral de totes les pantalles de `/gestio/` (amb el compte actiu, l'estat del TOTP, «Aparença», des de la #1306 «Fes-ne una drecera» (F-39), i «Surt»).
- **Entra i surt:** «Inici», «Avisos» (A-89, amb el nombre d'avisos sense llegir; al mòbil, un punt al botó «Menú»; #922), el Dashboard solt i 10 grups plegables (Persones, Cursos, Activitats, Material, Cobraments, Tresoreria, Despeses i ajuts, Web pública, Accés i RGPD, Configuració); una entrada només surt si el compte té el permís que declara la ruta, i un grup sense entrades no surt. Des de les #878 a #880 i la #965, nou entrades porten pestanyes: Altes i sol·licituds (Altes · Canvis i baixes · Alta presencial) i Llicències (Llistat · Per confirmar; «Registres de la fitxa» ja no surt a qui té LC5, des de la #968), a Persones; Remeses i retornats (Remeses · Retornats) i Mandats i campanya (Mètodes i mandats · Campanya de mandats), a Cobraments; Despeses (Llistat · Nova · Sense factura), a Despeses i ajuts (P-1126 = A i P-1127 = B; #965); Pàgines i destacades (Pàgines · Activitats destacades), Ajuda de la web (Preguntes freqüents · Tutorials) i Contacte (Missatges · Motius), a Web pública. Entrades noves: «Proveïdors i categories», a Despeses i ajuts (#889); «Devolucions», a Cobraments, després de «Pagaments», només amb B5 (#895); «Despeses», la primera de Despeses i ajuts, amb MG2 o MG1 «tot» (#908); i «Inventari» (MT3), «Material dels participants» (MT7) i «Revisions» (MT11), a Material, abans d'«Informes» (#910, #913 i #915). Del 21 i 22/12/2026, a Despeses i ajuts, després de «Despeses»: «Altres ingressos» (MG4, #920), «Factura manual» (MG9, #934, només amb la facturació encesa), «Hores de voluntariat» (MG13, #932) i «Informe per departament» (MG8, #929). El pas de la fitxa a llicències (C-76, #927), «Reenvia un enllaç de pagament» (B-57, #978, des de «Pagaments»), els subscriptors del butlletí (E-47, #974), repartir una despesa (D-16, #925) i les rectificatives (D-47, #934) s'obren des de la seva pantalla, sense entrada pròpia; també la càrrega de l'inventari (C-95), des d'«Inventari», i la llista de material d'una activitat (C-80), des de la seva fitxa. La llista de lloguer (#916) s'obre des de «Material dels participants»; «Cancel·la la llicència» (#912) i «Gestiona» un participant (#918), des de les seves llistes, sense entrada pròpia. Des de la #1070, «Sol·licituds de baixa» (AC31), a Activitats (C-98). Des de la #980, «Registre d'activitat» (Accés i RGPD) surt també al Tresorer (AJ11), que hi veu només els ajuts. L'entrada porta a la primera pestanya que el compte pot obrir; la tira només dibuixa les pestanyes del compte i, amb una sola, no surt. No és un control: cada vista torna a comprovar el permís. Es calcula un cop per petició. Des de la #1185 (decisió 136), «Persones sense fitxa de soci» es diu «No socis» (A-86; la #1159 li havia dit «Usuaris»). Des de les #1174 i #1177, «Altes» i «Sol·licituds de baixa» tenen «Per respondre» i «Historial» (A-44, C-98). Des de la #1187, la fitxa d'un pagament marca «Pagaments» (B-61), i les finestres «Afegeix-ne un de nou» (A-92), l'entrada del seu catàleg. Des de la #1216, «Pagaments de persones sense compte» (A-33) és a Cobraments (abans, «Enllaços de convidat», a Persones), i la fitxa d'un no soci marca «No socis» (A-93). Des de la #1237 (ENC-143), «Activitats» són dos grups. «Cursos»: Cursos, Catàleg de cursos, Passar llista, Reforços, Homologacions i Importació de titulacions. «Activitats»: Activitats, Calendari (#1253, amb AC7 o AC9), Medi ambient, Llocs, Sol·licituds de baixa i Informes; «Documents de recerca» ja no hi és (és una pestanya de Medi ambient, C-55). Les pantalles d'una activitat marquen «Cursos» o «Activitats» segons què és; la inscripció presencial també, i la fitxa d'un projecte, «Medi ambient» (#1256). Els documents d'una llicència marquen «Llicències», i la còpia del DNI, «Homologacions» (#1218). Des de la #1229, en imprimir una pantalla no surt el menú. Des de les #1276 i #1283 (ENC-152), «Material» no té pestanyes: Inventari, Catàleg de material (C-96 i C-89), Llistes de material (C-80), Centres de busseig (C-07), Revisions, Informes i Material dels participants (P-1380 = A, decisió 140); «Tarifes i plantilles» ja no hi és. Des de la #1299, la capçalera té «Cerca-ho tot» (F-38) i, des de la #1309, a sota hi ha la barra de pestanyes (F-40). Entrades noves del 30 i el 31/12/2026: «Disponibilitat» (AC9 o AC7) i «Quadrant» (AC7), a Activitats (#1354); «Pendents per antiguitat» (T1), a Cobraments, i «Finances per àmbit» (MG8), a Despeses i ajuts (#1337); «Fotos», a Web pública (#1351); i «Signatures de correu», a Configuració, per a tothom (#1314). El mapa de pàgines (E-50) s'obre des de «Pàgines».
- **Estats:** —
- **Ajustos i interruptors:** «Butlletí» només amb `website.newsletter_enabled` (apagat); «Factura manual» només amb algun tipus de càrrec a `billing.enabled_charge_kinds` (buit); «Carnets físics» només amb `members.cards.physical_and_number_enabled` (apagat). «Pantalles en construcció» només amb DX1.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-26 (permisos); F-13 (interruptors); A-89 (nombre d'avisos); C-98.
- **Alimenta:** F-28; F-11; totes les pantalles d'administració de les àrees A a E; C-102 (l'entrada «Calendari»); F-38 (les pantalles que es troben); F-39 (les pantalles que poden ser drecera); F-40 (els noms de les pestanyes); F-44 (quines pantalles es poden posar de costat).

<a id="f-31"></a>
### F-31 · Menú de l'àrea personal

- **Qui:** El sistema, per a qualsevol persona amb compte personal (soci o no soci).
- **On:** barra del mòbil (amb «Més» al mig), panell de l'escriptori i navegació sense JavaScript de l'àrea personal (`/socis/…`, `/compte/…`).
- **Entra i surt:** entrades principals Inici, Activitats, El meu carnet i Les meves quotes; «Més» en cinc grups: El meu compte (avisos, des de la #921, amb el nombre sense llegir i un punt als botons que hi porten, #922; des de la #1352, «Activitats guardades»; perfil, seguretat i aparença), Configuració (com pago la quota, mandat, butlletí), Tràmits (canvi de tipus, baixa), Documents (titulacions, factures) i Ajuda (ajuda i tutorials). Carnet, quotes, com pago, canvi de tipus i baixa només si la persona té fitxa de soci. Amb la quota per pagar, el menú té «Paga ara»; des de la #1127, si hi ha un pagament «a revisar», hi diu «No tornis a pagar la quota: ho revisem i t'avisem.» Des de la #1194 (ENC-174, en part), al mòbil cada botó de la barra torna a la pantalla i al punt on s'havia deixat, una fletxa porta enrere amb el nom de la pantalla, i s'avisa abans de perdre un formulari a mitges. Això queda només a la pestanya del navegador (`cris-retorn`), s'esborra en sortir i no guarda mai el que s'escriu ni cap pantalla de pagament. A l'administració ho fa, des de la #1309, la barra de pestanyes (F-40).
- **Estats:** —
- **Ajustos i interruptors:** «Mandat» només amb `MANDATE_SIGNING_ENABLED` (entorn; apagat a producció) i fitxa de soci; «Butlletí» només amb `website.newsletter_enabled`.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** B (Signar el mandat: interruptor); E (Butlletí: interruptor); A (Fitxa de soci); A-89 (nombre d'avisos); F-13; B-13 (un pagament «a revisar» treu el botó); C-110 (les activitats guardades).
- **Alimenta:** pantalles personals de A, B, C, D i E.

<a id="f-32"></a>
### F-32 · Triar l'aparença (clar, fosc o el del sistema)

- **Qui:** qualsevol persona amb sessió, a l'administració i a l'àrea personal.
- **On:** administració: barra lateral → «Aparença»; àrea personal: El meu compte → Seguretat i aparença (`/compte/seguretat/`).
- **Entra i surt:** Sistema (per defecte), Clar o Fosc. Es desa al dispositiu (no al servidor) i passa a les altres pestanyes.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** —

<a id="f-33"></a>
### F-33 · Marca de versió al peu

- **Qui:** El sistema, a totes les pàgines (públiques, personals i d'administració).
- **On:** peu de la pàgina: «Versió abc1234 · 18/12/2026».
- **Entra i surt:** el commit i la data que posa qui desplega (`APP_COMMIT`, `APP_BUILT_AT`); un valor estrany no surt.
- **Estats:** —
- **Ajustos i interruptors:** `SHOW_VERSION_STAMP` (entorn; encès al servidor de proves, apagat a producció i en local).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** —

<a id="f-37"></a>
### F-37 · Mode consulta: qui pot fer canvis en una pantalla

- **Qui:** El sistema, per a qualsevol compte d'administrador que pot mirar una pantalla però no canviar-hi res.
- **On:** des de la #1195 (ENC-132 c): a sota del títol de 37 pantalles (36 fins a la #1210, que hi va afegir la dels documents d'una llicència) de Persones, Activitats, Material, Cobraments, Tresoreria, marge, ajuts, tipus i preus de llicència, textos legals i ajustos.
- **Entra i surt:** surt «Pots mirar aquesta pantalla, però no canviar-hi res» i els rols que sí que hi poden fer canvis, segons la matriu d'ara; mai noms de persones. Si el compte hi pot fer algun canvi, no surt res. No hi és a les pantalles que ningú no pot canviar (informes, registre) ni a les que només s'obren amb el permís d'editar. És informació, no un control: el servidor continua comprovant cada permís.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-26 (la matriu).
- **Alimenta:** — (només informa).

<a id="f-38"></a>
### F-38 · «Cerca-ho tot»: la cerca global

- **Qui:** qualsevol compte d'administrador amb sessió d'administració. No té permís propi: cada grup de resultats demana el del seu llistat, i qui no el té no el veu.
- **On:** el botó «Cerca-ho tot» de la capçalera, a totes les pantalles de l'administració; `Ctrl+K` (`⌘K` al Mac); i el camp gran de l'Inici (F-28). Des de les #1297 a #1299 (ENC-153); els altres grups, a les #1302, #1303 i #1307. L'adreça és `/gestio/cerca/`. Sense JavaScript no surt.
- **Entra i surt:** entren com a mínim 2 lletres (100 com a màxim) i surten els resultats per grups mentre s'escriu. S'hi va amb les fletxes i Retorn, i Esc tanca. No compten els accents; un cognom mal escrit també es troba («Gracia» troba «Garcia»), només en noms de persona i amb paraules de 4 lletres o més.
  - **Socis** (P4): nom i número; amb P4 sencer, també el correu i el telèfon; amb C2, el document sencer. **No socis** (P24): nom i correu, que surt al resultat; amb P25, també el telèfon; amb C2, el document.
  - **Activitats i cursos** (AC7 o AC8): títol, lloc i dia. **Participants** (AC8), per a qui no té P4 o P24: l'instructor, només els seus.
  - **Pagaments** (B6; des de la #1313, P-1376 = B, ja no cal P4): concepte, import i la referència del proveïdor; amb T1, la de la transferència. Qui paga només surt i es busca amb P4. **Càrrecs sense cap pagament:** amb B6 sol, els que són a «A revisar»; la resta demana també P4 (P24 si no és soci; P10 si és una quota) (P-1353 = A, decisió 142). **Moviments** (T1).
  - **Llicències** (LC4): des de la #1313 (P-1377 = B), es troben pel nom amb LC4 sol, com al llistat; pel número de federació, amb C6.
  - **Material**, tipus, centres i llocs (MT3; MT8 o AJ03; MT8; AC21). **Pàgines** i **ajuda de la web** (WP1a i WP4, amb edició).
  - **Pantalles i accions**, pel nom, pel lloc al menú o per un sinònim («cobrar» porta a «Pagaments»). **Ajustos**, pel nom i per l'apartat.

  «Obre el llistat» surt si hi ha més resultats que el límit i el grup té llistat. Una persona anonimitzada només es troba amb la referència sencera. Sense escriure res, surt «Obertes fa poc»: fins a 10 pantalles, que el navegador esborra en sortir. El text que es busca no es desa enlloc: ni a l'adreça, ni al registre, ni a la sessió.
- **Estats:** —
- **Ajustos i interruptors:** `core.search_per_minute` (30 per minut i compte, de 5 a 300; VC-89, AJ00-4): també hi compten obrir la finestra i cada pausa mentre s'escriu. `core.search_results_per_group` (5, de 3 a 20; VC-90, AJ00-5). `core.search_synonyms` (una línia per sinònim, «cobrar = Pagaments»; VC-91, AJ00-6). Els canvia l'Administrador.
- **Avisos i correus:** —
- **Registre d'activitat:** — (una cerca no hi deixa res).
- **Estat:** funciona. A producció, abans de la migració, qui porta la base de dades hi ha d'activar l'extensió `pg_trgm` (A8 de la [checklist](../../checklist-produccio.md)).
- **Depèn de:** F-26 (els permisos); F-30 (les pantalles i els seus noms); F-11 (els ajustos que cadascú veu); F-13 (els límits i els sinònims); A-47; A-86; C-08; C-57; B-12; B-37; C-67; C-78; C-96; C-07; C-04; E-08; E-27; E-28.
- **Alimenta:** F-28 (el camp de l'Inici); F-40 (un resultat s'obre en una pestanya).

<a id="f-39"></a>
### F-39 · «Les teves dreceres» de l'Inici

- **Qui:** qualsevol compte d'administrador, només les seves.
- **On:** Inici (`/gestio/`): «Afegeix una drecera» i «Ordena o treu dreceres» (`/gestio/dreceres/afegeix/`, `ordena/` i `treu/`). També «Fes-ne una drecera», al peu de la barra lateral, a les pantalles del menú i a les fitxes (cal JavaScript). Des de les #1304 a #1306 (ENC-154).
- **Entra i surt:** entren l'adreça d'una pantalla de l'administració, un nom de fins a 40 caràcters i una de les 16 icones; surt un botó gran a l'Inici. Només s'admeten pantalles que el compte pot obrir. Es desa l'adreça amb els filtres, mai el text d'una cerca. L'ordre es canvia amb «Amunt» i «Avall», o arrossegant. Si el compte perd el permís d'una pantalla, la drecera s'amaga, no s'esborra, i continua comptant per al màxim. A l'Inici tot funciona sense JavaScript.
- **Estats:** —
- **Ajustos i interruptors:** `accounts.max_shortcuts` (24, de 4 a 60; VC-92, AJ01-23, Administrador).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-26 (els permisos); F-30 (les pantalles); F-13 (el màxim); A-25 (l'esborrat les treu).
- **Alimenta:** F-28; A-23 (surten a les dades de la persona).

<a id="f-40"></a>
### F-40 · Barra de pestanyes de l'administració

- **Qui:** qualsevol compte d'administrador, només les seves.
- **On:** a sota de la capçalera, a totes les pantalles de l'administració; al mòbil, un botó amb el nombre de pestanyes obre la llista. Des de la #1309 (ENC-155); abans només hi era per a les fitxes. Sense JavaScript no surt.
- **Entra i surt:** el menú canvia la pestanya on s'és; una fitxa n'obre una de nova o porta a la que ja hi ha; «+» obre l'Inici. N'hi caben 30. En tornar a una pestanya, la pantalla és al mateix punt, amb els mateixos apartats oberts, els filtres i la pàgina, però sense el text d'una cerca. Avisa abans de perdre un formulari a mitges. Des de la #1363 (P-1420 = C, decisió 142), la pestanya oberta creix quan el títol no s'hi llegeix, com a molt fins a l'amplada de la barra; les altres no canvien. Les pestanyes, la cerca (F-38) i les dues pantalles de costat (F-44) s'han provat amb Chromium, Firefox i WebKit (el motor de Safari); el CI ho repeteix només amb Chromium. Es mouen amb el ratolí o amb el teclat (fletxes, Inici, Fi, Supr i Maj+fletxa). Des de la #1310 (ENC-156): enrere i endavant dins de cada pestanya (20 passos), «Tanca-les totes» (menys les fixades) i «Torna a obrir l'última» (les 10 darreres). El nom de cada pestanya («Soci 0042 · Nom») el dona el servidor cada vegada, amb el permís del moment (#1308); si s'ha perdut, la pestanya desapareix. El navegador només guarda adreces, l'ordre, el punt de la pantalla i els apartats oberts, mai noms, i ho esborra en sortir. Des de la #1357 (ENC-175), el botó d'una pestanya la posa al costat (F-44).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-26 (els permisos); F-30 (el menú); F-38 (un resultat s'obre en una pestanya).
- **Alimenta:** F-41 (la pestanya que es fixa); F-44 (la pantalla del costat).

<a id="f-41"></a>
### F-41 · Pestanyes fixades

- **Qui:** qualsevol compte d'administrador, només les seves.
- **On:** el botó de fixar de la barra de pestanyes (F-40; `/gestio/pestanyes/fixa/` i `ordena/`). Des de les #1308 i #1310 (ENC-156).
- **Entra i surt:** una pestanya fixada queda al davant i surt a qualsevol ordinador on s'entri amb el compte. No es pot tancar fins que es deixa de fixar. N'hi caben 30, i l'Inici no es pot fixar. Es desen l'adreça i els filtres, mai el nom ni el text d'una cerca. Sense permís per a la pantalla, no surt. Des de la #1315, una pestanya acabada de fixar ja no es desfixa sola a la pantalla.
- **Estats:** fixada → sense fixar.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-40 (la barra); F-26 (els permisos); A-25 (l'esborrat les treu).
- **Alimenta:** A-23 (surten a les dades de la persona).

<a id="f-43"></a>
### F-43 · Signatures de correu

- **Qui:** qualsevol compte d'administrador. No té permís propi: no ensenya cap dada personal. L'adreça postal del club l'editen la Secretaria i l'Administrador (AJ01-24).
- **On:** Configuració → Signatures de correu (`/gestio/signatures/`). Des de la #1314 (ENC-168). L'adreça: Configuració → Ajustos → Socis.
- **Entra i surt:** s'escriuen el nom, el càrrec, l'àrea, el correu (d'entrada, el del club), el telèfon i l'adreça, i es tria una de tres plantilles (Clàssica, Amb línia o Compacta) i un de dos colors (Marí o Daurat). La signatura es copia amb format, com a text pla o en HTML, per enganxar-la al programa de correu. El que s'escriu no surt de la pantalla ni es desa. Des de la #1362 (P-1398 = B, decisió 142), l'adreça postal del club surt ja posada si és escrita a Ajustos, i cadascú la pot canviar a la seva signatura. Cal JavaScript.
- **Estats:** —
- **Ajustos i interruptors:** `core.club_postal_address` (buida d'inici, fins a 120 caràcters; VC-98, AJ01-24).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-13 (l'adreça postal del club).
- **Alimenta:** —

<a id="f-44"></a>
### F-44 · Dues pantalles de l'administració de costat

- **Qui:** qualsevol compte d'administrador.
- **On:** la barra de pestanyes (F-40), en una pantalla d'1.280 px o més. Des de la #1357 (ENC-175). Sense JavaScript o en una pantalla més estreta, no surt.
- **Entra i surt:** una pestanya es posa al costat amb el seu botó o arrossegant-la a la meitat dreta. La ratlla del mig es mou amb el ratolí o amb les fletxes, i `F6` passa d'una meitat a l'altra. Demana confirmació abans de tancar una pantalla amb canvis sense desar. Si la finestra s'estreny, torna a ser una pestanya. Només s'hi obren pantalles que pengen del menú; mai l'entrada, el doble factor, els comptes, els rols i permisos, la seguretat, les sol·licituds i l'exportació RGPD, editar un ajust, qui edita una pàgina, l'editor ni les versions d'una pàgina de la web. Ho decideix el servidor. El navegador només desa quina pestanya és al costat i l'amplada.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** F-40 (les pestanyes); F-30 (quines pantalles s'hi poden obrir).
- **Alimenta:** —

## Pantalles en construcció i eines de proves

<a id="f-34"></a>
### F-34 · Veure les pantalles en construcció

- **Qui:** al servidor de proves i a producció, només els comptes d'administrador amb DX1 (`core.under_construction.view`, des de la #1139, l'Administrador d'inici; abans, cap rol). En local, qualsevol persona amb sessió. Fins a la #952 (ENC-031), al servidor de proves les podia obrir tothom amb sessió.
- **On:** Configuració → Pantalles en construcció (`/gestio/en-construccio/`, entrada del menú només amb DX1) i `/en-construccio/`.
- **Entra i surt:** un índex amb 20 pantalles d'exemple (comunicar una avaria, avisos i novetats, calendari, calendari d'un dia, el fil de comentaris (#1226), els passos de la inscripció (#1229) i «Com va» (#1220), que ja són pantalles de debò (C-105, C-23 i A-96), «Recursos amb el seu gest» (#1149, #1164, #1194 i #1204, ENC-157: set recursos moguts tal com serien; el setè, Archivo, espera el sí del propietari; Solapas, Trámite i Teletipo, acceptats pel propietari a la decisió 135, i Retorno, Recoveco i Hojaldre, acceptats el 28/12/2026 (decisió 137); les captures dels originals ja no hi són), comprovant de la transferència, factures, fotos, projectes, publicar una activitat, safata d'avisos de l'àrea del soci, safata d'avisos de l'Inici d'administració, social, xats i, del material, els costos, la graella i la llista) i 5 mostraris (blocs de la web, selector de persones, des de la #1136, ENC-119, peces del llistat i de la fitxa, i, des de les #1297 i #1304, la cerca global i l'inici de l'administració, que ja són de debò: F-38 i F-28; el «Mode consulta» surt a les pantalles reals des de la #1195, F-37). Contingut inventat i fix; només lectura (qualsevol enviament torna 405) i cap dada de la base. Sense accés, «no trobat». Les dues safates d'avisos (#885, ENC-003) són el disseny de la safata que ja existeix (A-89, #921, [ENC-004](../encarrecs.md#enc-004)), amb els cinc estats (sense avisos, sense llegir, tot llegit, error i sessió caducada); «Avisos i novetats» comença ara per «Avisos per a tu». Les mostres del calendari de l'administració, de canviar qui dona una sessió i de canviar de data ja no hi són: la seva adreça porta al calendari de debò (C-102). Des de les #1314, #1337 i #1352 tampoc no hi són les de signatures de correu, finances per àmbit, pendents per antiguitat i activitats guardades, que ja són de debò (F-43, D-54, B-62 i C-110). «Recursos amb el seu gest» ha crescut amb els gestos de l'onada 7 i de l'editor (l'afegir i arrossegar blocs, el retall de fotos, el mapa, el quadrant, la cinta de guardar i les dues pantalles de costat, entre d'altres), que esperen que el propietari els validi.
- **Estats:** —
- **Ajustos i interruptors:** `SHOW_UNDER_CONSTRUCTION` (entorn; encès només en local; al servidor de proves, fixat apagat al fitxer de configuració des de la #952; apagat a producció i a les proves automàtiques).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** fictícia (contingut d'exemple; cap pantalla no funciona de debò).
- **Depèn de:** F-26 (DX1).
- **Alimenta:** —

<a id="f-35"></a>
### F-35 · Carregar les dades de demostració

- **Qui:** qui desenvolupa, amb l'ordre `seed_demo_data` (opcions `--conjunt`, `--seed`, fitxer de Cluber i `--without-cluber-batch`). El servidor de proves la fa sola el primer cop que arrenca.
- **On:** ordre de terminal. Només corre en local (configuració de desenvolupament o proves amb `DEBUG` i base local) o al servidor de proves (`DEMO_DATA_ALLOWED` i `STAGING_TOTP_SECRET` propi); sempre amb una base buida. Mai a producció.
- **Entra i surt:** crea, a través dels serveis (amb el seu registre d'activitat): persones inventades (cognoms de fauna marina, correus `@example.org`), textos legals de la junta (F-22) i consentiments, socis de la revisió amb quotes, carnets, sol·licituds, llicències i un fitxer de Cluber inventat; tresoreria (moviments, liquidacions, extractes CSV i Norma 43, remeses); pagaments en cada estat, retornats, devolució, convidats i mandats; activitats (des de la #1254, també una conferència i una reunió), inscripcions, avaluacions i material; web (contacte, subscripcions, un butlletí en esborrany, pàgines publicades i la portada encesa). Crea un compte d'administració per rol (admin, secretaria, tresorer, president, instructor, cursos) amb la contrasenya de proves i el TOTP de prova (al servidor de proves, el secret del servidor) i comptes personals per a alguns socis. Escriu a la pantalla els comptes i els enllaços. Tot això és el conjunt «proves», el de sempre. Des de les #1004 a #1014, `--conjunt any` crea la vida inventada d'un club, amb la data de cada fet i pels serveis de l'app. Des de la #1370 va de l'1/09/2024 al dia de la càrrega, amb activitats futures: 101 socis, dotze comptes d'administració principals amb tots els rols, 130 activitats fetes i 26 de futures, sis centres de busseig inventats, 95 peces de material, llicències, quotes i remeses, despeses, ajuts, banc i web, amb il·lustracions i documents de prova propis ([guia](../../guies/dades-demo-any.md)). La [volta guiada](../../guies/dades-demo-any-volta.md) diu què es veu, on i amb quin compte, i la [cobertura](../../guies/dades-demo-any-cobertura.md), quines dades té cada funció d'aquest catàleg. És el que carrega el servidor de proves, un sol cop i en un pas a part que ensenya el mes i els fets que porta; en un portàtil pot trigar fins a 45 minuts. Si es talla, no queda res a mitges i la web no s'obre buida.
- **Estats:** tots els estats de prova de cada mòdul.
- **Ajustos i interruptors:** encén `website.public_home_enabled` i, des de la #1027 (P-1130 = B), `website.public_images_enabled` (només a la demo i al servidor de proves, amb les fotos del repositori). El conjunt «any» encén també `website.newsletter_enabled`, `website.contact_enabled` i `members.cards.physical_and_number_enabled`, i omple `licences.first_licence_type`. Des de la #1370 n'encén dotze més, només dins d'aquestes dades ([la llista sencera](../../guies/dades-demo-any-administracio.md#1910-interruptors-encesos)); fora d'aquí continuen apagats. `DEMO_DATA_ALLOWED` (entorn; només el servidor de proves). `DEMO_PASSWORD` (entorn; només en local i al servidor de proves): una contrasenya curta per a tots els comptes del conjunt «any»; buida, la de proves de sempre. Des de la #1123, el servidor de proves la posa també, en arrencar, als comptes inventats d'una base que ja tenia dades (ordre `posa_contrasenya_demo`).
- **Avisos i correus:** els que facin els serveis (a la bústia de proves).
- **Registre d'activitat:** el de cada servei.
- **Estat:** funciona.
- **Depèn de:** F-22; serveis de A, B, C, D i E.
- **Alimenta:** dades de prova de totes les àrees; E (Portada pública i fotos, E-06, enceses a la demo; amb el conjunt «any», també el butlletí i el contacte).

<a id="f-36"></a>
### F-36 · Enviar un correu de prova

- **Qui:** qui desplega, amb l'ordre `send_test_email <adreça>` (adreces inventades o pròpies).
- **On:** ordre de terminal.
- **Entra i surt:** posa a la cua un correu de prova; en local va a la bústia de proves i a producció serveix per comprovar el proveïdor i el domini remitent (checklist G1).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** plantilla `prova` a l'adreça indicada.
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** —

## Notes

- **Ordenar i amagar blocs del dashboard (F-08):** el servei i el model existeixen, però cap vista no el crida: no hi ha manera de fer-ho des de la pantalla.
- **DB2 («Fer accions des del dashboard»)** està assignat d'inici al Resp. de cursos, al Tresorer, a l'Administrador i al President, però el dashboard no té cap acció: el pla el reserva per més endavant (RN-M08-06) i avui no fa res.
- **Qui veu el dashboard:** des de la #886 la Junta té DB1 (P-1122 A, en lectura, sense DB2). El Responsable de comunicació continua sense DB1: el panell «Comunicació» no el veu qui porta la comunicació. La Secretaria, el Responsable de material, el Departament d'Història i la Junta veuen el panell econòmic (saldos, marges) i, des de la #1142, tots vuit rols veuen les xifres exactes. Cal confirmar si és el que vol el club.
- **Indicador «Assistents a conferències»:** és al catàleg (i té text d'ajuda editable) però no surt mai fins que existeixi el mòdul 11.
- **Cua de feina (F-29):** des de la #881 substitueix la safata «Per revisar» i és per perfil. Des de la #890 i la #892 hi surten també les homologacions pendents (secretaria) i els socis impagats, les línies de l'extracte sense conciliar i les remeses per enviar (tresorer). Des de la #943 i la #944 hi surten també els candidats a impagat (tresorer) i les sol·licituds RGPD i els missatges de contacte (administrador). El Responsable de cursos, l'Instructor, el Responsable de material, el Responsable de comunicació i la Junta encara no tenen cua: des de la #970 els recomptes són fets i falta posar-los a l'Inici (MAN-21, [ENC-029](../encarrecs.md#enc-029)). El propietari ho ha demanat per al proper lot, amb el que hi ha de sortir per a cada perfil ([MAN-91](../mancances.md#man-91)). Des de la #968, les llicències per confirmar són una sola xifra. El president no en té cap de despeses: una despesa no té estat «per aprovar». Des de la #1306, l'Inici d'aquests rols té el cercador i les dreceres, i ja no hi ha les targetes del menú.
- **Pantalles en construcció (F-34):** des de la #952 (ENC-031), al servidor de proves el menú i l'adreça demanen el mateix permís, DX1; des de la #1139 el té d'inici l'Administrador.
- **Textos editables:** set àrees: socis, activitats, llicències, material, web pública, pagaments, i despeses, marges, ajuts i facturació (ENC-018, #954 a #956, #1035, #1036 i #1039; MAN-32, resolta; cinc textos més a les #1064, #1068, #1070 i #1073, dos a la #1128 i un a la #1300). Els de compte i seguretat, els d'un enllaç d'un sol ús i els avisos interns de socis, activitats, llicències, material i web es queden al codi (P-383 = B). Els textos per defecte de pagaments són provisionals [A validar: junta i tresorer].
- **Textos legals:** només l'Administrador publica (M12); la versió de la junta es publica a mà amb una ordre de terminal (F-22). Des de la #951, publicar una versió nova deixa un avís a la safata de qui té donat aquell consentiment (P-1070 = A).
- **Interruptors d'autenticació a l'apartat «Socis»:** Google i les claus d'accés (`accounts.*`) són a l'apartat d'ajustos de socis, que veuen la Secretaria i el Tresorer.
- **Avís de canvis de diners (F-15):** el correu va al Tresorer i a la Junta només si tenen compte d'administrador actiu amb correu de notificació; l'avís a la safata, des de la #951, no demana el correu. Qui és de la junta sense compte d'administrador no el rep: el club ha de donar un compte a cada persona de la junta abans de producció (P-1071 = B, H6 de la checklist); qui forma la llista de la junta és S-AJ-02 [A validar].
- **Funcions comunes sense àrea al repartiment:** la web instal·lable (service worker i `/ajuda/iphone/`, `core/views/pwa.py`) no és a cap àrea; no l'he catalogada aquí. Des de la #950, el service worker, el manifest i `/favicon.ico` (pública, buida) no toquen la sessió: abans, una d'aquestes peticions endarrerida podia tornar a la pantalla d'entrada qui acabava d'entrar.
- **Commit:** llegit a 34e94f4b i posat al dia a 9a7f5e7f (PR #878 a #886), a 518a996f (PR #882 a #904), a 39a3ef11 (fins a la #918), a af690baa (fins a la #940), a a9f4f8b9 (fins a la #962), a e2dddc68 (fins a la #980), a 35bdab29 (fins a la #997), a e5e90ba6 (fins a la #1018, i la #1020), a 0394e6ee (fins a la #1052), a 34e8a2f1 (fins a la #1078), a 8fdb99ca (fins a la #1102), a 266bc7ca (fins a la #1121), a df42397f (fins a la #1131), a 32449345 (fins a la #1159), a 232d8543 (fins a la #1201), a 3ca70a6f (fins a la #1216), a f45ad6c0 (fins a la #1259), a 5caa979b (fins a la #1263), a 3e7535a0 (fins a la #1287), a f2f02360 (fins a la #1310), a d94dbc48 (fins a la #1358) i a 61874b39 (fins a la #1370).

<a id="interruptors"></a>
## Tots els interruptors i ajustos encès/apagat

Ajustos sí/no (es canvien des de Configuració → Ajustos, F-13) i variables d'entorn sí/no de `config/settings/` (només les canvia qui desplega; no tenen pantalla). «Qui el pot encendre» és la configuració inicial de la matriu (`settings.edit.<clau>`).

| Clau | Què governa | Valor inicial | Qui el pot encendre | Què espera |
|---|---|---|---|---|
| `accounts.google_login_enabled` | Entrar i crear el compte personal amb Google (calen també `GOOGLE_OIDC_CLIENT_ID` i `_SECRET`) | apagat | Administrador (AJ01-9) | el sí del responsable (D2, autenticació); P-840 sobre el botó |
| `accounts.passkeys_enabled` | Entrar al compte personal amb una clau d'accés | apagat | Administrador (AJ01-10) | el sí del responsable (D2, autenticació); P-792, P-841 |
| `accounts.invite_new_users` | Enviar sola la invitació per crear el compte a qui no és soci (A-95; des de la #1213) | encès | Administrador (AJ01-22) | — |
| `activities.card_photos_enabled` | Fotos dels carnets de titulació | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Administrador (AJ02-5) | opció de la junta (VC-56; P-551, P-552) |
| `activities.environment_photos_enabled` | Fotos de les sortides de medi ambient | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Administrador (AJ02-26) | P-41 |
| `activities.declared_certifications_enabled` | Que els socis puguin declarar titulacions (C-43; des de la #1063) | encès | Administrador (AJ02-29) | — |
| `activities.filing_identity_copy` | Demanar la còpia del DNI per a una homologació (C-101; des de la #1207) | apagat | Administrador (AJ02-32) | P-1272 (si la federació l'exigeix) |
| `activities.filing_fees_enabled` | Cobrar les tramitacions a la federació (homologació, titulació) | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Tresorer i, des de la #1139, Administrador (AJ02-9) | P-427 |
| `equipment.rental_charges_enabled` | Cobrar al participant el material llogat i, des de la #1282, el del club amb preu d'ús (C-85), i fer-li acceptar un preu que puja (C-108) | apagat | Tresorer i Administrador (AJ03-4) | junta i tresorer (RN-M03-11, S-M03-03); abans, la MAN-70 (H10 de la checklist). La P-531 = B (#1117) i la P-1262 = A són fetes. Per respondre: P-1269 (els preus). La P-1357, la P-1371, la P-1390 i les P-1393 a P-1396 tenen resposta provisional (decisió 140) |
| `licences.non_members_enabled` | Llicència per a persones que no són sòcies | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Administrador (LC9) | opció de la junta (VC-39); P-502 |
| `licences.day_enabled` | Llicència d'un dia | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Administrador (AJ06-1) | la decisió del club (P-1201 = A, decisió 123: apagat a les dades inicials) |
| `members.instalments.enabled` | Pagament a terminis de la quota de ple dret | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Tresorer i Administrador (AJ01-7) | import provisional (P-61, P-991, P-998) |
| `members.exempt_full_rights_blocked` | Un soci exempt de quota per edat no pot passar a ple dret | apagat | Administrador i Tresorer (AJ01-14) | resposta de la junta (P-993; diners, D2) |
| `members.cards.physical_and_number_enabled` | Número de carnet i carnet físic (i l'entrada «Carnets físics» del menú) | apagat (encès pel conjunt «any» de `seed_demo_data`) | Administrador (AJ01-15) | decisió 119; P-999 |
| `members.left_profile_anonymise_enabled` | La tasca diària anonimitza els exsocis amb el termini de bloqueig vençut | apagat | Administrador (AJ01-20) | P-941, P-1002 (RGPD, D2) |
| `payments.provider.card_enabled` | Mètode targeta actiu (si el proveïdor l'ofereix) | encès | Administrador (AJ5b-11, amb doble factor) | — (proveïdor real: P-44, P-45) |
| `payments.provider.bizum_enabled` | Mètode Bizum actiu | encès | Administrador (AJ5b-11, amb doble factor) | — (proveïdor real: P-44, P-45) |
| `payments.provider.saved_card_enabled` | Mètode targeta guardada actiu | encès | Administrador (AJ5b-11, amb doble factor) | — (proveïdor real: P-44, P-45) |
| `payments.card_unconfirmed_review_enabled` | Passar a «a revisar» un pagament amb targeta que el banc no confirma (només aquesta tasca, B-09: no poder tornar a pagar mentre es revisa val sempre, des de la #1114) | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Tresorer i Administrador (AJ5b-13) | resposta del tresorer (P-982) |
| `payments.manual_payment_correction_enabled` | Anul·lar amb motiu un pagament registrat a mà per error (B-56) | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Tresorer i Administrador (AJ5b-17) | el sí per encendre'l (P-333 = A i P-1087 = A, fetes) |
| `payments.unmatched_notification_actions_enabled` | Lligar a un càrrec una notificació del proveïdor sense intent (tancar-la amb una nota ja es pot, des de la #1067, B-14) | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Tresorer i Administrador (AJ5b-16) | resposta del tresorer (P-935, P-1001) |
| `website.newsletter_enabled` | Butlletí (alta pública, menús i enviaments) | apagat (encès pel conjunt «any» de `seed_demo_data`) | Administrador (AJ07-4) | P-42 i el sí del propietari (P-1230 = B, feta a la #1064) |
| `website.contact_enabled` | Formulari de contacte públic | apagat (encès pel conjunt «any» de `seed_demo_data`) | Administrador (AJ07-6) | P-486 |
| `website.public_images_enabled` | Imatges públiques de la web | apagat (encès per `seed_demo_data` a la demo i al servidor de proves, des de la #1027) | Administrador (AJ07-8) | decisió 105 (P-663) |
| `website.review_flow_enabled` | Flux de revisió de les pàgines abans de publicar | apagat | Administrador (AJ07-11) | decisió del club (RN-M07-24, addenda 106) |
| `website.public_home_enabled` | Portada pública a `/` per a qui no té sessió | apagat (encès per `seed_demo_data` a la demo i al servidor de proves) | Administrador (AJ07-12) | P-772 |
| `website.youtube_enabled` | Vídeos de YouTube a la web | apagat | Administrador (AJ07-15) | P-574, P-685 |
| `website.video_upload_enabled` | Pujar vídeos propis a la web | apagat | Administrador (AJ07-17) | P-610, P-687 |
| `website.pdf_uploads_enabled` | Pujar PDF a la web i, des de la #973, el bloc «Fitxer» i servir els PDF al públic | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Administrador (AJ07-20) | el sí del propietari i una pantalla per pujar-ne, que la biblioteca de fotos no té (P-691 = A, feta a la #1061) |
| `website.client_exception_enabled` | Excepció de client al butlletí (qui no és soci i ha pagat) | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Administrador (AJ07-24) | el sí del propietari (P-710 definitiva, decisió 115); P-693 |
| `website.join_emails_enabled` | Correus de benvinguda i de seguiment per fer-se soci | apagat (encès pel conjunt «any» de `seed_demo_data`, des de la #1370) | Administrador (AJ07-23) | el sí del propietari (P-770 definitiva, decisió 115); P-771 (els textos) |
| `PAYMENTS_LIVE_CHARGES_ALLOWED` (entorn) | Cobraments reals amb el proveïdor en mode real | apagat (també forçat a apagat al servidor de proves i a les proves) | qui desplega | nivell 2 de producció amb l'autorització de la junta (decisió 025) |
| `PERSONAL_EMAIL_LOGIN_ENABLED` (entorn) | Entrar al compte personal amb un enllaç pel correu | apagat | qui desplega | P-707 |
| `MANDATE_SIGNING_ENABLED` (entorn) | Signar el mandat SEPA al compte personal (i l'entrada «Mandat» del menú) | apagat; encès en local i al servidor de proves | qui desplega | text del mandat i correu G3 aprovats per la junta (T-M05a-01; P-123, P-386) |
| `CLUBER_FINAL_IMPORT_ALLOWED` (entorn) | «Confirma la importació» i «Desfés la importació» de Cluber (A-88; pantalla des de la #894) | apagat (no és a la configuració: només s'encén si val exactament «cert») | qui desplega | la importació real, només a producció, amb còpies i el sí del propietari (decisió 115, punt 6) |
| `CLUBER_CERTIFICATIONS_IMPORT_ALLOWED` (entorn) | Confirmar la importació de titulacions de Cluber (C-50; la vista prèvia sempre funciona) | apagat (no és a la configuració: només s'encén si val exactament «cert») | qui desplega | la importació real, només a producció, amb còpies i el sí del propietari |
| `GDPR_ADMIN_NOTES_EXPORT_ENABLED` (entorn) | Exportació RGPD amb les notes de l'administració | apagat | qui desplega | el sí del propietari (P-416) |
| `GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED` (entorn) | Esborrar (RGPD) una persona que és responsable d'una sol·licitud d'ajut oberta (D-51) | apagat | qui desplega | — (P-1044 = A, 22/12/2026: es queda apagat) |
| `EXPIRED_INVOICE_PDFS_DESTROY_ENABLED` (entorn) | Destruir, passat el termini legal, el PDF de les factures d'una persona esborrada (A-29; des de la #993) | apagat | qui desplega | el sí escrit del propietari, H8 (P-1074 = A; no es pot desfer) |
| `EXPIRED_MANDATE_DATA_DESTROY_ENABLED` (entorn) | Destruir, passat el termini legal, l'IBAN i el titular d'un mandat que ja no val (B-58; des de la #1041) | apagat | qui desplega | que el banc confirmi els sis anys [A verificar] i el sí escrit del propietari, H8 (P-1077 = A; no es pot desfer) |
| `EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED` (entorn) | Canviar per una referència, passat el termini legal, el nom i el NIF d'un proveïdor o client que és una persona, també al registre d'activitat, destruir els documents que els porten i, des de la #1112, buidar el concepte de l'extracte del banc i canviar el pagador d'«Altres ingressos»; des de la #1130, també el motiu d'excloure una línia, el comprovant d'un pagament a mà i el document d'un altre ingrés, i des de la #1223, el motiu de desfer una exclusió i la resolució d'un ajut denegat o tancat sense cap ingrés (D-53; des de la #1040, ampliada a les #1056, #1057, #1112, #1130 i #1223) | apagat | qui desplega | el sí escrit del propietari, H8 (P-1075, P-1210, P-1211, P-1235, P-1263 i P-1264 = A i P-1232 = B, fetes; no es pot desfer) |
| `EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED` (entorn) | Canviar per la referència, passat el termini legal, els motius escrits a mà dels registres econòmics d'una persona esborrada, també al registre d'activitat (A-29; des de la #1113) | apagat | qui desplega | el sí escrit del propietari, H8 (P-1234 = C, feta; no es pot desfer) |
| `SAVED_CARD_AUTO_CHARGE_ENABLED` (entorn) | Cobrament automàtic de les quotes amb la targeta guardada i, des de la #1073, l'avís previ al soci (B-26) | apagat | qui desplega | proveïdor real verificat (P-44, P-45); la P-302 = B és feta |
| `SHOW_UNDER_CONSTRUCTION` (entorn) | Pantalles en construcció visibles per a tothom amb sessió | apagat; encès només en local (al servidor de proves, fixat apagat des de la #952) | qui desplega | — (a producció, apagat i DX1) |
| `SHOW_VERSION_STAMP` (entorn) | Marca de versió al peu | apagat; encès al servidor de proves | qui desplega | — (producció, apagat) |
| `DEMO_DATA_ALLOWED` (entorn) | Deixa córrer `seed_demo_data` al servidor de proves | apagat; encès només al servidor de proves | qui desplega (fitxer de configuració) | — (mai a producció) |
| `PRIVATE_FILES_LOCAL_ALLOWED` (entorn) | Desar els fitxers privats al disc local en lloc de l'emmagatzematge d'objectes | encès; apagat a producció | qui desplega (fitxer de configuració) | — |
| `FAKE_INTEGRATIONS_FORBIDDEN` (entorn) | Prohibeix arrencar amb el proveïdor i el banc ficticis | apagat; encès a producció | qui desplega (fitxer de configuració) | — (decisió 092) |
