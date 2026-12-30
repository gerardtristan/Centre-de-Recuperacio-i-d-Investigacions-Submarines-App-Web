# Lot E. Activitats, cursos i medi ambient

**Què s'hi guanya:** els cursos tenen el seu espai; una conferència o una fira ja no s'ha de fer passar per una sortida, i una sortida de medi ambient és una activitat com les altres.
**Peticions:** E1 a E6 i les dades configurables (26/12/2026) · **Respostes:** 7 = A · **Depèn de:** l'ENC-119 i l'ENC-121 (llistats); l'ENC-144, de l'ENC-140 (comptes).

<a id="enc-142"></a>
## ENC-142 · Tipus d'activitat amb característiques · PILOT · L, en dues PR · `risc:alt` (migració)

- **Què cal fer:** `Activity.Kind` passa a tenir **curs** i **activitat** (codi, perquè en depenen les regles). `OutingType` es generalitza a **tipus d'activitat**, una llista editable amb característiques que decideixen què demana la pantalla.

| Característica | Si és «sí» | Tipus inicials que la tenen |
|---|---|---|
| És busseig | Demana lloc del catàleg, centre, nivell i material | Sortida de busseig, Sortida de medi ambient |
| Té inscripció | Places, participants i llista | Totes menys Reunió i Fira |
| Té preu | Preu de soci i general, i cobrament | Sortida de busseig, Sortida de medi ambient |
| És de medi ambient | Subtipus, projecte i pestanya «Impacte ambiental» | Sortida de medi ambient |
| Surt a la web | Es pot publicar (07) | Totes menys Reunió i Assemblea |

- **Tipus inicials:** Sortida de busseig, Sortida de medi ambient, Conferència, Reunió, Assemblea i Fira. La conferència és una activitat simple; ponents i contingut històric són del mòdul 11.
- **On:** `apps/activities/models.py` i els 17 fitxers que miren `Kind` (`services`, `forms`, `public`, `stats`, `certificates`, `duplicate`…), marge, web pública i dashboard. La restricció `activity_outing_has_place` passa a demanar un lloc del catàleg o un de text lliure (`place_text`); que un tipus de busseig porti el del catàleg i els altres, el text, ho comprova el servei, perquè la base de dades no pot mirar el tipus.
- **Migració:** cada sortida passa a «activitat» amb el tipus que ja tenia; `outing_type` conserva les files i l'identificador. Reversible. A producció no hi ha dades.
- **PR:** (a) model, migració i serveis, amb la pantalla igual; (b) formulari d'alta que ensenya només els camps del tipus triat (Averia, lot I).
- **Regla del pla:** M02-6 (entitats) i RN-M02-70 nova amb la taula.
- **Criteris d'acceptació:** (1) el marge, les inscripcions, els informes i la web donen el mateix abans i després de la migració; (2) una reunió no demana lloc de busseig, nivell ni material; (3) canviar una característica d'un tipus no canvia les activitats que ja el fan servir si tenen inscrits o càrrecs: s'avisa i es rebutja; (4) crear i editar tipus demana el permís del catàleg (AC6) i queda al registre; (5) duplicar conserva el tipus.
- **Com s'ha fet la (a) (29/12/2026):** les característiques les decideix `apps/activities/traits.py`, per a tothom. `OutingType` i `outing_type` conserven el nom de codi. Els tipus d'ara queden amb totes les característiques, que és el que feien; els tipus inicials els crea la (b). El que ja hi havia amb `outing` (enllaços, blocs de la web i l'ajust del text de cancel·lació) continua valent sense tocar-ho. Queden per a la (b): ensenyar `place_text` a les fitxes i als llistats de l'administració i de l'àrea personal, i no parlar de places, d'inscripcions ni de preu a la fitxa pública d'un tipus que no en té.
- **Com s'ha fet la (b) (29/12/2026), en tres PR:** (b1) la migració `activities/0051` crea els quatre tipus que faltaven i canvia el nom de dos, sense tocar res que el club ja hagi canviat; «Sèniors» i «Jornada oberta» es queden. Les característiques d'un tipus es canvien des del catàleg («Canvia»). Un tipus sense inscripció no té data límit i el rellotge no el tanca. (b2) En una activitat nova es tria primer el tipus i surten els seus camps; en triar-ne un altre, el servidor torna el formulari amb el que ja s'havia escrit, i sense JavaScript ho fa el botó. «Cal llicència vigent» només surt si és de busseig ([P-1282](../../decisions/pendents.md)). (b3) Cada pantalla diu el nom del tipus i només ensenya el que té; el lloc escrit surt a les fitxes i als llistats, i s'hi pot buscar. El filtre públic continua triant entre curs i activitat.

<a id="enc-143"></a>
## ENC-143 · Menú: Cursos i Activitats · PILOT i DISSENY · M · `risc:mitja` · després de l'ENC-142

![Proposta: el menú separat i el llistat d'activitats](../../../design/wireframes/millores-2026-12/e1.png)

- **Què cal fer:** grup **Cursos** (Cursos, Catàleg de cursos, Passar llista, Reforços, Homologacions, Importació de titulacions) i grup **Activitats** (Activitats, Medi ambient, Llocs, Sol·licituds de baixa, Informes). Cada llistat amb la columna «Tipus» i el seu filtre.
- **On:** `apps/accounts/navigation.py` i els llistats. Les adreces antigues continuen funcionant.
- **Criteris d'acceptació:** (1) cap permís no canvia: qui veia una pantalla la continua veient; (2) cada pantalla filla marca l'entrada bona; (3) els enllaços desats i els dels correus continuen valent; (4) un curs no surt a «Activitats» ni al revés, i la cerca global els troba tots.
- **Com s'ha fet (29/12/2026):** tres adreces: `activitats/` (Activitats), `activitats/cursos/` (Cursos) i `activitats/reforc/` (Reforços, que abans era un filtre). Els permisos són els d'abans: AC7 als dos llistats i, a «Reforços», AC11 per a tots els cursos o AC10b per als que fa cadascú. El «Tipus» d'una activitat és el tipus de sortida; el d'un curs, la fitxa del catàleg. Una adreça desada amb `classe` o amb `estat=reforc` porta al llistat bo amb els altres filtres. Una xifra del dashboard que suma cursos i activitats enllaça als dos llistats. La plataforma no té cerca global, vistes desades ni exportació d'aquests llistats: no hi havia res per adaptar.

<a id="enc-144"></a>
## ENC-144 · Inscripció presencial completa · PILOT i DISSENY · L, en dues PR · `risc:alt` (dades personals)

![Proposta: la inscripció presencial per passos](../../../design/wireframes/millores-2026-12/e2.png)

- **Què cal fer:** una sola pantalla per passos, en lloc de les dues d'ara: **persona** (cerca o «Crea un usuari»), **material** (el que porta i el que necessita, amb talla), **opcions** i **resum**. Fa tot el que faria el participant, menys pagar.
- **On:** `apps/activities/views/admin_activities.py`; `equipment.needs` ja accepta les respostes; `guests.enrol_guest` i `enrol_existing` no canvien de regles (preu, representant, places, requisits).
- **Consentiments:** l'administració no els accepta per ningú. Es registra «signat en paper» amb la data, o s'envien a la persona amb la invitació. La declaració de salut, si cal, només com a lliurada sí o no.
- **PR:** (a) el pas de material al formulari d'ara (es pot fer de seguida); (b) els passos i la persona nova, després de l'ENC-140.
- **Criteris d'acceptació:** (1) el resultat és el mateix que si s'hi apunta la persona: necessitats, preu i càrrec pendent; (2) tornar enrere no perd res; (3) no es desa res fins a «Confirma la inscripció»; (4) un menor demana el representant; (5) amb l'activitat plena, ofereix la llista d'espera; (6) amb AC5 «les seves activitats», només en aquestes.
- **Com s'ha fet (29/12/2026):** la pantalla és `activitats/<número>/inscripcio-presencial/`, i a la fitxa de l'activitat hi ha un botó en lloc dels dos formularis. Partit en (a), els passos per a qui ja té fitxa, i (b), el no soci nou, el representant i treure els dos formularis: així cap pas no s'ha de refer després.
  - **«Crea un no soci»**, no «Crea un usuari» (decisió [136](../../decisions/136-qui-no-es-soci-es-diu-no-soci.md)). La persona neix en confirmar, amb la inscripció i la invitació, a la mateixa transacció.
  - **El que s'escriu viatja a la sessió del servidor,** mai a l'adreça, i s'esborra en confirmar, en descartar-ho o quan la sessió caduca. Cada pas fa la inscripció amb el servei de sempre i la desfà: el preu, els errors i la llista d'espera són els que sortiran en confirmar.
  - **El material surt sense preu.** Inscriure's només crea el càrrec de la inscripció; el d'un lloguer neix quan es confirma (RN-M03-11, apagat). El resum de la imatge, amb 45 € de material, diria un import que no es cobra.
  - **Consentiments:** només «signat en paper», amb la data, que va al registre d'activitat. Enviar-los amb la invitació no es pot fer encara, perquè en crear el compte no s'accepta res ([P-1306](../../decisions/pendents.md)). La declaració de salut no té on desar-se i no surt ([P-1305](../../decisions/pendents.md)).
  - **AC5 es pot donar amb l'abast «les seves activitats»** (part (c)); cap rol no canvia d'abast. **Queda per al menú:** la pantalla encara no marca cap entrada (`apps/accounts/navigation.py`).

<a id="enc-145"></a>
## ENC-145 · Historial de baixes · PILOT · S · `risc:baix`

- **Correcció:** la pantalla ja ensenya les tancades, sota les pendents, amb qui, quan i el motiu (ENC-076). El document de recerca deia que no hi eren, i no és cert.
- **Què cal fer:** separar-les en dues pestanyes, «Per respondre» i «Historial», amb cercador, dates (ENC-121 b) i la persona enllaçada (ENC-122).
- **Criteris d'acceptació:** (1) la pestanya «Per respondre» porta el nombre; (2) l'historial filtra per acceptada i no acceptada; (3) cada compte veu les mateixes que ara (AC31).
- **Com s'ha fet (27/12/2026):** l'historial és a `activitats/baixes/historial/`, amb el servei de l'ENC-120: es busca per persona o activitat, es filtra per la data de la petició i l'estat, i surt la més nova primer. Les que ja no cal respondre, perquè la inscripció ja no hi és, surten amb «Totes».

<a id="enc-146"></a>
## ENC-146 · «Impacte ambiental», pestanya de l'activitat, amb comentaris i fitxers · PILOT i DISSENY · L, en dues PR · `risc:alt` (migració i fitxers)

![Proposta: la pestanya Impacte ambiental](../../../design/wireframes/millores-2026-12/e4.png)

- **Què cal fer:** (a) els resultats, les fotos i els adjunts passen a una pestanya de la fitxa de l'activitat. Abans de la data, diu a partir de quin dia s'hi podran posar els resultats i ja deixa comentar i adjuntar. (b) Un fil de comentaris amb un o més fitxers.
- **Dades (02):** `ActivityComment` (activitat, text, autor, data, retirat amb motiu) i `ActivityCommentFile` (comentari, fitxer privat). `PrivateFile.Kind.ACTIVITY_FILE`, xifrat. Els documents que ja hi ha (`ResearchDocument` amb `activity`) es queden i surten al mateix fil.
- **Fitxers admesos:** JPG, PNG, WebP, PDF, Word (`.docx`), PowerPoint (`.pptx`), Excel (`.xlsx`), LibreOffice (`.odt`, `.odp`, `.ods`), text i CSV. La llista activa és l'ajust `activities.comment_file_types`, entre els formats que el codi sap comprovar. Fins a 10 fitxers per comentari i `UPLOAD_MAX_BYTES` cadascun. Un HEIC es rebutja i es demana en JPG: no hi ha res que en tregui la ubicació ([P-1304](../../decisions/pendents.md)). El vídeo, amb un enllaç.
- **Seguretat:** a `apps/core/files.py`, `validate_upload` obre el paquet d'un document (és un ZIP), en comprova el tipus declarat, rebutja les macros (`vbaProject.bin`, `.docm`, `.pptm`, `.xlsm`), les plantilles i els objectes que es carreguen de fora del fitxer (un enllaç normal i la plantilla de l'ordinador de l'autor, no), els objectes executables i els paquets que en desfer-se passen d'un límit. Es desa sempre la còpia que en fa `office_files.clean_copy`, mai l'original. El full de càlcul que porta a dins un gràfic s'admet si passa la mateixa comprovació; un objecte binari, no. Es descarreguen sempre (`Content-Disposition: attachment`), mai s'obren a la pàgina. De les imatges se'n treu la ubicació.
- **Fotos amb persones:** les del fil són internes i mai no surten a la web. Per publicar-ne una cal pujar-la a les fotos de la sortida, amb el consentiment i l'interruptor de sempre (AJ02-26).
- **Permís:** AC14: «Cons.» llegeix, «Sí» comenta i adjunta. Qui gestiona l'activitat (AC7) també hi pot comentar i obrir-ne els fitxers.
- **Regla del pla (RN-M02-68):** els adjunts passen de «documents (PDF)» a la llista de dalt, i s'hi afegeixen els comentaris. Substitueix la P-1133 C.
- **Criteris d'acceptació:** (1) un `.docx` amb macros, un `.exe` amb nom `.docx` i un ZIP qualsevol es rebutgen, amb un missatge que diu per què; (2) un comentari sense text però amb fitxer demana què és; (3) retirar un comentari en demana el motiu, i el fitxer deixa d'obrir-se; (4) cada descàrrega queda al registre; (5) l'enllaç antic de resultats porta a la pestanya; (6) la consulta de la junta (RN-M02-60) no ensenya els comentaris; (7) en un esborrat RGPD, l'autor passa a la referència.
- **Com s'ha fet la (a) (29/12/2026):** la pantalla de resultats, amb la mateixa adreça i els mateixos permisos, és la pestanya «Impacte ambiental». «Resum» és la fitxa de sempre; les pestanyes surten a qui pot obrir les dues (AC7 i AC14), i la junta, que no té AC7, hi entra des de «Medi ambient» i la veu sense pestanyes. Els resultats es poden posar des de l'últim dia de l'activitat i quan ja s'ha marcat com a feta (RN-M02-20): la pestanya diu les dues coses. Queden per a la (b) els comentaris i els seus fitxers.
- **Com s'ha fet la (b) (29/12/2026):** el fil és al lloc dels adjunts, amb la peça del sistema de disseny (§6.46). Hi comenta qui té AC14 o AC7 amb «Sí»; amb AC7 i sense AC14 la pestanya només ensenya el fil, sense els resultats, les fotos ni els documents d'abans. Retirar és d'AC14 amb «Sí». Si un fitxer no val, no es desa res i es diu quin és i per què. El límit de 10 fitxers és tècnic i va al codi, com el dels documents d'una llicència. Un WebP es desa com a JPG. El nom del fitxer es veu al fil, però no surt al registre ni a la descàrrega, que porta un nom posat pel codi. Els PDF pujats abans hi surten amb el seu títol; ja no se'n pugen de solts. Els fitxers es miren tots i es pugen abans de bloquejar l'activitat; si després no es pot desar, s'esborren. D'un document se'n treu l'autor de les propietats.

<a id="enc-147"></a>
## ENC-147 · Medi ambient: resultats, projectes i documents · PILOT i DISSENY · M · `risc:mitja` · després de l'ENC-146

- **Què cal fer:** l'apartat «Medi ambient» amb tres pestanyes. **Resultats** (E5): cercador, dates, subtipus i projecte, amb les xifres del filtre triat i una vista per projecte i per subtipus. **Projectes:** cada un amb les seves activitats, resultats i documents. **Documents** (E6): tots els de recerca, amb cercador i dates; el formulari de pujada, aquí i a la fitxa del projecte, amb el departament ja triat i una frase que digui què és i qui ho veu.
- **On:** `views/environment.py`, `research_documents.py`, `environment_overview.html` i `project_detail.html`.
- **Criteris d'acceptació:** (1) les xifres són la suma de les files filtrades; (2) els totals per projecte i per subtipus sumen el mateix; (3) «Documents de recerca» deixa de ser una entrada solta del menú; (4) l'exportació de la vista filtrada porta les mateixes files.
- **Com s'ha fet la (a) (29/12/2026):** «Projectes» i «Documents» són `medi-ambient/projectes/` i `medi-ambient/documents/`, amb AC14 com «Resultats»; el formulari de pujada, només amb AC14 amb edició. L'adreça d'abans, `medi-ambient/documents/nou/`, porta a la pestanya. A «Documents» hi ha els dels departaments ([P-1333](../../decisions/pendents.md)) i, a la fitxa del projecte, els adjunts de les seves activitats: un document encara no es pot lligar a un projecte ([P-1332](../../decisions/pendents.md)). El departament ja triat és el del tipus d'activitat de medi ambient o, des d'un projecte, el del projecte. El criteri 3 queda per a quan es pugui tocar el menú.
- **Com s'ha fet la (b) (29/12/2026):** «Resultats» fa servir el servei de llistats de l'ENC-120. El filtre d'any d'abans són ara les dates. La cerca mira el nom, el lloc i les espècies. «Mostra» canvia la taula d'activitats pels totals per projecte o per subtipus; les que no en tenen surten a «Sense projecte» i «Sense subtipus», i per això tots dos sumen el mateix. El CSV porta la taula que es veu, sencera, i cap persona: com el de l'ocupació, no queda al registre d'activitat.

<a id="enc-164"></a>
## ENC-164 · Dades pròpies als resultats i a les activitats · PILOT i DISSENY · M · `risc:alt` (migració) · després de l'ENC-142 i l'ENC-146

- **Què cal fer:** que el club pugui afegir la informació que li calgui sense programar res: «Superfície netejada (m²)», «Hores de voluntariat», «Transparència de l'aigua», «Empresa de la barca»…
- **Dades (02):** `CustomField` (nom, ajuda, tipus, unitat, obligatori, ordre, actiu, on surt i per a quins tipus d'activitat o subtipus) i `CustomFieldValue` (activitat, camp, valor). **Tipus:** nombre amb unitat, import en euros (ENC-163), text curt, text llarg, sí o no, data, i una opció o més d'una llista. **On surt:** als resultats o a la fitxa de l'activitat.
- **On:** «Catàleg de cursos › Dades pròpies» (AC6, amb registre). Surten a la pestanya «Impacte ambiental» (AC14) o a la fitxa (AC7), a l'exportació i, els nombres, sumats a la taula de resultats de l'ENC-147.
- **El que ja hi ha es queda igual:** residus, espècies i observacions no es toquen, perquè en depenen el dashboard i els informes.
- **Dades d'inici:** cap. El club hi afegeix les que demani cada ajut.
- **Límits:** en crear un camp, la pantalla recorda que no s'hi poden posar dades de salut ni de persones concretes. Aquests camps són interns i no surten mai a la web.
- **Regla del pla (RN-M02-71, nova):** aquests punts.
- **Criteris d'acceptació:** (1) un camp nou surt a l'activitat sense desplegar res; (2) canviar-ne el nom no perd cap valor; (3) un camp amb valors es desactiva, no s'esborra, i els valors antics es continuen veient; (4) el tipus d'un camp amb valors no es pot canviar; (5) una suma mai no barreja unitats; (6) un camp obligatori només bloqueja el desament dels resultats, no la publicació de l'activitat; (7) duplicar una activitat copia els camps de la fitxa i no els resultats.
- **Com s'ha fet (29/12/2026), en tres PR:** el catàleg; els valors, als resultats i a la fitxa; i les sumes amb el fitxer. AC6 només pot ser «Sí» o «No» (no té «Cons.»), i per això només entra a «Dades pròpies» qui les pot canviar. Un camp sense cap tipus ni subtipus marcat surt a totes les activitats, també als cursos. Amb valors, tampoc no en canvien la unitat ni el lloc ([P-1343](../../decisions/pendents.md)). Els camps de la fitxa no poden ser obligatoris ([P-1344](../../decisions/pendents.md)) ni surten al fitxer ([P-1345](../../decisions/pendents.md)).

<a id="enc-170"></a>
## ENC-170 · Triar dates amb el calendari del club (Hábil) · PILOT i DISSENY · M, en quatre PR · `risc:alt` (migració i permís)

![Proposta: triar els dies d'un curs](../../../design/wireframes/millores-2026-12/e_dates.png)

- **Què cal fer:** un sol camp de data, a tota la plataforma, amb un calendari que ensenya els caps de setmana, els festius, els dies que el club tanca i el que ja hi ha programat.
  1. **Sessions que es repeteixen:** «cada dimarts, 6 sessions» les proposa totes, se salta els festius i els dies tancats, i diu quins dies s'ha saltat i per què. Cada data es pot canviar o treure abans de desar. És a la fitxa d'un curs o d'una sortida («Afegeix sessions que es repeteixen», AC7 amb edició): fins a 52 en un sol cop, totes o cap, i els inscrits reben un sol avís. Amb dates proposades, la regla no s'edita («Canvia la regla» hi torna). Si la sèrie ja hi és idèntica (dies, hores, classe, lloc, pràctica i instructors), no es repeteix; si canvia en res, és una altra sèrie.
  2. **Terminis:** sota la data límit d'inscripció surt la data en paraules i quants dies són abans de l'inici («dimarts 9 de març de 2027, 5 dies abans de l'inici»). El camp és una data, no un nombre de dies: si n'hi ha d'haver un, és la [P-1277](../../decisions/pendents.md).
- **Dades (00):** `core.ClubDay` (data, nom, tipus: festiu o tancat, si es repeteix cada any). S'edita a «Ajustos › Calendari del club». Neix buit: els festius de cada any els hi posa la secretaria, d'un en un o amb una llista enganxada.
- **El que no canvia:** la 070 i els altres terminis del pla continuen comptant com ara. Aquí només s'ensenya la data que en surt; cap termini no passa a dies hàbils.
- **On:** `templates/core/_camp_data.html`. Es continua podent escriure la data («15/11/2026») i, al mòbil, surt el selector del telèfon.
- **PR:** (a1) calendari del club i el servei que el llegeix; (a2) camp de data; (a3) l'avís en desar un festiu; (b) sessions que es repeteixen, a cursos i activitats.
- **On és el camp ara:** a tot arreu on es programa un dia: les dates d'una activitat (inici, final i límit d'inscripció), les de cada sessió, la còpia d'una activitat, la data límit en reobrir les inscripcions, les classes de reforç, les revisions del material (prevista i propera), la data de cobrament d'una remesa, i programar una pàgina o destacar una activitat a la web. En un altre formulari, `apps.core.dates.DateInput` o `DateTimeInput`; en un d'escrit a mà, l'etiqueta de plantilla `camp_data`. En desar, `dates.warn` avisa d'un festiu. Canviar una activitat de data al calendari ja ho diu a «Mira què passarà». **No li cal** on s'apunta un dia que ja ha passat o que no es tria per calendari: naixements, altes, llicències, despeses, tresoreria, preus «vigents des del» i filtres dels llistats.
- **Criteris d'acceptació:** (1) un festiu avisa, però no prohibeix; (2) treure un festiu no mou cap sessió ja desada; (3) el dia del canvi d'hora, una sessió de les 19.00 continua sent a les 19.00; (4) es fa servir amb el teclat i sense JavaScript; (5) només surten les activitats que el compte pot veure.
