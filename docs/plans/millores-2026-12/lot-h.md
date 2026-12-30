# Lot H. Navegació i cerca global

**Què s'hi guanya:** l'administració es fa servir com un navegador: `Ctrl+K` a tot arreu, una pàgina d'inici amb cercador i dreceres, i pestanyes que es queden.
**Peticions:** H1 a H4 · **Respostes:** 12 = A i 13 = A · **Depèn de:** l'ENC-120 (`unaccent`). Les pantalles noves dels lots C, E i F ja han de ser al menú.
**Ordre dins del lot:** ENC-153, 154, 155 i 156. Cada un serveix sense el següent. L'ENC-174 i l'ENC-175 surten dels recursos nous.

<a id="enc-153"></a>
## ENC-153 · Cerca global amb Ctrl+K · PILOT i DISSENY · L, en tres PR · `risc:alt` (dades personals i migració)

![Proposta: la cerca global](../../../design/wireframes/millores-2026-12/h4.png)

- **Què cal fer:** una barra a dalt de tota l'administració, que s'obre amb `Ctrl+K` (`⌘K` al Mac). Resultats per grups, amb fletxes i Retorn. Sense escriure res, el que s'ha obert últimament i les dreceres.

| Troba | Buscant per | Permís |
|---|---|---|
| Socis i usuaris | Nom, número, correu, telèfon; document, amb C2 | El del llistat |
| Activitats i cursos | Nom, lloc, data | El del llistat |
| Pagaments, càrrecs i moviments | Referència, concepte, import | B6 i P4; els moviments, T1 |
| Llicències | Número, amb C6; nom de la persona, amb P4 | LC4 |
| Material: peces, tipus, centres i llocs | Codi, tipus o nom | El de cada pantalla: MT3, MT8 i AC21 |
| Pantalles i accions | Nom i sinònims («cobrar», «neoprè») | El del menú |
| Ajustos | Nom i ajuda | El de l'apartat |
| Pàgines i ajuda de la web | Títol | WP1 (només les assignades, si és per pàgina) i WP4 |

- **Com:** `apps/core/search.py` amb un registre, com el del menú: cada mòdul hi declara què s'hi busca, amb quin permís i on porta. El servidor només consulta el que el compte pot obrir. `unaccent` i `pg_trgm`, per trobar «Garcia» amb «garcia» o «Gracia». Sense índexs: mesurat el 30/12/2026, amb un any de dades el PostgreSQL no en faria servir cap, i amb 5.000 persones només s'estalviarien 5 ms.
- **Privacitat:** el text va per `POST` i no queda ni a l'adreça ni al registre d'activitat. Mai no es diu que hi ha resultats amagats. El recent es desa al navegador només com a adreces, mentre dura la sessió.
- **Configurable:** `core.search_per_minute` (30 per compte; de 5 a 300), `core.search_results_per_group` (5; de 3 a 20) i `core.search_synonyms` (una línia per paraula: «cobrar = Pagaments»). El límit de la P-895 no canvia.
- **PR:** (a) registre, pantalles, accions i ajustos; (b) persones, activitats i diners; (c) la resta i els sinònims.
- **Regla del pla:** RN-M01-110 nova, amb la taula i la privacitat.
- **Criteris d'acceptació:** (1) una prova recorre cada font amb un compte sense permís i no en treu res; (2) un instructor no troba cap persona de fora de les seves sessions; (3) amb les dades de demostració, respon en menys de mig segon; (4) es fa servir només amb teclat i el lector diu quants resultats hi ha; (5) dins d'un camp de text, `Ctrl+K` també funciona i no perd el que s'hi ha escrit; (6) una persona anonimitzada només surt per la referència.

<a id="enc-154"></a>
## ENC-154 · La pàgina d'inici · DISSENY i PILOT · M · `risc:mitja` (migració petita)

![Proposta: la pàgina d'inici](../../../design/wireframes/millores-2026-12/h3.png)

- **Què cal fer:** el logotip, el cercador de l'ENC-153 amb el cursor a dins, **les teves dreceres**, amb les icones animades d'Archivo (la carpeta s'obre, la descàrrega cau a la safata), i, a sota, «Per fer ara» (P-1121). Marxen les targetes que repeteixen el menú.
- **Dades:** `accounts.Shortcut` (compte, nom, adreça interna, icona d'una llista, ordre). Fins a 24 per compte (`accounts.max_shortcuts`).
- **Crear-les:** enganxant un enllaç, o amb «Fes-ne una drecera» a les pantalles del menú i a les fitxes que ja saben quin permís demanen (`apps/core/page_titles.py`). Com que els filtres són a l'adreça (lot A), «Socis impagats» pot ser una drecera.
- **On:** `templates/accounts/admin_home.html` i `apps/accounts/work_queue.py`, que no canvia.
- **Criteris d'acceptació:** (1) només s'accepten adreces de l'administració: una de fora, `//` o `javascript:` es rebutgen; (2) una drecera a una pantalla sense permís no surt; (3) s'ordenen arrossegant i amb botons; (4) el nom el posa la persona, i se li diu que no hi posi dades de ningú; (5) cada compte veu les seves.

<a id="enc-155"></a>
## ENC-155 · Una barra de pestanyes per a tot · DISSENY i PILOT · L · `risc:mitja` · després de l'ENC-136

![Proposta: la barra de pestanyes](../../../design/wireframes/millores-2026-12/h1.png)

- **Què cal fer:** Solapas passa a valer per a qualsevol pantalla. Totes de la mateixa mida; un nom que no hi cap s'esvaeix i, en passar-hi el cursor o el focus, corre una vegada i torna. El menú canvia la pestanya on ets; una fitxa n'obre una de nova o salta a la que ja hi ha; «+» obre l'inici.
- **Què es desa:** a `sessionStorage`, només l'adreça, l'ordre, el punt de la pàgina i quines seccions són obertes. El títol («Soci 0042 · Nom») el posa el servidor cada cop, amb el permís del moment. Canvia la P-96 B: el nom es veu, però no es desa enlloc.
- **No perdre on eres:** en tornar a una pestanya, es recupera el punt de la pàgina, les seccions obertes, els filtres i la pàgina del llistat. És el que demana el propietari per a Solapas.
- **Com:** cada pestanya torna a carregar la pàgina. No es guarden pàgines vives.
- **On:** `static/js/solapas.js`, §6.11 del sistema de disseny i la plantilla base de l'administració. Un punt nou torna els títols d'una llista d'adreces (`POST`).
- **Criteris d'acceptació:** (1) cap nom ni correu a `sessionStorage` ni a `localStorage`; (2) en tancar la sessió no en queda cap; (3) perdre un permís fa desaparèixer la pestanya; (4) marxar amb canvis sense desar avisa; (5) el text que corre s'atura en treure el cursor i no es mou amb el moviment reduït (WCAG 2.2.2); (6) al mòbil, un botó amb el nombre n'obre la llista; (7) fletxes, Inici, Fi i Supr, segons el patró del W3C; (8) sense JavaScript, l'administració funciona com ara; (9) anar a una altra pestanya i tornar deixa la pantalla al mateix punt, amb els mateixos filtres.

<a id="enc-156"></a>
## ENC-156 · Fixar, tancar-les totes, córrer i tirar enrere · PILOT i DISSENY · M · `risc:mitja` (migració petita) · després de l'ENC-155

- **Què cal fer:** fixar una pestanya (queda a l'esquerra i a qualsevol ordinador), «Tanca-les totes» (menys les fixades), una barra per córrer quan no hi caben, enrere i endavant de cada pestanya, i «Torna a obrir l'última».
- **Dades:** `accounts.PinnedTab` (compte, adreça interna, ordre), amb la mateixa validació que les dreceres.
- **Criteris d'acceptació:** (1) les fixades hi són en tornar a entrar i no les veu cap altre compte; (2) «Tanca-les totes» avisa si n'hi ha amb canvis sense desar; (3) les fletxes del navegador continuen funcionant; (4) no es fa servir cap drecera de Chrome (`Ctrl+T`, `Ctrl+W`, `Ctrl+Tab`).

<a id="enc-174"></a>
## ENC-174 · La barra del mòbil recorda on eres (Retorno) · DISSENY i PILOT · M · `risc:mitja`

- **Què cal fer:** a l'àrea del soci, cada botó de la barra de baix guarda el seu camí. Si estaves mirant una sortida, vas a «Carnet» i tornes a «Activitats», trobes la mateixa sortida, al mateix punt. Tocar el botó on ja ets torna al principi de l'apartat. A dalt, una fletxa amb el nom de la pantalla anterior.
- **On:** `templates/members/_ramillete.html` i `static/js/ramillete.js`. Ramillete es queda: Retorno n'és el comportament. Val també per a l'administració al mòbil, amb la llista de pestanyes de l'ENC-155.
- **Què es desa:** a `sessionStorage`, l'adreça i el punt de la pàgina de cada apartat. Mai el que s'ha escrit: si hi ha un formulari a mitges, s'avisa abans de marxar.
- **El gest d'enrere** és el del telèfon. No en fem un de propi, perquè xocaria amb el de l'iPhone i el de l'Android.
- **Criteris d'acceptació:** (1) el botó enrere del telèfon i la fletxa van al mateix lloc; (2) si la pantalla desada ja no es pot obrir, s'obre el principi de l'apartat; (3) en tancar la sessió no en queda res; (4) un enllaç d'un correu obre la seva pantalla, i la fletxa porta al principi de l'apartat; (5) després de pagar, tornar enrere no torna a obrir el pagament.

<a id="enc-175"></a>
## ENC-175 · Dues pantalles de costat (Genio) · DISSENY i PILOT · L · `risc:alt` (capçalera de seguretat) · després de l'ENC-156

![Proposta: dues pestanyes de costat](../../../design/wireframes/millores-2026-12/h_costat.png)

- **Què cal fer:** arrossegar una pestanya a la meitat dreta, o «Posa-la al costat», parteix la pantalla en dues: per exemple, la llista de pagaments i la fitxa del soci. Una guia ensenya on quedarà, la ratlla del mig es mou, i en tancar-ne una l'altra torna a ocupar-ho tot. En minimitzar-la, s'encongeix fins a la seva pestanya: és el gest de Genio.
- **Per què no finestres soltes:** amb finestres flotants, com en un ordinador, s'ha d'anar col·locant cada una i al portàtil no hi caben. Dues de costat fan el que es demana, tenir-ne més d'una a la vista, i les altres són a un clic a la barra.
- **Com:** la segona pantalla és un marc de la mateixa administració. Avui `X_FRAME_OPTIONS` és `DENY`: passa a `SAMEORIGIN` només a les pantalles de l'administració que s'hi poden obrir. Entrar, el doble factor, els permisos i la seguretat del compte es queden en `DENY`.
- **Límits:** només a partir de 1.280 px d'amplada, i dues com a màxim.
- **Criteris d'acceptació:** (1) cap web de fora no pot posar cap pantalla nostra dins d'un marc, i les excloses, tampoc nosaltres; (2) cada meitat demana els seus permisos; (3) si caduca la sessió en una, les dues porten a entrar; (4) amb la finestra estreta, la segona torna a ser una pestanya i no perd el que s'hi ha escrit sense avisar; (5) la ratlla es mou amb les fletxes, i `F6` passa d'una meitat a l'altra.
