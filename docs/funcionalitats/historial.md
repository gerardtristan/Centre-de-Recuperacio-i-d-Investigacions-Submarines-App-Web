# Historial de canvis de l'app

Què ha canviat a la plataforma, explicat per a la gent del club. El més nou, a dalt. Cada línia porta el número de la PR (el canvi al codi) i, quan n'hi ha, l'enllaç a l'entrada del [diari de construcció](../diari-de-construccio/README.md), on hi ha el detall tècnic i les captures.

Res d'això no és encara a producció: tot es pot provar a la demostració amb dades inventades. Què es pot fer avui, al [catàleg](cataleg.md).

## 01/01/2027

**Millores de la interfície**
- A la web, l'autor d'una cita, els peus de foto i les dades d'una activitat també es llegeixen sobre els fons de color (#1369, [errors de la demostració](../diari-de-construccio/errors-demostracio-2027-01-01.md)).
- A «Fotos», amb Firefox, Maj + Espai també tria un tram sencer de fotos (#1367, [lot 0](../diari-de-construccio/lot-0-2027-01-01.md)).

**Canvis de com funciona**
- Les inscripcions d'una activitat es tanquen encara que l'avís de marge baix, o el de «tancada sense inscrits», no es pugui enviar en aquell moment. L'avís es torna a provar durant unes 24 hores (#1367, [lot 0](../diari-de-construccio/lot-0-2027-01-01.md)).
- En passar les llicències de la fitxa dels socis al mòdul de llicències, les que ja hi són no es tornen a passar (#1369, [errors de la demostració](../diari-de-construccio/errors-demostracio-2027-01-01.md)).

## 31/12/2026

**Funcions noves**
- «Disponibilitat», a Activitats: cada instructor diu quins dies i a quines hores pot fer classe, sense haver d'explicar per què. Si ho canvia i ja tenia una sessió assignada aquell dia, l'app avisa qui gestiona les activitats (#1326, #1327 i #1354, [ENC-171 (a)](../diari-de-construccio/ENC-171a.md)).
- «Quadrant», a Activitats: la setmana sencera, amb una fila per instructor i les sessions que no tenen ningú. «Proposa» les reparteix entre qui pot, i res no es desa fins que una persona ho confirma (#1328, #1329 i #1354, [ENC-171](../diari-de-construccio/ENC-171-pantalla.md)).
- A l'ordinador, l'administració pot tenir dues pantalles de costat, amb una ratlla al mig que es mou (#1357, [ENC-175](../diari-de-construccio/ENC-175-pantalla.md)).
- Si les inscripcions d'una activitat es tanquen sense que s'hi hagi apuntat ningú i ja té costos, el responsable i el tresorer reben un avís que ho diu, un sol cop (#1362, [ENC-182 (b)](../diari-de-construccio/ENC-182b.md)).
- Cada curs del catàleg pot dir quina titulació d'instructor demana. D'entrada és buida a tots, i llavors no es comprova res (#1361, [ENC-182 (a)](../diari-de-construccio/ENC-182a.md)).

**Millores de la interfície**
- L'adreça postal del club s'escriu una vegada a «Ajustos» i surt ja posada a les signatures de correu. Fins que la secretaria no l'escrigui, és buida (#1362, [ENC-182 (b)](../diari-de-construccio/ENC-182b.md)).
- A l'administració, la pestanya oberta creix quan el títol no s'hi llegeix (#1363, [ENC-182 (c)](../diari-de-construccio/ENC-182c.md)).
- A la inscripció presencial, el resum del material s'omple mentre es tria (#1363, [ENC-182 (c)](../diari-de-construccio/ENC-182c.md)).
- Si guardar una activitat falla, el botó torna a respondre (#1356, [ENC-167](../diari-de-construccio/ENC-167-retoc.md)).

**Canvis de com funciona**
- Cada sessió diu quants instructors calen (un, si no es canvia). El quadrant busca els que falten i, si no els troba tots, diu quants en queden i per què (#1361, [ENC-182 (a)](../diari-de-construccio/ENC-182a.md)).
- En confirmar el quadrant s'avisa cada instructor, i les persones inscrites ja no reben cap correu (#1361, [ENC-182 (a)](../diari-de-construccio/ENC-182a.md)).
- Qui ha pujat una foto a la web en pot corregir el text alternatiu, l'autor i el permís d'ús, a «Fotos» (#1362, [ENC-182 (b)](../diari-de-construccio/ENC-182b.md)).

## 30/12/2026

**Funcions noves**
- Es pot guardar una activitat per mirar-la després, des del catàleg o des de la seva fitxa, també sense compte. Es troben a «Activitats guardades», i ningú més no ho sap (#1325 i #1352, [ENC-167](../diari-de-construccio/ENC-167-pantalla.md)).
- «Fotos», a Web pública: totes les fotos del club en un sol lloc, amb carpetes, etiquetes i cercador. De cada una es veu si es pot publicar i on es fa servir, i se'n poden moure unes quantes de cop (#1331 a #1334 i #1351, [ENC-178](../diari-de-construccio/ENC-178-pantalla.md)).
- Una foto de la biblioteca es posa en una pàgina, una notícia, una sortida o un curs amb «Fes-la servir», sense tornar-la a pujar (#1335, [ENC-178 (b)](../diari-de-construccio/ENC-178b.md)).
- A l'editor de la web, una foto es deixa anar sobre la pàgina, se substitueix, es retalla i se'n tria el centre sense sortir-ne (#1320, #1321 i #1346, [ENC-161](../diari-de-construccio/ENC-161-pantalla.md)).
- Cada pàgina de la web pot tenir el seu color, les seves lletres i les seves cantonades, i es veu com quedarà a qualsevol amplada (#1322 i #1330, [ENC-177](../diari-de-construccio/ENC-177.md)).
- «Mapa de pàgines»: un dibuix de quina pàgina de la web porta a quina, amb els enllaços trencats marcats. Estirant un cable es canvia on porta un botó (#1341, #1342 i #1349, [ENC-176](../diari-de-construccio/ENC-176-pantalla.md)).
- «Finances per àmbit», a Despeses i ajuts: ingressos, costos i benefici per departament, tipus, projecte o activitat (#1316 i #1337, [ENC-166 (a)](../diari-de-construccio/ENC-166a.md)).
- «Pendents per antiguitat», a Cobraments: què es deu al club i des de quan (#1317 i #1337, [ENC-166 (b)](../diari-de-construccio/ENC-166b.md)).
- «Quant triga cada tràmit», al dashboard: quants dies passen fins que s'acaba una alta, una llicència, una homologació, un cobrament o una baixa, i on s'encallen (#1318, #1319 i #1343, [ENC-173](../diari-de-construccio/ENC-173-pantalla.md)).
- «Signatures de correu», a Configuració: cada persona del club es fa la signatura i la copia al seu correu (#1314, [ENC-168](../diari-de-construccio/ENC-168.md)).
- «Cerca-ho tot»: amb `Ctrl+K`, des de qualsevol pantalla de l'administració, es busca tot alhora: socis, no socis, activitats, pagaments, llicències, material, pàgines de la web, pantalles i ajustos. Cadascú només hi troba el que ja pot veure, i el que s'escriu no es desa enlloc (#1297, #1298, #1299, #1302, #1303 i #1307, [ENC-153 (a)](../diari-de-construccio/ENC-153a.md), [(b)](../diari-de-construccio/ENC-153b.md) i [(c)](../diari-de-construccio/ENC-153c.md)).
- L'inici de l'administració té un cercador gran i «Les teves dreceres»: cadascú hi posa les pantalles que fa servir més, amb el nom i la icona que vol (#1304, #1305 i #1306, [ENC-154](../diari-de-construccio/ENC-154c.md)).
- Una barra de pestanyes a tota l'administració. En tornar a una pestanya, tot és com s'havia deixat, i l'app avisa abans de perdre un formulari a mitges (#1308 i #1309, [ENC-155](../diari-de-construccio/ENC-155.md)).
- Les pestanyes es poden fixar, i les fixades surten a qualsevol ordinador. També hi ha enrere i endavant, «Tanca-les totes» i «Torna a obrir l'última» (#1308 i #1310, [ENC-156](../diari-de-construccio/ENC-156.md)).

**Millores de la interfície**
- En inscriure's, el botó «Ho porto tot» respon de cop tot el material obligatori (#1295, [ENC-180 (e)](../diari-de-construccio/ENC-180e.md)).
- Un document de recerca es pot lligar a un projecte, i surt a la fitxa del projecte (#1293, [ENC-180 (d)](../diari-de-construccio/ENC-180d.md)).
- A la finestra del material, els apartats es veuen separats, i un preu que no es pot canviar es veu desactivat (#1310, [ENC-151](../diari-de-construccio/ENC-151r.md)).
- «Cerca-ho tot» entén sinònims («cobrar» porta a «Pagaments»), i l'administrador en pot afegir (#1307, [ENC-153 (c)](../diari-de-construccio/ENC-153c.md)).
- A l'editor de la web, un «+» entre els blocs obre un tauler amb cercador, i hi ha tres seccions ja fetes (#1323, [ENC-160](../diari-de-construccio/ENC-160.md)).
- Els blocs de la web s'arrosseguen sobre la pàgina, i una secció es fa d'una, dues o tres columnes (#1340 i #1345, [ENC-162](../diari-de-construccio/ENC-162-pantalla.md)).
- A l'editor de la web, «Desfés» i «Refés» recorden fins a 1.000 passos; abans, 50 (#1336, [ENC-158](../diari-de-construccio/ENC-158.md)).
- El calendari del club, amb els dies festius marcats, surt a tots els formularis on es programa un dia (#1339, [ENC-170 (c)](../diari-de-construccio/ENC-170c.md)).
- El projecte d'un document de recerca es pot canviar o treure (#1313, [ENC-181](../diari-de-construccio/ENC-181.md)).
- `Esc` ja no tanca una finestra sense preguntar si s'hi ha marcat una casella o triat alguna cosa (#1347, [retocs](../diari-de-construccio/ENC-134-retocs-pantalla.md)).
- Una pestanya acabada de fixar ja no es desfixa sola a la pantalla (#1315).

**Canvis de com funciona**
- L'inici ja no té les targetes del menú, per a cap perfil: el menú és a la barra lateral (#1306, [ENC-154](../diari-de-construccio/ENC-154c.md)).
- Una activitat sense ningú inscrit ensenya el «Marge previst si s'omple», amb els ingressos i els costos de totes les places. En un curs, el material compta només els dies amb pràctica (#1294, [ENC-180 (b)](../diari-de-construccio/ENC-180b.md)).
- Si a un participant li calen dues unitats d'un material, l'activitat no es pot tancar amb una de sola, tret que qui porta el material marqui «No li cal res més» (#1300, [ENC-180 (c)](../diari-de-construccio/ENC-180c.md)).
- Si dues persones omplen alhora els resultats de medi ambient, la segona ja no esborra els de la primera: l'app l'avisa i no perd el que havia escrit (#1293, [ENC-180 (d)](../diari-de-construccio/ENC-180d.md)).
- «Cerca-ho tot» troba els pagaments i les llicències amb el mateix permís que els seus llistats. El nom de qui paga continua demanant el permís de veure els socis (#1313, [ENC-181](../diari-de-construccio/ENC-181.md)).
- L'avís de marge baix també es mira en tancar les inscripcions (#1313, [ENC-181](../diari-de-construccio/ENC-181.md)).
- Hi ha cinc ajustos nous: els trams dels pendents, el descans i el màxim de sessions d'un instructor, quant es guarda la seva disponibilitat i quants casos calen per dir quant triga un tràmit (#1315).

**Coses que s'han apagat o encès**
- El cobrament del material continua apagat, amb les regles noves a punt: d'un curs, el material del club no es cobra; una peça que no s'ha fet servir no es paga, i un convidat rep un sol correu amb tots els càrrecs (#1300 i #1301, [ENC-180 (c2)](../diari-de-construccio/ENC-180c2.md)).
- El text dels comentaris d'una persona surt a la seva exportació amb notes, si algú l'ha revisat (#1293), també el dels comentaris retirats (#1313, [ENC-181](../diari-de-construccio/ENC-181.md)). També apagat.
- La resolució antiga d'un ajut es destrueix passat el termini legal; la vigent, mai (#1293). També apagat.

## 29/12/2026

**Funcions noves**
- «Com va»: a l'inici, cada persona veu en quin pas és la seva alta, la seva llicència, el seu curs o la seva activitat, què falta i si li toca pagar. També surt en acabar «Fer-se soci» i a la pàgina de l'activitat on ja té plaça (#1231, #1233, #1236, #1247 i #1255, [ENC-172 (a)](../diari-de-construccio/ENC-172a.md)).
- «Calendari», a Activitats: tot el que hi ha programat, per setmana, per dia o en quatre setmanes. Marca si un instructor, un lloc o una peça de material fan falta a dos llocs alhora. L'instructor hi veu només les seves classes (#1238, #1239, #1244 i #1253, [ENC-165 (a)](../diari-de-construccio/ENC-165a1.md)).
- Si un instructor falta, des del calendari es canvia de cop qui dona les seves classes d'aquell dia. L'app només proposa qui és lliure i pot fer-les, i avisa tothom (#1243, [ENC-165 (b)](../diari-de-construccio/ENC-165b1.md)).
- Una activitat es pot canviar de data arrossegant-la al calendari. Abans de desar, l'app diu què passarà: quines classes es mouen, a quants inscrits s'avisarà i si hi ha cap xoc (#1245, [ENC-165 (c)](../diari-de-construccio/ENC-165c2.md)).
- Cada activitat de medi ambient té la pestanya «Impacte ambiental», amb els resultats i un fil de comentaris on es poden adjuntar documents, fulls de càlcul, fotos i PDF. Es guarden xifrats i sense la ubicació de les fotos (#1230, #1234, #1248, #1257 i #1258, [ENC-146 (b)](../diari-de-construccio/ENC-146c.md)).
- Hi ha tipus d'activitat nous: conferència, reunió, assemblea i fira. Per a cada tipus es diu si és de busseig, si té inscripció, si té preu, si és de medi ambient i si surt a la web (#1232, #1235 i #1246, [ENC-142 (a)](../diari-de-construccio/ENC-142a.md)).
- El club pot afegir les dades que li calguin a les activitats o als resultats de medi ambient, sense programar res: per exemple, «Superfície netejada», en m². Es creen al catàleg de cursos, a «Dades pròpies». Els nombres i els imports se sumen sols a «Medi ambient» i surten al fitxer que es descarrega. No surten mai a la web (#1260, #1261 i #1262, [ENC-164](../diari-de-construccio/ENC-164.md)).
- El material de cada activitat surt d'una llista amb nom, com «MINKA». Cada línia diu si és obligatori i quants en calen, i una llista pot partir d'una altra. Substitueix el «material típic» (#1271, #1272 i #1273, [ENC-148](../diari-de-construccio/ENC-148.md)).
- La fitxa d'una activitat de busseig té la pestanya «Material»: una graella amb tots els participants, on es veu què porta cadascú i què falta. S'hi assigna, un a un o tots de cop, es lliura i es retorna (#1277 i #1278, [ENC-150 (b)](../diari-de-construccio/ENC-150b.md)).
- Qui s'ha inscrit pot canviar el material que va demanar fins a uns dies abans. Després, ho fa qui porta el material (#1281, [ENC-150 (c)](../diari-de-construccio/ENC-150c.md)).
- «Costos i preus»: el tresorer o el responsable de material canvien, amb un motiu, què costa el material d'una activitat i què en paga el participant. L'app avisa si el club hi perd (#1284 i #1285, [ENC-151 (b)](../diari-de-construccio/ENC-151b2.md)).
- El material del club pot tenir un preu d'ús per dia, de soci i de no soci. De moment no es cobra (#1280, [ENC-151 (a)](../diari-de-construccio/ENC-151a.md)).

**Millores de la interfície**
- El menú separa «Cursos» i «Activitats», i cada un té el seu llistat. Els reforços per decidir també tenen el seu (#1237 i #1241, [ENC-143](../diari-de-construccio/ENC-143.md)).
- La inscripció presencial es fa en quatre passos: persona, material, opcions i resum. No es desa res fins al final, i serveix igual per a un soci, un no soci o un menor amb el seu representant (#1240, #1242 i #1256, [ENC-144 (b)](../diari-de-construccio/ENC-144b.md)).
- «Medi ambient» té tres pestanyes: resultats, projectes i documents. Els resultats es busquen, es filtren per dates, se sumen per projecte i es descarreguen en un fitxer (#1251 i #1252, [ENC-147 (a)](../diari-de-construccio/ENC-147.md)).
- En crear una activitat, el formulari només demana el que toca al seu tipus: una reunió no demana ni preu ni places (#1249 i #1254, [ENC-142 (b2)](../diari-de-construccio/ENC-142b2.md)).
- El tresorer pot obrir el rebut des de la fitxa del pagament (#1227, [ENC-179 (b)](../diari-de-construccio/ENC-179b.md)).
- En imprimir una pantalla d'administració ja no surt el menú (#1229, [ENC-144](../diari-de-construccio/ENC-144.md)).
- El menú «Material» té una entrada per a cada cosa, i «Tarifes i plantilles» desapareix. El «Catàleg de material» reuneix els tipus, el cost i el preu en una sola taula, i la tarifa nova d'un centre s'escriu a la mateixa taula (#1276 i #1283, [ENC-152](../diari-de-construccio/ENC-152.md)).

**Canvis de com funciona**
- Amb un pagament «a revisar», ja no s'envia el recordatori de la quota ni cap enllaç per pagar (#1227, [ENC-179 (b)](../diari-de-construccio/ENC-179b.md)).
- No es pot apuntar un pagament a mà si l'extracte del banc ja porta una transferència d'aquell càrrec per decidir (#1227, [ENC-179 (b)](../diari-de-construccio/ENC-179b.md)).
- Un paquet de justificació d'un ajut que ja no és vàlid no es pot descarregar, i l'import d'una despesa no pot baixar del que ja s'ha posat en un ajut (#1223, [ENC-179 (c)](../diari-de-construccio/ENC-179c.md)).
- La caducitat d'una llicència que algú escriu no pot ser d'aquí a més de 10 anys. L'administrador pot canviar aquest màxim (#1228, [ENC-179 (a)](../diari-de-construccio/ENC-179a.md)).
- Si a un no soci li ha caducat la invitació per crear el compte i es torna a inscriure, en rep una altra (#1228, [ENC-179 (a)](../diari-de-construccio/ENC-179a.md)).
- A la fitxa d'una persona surten també les inscripcions cancel·lades i les caducades (#1228, [ENC-179 (a)](../diari-de-construccio/ENC-179a.md)).
- Una activitat conserva el seu departament encara que s'hagi desactivat (#1228, [ENC-179 (a)](../diari-de-construccio/ENC-179a.md)).
- Si es treu un lloguer que el centre ja tenia a la llista, l'app recorda que s'ha d'avisar el centre fins que s'envia la llista nova (#1228, [ENC-179 (a)](../diari-de-construccio/ENC-179a.md)).
- Qui no pot veure les dades dels socis ja no llegeix el número de soci als pagaments del carnet físic (#1227, [ENC-179 (b)](../diari-de-construccio/ENC-179b.md)).
- L'edat mínima d'una activitat es comprova també al taulell, encara que la persona ja tingui fitxa (#1250, [ENC-144 (c)](../diari-de-construccio/ENC-144c.md)).
- L'avís d'un pagament anul·lat arriba només a qui porta aquella activitat (#1255, [ENC-172 (d)](../diari-de-construccio/ENC-172d.md)).
- Els PDF de la web surten sense la ubicació de les fotos també quan una foto en porta una altra d'amagada. Pujar-ne continua apagat (#1259, [ENC-065 (b)](../diari-de-construccio/ENC-065b.md)).
- Als resultats de medi ambient, «1.250» quilos ja es desen com a 1.250. Abans, el punt es llegia com una coma i en quedaven 1,25. Els resultats que ja hi havia no canvien sols: si algun es va escriure amb punt, cal mirar-lo (#1262, [ENC-164](../diari-de-construccio/ENC-164.md)).
- El registre d'activitat diu el nom de cada dada pròpia i el valor que tenia aquell dia (#1263, [ENC-164](../diari-de-construccio/ENC-164.md)).
- El cost de material previst d'una activitat es calcula sol, amb el que cadascú té assignat o necessita. Ja no s'escriu a mà, i si falta algun cost, ho diu (#1274 i #1275, [ENC-149](../diari-de-construccio/ENC-149.md)).
- En inscriure's, s'ha de dir si es porta o es necessita cada material obligatori; l'opcional es demana només si es vol (#1273, [ENC-148](../diari-de-construccio/ENC-148.md)).
- «Busseig» és la llista de material de sortida de les activitats de busseig. En canviar el tipus d'una activitat, un avís diu si el material ha canviat (#1279, [ENC-148 (c)](../diari-de-construccio/ENC-148c.md)).

**Coses que s'han apagat o encès**
- Cobrar al participant el material del club, a més del llogat: fet i apagat. Falten els preus i el sí de la junta i del tresorer (#1282, [ENC-151 (a, 2)](../diari-de-construccio/ENC-151a2.md)).
- Si el preu del material d'algú puja, l'ha d'acceptar abans de pagar-lo; si no, val el d'abans. Fet i apagat, amb el mateix interruptor (#1286 i #1287, [ENC-151 (b, 3)](../diari-de-construccio/ENC-151b3.md)).

## 28/12/2026

**Funcions noves**
- «Calendari del club», a Ajustos: la secretaria i l'administrador hi apunten els festius i els dies que el club tanca, un a un o enganxant-hi una llista. D'entrada és buit (#1189, [ENC-170](../diari-de-construccio/ENC-170.md)).
- En posar una data a una activitat o a una sessió, a sota s'hi llegeix quin dia de la setmana és i si és festiu, i es pot obrir un calendari amb el que ja hi ha programat. Si es desa un dia festiu o tancat, l'app avisa, però no ho impedeix (#1191 i #1192, [ENC-170 (camp)](../diari-de-construccio/ENC-170-camp.md) i [ENC-170 (avís)](../diari-de-construccio/ENC-170-avis.md)).
- «Afegeix sessions que es repeteixen»: per a un curs de cada dimarts, l'app proposa totes les dates, se salta els festius i els dies que el club tanca, i les desa de cop. Els inscrits reben un sol avís (#1197, [ENC-170 (sèries)](../diari-de-construccio/ENC-170-series.md)).
- «Mode consulta»: si una pantalla només la pots mirar, ho diu a dalt, amb els rols que hi poden fer canvis (#1195, [ENC-132 (c)](../diari-de-construccio/ENC-132c.md)).
- Qui no és soci ja té fitxa: les seves dades, el compte, les activitats, els pagaments, les llicències i les titulacions. Cadascú hi veu només el que li toca; el responsable de cursos, només la gent de les seves activitats (#1211 i #1214, [ENC-138 (b)](../diari-de-construccio/ENC-138b.md) i [ENC-138 (c)](../diari-de-construccio/ENC-138c.md)).
- «Fes-lo soci»: des d'aquesta fitxa s'obre l'alta ja omplerta. La persona és la mateixa i no perd cap inscripció ni cap pagament. «Edita les dades» en corregeix les errades (#1214, [ENC-138 (c)](../diari-de-construccio/ENC-138c.md)).
- Cada llicència pot tenir els seus documents: la foto, un carnet d'una altra agència o un justificant. Els puja el soci o la secretaria, es guarden xifrats i s'esborren sols un any després que caduqui la llicència (#1207, #1208, #1210 i #1212, [ENC-134 (a)](../diari-de-construccio/ENC-134a.md) i [ENC-134 (b)](../diari-de-construccio/ENC-134b.md)).
- Qui no és soci i s'inscriu al taulell rep sol un correu per crear el seu compte. L'enllaç per pagar li continua arribant com sempre (#1213, [ENC-140 (a)](../diari-de-construccio/ENC-140a.md)).

**Millores de la interfície**
- La conciliació del banc explica com es fa, en tres passos: el que diu el banc, el que proposa la plataforma i el que confirmes tu. I la fitxa del soci diu quin mètode de pagament té i porta al seu mandat (#1193, [ENC-132](../diari-de-construccio/ENC-132.md)).
- Més llistats de diners es poden buscar, filtrar per dates i ordenar: els moviments, la conciliació, els mandats, les remeses, els retornats i les devolucions, que ara són una sola taula (#1176, #1186 i #1188, [ENC-121a](../diari-de-construccio/ENC-121a.md), [ENC-121a2](../diari-de-construccio/ENC-121a2.md) i [ENC-121a3](../diari-de-construccio/ENC-121a3.md)).
- El nom d'un soci porta a la seva fitxa també des de les remeses, els retornats, les devolucions, la conciliació i el pagament a mà, a qui la pot obrir (#1190, [P-1293](../diari-de-construccio/P-1293.md)).
- Al mòbil, la barra de l'àrea del soci recorda on eres: cada botó torna a la pantalla i al punt on l'havies deixat, hi ha una fletxa per tornar enrere, i avisa abans de perdre un formulari a mitges (#1194, [ENC-174](../diari-de-construccio/ENC-174.md)).
- A l'editor de la web, el botó de negreta, cursiva o llista que és posat es veu marcat, i la vista prèvia comença amb la mida del mòbil (#1198, [ENC-159d](../diari-de-construccio/ENC-159d.md)).
- Cada xifra del dashboard obre el seu llistat ja filtrat, amb el mateix nombre: els impagats, les llicències per renovar, les places lliures, els ajuts que tanquen, les despeses sense factura… (#1196 i #1199, [ENC-129 (a)](../diari-de-construccio/ENC-129a.md) i [ENC-129 (b)](../diari-de-construccio/ENC-129b.md)).
- El calendari per triar una data ensenya cada dia en una casella, amb els festius, els dies tancats i el nom de l'activitat (#1201, [ENC-170 (estil)](../diari-de-construccio/ENC-170-estil.md)).
- Als llistats, un avís diu si hi ha filtres triats que encara no s'han aplicat. A la fitxa d'un pagament, l'hora de cada pas surt en una columna (#1200, [ENC-120 (d)](../diari-de-construccio/ENC-120d.md)).
- El llistat de «No socis» es busca, es filtra i s'ordena com el de socis, i diu quan es va apuntar cadascú i què té per pagar (#1205, [ENC-138 (a)](../diari-de-construccio/ENC-138a.md)).
- «Enllaços de convidat» ara es diu «Pagaments de persones sense compte» i és a «Cobraments». Qui paga amb un enllaç veu, en acabar, com crear el compte (#1216, [ENC-140 (b)](../diari-de-construccio/ENC-140b.md)).
- Als subscriptors del butlletí es pot veure qui encara no ha confirmat el correu, i un correu porta a la fitxa de qui el fa servir. Continua apagat, com el butlletí (#1206, [ENC-139](../diari-de-construccio/ENC-139.md)).
- A la barra de filtres, el botó «Filtra» ja no cau sol a una altra línia i cap opció no surt tallada (#1209, [ENC-120 (filtres)](../diari-de-construccio/ENC-120-filtres.md)).
- Els apartats plegats s'obren amb el contingut que baixa. Aquest gest i un altre per a les finestres esperen el sí del propietari (#1204, [ENC-157 (gestos)](../diari-de-construccio/ENC-157-gestos.md)).
- Retocs: el mes del calendari és més ample, cada sessió repetida va en una fila, i la pàgina de documents ensenya la icona, qui ha pujat cada un i quan caduca la llicència (#1203 i #1215, [ENC-170 (retocs)](../diari-de-construccio/ENC-170-retocs.md) i [ENC-134 (retocs)](../diari-de-construccio/ENC-134-retocs.md)).
- La fitxa d'un no soci diu a dalt si encara no té compte, amb el botó per convidar-lo, i quant té per pagar (#1218, [ENC-138 (retocs)](../diari-de-construccio/ENC-138-retocs.md)).

**Canvis de com funciona**
- Les «llicències per renovar» del dashboard ja no compten les que encara no han començat, i el nombre pot baixar (#1196, [ENC-129 (a)](../diari-de-construccio/ENC-129a.md)).
- La secretaria també pot veure els no socis. El telèfon i l'adreça tenen un permís a part (#1205, [ENC-138 (a)](../diari-de-construccio/ENC-138a.md)).
- El fitxer de subscriptors porta només les files filtrades, i mai qui no ha confirmat el correu (#1206, [ENC-139](../diari-de-construccio/ENC-139.md)).
- Si es canvia el correu d'una persona, la invitació que tenia per crear el compte deixa de valer (#1213, [ENC-140 (a)](../diari-de-construccio/ENC-140a.md)).

**Coses que s'han apagat o encès**
- Encesa: la invitació per crear el compte a qui no és soci. L'administrador la pot apagar a Ajustos (#1213, [ENC-140 (a)](../diari-de-construccio/ENC-140a.md)).
- Apagada: demanar la còpia del DNI per a una llicència o una homologació. És a punt, però ningú no la demana fins que se sàpiga si la federació l'exigeix (#1207 i #1212, [ENC-134 (a)](../diari-de-construccio/ENC-134a.md) i [ENC-134 (b)](../diari-de-construccio/ENC-134b.md)).
## 27/12/2026

**Funcions noves**
- Els avisos llegits es poden treure de la safata, un a un o tots de cop. Un ajust, apagat d'entrada, fa que s'esborrin sols al cap d'uns dies; els que no s'han llegit no s'esborren mai (#1147, [ENC-127](../diari-de-construccio/ENC-127.md)).
- Una activitat es pot duplicar des de la seva fila al llistat, sense entrar a la fitxa: es tria la data d'inici i s'obre l'esborrany nou (#1150, [ENC-125](../diari-de-construccio/ENC-125.md)).
- Una homologació es porta pas a pas: demanada, enviada a la federació i resolta, amb qui i quan ha fet cada pas i només el botó que toca. Un filtre ensenya les que fa massa dies que són a la federació; els dies es canvien als ajustos (#1148 i #1154, [ENC-135](../diari-de-construccio/ENC-135.md)).
- Una alta es pot aprovar o rebutjar des de la seva fitxa. I una alta ja resolta es pot tornar a obrir per veure com va acabar, sense les dades de la persona (#1135, [ENC-136](../diari-de-construccio/ENC-136.md)).
- A l'editor de la web, un bloc es pot copiar i enganxar, també en una altra pàgina, i si es perd la connexió el canvi es pot tornar a enviar (#1141, [ENC-158](../diari-de-construccio/ENC-158.md)).
- Cada pagament té la seva fitxa: què és, qui l'ha fet, tots els passos amb l'hora i els altres intents, amb els botons per revisar-lo, reenviar l'enllaç o tornar els diners (#1167 i #1169, [ENC-131](../diari-de-construccio/ENC-131.md)).
- «Altes» té un «Historial»: totes les altes aprovades i rebutjades, amb el nom, per veure com va acabar cada una. Les baixes d'activitat també en tenen (#1174 i #1177, [ENC-136](../diari-de-construccio/ENC-136-historial.md) i [ENC-121 (b)](../diari-de-construccio/ENC-121-b.md)).
- «Afegeix-ne un de nou»: si en un formulari falta un lloc, un centre, un tipus de material, un departament o un altre element d'una llista, es crea allà mateix i queda triat, sense perdre el que s'havia escrit. Només ho pot fer qui pot canviar aquella llista (#1172 i #1180, [ENC-126](../diari-de-construccio/ENC-126.md)).

**Millores de la interfície**
- «Altes pendents» fa servir tota l'amplada de la pantalla: una taula que s'ordena per persona, tipus o data, amb «Aprova» i «Rebutja» a cada fila (#1146, [ENC-124](../diari-de-construccio/ENC-124.md)).
- A l'editor de la web, triar, moure, amagar o desfer un bloc ja no torna a carregar la pàgina. Cada bloc té un nom curt i una icona, i els camps són en dues pestanyes, «Contingut» i «Aspecte» (#1138, [ENC-158](../diari-de-construccio/ENC-158.md)).
- Els noms de les persones i els títols de les activitats porten a la seva fitxa des dels mandats, els pagaments, les quotes, les llicències i les sol·licituds de baixa, a qui la pot obrir (#1145, [ENC-122](../diari-de-construccio/ENC-122.md)).
- Els imports s'escriuen i es veuen en euros a tot arreu («45», «45,5» o «1.234,50»), i un preu de zero diu «Gratuït» (#1140 i #1158, [ENC-163](../diari-de-construccio/ENC-163.md) i [ENC-163 (b)](../diari-de-construccio/ENC-163b.md)).
- Les accions delicades es confirmen en una finestra: desapuntar-se, demanar la baixa, cancel·lar una activitat, anul·lar un càrrec o treure un rol. I si es tanca una finestra amb text escrit, pregunta abans de perdre'l (#1143 i #1156, [ENC-169](../diari-de-construccio/ENC-169.md) i [ENC-169 (retocs)](../diari-de-construccio/ENC-169b.md)).
- Les pantalles ja no diuen «no soci»: ara hi ha «Usuaris» (abans «Persones sense fitxa de soci»), «Preu general» i «Oberta a usuaris» (#1159, [ENC-137](../diari-de-construccio/ENC-137.md)).
- Els botons ja no acaben en «…», i hi ha a punt les peces comunes per als llistats i les fitxes que vindran (#1136, [ENC-119](../diari-de-construccio/ENC-119.md)).
- A «Pantalles en construcció» es poden comparar tres dissenys nous amb l'original, a l'espera que el propietari digui quins vol (#1149, [ENC-157](../diari-de-construccio/ENC-157.md)).
- Retocs a les homologacions («enviada» en lloc de «tramitada») i altres detalls trobats en revisar el lot (#1155).
- El llistat de socis i el de pagaments es busquen, es filtren per dates i s'ordenen clicant el títol de cada columna. Tant se val si s'escriu amb accents o sense, i el fitxer que es baixa porta el que s'ha buscat (#1170, #1171 i #1173, [ENC-120](../diari-de-construccio/ENC-120.md) i [ENC-120 (c)](../diari-de-construccio/ENC-120c.md)).
- També els cursos i sortides, les homologacions, les baixes, les llicències, l'inventari, les revisions, els missatges de contacte, els subscriptors i el registre d'activitat (#1177, #1179, #1181, #1183 i #1184, [ENC-121 (b)](../diari-de-construccio/ENC-121-b.md), [ENC-121 (b), llicències](../diari-de-construccio/ENC-121-b-llicencies.md), [ENC-121 (c)](../diari-de-construccio/ENC-121c.md) i [ENC-121 (c), registre](../diari-de-construccio/ENC-121c3.md)).
- La fitxa del soci és més curta: cada apartat és plegat, amb un resum, i s'obre quan cal. Hi surten també les activitats i els pagaments, a qui els pot veure (#1175, #1178 i #1182, [ENC-123](../diari-de-construccio/ENC-123.md) i [ENC-123 (c)](../diari-de-construccio/ENC-123c.md)).
- A l'editor de la web, els textos s'escriuen directament sobre la pàgina, amb una barra petita per posar negreta, cursiva, enllaços i llistes (#1160 a #1162, [ENC-159](../diari-de-construccio/ENC-159.md)).
- Al final, qui no té fitxa de soci torna a dir-se «no soci» a tot arreu: «No socis», «Preu no soci» i «Oberta a no socis». «Usuari» és qualsevol persona amb compte (#1185, [ENC-137 (b)](../diari-de-construccio/ENC-137b.md)).
- A «Pantalles en construcció», els recursos de disseny es veuen moguts, tal com serien. El propietari n'ha acceptat tres (#1164, [ENC-157](../diari-de-construccio/ENC-157.md)).
- Les finestres d'afegir i la fitxa d'un pagament marquen la seva entrada al menú (#1187, [ENC-126 (c)](../diari-de-construccio/ENC-126c.md)).

**Canvis de com funciona**
- L'administrador té d'entrada tots els permisos que es poden editar. Per tant, també pot fer la feina de diners del tresorer (conciliar, tornar diners, registrar un pagament a mà), menys les remeses (#1139, [ENC-130](../diari-de-construccio/ENC-130.md)).
- Cada vegada que es tornen diners cal un codi nou del mòbil, i ningú no pot tornar, descartar ni anul·lar un càrrec seu (#1151, [T-096](../diari-de-construccio/T-096-devolucions.md)).
- El dashboard ensenya les xifres exactes, també les petites. Abans les amagava o les arrodonia; els dos ajustos que ho regulaven ja no hi són (#1142, [ENC-128](../diari-de-construccio/ENC-128.md)).
- «Afegeix una llicència», a la fitxa del soci, demana el tipus d'una llista, el número i la caducitat, i la llicència compta de seguida per a les activitats (#1137, [ENC-133](../diari-de-construccio/ENC-133.md)).
- A l'editor de la web, «Desfés» ja no pot desfer el canvi d'una altra persona, i el que s'escriu mentre s'està desant no es perd (#1165 i #1168, [ENC-158](../diari-de-construccio/ENC-158.md)).

## 24/12/2026

**Funcions noves**
- «Recalcula el marge»: quan es torna a obrir un període per corregir un error, el tresorer i l'administrador poden recalcular el marge d'una activitat des de la seva fitxa. El marge d'abans es conserva, i el que va entrar tard es veu a part (#1089, [ENC-089](../diari-de-construccio/ENC-089.md)).
- Un patrocini o un donatiu es pot lligar a una activitat, i llavors compta al seu marge. Un ajut, mai (#1088, [ENC-088](../diari-de-construccio/ENC-088.md)).
- Una factura o un patrocini que arriba quan el marge de l'activitat ja és tancat s'hi pot lligar igualment. Cal marcar una casella: el marge tancat no canvia i l'import surt a part, com a ajust posterior (#1097, [ENC-096](../diari-de-construccio/ENC-096.md)).
- L'informe per departament té una línia nova, «Ajustos posteriors», amb el que entra per a una activitat que ja era tancada: una devolució, una comissió, una factura tardana o una anul·lació. I repartir una factura vella ja no canvia l'informe del mes que es va pagar (#1095, [ENC-094](../diari-de-construccio/ENC-094.md)).
- El tresorer pot anul·lar, amb un motiu, un càrrec que ja no s'ha de pagar perquè allò que pagava s'ha cancel·lat. Surten a «Devolucions», a part (#1115, [ENC-103](../diari-de-construccio/ENC-103.md)).
- Si un alumne no paga una classe de reforç, el tresorer en pot anul·lar el càrrec des del marge de l'activitat, amb un motiu. Abans, aquell càrrec no deixava tancar el curs (#1116, [ENC-104](../diari-de-construccio/ENC-104.md)).
- Un projecte de medi ambient es pot donar per acabat, i tornar-lo a obrir, des del catàleg de cursos. Acabat, ja no surt a les sortides noves; les que ja el tenien no canvien (#1109, [ENC-108](../diari-de-construccio/ENC-108.md)).
- «Treu-la»: una peça assignada per error a un participant es pot treure, amb un motiu, mentre no se li ha donat. Si és llogada, la pantalla diu si s'ha d'avisar el centre (#1126, [ENC-116](../diari-de-construccio/ENC-116.md)).
- Quan el tresorer revisa un pagament i no s'havia cobrat, qui paga una quota, una llicència o un reforç rep un correu nou, «Ja pots tornar a pagar». El text es pot canviar des de l'app (#1128, [ENC-118](../diari-de-construccio/ENC-118.md)).

**Millores de la interfície**
- Quan es demana o es valida una baixa, la pantalla diu que també s'esborra la targeta guardada. I si una quota l'ha retornada el banc, el missatge diu on s'ha de decidir què se'n fa (#1090, [ENC-090](../diari-de-construccio/ENC-090.md)).
- El NIF del club és el mateix al carnet, als rebuts i als textos legals. Abans n'hi havia dos de diferents (#1106, [ENC-100](../diari-de-construccio/ENC-100.md)).
- Mentre el tresorer revisa un pagament, «Paga ara» ja no surt enlloc: s'hi llegeix «No tornis a pagar» (#1127, [ENC-115](../diari-de-construccio/ENC-115.md)).
- A la fitxa d'un ajut, un ingrés anul·lat hi surt com a «Anul·lat» (#1129, [ENC-117](../diari-de-construccio/ENC-117.md)).
- La pàgina per anul·lar un reforç que no s'ha pagat marca «Cursos i sortides» al menú, que és d'on s'hi arriba (#1125, [ENC-114](../diari-de-construccio/ENC-114.md)).

**Canvis de com funciona**
- El tresorer i la junta reben un correu i un avís a la safata quan una activitat té un preu diferent de l'estàndard, també si és un esborrany (#1087, [ENC-087](../diari-de-construccio/ENC-087.md)).
- Una peça de material que és de baixa, en revisió o amb la revisió vençuda surt marcada al material de l'activitat i no es pot lliurar (#1086, [ENC-086](../diari-de-construccio/ENC-086.md)).
- El marge d'una activitat compta també les classes de reforç pagades. I a l'informe per departament, un ingrés anul·lat ja no hi continua sumant (#1088, [ENC-088](../diari-de-construccio/ENC-088.md)).
- Una quota que potser ja s'ha pagat no es torna a cobrar sola: si té un pagament per revisar o una transferència per confirmar, no entra a la remesa ni es cobra amb la targeta guardada. I si s'anul·la una remesa, els avisos que encara no havien sortit ja no s'envien (#1091, [ENC-091](../diari-de-construccio/ENC-091.md)).
- Si algú s'inscriu o paga mentre s'està cancel·lant una activitat, la inscripció també queda cancel·lada i el tresorer rep la proposta per tornar-li els diners (#1092, [ENC-092](../diari-de-construccio/ENC-092.md)).
- En tancar un període, la llista de control demana tancar també les activitats cancel·lades que tenen algun diner, encara que siguin d'un mes anterior. I mentre un període és reobert, una despesa repartida a l'activitat equivocada es pot corregir (#1093, [ENC-093](../diari-de-construccio/ENC-093.md)).
- Si algú sense permís prova d'obrir una pantalla dels ajuts, queda apuntat al registre d'activitat (#1090, [ENC-090](../diari-de-construccio/ENC-090.md)). També si prova de fer una acció a la fitxa d'una sol·licitud (#1101, [ENC-098](../diari-de-construccio/ENC-098.md)).
- Si canvien les dates d'una activitat, el material del club que hi era assignat passa als dies nous, també el que ja s'ha lliurat. Si una peça ja és en una altra activitat, s'ha de tornar a assignar o, si ja s'havia lliurat, recollir-la i donar-ne una altra; qui canvia les dates ho veu en desar (#1096, [ENC-095](../diari-de-construccio/ENC-095.md)).
- En cancel·lar un curs o una inscripció, les classes de reforç també es cancel·len: el que no s'ha pagat s'anul·la, i del que s'ha pagat el tresorer rep una proposta de devolució a part. Si l'alumne es dona de baixa quan ja n'ha fet alguna i no l'ha pagada, la continua devent. La pantalla de baixa diu tot el que ha pagat, curs i reforços, i la devolució que es proposa descompta el que ja s'ha tornat (#1098, [ENC-097](../diari-de-construccio/ENC-097.md)).
- En cancel·lar una llicència pagada, la devolució que es proposa també descompta el que ja s'ha tornat. Si mentrestant se n'ha tornat una altra part, només es torna la resta; i si ja s'ha tornat tot o aquell pagament s'havia desfet, la pantalla de devolucions diu que es descarti la proposta. I si una devolució no s'ha pogut fer i es descarta, es pot tornar a fer des de la proposta. Tot això val també per a les activitats (#1102, [ENC-099](../diari-de-construccio/ENC-099.md)).
- Un ingrés, també el d'un ajut, ja no es pot apuntar amb una data futura (#1101, [ENC-098](../diari-de-construccio/ENC-098.md)).
- Mentre el tresorer revisa un pagament, aquell import no es pot tornar a pagar de cap manera: la pantalla diu «No tornis a pagar: ho revisem» (#1114, [ENC-102](../diari-de-construccio/ENC-102.md)). Si al final no s'havia cobrat, qui paga rep un avís que ja hi pot tornar, i el termini d'una inscripció torna a comptar sencer (#1119, [ENC-112](../diari-de-construccio/ENC-112.md)). Ni aquest avís ni el recordatori d'una transferència no surten mentre un altre cobrament del mateix import és en curs o es revisa (#1121).
- Una inscripció, una classe de reforç o una llicència ja cancel·lada no la pot pagar ningú, encara que se'n desfaci el pagament. I si el tresorer desfà la conciliació d'una transferència, qui porta les inscripcions o les llicències en rep un avís (#1115, [ENC-103](../diari-de-construccio/ENC-103.md)).
- Un alumne amb dos reforços que es dona de baixa només continua devent el que ja ha començat; l'altre s'anul·la. I qui té la mateixa peça de material per a dues activitats la recull un sol cop (#1118, [ENC-110](../diari-de-construccio/ENC-110.md)).
- Si canvien les dates d'una activitat, el material llogat també passa als dies nous, i la pantalla diu quants lloguers s'han de revisar amb el centre. Cancel·lar una sessió deixa lliure el material que tenia previst. I una peça ja lliurada surt «En ús» fins que es retorna (#1110, [ENC-105](../diari-de-construccio/ENC-105.md)).
- Un ajut que dona diners a dos departaments pot justificar les despeses de tots dos (#1108, [ENC-107](../diari-de-construccio/ENC-107.md)).
- En tancar un període, la llista de control ensenya també les activitats fetes de mesos anteriors que encara no s'han tancat (#1107, [ENC-109](../diari-de-construccio/ENC-109.md)).
- El termini legal per conservar la identitat d'una persona esborrada compta ara des de l'últim moviment de diners que hi té a veure, també una anul·lació o una devolució. Abans, alguna s'hauria pogut esborrar massa aviat (#1113, [ENC-101b](../diari-de-construccio/ENC-101b.md)).
- Si s'ha cobrat un import diferent del que tocava, qui ha pagat ho llegeix a la pantalla i sap que no ha de tornar a pagar, i el tresorer veu que abans de tancar-ho ha de tornar o apuntar aquells diners. També val per a un cobrament que arriba tard (#1128, [ENC-118](../diari-de-construccio/ENC-118.md)).
- El tresorer pot apuntar un pagament a mà encara que el soci hagi anunciat una transferència, si el banc no la porta. Si ja la porta, primer s'ha de decidir a «Conciliació» (#1128, [ENC-118](../diari-de-construccio/ENC-118.md)).
- Una sortida es pot editar encara que el seu tipus s'hagi desactivat: conserva el que tenia (#1125, [ENC-114](../diari-de-construccio/ENC-114.md)).
- Si un alumne es dona de baixa devent una classe de reforç ja feta i després la paga, ja no en surt cap proposta de devolució (#1125, [ENC-114](../diari-de-construccio/ENC-114.md)).
- Si canvien les dates d'una activitat, el material propi dels participants també passa als dies nous (#1126, [ENC-116](../diari-de-construccio/ENC-116.md)).
- Abans d'enviar la justificació d'un ajut, l'app torna a mirar cada despesa. Si alguna ha canviat, en diu el número i el motiu i demana preparar-la de nou (#1129, [ENC-117](../diari-de-construccio/ENC-117.md)).

**Coses que s'han apagat o encès**
- Passat el termini legal, l'app també podrà treure els noms que queden a l'extracte del banc i a «Altres ingressos» (#1112, [ENC-101](../diari-de-construccio/ENC-101.md)), i els motius escrits a mà a les quotes, els pagaments i les factures d'una persona esborrada (#1113, [ENC-101b](../diari-de-construccio/ENC-101b.md)). Tot això no es pot desfer i arriba apagat: a producció només s'encén amb el sí escrit del propietari.
- Si es cancel·la un lloguer de material ja pagat, en sortirà una proposta de devolució per al tresorer (#1117, [ENC-106](../diari-de-construccio/ENC-106.md)). El cobrament del lloguer continua apagat.
- Passat el termini legal, l'app també podrà destruir el motiu escrit en excloure una línia del banc, el comprovant d'un pagament apuntat a mà i el document d'un altre ingrés (#1130, [ENC-113](../diari-de-construccio/ENC-113.md)). No es pot desfer i arriba apagat: a producció només s'encén amb el sí escrit del propietari.

## 23/12/2026

**Funcions noves**
- L'inventari de material es pot carregar de cop des d'un full de càlcul. Abans de confirmar-ho, la pantalla ensenya fila per fila què entrarà, què ja hi és i què té algun error (#982 i #983, [ENC-034](../diari-de-construccio/ENC-034.md)). Si no era el que tocava, la càrrega es pot desfer amb un motiu, mentre ningú no hagi fet servir ni canviat cap d'aquelles peces (#989, [ENC-034b](../diari-de-construccio/ENC-034b.md)). Ho poden fer el responsable de material i l'administrador.
- A la fitxa d'un curs del catàleg es tria el nivell oficial que cal tramitar a la federació. Quan s'emet el certificat d'un alumne apte, l'alumne surt sol a «Titulacions i llicències per tramitar» (#1003, [ENC-047](../diari-de-construccio/ENC-047.md)). Abans cal crear els nivells de la FECDAS.
- La secretaria i els altres rols amb el permís poden registrar la llicència federativa que una persona ja té d'una altra banda, des de «Llicències». No té cap cost ni s'ha de tramitar. I al catàleg de cursos es poden afegir i desactivar agències de titulació (#1001, [ENC-045](../diari-de-construccio/ENC-045.md)).
- «Tipus de material»: des de l'inventari es poden afegir tipus nous, canviar-los i desactivar els que ja no es fan servir. Un tipus desactivat ja no es demana a les inscripcions noves (#990, [ENC-039](../diari-de-construccio/ENC-039.md)).
- El material típic es pot canviar per a una sola activitat, des de la seva fitxa, sense tocar la plantilla de les altres. Val per a les inscripcions noves: no canvia el material ja repartit ni cap import (#986, [ENC-036](../diari-de-construccio/ENC-036.md)).
- La secretaria i l'administrador poden retirar el consentiment d'imatges d'un soci que ho demana al club, també si és un menor de 14 anys i ho demana el seu representant. Cal escriure'n el motiu, i les fotos amb menors on surt es retiren soles (#995, [ENC-043](../diari-de-construccio/ENC-043.md)).
- Un menor de 14 a 17 anys, o un soci de menys de 14, s'inscriu a una activitat com sempre, però surt amb la marca «Falta l'autorització» fins que el club registra que té la del pare, la mare o el tutor legal. Sense això no se'l pot marcar com a assistent. Només es desa qui ho ha registrat i quan (#1030, [ENC-054](../diari-de-construccio/ENC-054.md)).
- Quan canvia el material d'una activitat, la seva fitxa avisa que el cost previst ha quedat antic i porta un botó per tornar-lo a calcular. El cost no canvia mai sol (#1031, [ENC-056](../diari-de-construccio/ENC-056.md)).
- El tresorer i l'administrador poden tancar, amb un motiu, una factura que ha fallat i que no s'emetrà. La factura es conserva i ja no atura l'esborrat de les dades d'una persona (#1025, [ENC-051](../diari-de-construccio/ENC-051.md)).
- L'administrador pot canviar des de l'app el text dels correus de pagaments que reben els socis: l'avís abans de cobrar la quota, el mandat, la confirmació d'un pagament o un recordatori. L'import, la data i l'enllaç no es poden treure (#1035, [ENC-018c](../diari-de-construccio/ENC-018c.md)).
- També pot canviar els avisos de pagaments que rep la tresoreria (#1036, [ENC-018c2](../diari-de-construccio/ENC-018c2.md)), i els correus de despeses, marges, ajuts i factures (#1039, [ENC-018e](../diari-de-construccio/ENC-018e.md)).
- «Sol·licituds de baixa»: quan un soci ja no pot cancel·lar sol una activitat, la seva petició arriba a una pantalla on algú la respon, sempre amb un motiu que el soci rep per correu. La poden respondre la secretaria, el tresorer, el responsable de cursos, el president i l'administrador. Si l'activitat era pagada, el tresorer decideix la devolució (#1069 i #1070, [ENC-076](../diari-de-construccio/ENC-076.md)).
- Un soci pot retirar una titulació que va declarar per error, mentre ningú no l'hagi verificat. I qui les verifica la pot rebutjar, amb un motiu que el soci veu. Un ajust nou permet apagar les declaracions; comença encès, com fins ara (#1063, [ENC-075](../diari-de-construccio/ENC-075.md)).
- L'autorització d'un menor registrada per error es pot desfer, amb un motiu, mentre la persona no consti com a assistent (#1059, [ENC-074](../diari-de-construccio/ENC-074.md)).
- El tresorer i l'administrador poden tancar amb una nota un avís del proveïdor de pagaments que no quadra amb cap pagament (#1067, [ENC-070a](../diari-de-construccio/ENC-070a.md)).
- Si una quota no s'ha pogut cobrar, el correu per pagar-la d'una altra manera es pot tornar a enviar des de la fitxa del soci (#1068, [ENC-070b](../diari-de-construccio/ENC-070b.md)).
- Els documents d'una sortida de medi ambient es poden pujar també abans de fer-la, i se'n pot retirar un amb un motiu (#1075, [ENC-078](../diari-de-construccio/ENC-078.md)).
- El tresorer pot anul·lar, amb un motiu, una remesa creada per error o que el banc ha rebutjat sencera. Les quotes tornen a quedar pendents i es poden pagar o posar en una remesa nova. Si ja se n'havia descarregat el fitxer, abans ha de confirmar que el banc no n'ha abonat cap part (#1080, [ENC-081](../diari-de-construccio/ENC-081.md)).

**Millores de la interfície**
- Menú més curt: «Despeses» i «Tarifes i plantilles» són ara una sola entrada cadascuna, amb pestanyes a dins. Cadascú hi veu les mateixes coses que abans (#965, [T-DX-341 i T-DX-342](../diari-de-construccio/T-DX-341-342.md)).
- Al registre d'activitat, els estats, els rols i els consentiments surten amb el seu nom i no amb un codi en anglès; els que quedaven, a les #1000 i #1002. El correu que avisa d'un canvi de preu diu sempre el nom del que ha canviat, i a les pantalles per tornar diners i per anul·lar un pagament hi ha un enllaç per tornar als pagaments (#988, [ENC-038](../diari-de-construccio/ENC-038.md)).
- Al registre d'activitat, les paraules curtes ja no surten partides i els filtres tenen la mateixa alçada; i al material dels participants, els botons ja no es toquen (#963, [T-DX-348](../diari-de-construccio/T-DX-348.md)).
- Al registre d'activitat, totes les accions tenen un nom en català (#1002, [ENC-046](../diari-de-construccio/ENC-046.md)), i els camps, les llistes i els imports s'entenen, amb els imports en euros. A «Material típic», un tipus desactivat surt amb la marca «(desactivat)» (#1000, [ENC-044](../diari-de-construccio/ENC-044.md)).
- Enllaços que faltaven: de «Participants» a les titulacions de cada soci, per al responsable de cursos i sortides; d'«Homologacions» a les titulacions per tramitar; i de l'informe per departament al marge de cada activitat, també per a la junta. Els textos de les pantalles i els missatges d'error ja no porten números de mòdul ni codis interns; en queden pocs, com els títols de la matriu de permisos i dos textos de la web de la demostració (P-1131) (#1001, [ENC-045](../diari-de-construccio/ENC-045.md)).
- Dos enllaços que portaven a «no trobat» només surten a qui hi pot entrar (#1015, [ENC-048](../diari-de-construccio/ENC-048.md)).
- A la fitxa d'un curs del catàleg, si no es tria cap mode de requisits, ara diu quin val: el de l'ajust general. Abans deia «Cap». I als subscriptors del butlletí, el botó diu «Descarrega el CSV», com a la resta de pantalles (#1018, [ENC-049](../diari-de-construccio/ENC-049.md)).
- Al registre d'activitat, els últims camps que sortien en anglès («Role», «Name», «Status») surten en català. I la pantalla d'una remesa ja no ensenya un codi intern (#1020, [ENC-050](../diari-de-construccio/ENC-050.md)).
- A la safata d'avisos, un botó per marcar-los tots com a llegits d'un sol cop (#1028, [ENC-059](../diari-de-construccio/ENC-059.md)).
- Els textos de les pàgines inicials de la web ja no porten codis interns, com «(P-728)» (#1027, [ENC-057](../diari-de-construccio/ENC-057.md)).
- A la pantalla de pagament, si algú deixa a mitges un pagament amb targeta, hi troba «Continua el pagament» i és el mateix pagament, no un de nou (#1062, [ENC-069](../diari-de-construccio/ENC-069.md)).
- El responsable de cursos i l'instructor obren des de «Participants» la fitxa resumida d'una persona, amb les titulacions i els requisits, sense cap dada de contacte. L'instructor, només a les seves sessions. I el llistat de persones sense fitxa de soci ja no barreja alumnes i convidats amb qui administra la plataforma (#1071, [ENC-077](../diari-de-construccio/ENC-077.md)).
- A «Mandats», la tresoreria veu qui té triada la domiciliació però té el mandat caducat, revocat o bloquejat (#1074, [ENC-072](../diari-de-construccio/ENC-072.md)).
- A la web, l'avís legal i la política de galetes comencen dient que el text és provisional, perquè la junta encara no l'ha aprovat. I «Formació i cursos» ensenya els propers cursos amb el preu de cada un, sense cap preu escrit a mà (#1065, [ENC-067](../diari-de-construccio/ENC-067.md)).
- El servei de mapes d'«Obre al mapa» es pot canviar a «Ajustos» (#1075, [ENC-078](../diari-de-construccio/ENC-078.md)).
- Al calendari d'ajuts surten també les convocatòries obertes tot l'any i les sol·licituds que s'han quedat sense responsable. I la justificació diu quina part de l'import concedit porta (#1084, [ENC-085](../diari-de-construccio/ENC-085.md)).
- A la web, quan no hi ha cap activitat, ho diu i convida a subscriure's al butlletí, si és encès (#1082, [ENC-083](../diari-de-construccio/ENC-083.md)).

**Canvis de com funciona**
- Més avisos a la safata, a més del correu: quan el marge previst d'una activitat és massa baix i quan s'acosta un termini d'un ajut (#984, [ENC-035](../diari-de-construccio/ENC-035.md)), i quan una despesa queda fora de la justificació d'un ajut o canvia després d'haver-la enviat (#985, [ENC-035b](../diari-de-construccio/ENC-035b.md)).
- Si la justificació d'un ajut no porta cap despesa, la pantalla ho avisa i cal confirmar-ho abans de generar-la i abans d'enviar-la (#987, [ENC-037](../diari-de-construccio/ENC-037.md)).
- El correu que avisa que s'ha anul·lat una despesa d'una justificació ja enviada diu també l'import (#1015, [ENC-048](../diari-de-construccio/ENC-048.md)).
- Quan un soci demana la baixa d'una activitat fora de termini, la pantalla diu que respondrà el club. Deia que ho faria la secretaria, que no rep la sol·licitud (#1001, [ENC-045](../diari-de-construccio/ENC-045.md)).
- La junta ja no veu els noms de qui participa a una activitat: continua veient quanta gent hi ha i l'horari. La resta de rols hi veuen el mateix que abans (#1026, [ENC-055](../diari-de-construccio/ENC-055.md)).
- Quan un soci es dona de baixa, el permís per cobrar-li la quota pel banc queda anul·lat el mateix dia. Si li queda una quota per pagar, la paga d'una altra manera; i si torna a ser soci, n'ha de signar un de nou (#1044, [ENC-061](../diari-de-construccio/ENC-061.md)).
- El correu que diu que un mandat del banc s'ha revocat ja no diu «Has revocat» quan ho ha fet la tresoreria (#1046, [error-text-mandat-revocat](../diari-de-construccio/error-text-mandat-revocat.md)).
- En duplicar una activitat, la còpia surt amb el cost de material previst ja calculat. Abans sortia sense cost (#1037, [error-duplicar-cost-material](../diari-de-construccio/error-duplicar-cost-material.md)).
- Tres correccions: l'avís del cost de material surt també quan es canvia el tipus d'una sortida; si es marca «No vull rebre informació d'activitats» en inscriure un menor de 14 anys, es desa per al seu representant; i «Falta l'autorització» surt també a la llista de qui encara no ha pagat (#1045, [errors-revisio-23-12](../diari-de-construccio/errors-revisio-23-12.md)).
- Un curs ja no es pot publicar si no té cap sessió. I l'avís que el cost de material ha quedat antic surt també quan canvien les dates o el lloc (#1059, [ENC-074](../diari-de-construccio/ENC-074.md)).
- Qui rep una devolució ho sap per correu i ho veu al rebut (#1068, [ENC-070b](../diari-de-construccio/ENC-070b.md)). Quan es tornen tots els diners d'una quota o es desfà un pagament apuntat a mà, l'estat del soci, la inscripció i la llicència no canvien sols: la plataforma avisa qui ho ha de decidir (#1067, [ENC-070a](../diari-de-construccio/ENC-070a.md)).
- Si arriba una transferència mentre la mateixa persona té un pagament amb targeta obert, el rebut surt sol quan la targeta acaba (#1062, [ENC-069](../diari-de-construccio/ENC-069.md)).
- Conciliació amb el banc: casar una línia a mà demana un motiu, una conciliació desfeta torna a quedar «a revisar» i una liquidació del proveïdor només es confirma amb la seva línia del banc (#1058, [ENC-068](../diari-de-construccio/ENC-068.md)).
- La campanya per signar el mandat del banc envia als socis que encara no tenen compte un enllaç per crear-lo, i després els deixa a «Com pago la quota». Abans els enviava a una pàgina que els demanava entrar (#1074, [ENC-072](../diari-de-construccio/ENC-072.md)).
- Quan un soci es dona de baixa, la targeta que tenia guardada per a les quotes s'esborra el mateix dia (#1073, [ENC-071](../diari-de-construccio/ENC-071.md)).
- En esborrar les dades d'una persona, els motius que algú havia escrit en cancel·lar-li una inscripció o revocar-li el mandat també surten del registre d'activitat. I l'esborrat s'espera si la federació encara li ha d'emetre una llicència (#1055, [ENC-063](../diari-de-construccio/ENC-063.md)).
- Si una part interna de la plataforma falla i ja no es torna a provar, l'administrador rep un correu (#1066, [ENC-073](../diari-de-construccio/ENC-073.md)).
- Quatre correccions: una transferència que arriba tard ja no pot deixar una remesa sense casar amb el banc; la data d'una factura d'una despesa no pot ser futura; la confirmació d'un missatge als inscrits es veu a la mateixa pantalla, sense cap enllaç que porti a «no trobat»; i a l'Inici del tresorer ja no surt «transferències sense rebut», perquè el rebut surt sol (#1077, [ENC-080](../diari-de-construccio/ENC-080.md)).
- Si un soci es dona de baixa mentre el banc li cobra la quota, la baixa tira endavant i la quota espera. Si el banc la cobra, el tresorer decideix si la torna; si no, i vencia després de la baixa, s'anul·la (#1081, [ENC-082](../diari-de-construccio/ENC-082.md)).
- Les places d'una activitat ja no es poden baixar per sota de les ocupades. I si canvien les dates, el lloc, el punt de trobada o el programa d'una activitat publicada, qui hi té plaça rep un correu i un avís (#1082, [ENC-083](../diari-de-construccio/ENC-083.md)).
- Una activitat cancel·lada també es pot tancar econòmicament, amb la seva pèrdua: la factura que el centre de busseig cobra igualment s'hi pot repartir (#1083, [ENC-084](../diari-de-construccio/ENC-084.md)).
- Un ajut per a dos departaments es pot registrar en dos ingressos, un per a cada un. I si qui porta una sol·licitud ja no té cap rol dels ajuts, els avisos van al tresorer (#1084, [ENC-085](../diari-de-construccio/ENC-085.md)).
- Pagar o anul·lar una despesa ja no accepta una data futura (#1080, [ENC-081](../diari-de-construccio/ENC-081.md)).

**Coses que s'han apagat o encès**
- Butlletí, que continua apagat: qui en retiri el consentiment al seu perfil deixarà de rebre'l al moment (#991, [ENC-040](../diari-de-construccio/ENC-040.md)), i si algú canvia el correu amb què entra, el rebrà a l'adreça nova (#992, [ENC-040b](../diari-de-construccio/ENC-040b.md)).
- La destrucció del PDF de les factures d'una persona que ha demanat esborrar les seves dades, quan ja ha passat el termini legal, és feta però arriba apagada fins que es decideixi: no es pot desfer (#993, [ENC-041](../diari-de-construccio/ENC-041.md)).
- Butlletí, que continua apagat: qui l'envia tria a quines preferències arriba («Només les sortides i els cursos», «Un resum al mes»), i qui marca «No vull rebre informació d'activitats» el deixa de rebre (#1032, [ENC-058](../diari-de-construccio/ENC-058.md)).
- Les fotos de la web s'han encès a la demostració i al servidor de proves. A la web de debò continuaran apagades fins que el club ho decideixi (#1027, [ENC-057](../diari-de-construccio/ENC-057.md)).
- Feta però apagada: sis anys després de l'última despesa o factura, el nom i el NIF d'un proveïdor o client que és una persona se substitueixen per una referència (#1040, [ENC-052](../diari-de-construccio/ENC-052.md)).
- Feta però apagada: sis anys després que un mandat del banc deixi de valer, se'n destrueixen el número de compte i el nom del titular (#1041, [ENC-053](../diari-de-construccio/ENC-053.md)).
- Aquestes destruccions no es poden desfer i no s'encendran sense el sí escrit del propietari. Se n'han corregit uns quants casos: per exemple, si en falla una, les altres continuen, i una persona amb més d'una fitxa té un sol termini (#1050, [errors-destruccions-23-12](../diari-de-construccio/errors-destruccions-23-12.md)).
- El propietari ha respost les preguntes que quedaven sobre aquestes destruccions, que continuen apagades. Quan s'encenguin, el nom d'un proveïdor sortirà també del registre d'activitat (#1056, [ENC-064a](../diari-de-construccio/ENC-064a.md)) i es destruiran la factura i el comprovant del banc que el porten a dins; la pantalla hi dirà «Document destruït» (#1057, [ENC-064b](../diari-de-construccio/ENC-064b.md)). Si la despesa és d'un ajut, els sis anys compten des que l'ajut es tanca.
- Feta però apagada, com el cobrament amb targeta guardada: el soci rebrà un correu uns dies abans amb l'import, el dia i la targeta. Sense aquest correu no es cobra (#1073, [ENC-071](../diari-de-construccio/ENC-071.md)).
- Butlletí, que continua apagat: si algú atura el butlletí d'una altra persona des d'un formulari públic, aquella adreça rep un correu que ho diu (#1064, [ENC-066](../diari-de-construccio/ENC-066.md)).
- Facturació, que continua apagada: quan una factura falli, el tresorer i l'administrador en tindran un avís a la safata, i «Rectificatives» dirà per què una devolució no en pot tenir (#1084, [ENC-085](../diari-de-construccio/ENC-085.md)).
- Pujar PDF a la web, que continua apagat: la plataforma en treu el nom de qui l'ha fet abans de desar-lo (#1061, [ENC-065](../diari-de-construccio/ENC-065.md)).

## 22/12/2026

**Funcions noves**
- Una despesa es pot repartir entre activitats: per participants, a parts iguals o a mà. La plataforma proposa els imports i es poden corregir; així el cost arriba al marge de cada activitat (#925, [ENC-009c](../diari-de-construccio/ENC-009c.md)).
- «Informe per departament»: activitats, despeses, ajuts i altres ingressos d'un departament entre dues dates, amb la descàrrega en CSV. El fan el tresorer i l'administrador, i la junta el veu (#929, [ENC-009d](../diari-de-construccio/ENC-009d.md)).
- «Hores de voluntariat»: el tresorer i l'administrador apunten les hores i la funció, sense el nom de la persona (#932, [ENC-009e](../diari-de-construccio/ENC-009e.md)).
- Material: «Centres i tarifes», per editar els centres de busseig i entrar-hi els preus de lloguer (#928, [ENC-022a](../diari-de-construccio/ENC-022a.md)), i «Material típic», per dir què necessita cada participant segons el curs o el tipus de sortida (#930, [ENC-022b](../diari-de-construccio/ENC-022b.md)). Ara ja es pot assignar material llogat a un centre, i la inscripció a una activitat amb material típic demana quin material cal.
- L'administrador pot passar a llicències els registres apuntats a la fitxa dels socis, i desfer-ho. Un cop passades, compten per als requisits d'una activitat (#927, [ENC-012](../diari-de-construccio/ENC-012.md)).
- Un convidat de menys de 14 anys s'inscriu a la seu, amb el nom, el correu i el telèfon del pare, la mare o el tutor i la seva autorització, i és el representant qui rep tots els correus. Des de la web ja no es pot fer: el missatge demana que es posi en contacte amb el club (#959, [ENC-025a](../diari-de-construccio/ENC-025a.md)). Als menors inscrits abans, Participants hi diu «Falta el representant» i es registra a «Gestiona»; mentre hi falta, no reben cap correu ni cap plaça de la llista d'espera (#960, [ENC-025b](../diari-de-construccio/ENC-025b.md)).
- L'administrador pot canviar els textos dels correus de les activitats (#954, [ENC-018a](../diari-de-construccio/ENC-018a.md)), del venciment de la llicència i del càrrec d'un lloguer (#955, [ENC-018b](../diari-de-construccio/ENC-018b.md)) i del contacte i el butlletí de la web (#956, [ENC-018d](../diari-de-construccio/ENC-018d.md)), amb vista prèvia, com els dels socis. Els dels pagaments, les despeses i els ajuts encara no.
- El tresorer i l'administrador poden obrir el PDF d'una factura d'una persona que ha demanat esborrar les seves dades, des de «Dades bloquejades» i dient per què; cada vegada queda al registre (#957, [ENC-023](../diari-de-construccio/ENC-023.md)).
- El tresorer i l'administrador poden tornar a enviar a una persona l'enllaç per pagar que ja havia rebut, des de «Pagaments». Va a la seva adreça de sempre, i l'enllaç d'abans deixa de funcionar (#978, [ENC-032d](../diari-de-construccio/ENC-032d.md)).
- Material: si un centre cobra un lloguer a un preu diferent del de la seva tarifa, es pot apuntar el que ha costat de debò. I si es cancel·la una activitat quan el centre ja tenia la llista, la pantalla recorda que cal avisar-lo (#976, [ENC-032b](../diari-de-construccio/ENC-032b.md)).
- El tresorer veu el registre d'activitat dels ajuts: qui ha fet què i quan. I la junta pot obrir la factura i el comprovant de les despeses lligades a un ajut, des de la sol·licitud (#977, [ENC-032c](../diari-de-construccio/ENC-032c.md)).
- Web: el títol i l'adreça d'una pàgina es poden canviar des de l'editor, i l'adreça d'abans porta a la nova (#972, [ENC-030b](../diari-de-construccio/ENC-030b.md)).

**Millores de la interfície**
- A l'Inici de l'administració, el tresorer veu quants socis són candidats a impagat, amb l'enllaç a la llista on ho decideix (#943, comptador de la #935, [T-DX-344](../diari-de-construccio/T-DX-344.md)), i l'administrador, les peticions d'esborrar dades i els missatges de contacte nous (#944, [T-DX-346](../diari-de-construccio/T-DX-346.md)).
- Als textos dels correus d'«Ajustos», un enllaç llarg ja no fa sortir la pàgina de la pantalla en un mòbil petit (#937, [T-DX-345](../diari-de-construccio/T-DX-345.md)).
- A la llista de participants d'una activitat i al llistat de llicències, el tresorer té un enllaç per registrar a mà el pagament que falta, sense haver-lo de buscar a «Pagaments» (#967, [ENC-027](../diari-de-construccio/ENC-027.md)).
- Les llistes de feina es poden filtrar pel que està pendent: activitats amb reforç per resoldre, sessions passades sense llista, revisions vençudes, material no retornat a temps i pàgines enviades a revisió (#970, [ENC-029](../diari-de-construccio/ENC-029.md)). Que l'Inici ho digui amb un número encara no hi és.
- A l'editor de la web, «Bloc nou» només ofereix els blocs que ara sortirien a la web, i la revisió avisa dels que no hi sortirien (#973, [ENC-030c](../diari-de-construccio/ENC-030c.md)).

**Canvis de com funciona**
- Alguns correus arriben també a la safata d'avisos: la renovació de la quota, l'últim recordatori per triar com es paga, els d'una activitat (inscripció, plaça oferta, recordatori, resultat, certificat…) i, per a qui porta el material, les revisions que vencen (#923, [ENC-004b](../diari-de-construccio/ENC-004b.md)).
- Tres avisos més a la safata: a qui ha demanat una homologació, com va; a qui va acceptar un text legal, que n'hi ha una versió nova (no cal acceptar res), que ara es pot llegir al perfil; i al tresorer i a la junta, cada canvi d'un preu o d'un altre valor de diners, encara que no tinguin cap correu d'avisos posat (#951, [ENC-026](../diari-de-construccio/ENC-026.md)).
- Quan els registres de llicència de la fitxa passen a llicències, no es perd la data de caducitat que havia dit el soci: continua pendent que la secretaria la confirmi (#947, [ENC-028a](../diari-de-construccio/ENC-028a.md)).
- Qui acabava d'entrar ja no torna de vegades a la pantalla d'entrada (#950, [error d'entrada](../diari-de-construccio/error-entrada-service-worker.md)).
- Al servidor de proves, les pantalles «En construcció» només les veu qui té el permís; d'inici, ningú (#952, [ENC-031](../diari-de-construccio/ENC-031.md)).
- Els correus d'una persona de menys de 14 anys amb l'enllaç per pagar i amb la resposta a una petició d'esborrar les dades van al seu representant; i el llistat d'homologacions per a la federació només porta la data de naixement si el descarrega la secretaria o l'administrador (#938, [ENC-019](../diari-de-construccio/ENC-019.md)).
- Les dades de material, d'ajuts i de factures d'una persona surten quan demana les seves dades, i es tracten com toca quan demana esborrar-les. No es pot esborrar qui és responsable d'un ajut obert ni qui té una factura a mig fer (#936, [ENC-021](../diari-de-construccio/ENC-021.md)).
- Els blocs que es comparteixen entre pàgines de la web demanen el mateix permís que el menú i el peu. Amb els permisos d'ara, no canvia res per a ningú (#924, [P-1202](../diari-de-construccio/P-1202.md)).
- Hi ha una sola llista de llicències per confirmar, i una sola xifra a l'Inici. El soci diu quan li caduca la llicència en un sol lloc, «La meva llicència», i ja no pot registrar-ne una altra del mateix tipus si li falta la data de la primera (#968, [ENC-028](../diari-de-construccio/ENC-028.md); #969, [ENC-028b](../diari-de-construccio/ENC-028b.md)).
- A Participants i a Passar llista, només veu la llicència de cada persona qui en té el permís. El tresorer, el responsable de material i la junta ja no la veuen a Participants, ni un responsable de cursos a Passar llista d'una activitat que no porta; l'instructor hi veu només sí o no (#976, [ENC-032b](../diari-de-construccio/ENC-032b.md)).
- Si una publicació programada de la web no es pot fer, qui la va programar en rep un avís, amb el motiu (#971, [ENC-030d](../diari-de-construccio/ENC-030d.md)).
- Prémer dues vegades el botó ja no registra dues vegades el mateix ingrés: ni a «Altres ingressos» (#975, [ENC-032a](../diari-de-construccio/ENC-032a.md)) ni el d'un ajut (#977, [ENC-032c](../diari-de-construccio/ENC-032c.md)). Si un cobrament s'ha anul·lat mentrestant, la llicència ja no surt com a pagada. I el correu del lloguer de material d'un menor de 14 anys, avui apagat, aniria al seu representant (#975).
- Una activitat cancel·lada continua a la llista de material mentre quedin peces per retornar (#977, [ENC-032c](../diari-de-construccio/ENC-032c.md)).

**Coses que s'han apagat o encès**
- «Factura manual» i «Rectificatives» arriben apagades, com tota la facturació, fins que es decideixi l'IVA i el sistema de factures (#934, [ENC-009f](../diari-de-construccio/ENC-009f.md)).
- «Anul·la el pagament a mà», per corregir amb un motiu un pagament registrat a mà per error, arriba apagat fins que el tresorer digui com ho vol (#953, [ENC-017](../diari-de-construccio/ENC-017.md)).
- Fotos amb menors d'edat, tant de les sortides com de la web: una foto de sortida només es podrà publicar si diu qui hi surt i tothom té el consentiment d'imatges registrat, i es retira sola si algú el retira; una de la biblioteca de la web, mai. Les fotos de la web continuen apagades (#958, [ENC-024](../diari-de-construccio/ENC-024.md)).
- «Subscriptors» del butlletí: l'administrador en podrà veure la llista i descarregar-la. Arriba apagat, com el butlletí (#974, [ENC-030a](../diari-de-construccio/ENC-030a.md)).
- Els fitxers PDF ja es poden veure i descarregar a la web, però continuen apagats fins que es decideixi què es fa amb el nom de l'autor que poden portar a dins (#973, [ENC-030c](../diari-de-construccio/ENC-030c.md)).
- Facturació, que continua apagada: quan s'encengui, una factura que ha fallat es tornarà a demanar cada dia i prémer dues vegades el botó no en farà dues (#966, [ENC-033](../diari-de-construccio/ENC-033.md)).

## 21/12/2026

**Funcions noves**
- Safata d'avisos dins la plataforma, per al soci i per a qui administra: cada persona hi veu els seus avisos, amb un enllaç a la pantalla on es resol, i els marca com a llegits. Els tres més nous surten a l'inici (#921, [ENC-004a](../diari-de-construccio/ENC-004a.md)).
- «Altres ingressos»: el tresorer i l'administrador registren un patrocini, un donatiu o un altre ingrés, que arriba a la tresoreria (#920, [ENC-009b](../diari-de-construccio/ENC-009b.md)).
- Llista d'espera: des de Participants, «Gestiona» deixa moure algú de la llista, oferir-li una plaça, respondre la plaça oferta d'un convidat i cancel·lar una inscripció en nom del participant, sempre amb motiu. Qui rep una plaça la pot acceptar o rebutjar a «Les meves activitats», com diu el correu (#918, [ENC-005](../diari-de-construccio/ENC-005.md)).
- Material: l'inventari de peces, amb l'alta, la correcció, la baixa amb motiu i l'historial de cada peça (#910, [ENC-006a](../diari-de-construccio/ENC-006a.md)); el material dels participants d'una activitat, per assignar-lo (del club, llogat o propi), lliurar-lo, retornar-lo o marcar-lo com a no fet servir (#913, [ENC-006b](../diari-de-construccio/ENC-006b.md)); les revisions, amb les peces vençudes o a prop (#915, [ENC-006c](../diari-de-construccio/ENC-006c.md)); i la llista de lloguer per a cada centre, per imprimir o en CSV, sense noms ni preus (#916, [ENC-006d](../diari-de-construccio/ENC-006d.md)). El cobrament del lloguer al participant continua apagat.
- La secretaria pot cancel·lar una llicència sol·licitada, pagada o tramitada des del llistat, amb un motiu; si estava pagada, el tresorer en rep la proposta de devolució (#912, [ENC-007](../diari-de-construccio/ENC-007.md)).
- Despeses: la llista de totes les despeses i la fitxa de cada una, des d'on el tresorer la paga (el moviment arriba a la tresoreria), l'anul·la amb motiu o la corregeix mentre és per pagar. Una de pagada es corregeix anul·lant-la i tornant-la a registrar, amb la mateixa factura (#908, [ENC-009a2](../diari-de-construccio/ENC-009a2.md)).

**Millores de la interfície**
- L'entrada «Avisos» és al menú de la secretaria i de tots els responsables i al del soci, amb el nombre d'avisos per llegir; al mòbil, un punt marca que n'hi ha (#922, [T-DX-343](../diari-de-construccio/T-DX-343.md)).

**Canvis de com funciona**
- Inscripció presencial: primer es busca la persona pel nom o el número de soci; si ja és a la plataforma, s'inscriu amb el seu preu i no es duplica, també a una activitat només per a socis. Si no hi és, es fa com a convidat (#914, [ENC-013](../diari-de-construccio/ENC-013.md)).
- Una instal·lació nova ja porta els sis tipus de llicència (Aficionat i Tècnic; d'un dia, d'any natural i de 365 dies), sense preus. La llicència d'un dia continua apagada: per encendre-la, cal l'opció a «Ajustos» i després activar els dos tipus d'un dia (#911, [ENC-008](../diari-de-construccio/ENC-008.md)).

## 20/12/2026

**Funcions noves**
- El tresorer pot tornar diners des de la plataforma: d'un pagament (tot o una part) o des de la llista nova «Devolucions», on decideix les propostes de les inscripcions i les llicències cancel·lades. De moment només amb el proveïdor de pagaments de proves (#895, [ENC-002](../diari-de-construccio/ENC-002.md)).
- Proveïdors i categories de despesa: es creen, es corregeixen i es desactiven des de l'app, i una instal·lació nova ja pot registrar la primera despesa (#889, [ENC-009a](../diari-de-construccio/ENC-009a.md)).
- A la fitxa d'una sol·licitud d'ajut concedida, el tresorer i l'administrador lliguen despeses a l'ajut, i el paquet de justificació ja no surt buit; la Junta les veu, però no les canvia (#901, [ENC-009a3](../diari-de-construccio/ENC-009a3.md)).
- Una persona amb compte que encara no és sòcia veu a l'inici el que té per pagar, amb «Paga ara», i «Els meus pagaments» (#882, [P-1123](../diari-de-construccio/P-1123.md)).
- La importació final de Cluber ja té pantalla: després de la prova, «Confirma la importació» crea els socis i n'ensenya el resum, i «Desfés la importació» la desfà amb motiu. Continua tancada fins a la importació real, a producció (#894, [ENC-001](../diari-de-construccio/ENC-001.md)).

**Millores de la interfície**
- A l'Inici de l'administració, la secretaria veu quantes homologacions de nivell hi ha pendents (#890, [T-DX-337](../diari-de-construccio/T-DX-337.md)), i el tresorer, quants socis impagats, quantes línies del banc sense conciliar i quantes remeses per enviar té (#892, [T-DX-338](../diari-de-construccio/T-DX-338.md)); cada xifra porta a la seva llista (comptadors, #887, [PILOT-comptadors](../diari-de-construccio/PILOT-comptadors.md)).
- A «Revisa una devolució», descartar-la és un formulari a part, amb el seu motiu i un botó vermell, i avisa que no es pot desfer (#897, [T-DX-340](../diari-de-construccio/T-DX-340.md)).
- «Torna els diners» ja no ve amb l'import omplert i, abans de tornar res, ensenya un resum que cal confirmar amb «Sí, torna els diners»; a «Revisa una devolució», l'error diu quin motiu falta (#905, [ENC-002b](../diari-de-construccio/ENC-002b.md)).
- Al cost d'ús del material, el camp es diu «Motiu del canvi», com als preus del centre, del lloc i del catàleg (#900, [R18-16](../diari-de-construccio/R18-16.md)).
- A l'Inici de l'administració, el president també veu «Per fer ara», amb les altes pendents i les sol·licituds de canvi o baixa que decideix (#884, [T-DX-335](../diari-de-construccio/T-DX-335.md)).
- Disseny de la safata d'avisos del club, per al soci (Inici i menú) i per a l'administració (Inici): de moment només és una pantalla en construcció; la pantalla «Avisos i novetats» comença per «Avisos per a tu» (#885, [T-DX-336](../diari-de-construccio/T-DX-336.md)).

**Canvis de com funciona**
- La Junta pot consultar el Dashboard (només mirar, sense cap dada personal) i la Secretaria pot enviar, reenviar i revocar els enllaços de convidat; cada acció queda al registre (#886, [P-1122 i P-1124](../diari-de-construccio/P-1122-P-1124.md)).
- Un soci marcat com a impagat paga el preu de no soci a les activitats i a les llicències, i no pot fer d'instructor. Continua entrant a la seva àrea, hi veu el que deu i ho pot pagar (#904, decisió 125, [ENC-016](../diari-de-construccio/ENC-016.md)).
- En descarregar «Les meves dades» hi surten també les llicències i les seves sol·licituds; en esborrar una persona, les seves llicències es conserven sense el número federatiu (#898, [ENC-011](../diari-de-construccio/ENC-011.md)).

## 19/12/2026

**Funcions noves**
- A l'Inici de l'administració, la secretaria i el tresorer troben «Per fer ara»: una xifra per cada cosa que els toca atendre (altes, sol·licituds, llicències per confirmar i missatges de contacte; pagaments a revisar, retornats i despeses sense factura), que porta a la llista on s'atén, i a sota «Accions habituals». Substitueix la safata «Per revisar», i ja no hi veuen el menú repetit en targetes (#881, [T-DX-334](../diari-de-construccio/T-DX-334.md)).
- Ajuts: una sol·licitud presentada es pot tancar, desfer, copiar, respondre un requeriment, demanar una pròrroga i registrar-ne l'ingrés (#875, [T-M09A-20](../diari-de-construccio/T-M09A-20.md)).
- Ajuts: es registra si l'ajut s'ha concedit o denegat, amb la resolució de l'organisme desada com a fitxer privat i xifrat (#876, [T-M09A-20b](../diari-de-construccio/T-M09A-20b.md)).
- Ajuts: pantalla «Convocatòries d'ajut» per donar-ne d'alta, editar-les i copiar-les a l'edició de l'any següent (#868, [T-M09A-18](../diari-de-construccio/T-M09A-18.md)); i sol·licitud nova, amb la revisió de l'elegibilitat, fins a «presentada» (#870, [T-M09A-19](../diari-de-construccio/T-M09A-19.md)).
- El soci pot cancel·lar una inscripció a una activitat o demanar-ne la baixa (#863, [R18-10](../diari-de-construccio/R18-10.md)).
- El nom d'un participant obre una fitxa resumida, sense sortir de la llista (#864, [R18-03](../diari-de-construccio/R18-03.md)).
- L'administrador pot crear comptes d'administrador des de l'app, amb una contrasenya temporal (#856, [R18-11](../diari-de-construccio/R18-11.md)).
- L'editor de la web té dos blocs nous: «Carrusel d'imatges» i «Mapa» (#858, [R18-13](../diari-de-construccio/R18-13.md)).
- Medi ambient: tres blocs de dades, adjunts privats i una taula de resultats que es pot filtrar (#860, [R18-15](../diari-de-construccio/R18-15.md)).
- Botó «Accepta els requisits» a la fila de cada participant que no els compleix (#861, [R18-08](../diari-de-construccio/R18-08.md)).
- Cada centre de busseig té un preu base per sortida, que fa servir el preu d'una sortida (#862, [R18-06](../diari-de-construccio/R18-06.md)).
- Llistat de persones que no són sòcies (alumnes, convidats), només per consultar (#848, [R18-12](../diari-de-construccio/R18-12.md)).
- Un lloc de sortida pot tenir ubicació, i es pot crear el centre de busseig al moment (#850, [R18-05](../diari-de-construccio/R18-05.md)).
- «Registra un pagament a mà» surt a cada càrrec pendent dels llistats de pagaments i de quotes (#851, [R18-02](../diari-de-construccio/R18-02.md)).
- La fitxa d'un curs del catàleg té els nivells en llista i requisits que se sumen (#854, [R18-07](../diari-de-construccio/R18-07.md)).
- El soci pot declarar una titulació que té, i la secretaria la dona per bona a mà (#855, [R18-09](../diari-de-construccio/R18-09.md)).

**Millores de la interfície**
- Algunes entrades del menú d'administració s'han ajuntat en una sola amb pestanyes: «Altes i sol·licituds» i «Llicències», a Persones (#878, [T-DX-331](../diari-de-construccio/T-DX-331.md)); «Remeses i retornats» i «Mandats i campanya», a Cobraments (#879, [T-DX-332](../diari-de-construccio/T-DX-332.md)); i «Pàgines i destacades», «Ajuda de la web» i «Contacte», a Web pública (#880, [T-DX-333](../diari-de-construccio/T-DX-333.md)). Cada persona només veu les pestanyes que pot obrir.
- El menú d'administració s'ha reordenat en nou grups per feina (Persones, Activitats, Material, Cobraments, Tresoreria, Despeses i ajuts, Web pública, Accés i RGPD i Configuració), amb noms més clars; i s'ha fet la part visual del document del propietari: matriu de permisos amb color, botons a l'inici d'administració, ressaltat de l'element on porta un avís i marca de versió a la demo (#871, [T-DX-312](../diari-de-construccio/T-DX-312.md) a [T-DX-330](../diari-de-construccio/T-DX-330.md)).
- «Entra amb un enllaç pel correu» porta el soci que ja ha entrat al seu inici (#852, [R18-01a](../diari-de-construccio/R18-01a.md)); i petits arreglos a participants, alta, conciliació, quotes i catàleg (#853, [R18-01b](../diari-de-construccio/R18-01b.md)).

**Canvis de com funciona**
- Un curs no es pot publicar si no té instructor (#849, [R18-04](../diari-de-construccio/R18-04.md)).
- Aprovar una alta no apunta al butlletí qui després hi ha dit que no (#847, #872, decisió 122, [T-DX-264c](../diari-de-construccio/T-DX-264c.md)).

**Coses que s'han apagat o encès**
- A la demostració i al servidor de proves, la web ja surt viva: les pàgines inicials publicades i la portada encesa. A producció no canvia res (#859, [R18-14](../diari-de-construccio/R18-14.md)).
- En lligar una notificació del proveïdor sense intent, el tresorer tria si era targeta o Bizum; continua darrere d'un interruptor apagat (#867, [T-DX-266b](../diari-de-construccio/T-DX-266b.md)).

## 18/12/2026

**Canvis de com funciona**
- El propietari va respondre les 16 preguntes del document «Problemes Plataforma CRIS» (P-1100 a P-1115); les regles noves són al pla, i el que s'ha construït amb elles surt el 19/12 (#845, decisió 126, [R18-00](../diari-de-construccio/R18-00-regles-i-decisio-126.md)).

## 17/12/2026

**Funcions noves**
- La fitxa d'una alta pendent mostra les dades, els textos que ha acceptat la persona i l'historial (#840).
- El tresorer podrà lligar al compte de trànsit, o descartar, una notificació del proveïdor que no té cap intent de pagament (#818, [T-DX-266](../diari-de-construccio/T-DX-266.md)).
- El perfil d'un exsoci es bloqueja i, passat el termini, s'anonimitza sol (#819, [T-DX-267](../diari-de-construccio/T-DX-267.md)).

**Millores de la interfície**
- Les pantalles d'entrada, alta, recuperació i entrada per correu no pinten cap menú, i qui ja ha entrat va al seu inici (#821, #835).
- Enllaços nous: a la fitxa del soci, als moviments d'un compte i a la importació de l'extracte (#836).
- «Què has de fer ara» del soci: cada fila és un sol enllaç amb «Paga ara →» o «Ves-hi →» (#824).
- La safata «Per revisar» amaga els comptadors a zero, i el llistat de pagaments porta «Revisa» a cada fila (#828).
- El catàleg diu quin és l'ajust general dels requisits i hi enllaça (#820); el nom del participant enllaça la fitxa del soci (#822); el títol d'una activitat buit es fa amb el nivell i el lloc (#823).
- La fitxa d'un ajust és més clara, la marca «Protegit» de la matriu es veu al mòbil i «Carnets físics» i «Importació de titulacions» surten al menú (#799, #800, #801, [T-DX-308](../diari-de-construccio/T-DX-308.md) a [T-DX-310](../diari-de-construccio/T-DX-310.md)).
- Dades de demostració més riques: socis, persones, catàleg, titulacions, activitats i inscrits (#826, #831, [MIL-C4a](../diari-de-construccio/MIL-C4a.md), [MIL-C4b](../diari-de-construccio/MIL-C4b.md)).

**Canvis de com funciona**
- L'identificador de creditor SEPA es canvia com un valor de diners: amb nota, registre i avís al tresorer (#842, decisió 121, [T-DX-271](../diari-de-construccio/T-DX-271.md)).
- Les dades d'un exsoci queden bloquejades 6 anys després de la baixa (abans, 3) (#843, P-1002).
- Si una persona s'ha donat de baixa del butlletí després de demanar l'alta, aprovar l'alta no li torna a enviar la confirmació (#844, [T-DX-264b](../diari-de-construccio/T-DX-264b.md)).
- Un mandat amb un altre identificador de creditor no entra a cap remesa (#825, [T-DX-270](../diari-de-construccio/T-DX-270.md)).
- L'administrador pot editar els 12 ajustos que no tenien ningú assignat (#832, #833).

**Coses que s'han apagat o encès**
- Lligar o descartar notificacions sense intent (#818) i anonimitzar sol el perfil d'un exsoci (#819): fets, però apagats fins que es respongui (P-935, P-1002).

## 16/12/2026

**Funcions noves**
- Importació de titulacions des de Cluber per lots, amb l'opció de desfer-la (#738, [T-M02-31](../diari-de-construccio/T-M02-31-nucli.md)).
- Carnet físic i número de carnet (#781, [T-DX-227b](../diari-de-construccio/T-DX-227b.md)).
- Abans d'apuntar-se, la persona veu els requisits de l'activitat (#791).
- L'inici de l'administració té la safata «Per revisar» amb el que cal mirar (#792, [P0-6a](../diari-de-construccio/T-DX-220-P0-6a.md)).
- Revisar un pagament ensenya l'import esperat i el que ha notificat el proveïdor (#793, [P0-6b](../diari-de-construccio/T-DX-220-P0-6b.md)).
- Activitats públiques amb el filtre «Tipus», les places lliures i el programa (#795), i la política de cancel·lació a la fitxa (#803).
- La conciliació es pot filtrar, i els orígens i els proveïdors surten amb el seu nom (#796).
- L'identificador de creditor SEPA és un ajust que es canvia des de l'app (#812, [T-DX-263](../diari-de-construccio/T-DX-263.md)).
- El primer correu a una persona donada d'alta per una altra porta l'avís de protecció de dades (#813, [T-DX-265](../diari-de-construccio/T-DX-265.md)).
- «Documents de recerca» al menú d'administració (#782, [T-DX-306](../diari-de-construccio/T-DX-306.md)).
- L'inici d'un compte sense fitxa de soci explica per què és buit (#817).

**Millores de la interfície**
- Aspecte més net: botons i camps plans, paleta del tema clar nova i avisos amb fons neutre i barra ambre (#740, #741, #742, #750).
- El carnet té un sol «Mostra el QR» i una secció «Desa'l o imprimeix-lo» (#743).
- Al mòbil, les taules s'apilen i les paraules llargues es parteixen; els formularis públics fan l'amplada de l'entrada (#744, #753, #761).
- Web pública: «C.R.I.S.» a la capçalera, botons «Fes-te soci» i «Entra», i la pàgina d'error diu «No existeix o no hi tens accés» (#745, #754).
- El menú d'administració marca la pantalla d'on s'ha obert cada fitxa, i «Textos legals» és dins de «Configuració» (#746).
- La baixa, esborrar el compte i desfer una importació porten un botó de perill (#747, #783).
- El menú del soci és una sola llista, amb «Més» en cinc grups, i el perfil ja no té la columna d'ajuda (#748, #749).
- Dashboard: pestanyes en files al mòbil, «Què vol dir?» plegat, títols sense enllaç i una sola adreça (#751, #752, #797).
- Fora els codis interns de les pantalles: ajustos, dashboard, pagaments, remeses, registre, matriu de permisos i «Qui edita» (#778, #794, #805); la matriu fa tota l'amplada i al mòbil és una graella (#760).
- Els desplegables diuen «Tria…» o «Cap», la casella del consentiment no diu «(versió N)» i «Tria un fitxer» és en català (#787, #790, #755).
- «Com pago la quota» quan el mandat no és actiu, i el mandat no explica al soci la configuració que li falta al club (#789, #804).
- Revisió de les pantalles en construcció (#756 a #759, #762 a #774).

**Canvis de com funciona**
- Un soci exempt de quota no passa a ple dret si s'encén l'interruptor, i les factures porten el text del rebut (#777, [T-DX-229](../diari-de-construccio/T-DX-229.md)).
- L'inici no posa «Paga ara» a una quota amb un pagament amb targeta encara per confirmar (#785, [T-DX-261](../diari-de-construccio/T-DX-261.md)).
- Qui accepta el butlletí en fer-se soci ha de confirmar-ho pel correu (#811, [T-DX-264](../diari-de-construccio/T-DX-264.md)).
- La remesa no surt si un mandat té un altre identificador de creditor (#816, [T-DX-268](../diari-de-construccio/T-DX-268.md)).
- La demostració té un soci de prova per a cada estat (#736, [T-DX-262](../diari-de-construccio/T-DX-262.md)).
- Respostes del propietari i regles noves al pla: decisions 117 i 120, valors VC-70 a VC-72 i passos per autenticar el correu a Brevo (#788, #807, #808, #809).

**Coses que s'han apagat o encès**
- Apagats en arribar: el carnet físic (#781), un pagament amb targeta que el banc no confirma passa a revisar (#779, P-982) i el bloqueig del ple dret dels exempts (#777).

## 15/12/2026

**Funcions noves**
- Importació de titulacions des de Cluber (#716, [T-M02-31](../diari-de-construccio/T-M02-31.md)).
- «Resultats ambientals»: la junta consulta les dades de medi ambient de totes les sortides (#709, #712, [T-M02-64](../diari-de-construccio/T-M02-64.md)).
- Es pot canviar el ple dret i l'edat mínima d'un tipus de soci que ja té socis (#710, [T-M01-58](../diari-de-construccio/T-M01-58.md)).
- Carnet nou amb un avís i doble confirmació (#727, [T-DX-227a](../diari-de-construccio/T-DX-227a.md)).
- Avís legal i política de galetes, en esborrany (#722), i textos legals revisats contra l'RGPD i la LSSI (#733).
- El termini de conservació dels missatges de contacte és un ajust (#707, [T-M07-48](../diari-de-construccio/T-M07-48.md)).

**Millores de la interfície**
- Revisió del disseny (lots A-1 i A-2): canvi de tipus sense bucle, l'inici del soci amb un sol estat i un sol «Paga ara», un soci que obre l'administració no veu «La sessió ha caducat», qui ja ha entrat va a l'inici, estats del soci, llicència i titulacions més clars (#717 a #721, #726, #730).
- Les pàgines inicials de la web, sense repeticions (#723); l'edat del convidat sense la casella «Soc major d'edat» (#706); menú dels missatges de contacte bloquejats (#715).

**Canvis de com funciona**
- La data de naixement és obligatòria per a un no soci i a l'alta presencial, en lloc de la casella «Soc major d'edat» (#708, [T-M02-63](../diari-de-construccio/T-M02-63.md)).
- Els correus surten de cris@cris1954.cat (#704, #713, decisió 116).
- Terminis: el total és la quota més el recàrrec, que és de 6 € (96 € en tres terminis); provisional i apagat (#728, #732, #734).
- Respostes del propietari del 14/12 i el 15/12 i regles al pla: decisions 115, 116 i 119 (#703, #711, #724, #731).

## 09/12/2026

**Canvis de com funciona**
- Els fitxers privats es desen en una carpeta per tipus, i els que queden sense fitxa s'esborren sols (#700, [T-M00-16](../diari-de-construccio/T-M00-16.md), decisió 114).

## 08/12/2026

**Funcions noves**
- Un selector de persones amb cerca, per triar la persona autora d'una foto (#685, #686, #690, [T-M02-61](../diari-de-construccio/T-M02-61.md)).
- La portada de la web, sense activitats, enllaça al butlletí (#694, [T-M07-46](../diari-de-construccio/T-M07-46.md)).
- Entrar amb Google al servidor de proves del portàtil (#688, [T-M01-57](../diari-de-construccio/T-M01-57.md)).

**Millores de la interfície**
- L'etiqueta «En construcció» va a la seva línia al mòbil (#689).

**Canvis de com funciona**
- Al dashboard, un total d'1 a 4 amb un grup amagat diu «menys de 5» (#687, [T-M08-16](../diari-de-construccio/T-M08-16.md)).
- La cerca de persones té un límit per compte i hora i queda al registre (#691, [T-M02-62](../diari-de-construccio/T-M02-62.md)).
- Cada dia s'esborren els comprovants de transferència que han quedat sense pagament (#693).
- Respostes del propietari i regles: decisions 112 i 113 (#683, #684, #692, #695).

## 07/12/2026

**Funcions noves**
- Dashboard: quan hi ha grups amagats per privacitat, el total surt aproximat («≈», múltiple de 5) (#677, [T-M08-15](../diari-de-construccio/T-M08-15.md)).
- Permís de la persona per publicar la seva foto a la web, i autor de cada foto (#679); l'estat avisa quan cal tornar-lo a autoritzar (#681, [T-M02-60](../diari-de-construccio/T-M02-60.md)).
- Vídeo propi servit per trossos, crèdits de les fotos i avís de YouTube (#670, [T-M07-40](../diari-de-construccio/T-M07-40.md), [T-M07-41](../diari-de-construccio/T-M07-41.md)); «Fotos: A i B» al peu de la galeria (#673).
- Excepció de client de 12 mesos i correu de benvinguda informatiu (#672, [T-M07-42](../diari-de-construccio/T-M07-42.md), [T-M07-43](../diari-de-construccio/T-M07-43.md)).

**Millores de la interfície**
- L'avís del vídeo en una placa, la columna «Xifra» a la dreta i caselles amb l'ajuda i l'espai iguals (#671, #678, #680, #682).

**Canvis de com funciona**
- La prova d'acceleració i les fusions automàtiques valen fins que comenci la producció (#676).
- Respostes del propietari del 07/12 i regles de les decisions 109 a 111 (#658, #674, #675).

**Coses que s'han apagat o encès**
- L'excepció de client i la benvinguda (#672) i el vídeo propi i YouTube (#670) arriben apagats.

## 06/12/2026

**Funcions noves**
- Entrar amb Google i amb una clau d'accés (#644, [T-M01-54](../diari-de-construccio/T-M01-54.md), [T-M01-55](../diari-de-construccio/T-M01-55.md)); la clau d'accés compta com a doble factor (#660, [T-M01-55c](../diari-de-construccio/T-M01-55c.md)).
- Dashboard amb gràfics accessibles i la taula al costat, també inscripcions per mes (#657, #663, #664, #667, [T-M08-11](../diari-de-construccio/T-M08-11.md)).
- Editor de la web: blocs d'imatge, galeria, imatge amb text, vídeo, fitxer i dades del club (#642, #643).
- Web pública: pàgines inicials, portada, baixa del butlletí d'un sol clic, cerca a Google (SEO) i protecció de continguts (CSP) (#637).
- Menú del peu a la web pública; destacades i «Menú, capçalera i peu» al menú d'administració (#647, #648).
- Responsable de cada ajut sota el calendari i «Sense responsable» al menú (#650, #656).

**Millores de la interfície**
- La pàgina publicada i la vista prèvia amb la columna dels blocs, la foto real al selector de fotos i el menú públic a 1024 i 320 px (#645, #653, #662).
- «Continua amb Google» segons les pautes de Google (#661); dashboard en graella (#665); revisions dels lots 2 i 3 (#641, #646, #655).
- Fora les pantalles «en construcció» de la portada, l'editor i l'ajuda (#654, #668); plegable d'alternatives en donar-se de baixa del butlletí (#651).

**Canvis de com funciona**
- Assignar un rol a un compte en tanca les sessions obertes (#660).
- Les hores es mostren en hora local (#644, #650).
- Respostes del propietari del 06/12: decisions 109 i 110 (#659, #667).

**Coses que s'han apagat o encès**
- Google i les claus d'accés arriben apagats (Ajustos).

## 05/12/2026

**Funcions noves**
- El text de la capçalera i del peu de la web es desa i es veu a la web pública (#636).

---

No s'hi apunten les PR que només són de documentació, de proves, de dades de demostració, del servidor de proves, del CI o de l'estat de les tasques (per exemple, #669, #697, #698, #701, #702, #705, #714, #815, #834, #839, #841, #846, #869, #873, #877, #883, #888, #891, #893, #896, #899, #902, #903, #906, #907, #909, #917, #919, #926, #931, #933, #941, #942, #945, #946, #949, #964, #981, #994, #998, #999, #1004 a #1014, #1019, #1021 a #1024, #1033, #1042, #1047, #1049, #1051, #1053, #1054, #1076, #1079, #1100, #1103, #1104, #1105, #1122, #1123, #1124, #1132, #1133, #1134, #1163, #1166, #1202, #1217, #1219, #1220, #1221, #1222, #1224, #1225, #1226, #1264 a #1270, #1288 a #1292, #1311, #1312, #1359, #1360, #1365, #1366, #1368, #1370) ni les que només n'agrupen d'altres (#939, #940, #961, #962, #979, #980, #996, #997, #1016, #1017, #1029, #1034, #1038, #1043, #1048, #1052, #1060, #1072, #1078, #1085, #1094, #1099, #1111, #1120, #1131, #1144, #1152, #1153, #1157, #1296, #1324, #1338, #1344, #1348, #1350, #1353, #1355, #1358, #1364).

**Revisat fins a la PR #1370, commit `61874b39`** (02/01/2027).
