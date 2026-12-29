# Lot I. Recursos de Moxen

**Què s'hi guanya:** que es notin. Els 38 primers recursos són al repositori, però 9 només surten en pantalles en construcció, 5 enlloc, i la resta han perdut el gest que els feia reconeixibles.
**Petició:** I1, la llista del propietari del 26/12/2026 i els recursos nous del mateix dia (22.39) · **Respostes:** 14 = A (estructura i gest) · **Depèn de:** cada recurs va amb la pantalla del seu lot; no hi ha cap PR que «posi recursos» sola.

<a id="enc-157"></a>
## ENC-157 · Estructura i gest · DISSENY · M la base, i S per recurs · `risc:mitja`

- **Què cal fer, un cop:**
  1. Canviar la regla D20 a [`design-system.md`](../../design-system.md): «Oleaje és l'única animació contínua. Un recurs pot tenir el seu **gest**: un moviment curt (fins a 600 ms), una sola vegada, que respon a una acció o ensenya un canvi. Amb `prefers-reduced-motion` no n'hi ha. Cap gest retarda una acció (decisió 134).»
  2. Una pantalla a «En construcció» (DX1) amb els recursos nostres, funcionant. Cap captura dels originals: el repositori és públic (correcció del propietari, 27/12/2026).
- **Per a cada recurs:** la tasca no es tanca fins que el propietari l'ha vist en aquesta pantalla i ha dit que sí. Fins ara es comprovava que la peça hi fos, no que s'hi assemblés.

| Recurs | Gest | On | Lot |
|---|---|---|---|
| **Solapas** | La pestanya creix en obrir-se i les altres li fan lloc en arrossegar | Barra de pestanyes | H (ENC-155) |
| **Tramite** | La línia s'omple fins al pas nou | Homologació i intent de pagament | D (ENC-135) i G (ENC-131) |
| **Teletipo** | La fila activa llisca amb el teclat | Cerca global i llistats | H (ENC-153) |
| Recoveco | La secció s'obre amb el contingut que baixa | Seccions de les fitxes | A (ENC-119) |
| Parrilla | Els veïns s'aparten | Dreceres i blocs del dashboard | H (ENC-154) i B |
| Averia | La pregunta següent surt segons la resposta | Crear una activitat | E (ENC-142) |
| Camilla i Comanda | El resum s'omple a mesura que es tria | Inscripció presencial i material | E (ENC-144) i F (ENC-148) |
| Marcador | La cinta cau i es queda | Guardar una activitat | ENC-167 |
| Cartola i Gastos | Les barres i l'anell es dibuixen un cop | Pendents i finances per àmbit | ENC-166 |
| Hojaldre | La capa de sota s'enfonsa en obrir-ne una altra | Diàlegs i reconfirmacions | A (ENC-169) |
| Cartelera | L'activitat s'agafa i el dia que la rep s'il·lumina | Calendari de l'administració | ENC-165 |
| Archivo | La icona fa el que diu: la fletxa cau, la carpeta s'obre | Inici, cerca, descàrregues i pujades | H (ENC-154) i arreu |
| Genio | La pestanya s'encongeix fins al seu lloc | Dues pantalles de costat | H (ENC-175) |
| Horario, Reasigna, Asueto i Solape | La sessió vola cap a qui la fa; els xocs es cusen | Calendari de l'administració | ENC-165 |
| Probador, Expositor, Fototeca i Pregon | La vista prèvia canvia en triar | Editor de pàgines | J |
| Montaje, Reflujo i Alambique | El bloc cau al seu lloc; les peces es recol·loquen en canviar l'amplada; el cable s'enganxa | Editor de pàgines | J |

- **Els tres primers:** Solapas, Tramite i Teletipo, perquè són a les pantalles de cada dia. El propietari ens deixa la tria.
- **Límits:** cap codi carregat des de fora, cap dada personal al navegador, els colors i la lletra del C.R.I.S., i el contrast comprovat. Autentico i Emisor calculen al servidor.
- **Criteris d'acceptació:** (1) amb el moviment reduït, la pantalla fa el mateix sense moure's; (2) cap gest passa de 600 ms ni bloqueja un clic; (3) la comparació hi és per a cada recurs de la taula que es doni per fet; (4) el propietari els veu amb el compte d'administrador (DX1, ENC-130).

## On va cada recurs

El que va demanar el propietari per a cada un (16/11 i 26/12/2026), com està avui i qui ho porta endavant. «Ja hi és» vol dir que la pantalla funciona; el gest hi arriba amb l'ENC-157.

| Recurs | Per a què el vol | Avui | Qui ho fa |
|---|---|---|---|
| Solapas | Navegar per l'administració sense perdre on eres | Només a les fitxes | ENC-155 i 156 |
| Reasigna · Asueto · Solape | El calendari de l'administració: canviar qui dona una sessió, el detall d'un dia, els xocs | En construcció; Solape, enlloc | ENC-165 |
| Horario | El calendari de tothom, també dels socis | Ja hi és, a «Les meves activitats» | ENC-165 (administració) |
| Cartola | Les dates dels pagaments | En construcció | ENC-166 |
| Gastos | Ingressos, costos i benefici, triant l'àmbit (les sortides de Minka, un curs) | En construcció; l'anell ja surt al marge i a les despeses | ENC-166 |
| Marcador | Guardar una activitat, soci o no | En construcció | ENC-167 |
| Antefirma | Les signatures de correu de la junta i del club | En construcció | ENC-168 |
| Autentico | Validar pagaments, socis i sol·licituds | Ja hi és, al carnet | El segell, en aprovar una alta (ENC-136) i en confirmar un pagament (ENC-131) |
| Averia | Publicar activitats | En construcció | ENC-142 |
| Camilla · Comanda | Apuntar-se i pagar | Els passos hi són, el disseny no | ENC-144 i 148 |
| Tramite · Deposito | La part de pagament i les transferències | Ja hi són | ENC-131 i 135 |
| Vigencia | El temps que queda de llicències i quotes | Ja hi és | ENC-157 |
| Emisor | Factures | El segell ja surt al rebut | Amb les factures (09) |
| Recoveco | Preguntes freqüents | Ja hi és | ENC-119 (fitxes) |
| Errata | Un camp que falta o és erroni | Ja hi és, a tots els formularis | ENC-157 |
| Avisador | Permisos «veure» i «veure i editar» | Ja hi és | ENC-157 |
| Baliza · Apoderado | Notificacions i verificacions | Ja hi són, a la safata d'avisos | ENC-127 |
| Parrilla | Dashboard configurable | Ja hi és | ENC-154 (dreceres) |
| Ramillete · Oleaje · Eclipse · Duermevela | La barra del soci, la portada i el tema clar o fosc | Ja hi són | ENC-157 |
| Convite | Entrar a una activitat, amb les fotos del lloc | Ja hi és | ENC-157; el mapa 3D, al mòdul 12 |
| Desfile · Vistazo | Projectes i sortides a la web | Desfile ja hi és; Vistazo es va retirar perquè no anava amb el dit | ENC-160: una secció «Projectes» amb Vistazo a l'ordinador i Desfile al mòbil |
| Probador · Pregon · Fototeca · Expositor | La web sense codi i les fotos | Fototeca, Probador i Expositor, en part; Pregon, en construcció | ENC-160 i 161; les fotos de fauna, al mòdul 12 |
| Monograma | Els avatars marins | Ja hi és | Mòdul 12 |
| Teletipo · Amanuense | Els xats | En construcció | Mòdul 10. Teletipo, també a la cerca (ENC-153) |
| Seguir | La part social | En construcció | Mòdul 12 |

## Els recursos nous (26/12/2026)

El propietari n'ha triat quinze: tres ja hi eren (Oleaje, Probador i Fototeca) i dotze són nous. S'han obert i mirat funcionant els onze nous de la seva carpeta. **Retén no hi és**, i s'ha mirat a la web de Moxen.

| Recurs | Què és de debò | Per a què el vol | Què se'n fa | Qui ho fa |
|---|---|---|---|---|
| **Retorno** | Barra de mòbil on cada botó guarda el seu camí | Facilitar la navegació al mòbil | El comportament sencer, sobre Ramillete | ENC-174 |
| **Lapso** | Quant triga cada etapa, i quina frena | Dashboard | El bloc «Quant triga cada tràmit» | ENC-173 |
| **Taller** | Seguiment per etapes, amb el que espera la teva resposta | Fer-se soci, un curs o una sortida | «Com va», a l'àrea del soci | ENC-172 |
| **Hábil** | Calculadora de terminis que se salta festius | Posar un curs, una sortida i les dates en general | El camp de data de tota la plataforma | ENC-170 |
| **Genio** | Finestres com les d'un ordinador | Tenir diverses pàgines obertes alhora | Dues pantalles de costat i el gest d'encongir | ENC-175 |
| **Oleaje** | Ones entre seccions | Part de la navegació dels socis o de la web | Ja és a la portada del soci; a la web, entre seccions de la portada. Dins d'un menú, no: retardaria cada clic | ENC-157 |
| **Probador** | Plantilles en miniatura que s'obren en gran | Editar la web | La tria de plantilla en crear una pàgina | ENC-177 |
| **Fototeca** | Biblioteca amb carpetes i selecció múltiple | Gestionar i moure les fotos del club | La biblioteca de fotos | ENC-178 |
| **Hojaldre** | Diàlegs que s'apilen bé | Finestres emergents i reconfirmacions | La peça comuna de diàleg | ENC-169 |
| **Archivo** | Quatre icones amb estat: descarregar, desar, carpeta i paperera | Logotips i la cerca d'inici | Les icones de les dreceres, les descàrregues i les pujades. El logotip del club no s'anima | ENC-154 |
| **Cartelera** | Quatre setmanes amb peces que es mouen de dia | Moure dates i disponibilitat d'instructors | La vista de mes | ENC-165 (c) |
| **Retén** | **No és un gràfic:** és un quadrant de torns que s'omple sol i explica què no hi cap | «Dashboard i grafismes?» | El quadrant d'instructors, on encaixa de debò | ENC-171 |
| **Alambique** | Nodes units amb cables, per retocar una foto | Connectar les pàgines que s'estan fent | El mapa de pàgines i enllaços. El retoc de fotos, no | ENC-176 |
| **Montaje** | Editor de pàgines amb blocs, escriptura directa i un panell d'estil | Editar la web sense tocar codi | És el model de tot el lot J | ENC-158 a 162 i 177 |
| **Reflujo** | Un marc que s'estira i les peces es recol·loquen | L'animació en canviar la mida de la pantalla | La vista prèvia per amplades de l'editor. A la web, les peces es recol·loquen sense animació, perquè en girar el mòbil ja n'hi ha prou | ENC-177 |

**On són.** Els 38 primers es queden a `design/extern/` (P-1273). Els zips nous són a la carpeta del propietari i a la compartida del projecte (`recursos-moxen/`): per treballar no cal pujar-los. **Sempre se'n fa una adaptació, mai una còpia idèntica** (propietari, 26/12/2026).

**Per a tots:** cap no porta dependències. Tots carreguen una tipografia de fora, que se substitueix per la nostra; les fotos de prova no es fan servir, i les dates, els festius, els torns i els imports els calcula el servidor.

### Altres de la mateixa web que encaixen

El propietari convida a buscar-n'hi més. D'aquests només se n'ha llegit la fitxa: abans de fer-los servir, cal el zip.

| Recurs | Què fa | On aniria |
|---|---|---|
| Reintegro | Diu quant es torna segons quan canceles | ENC-169, en desapuntar-se |
| Reitera | Cites que es repeteixen i se salten els festius | ENC-170, sessions d'un curs |
| Suplente | La llista d'espera omple el lloc que queda lliure | Llista d'espera de les activitats |
| Arriendo i Talla | Quantes unitats queden cada dia; la talla, a partir de les mides | Material (lot F) |
| Rebusca i Vado | Buscar dins dels ajustos; què fer quan no hi ha resultats | Cerca global (ENC-153) |
| Escrúpulo | La barra de canvis sense desar | Tots els formularis llargs |
| Sangría | L'arbre de pàgines que s'ordena arrossegant | Menú de la web (ENC-176) |
| Tregua | Una baixa honesta, amb alternatives | Baixa de soci |
| Parangón | Triar el període i comparar-lo amb l'anterior | Dashboard |

Els 20 principis d'animació i les 20 regles de disseny que acompanyen la llista ja són al [sistema de disseny](../../design-system.md#15-regles-b-c-i-d-dels-recursos-externs), i la revisió de cada recurs els fa servir de llista de comprovació.

<a id="enc-165"></a>
## ENC-165 · El calendari de l'administració · PILOT i DISSENY · L, en tres PR · `risc:mitja` · després de l'ENC-142 i l'ENC-169

- **Què cal fer:** un calendari amb totes les activitats i sessions: setmana en graella (Horario), agenda al mòbil i, en obrir un dia, el detall del que s'hi ha de fer (Asueto): sessions, material que surt i torna, i qui hi és.
- **Xocs (Solape):** un mateix instructor, una peça o un lloc a la mateixa hora surt marcat i en una llista. Els calcula el servidor (`apps/activities/calendar.py`) comparant les hores. Una peça no pot ser mai a dues activitats (RN-M03-02): el seu xoc és el de la que s'ha quedat sense dies en canviar una data. `sessions.instructor_warnings` no mira cap hora, només els requisits per fer classe, que ja surten a la fitxa. Què compta com a xoc de lloc: [P-1330](../../decisions/pendents.md).
- **Canviar qui dona una sessió (Reasigna):** si algú falta, es proposen els instructors lliures que compleixen els requisits. Res no es desa fins a «Confirma», i s'avisa els afectats. Surten les sessions d'aquell dia que dona qui falta; els companys que hi ha es queden. Els requisits (RN-M02-26) valen sempre aquí, també si l'ajust VC-46 només avisa. Cada instructor rep un avís a la safata i els inscrits, el correu de canvi de la RN-M02-18: [P-1331](../../decisions/pendents.md).
- **Vista de mes (Cartelera):** quatre setmanes, amb cada activitat al seu dia, el color del tipus i l'estat (esborrany, oberta, plena, feta; els altres estats, amb el seu nom). El seu dia és el que comença; si ja se n'ha fet alguna sessió, el de la primera que falta. Per canviar-la de data, s'arrossega a un altre dia. Si té inscrits, abans surt què passarà (a qui s'avisa, quins xocs hi ha, quin material està reservat) i es confirma amb un motiu (ENC-169). Una activitat feta o cancel·lada no es mou, ni cap a un dia que ja ha passat. Es mouen totes les sessions que falten, els mateixos dies i amb la mateixa hora; la data límit d'inscripció no es toca. Als inscrits els arriba un sol correu (RN-M02-18); als instructors, cap, com quan es canvia des de la fitxa.
- **Permís:** qui gestiona activitats, tot (AC7); l'instructor, les seves sessions (AC9) i sense reassignar, ni cap nom ni activitat d'altri, tampoc als xocs. El material del dia, amb MT7.
- **PR:** (a) calendari, dia i xocs; (b) reassignar; (c) vista de mes i moure.
- **Criteris d'acceptació:** (1) l'instructor no hi veu cap sessió d'altri; (2) un instructor amb una altra sessió a la mateixa hora no es proposa; (3) si mentrestant algú ha canviat la sessió, confirmar avisa i no trepitja res; (4) tot el que es fa arrossegant es pot fer amb botons; (5) la pantalla en construcció desapareix i la seva adreça porta a la nova; (6) moure un curs mou totes les sessions que encara no s'han fet, i cada xoc es veu abans de confirmar.

<a id="enc-166"></a>
## ENC-166 · Finances per àmbit i pagaments pendents per antiguitat · PILOT i DISSENY · M, en dues PR · `risc:alt` (diners)

- **Què cal fer:** (a) **Finances per àmbit (Gastos):** ingressos, costos i benefici, triant departament, tipus d'activitat, subtipus, projecte o curs, i encenent i apagant els que es volen sumar. Per exemple, només les sortides de Minka, o només un curs concret. (b) **Pendents per antiguitat (Cartola):** els càrrecs pendents i retornats en trams, amb el total de cada un.
- **On:** els càlculs són els de `apps/margins/reports.py`; no se'n fa cap de nou. Els pendents surten de `core.Charge`.
- **Configurable:** `treasury.aging_buckets` (30 i 60 dies).
- **Permís:** MG8 (`expenses.reports`) per a (a); T1 per a (b), i el nom del pagador, amb P4.
- **Criteris d'acceptació:** (1) la suma dels àmbits encesos és la de l'informe per departament del mateix període; (2) un ingrés o una despesa mai no compta dues vegades; (3) l'anell té la taula equivalent; (4) la suma dels trams és el total pendent; (5) sense P4 no hi ha cap nom.

<a id="enc-167"></a>
## ENC-167 · Guardar una activitat · PILOT i DISSENY · S · `risc:mitja` (migració petita)

- **Què cal fer:** el punt de llibre (Marcador) a cada activitat, a l'àrea del soci i a la web. Amb compte, es desa al servidor (`activities.SavedActivity`) i surt a «Guardades»; sense compte, el navegador només recorda els identificadors, i s'ofereix crear el compte o rebre el butlletí.
- **Criteris d'acceptació:** (1) la llista la veu només qui l'ha feta; (2) en entrar, les del navegador passen al compte i s'esborren d'allà; (3) una activitat retirada o cancel·lada surt amb el seu estat; (4) una activitat no publicada no es pot guardar; (5) en un esborrat RGPD, les files s'esborren; (6) no es diu a ningú qui l'ha guardada.

<a id="enc-168"></a>
## ENC-168 · Signatures de correu · DISSENY i PILOT · S · `risc:baix`

- **Què cal fer:** fer funcional la pantalla d'Antefirma: es tria la plantilla i el color del club, s'escriuen el càrrec i el contacte, i es copia la signatura amb format o com a text. Una per a cada persona de la junta i una de general.
- **Criteris d'acceptació:** (1) no es desa cap nom ni cap telèfon personal: el que s'escriu només és a la pantalla; (2) la signatura es veu bé enganxada a un correu, també en fosc; (3) només porta el correu, l'adreça i el logotip del club, i cap imatge de fora.

<a id="enc-171"></a>
## ENC-171 · Disponibilitat d'instructors i quadrant (Retén) · PILOT i DISSENY · L, en dues PR · `risc:alt` (migració i dades personals) · després de l'ENC-165

![Proposta: el quadrant d'instructors](../../../design/wireframes/millores-2026-12/i_quadrant.png)

- **Què cal fer:**
  1. **Disponibilitat:** cada instructor marca, des del mòbil, quan pot i quan no: un dia, unes hores o cada setmana. Qui gestiona activitats ho pot fer per ell.
  2. **Quadrant:** les sessions sense instructor a dalt i els instructors a l'esquerra. «Proposa» les omple respectant les regles, i on no pot, diu quina regla ho impedeix i què ho arreglaria («falta un instructor de nivell 2 dissabte»). Res no es desa fins a «Confirma», i s'avisa cada instructor.
- **Regles que ja hi són:** els requisits de l'instructor (RN-M02-26) i els xocs de l'ENC-165. **Noves i configurables:** `activities.instructor_rest_hours` (0) i `activities.instructor_max_sessions_week` (0, sense límit).
- **Dades (02):** `InstructorAvailability` (persona, des de, fins a, repetició, puc o no puc). **No demana cap motiu**, i la pantalla no té on escriure'l: un motiu podria ser una dada de salut.
- **Permís:** l'instructor, la seva; AC7, la de tots. Ningú més no la veu. Les passades s'esborren al cap de `activities.availability_keep_days` (90).
- **Com ho calcula:** el servidor, amb un límit de temps de dos segons. Si no troba la solució completa, ensenya la millor i ho diu.
- **Criteris d'acceptació:** (1) mai no es proposa ningú que no compleixi els requisits o que hagi dit que no pot; (2) amb les mateixes dades surt la mateixa proposta; (3) la feina es reparteix: a igualtat, primer qui té menys sessions aquell mes; (4) qui no ha marcat res surt com a «no ho ha dit», no com a disponible; (5) si algú canvia la disponibilitat després d'assignar-lo, s'avisa i no es treu sol; (6) un instructor no veu la disponibilitat dels altres.

<a id="enc-172"></a>
## ENC-172 · «Com va»: el recorregut, a l'àrea del soci (Taller) · DISSENY i PILOT · M · `risc:mitja` · després de l'ENC-135

![Proposta: com va un curs](../../../design/wireframes/millores-2026-12/i_recorregut.png)

- **Què cal fer:** una targeta que diu en quin punt ets, què s'ha fet i quan, què ve ara i, a dalt, **què espera de tu**, amb el botó per fer-ho.

| Recorregut | Etapes |
|---|---|
| Fer-se soci | Sol·licitud enviada, revisada, quota pagada, carnet |
| Un curs | Inscripció, pagament, classes (3 de 6), avaluació, homologació (només si dona una titulació oficial), titulació |
| Una sortida | Inscripció, pagament, material, el dia, feta |
| Una llicència | Demanada, pagada, tramitada, activa (sense «pagada» si va inclosa en un curs) |

- **On:** una peça (`templates/members/_recorregut.html`) i, a cada mòdul, un servei que torna les etapes a partir dels estats que ja hi ha. Cap estat ni taula nova. Surt a l'inici del soci, a la fitxa pública de l'activitat (només a qui hi té plaça, en lloc del botó d'inscriure's) i a la pantalla de després d'enviar la sol·licitud d'alta (només si és «per a mi»: la resposta d'una altra persona no diu res del seu estat, CA-M01-02). L'administració veu la mateixa a la fitxa de la persona, sense l'acció i amb els permisos d'aquella pantalla.
- **PR:** la peça, #1220; després, una per a fer-se soci, una per a una llicència i una per a un curs i una sortida; la fitxa de l'activitat, a part.
- **Criteris d'acceptació:** (1) una etapa només surt feta si el servidor la té feta; el pagament, només confirmat; (2) si una sol·licitud es rebutja, el recorregut ho diu amb el que ja es comunica a la persona i què es pot fer, i no queda a mitges (el motiu intern no hi surt: RN-M01-88 i [P-1289](../../decisions/pendents.md)); (3) si no cal pagar o no cal material, l'etapa no surt; (4) els textos de cada etapa són editables; (5) no mostra cap nota interna ni qui l'ha revisat; (6) un lector de pantalla diu «etapa 3 de 6, ara».
