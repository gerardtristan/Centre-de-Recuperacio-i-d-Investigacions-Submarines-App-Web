# Lot H. Navegació i cerca global

**Què s'hi guanya:** l'administració es fa servir com un navegador: `Ctrl+K` a tot arreu, una pàgina d'inici amb cercador i dreceres, i pestanyes que es queden.
**Peticions:** H1 a H4 · **Respostes:** 12 = A i 13 = A · **Depèn de:** l'ENC-120 (`unaccent`). Les pantalles noves dels lots C, E i F ja han de ser al menú.
**Ordre dins del lot:** ENC-153, 154, 155 i 156. Cada un serveix sense el següent.

<a id="enc-153"></a>
## ENC-153 · Cerca global amb Ctrl+K · PILOT i DISSENY · L, en tres PR · `risc:alt` (dades personals i migració)

![Proposta: la cerca global](../../../design/wireframes/millores-2026-12/h4.png)

- **Què cal fer:** una barra a dalt de tota l'administració, que s'obre amb `Ctrl+K` (`⌘K` al Mac). Resultats per grups, amb fletxes i Retorn. Sense escriure res, el que s'ha obert últimament i les dreceres.

| Troba | Buscant per | Permís |
|---|---|---|
| Socis i usuaris | Nom, número, correu, telèfon; document, amb C2 | El del llistat |
| Activitats i cursos | Nom, lloc, data | El del llistat |
| Pagaments, càrrecs i moviments | Referència, concepte, import | P4 i T |
| Llicències i material | Número, codi de la peça | LC i MT |
| Pantalles i accions | Nom i sinònims («cobrar», «neoprè») | El del menú |
| Ajustos | Nom i ajuda | El de l'apartat |
| Pàgines i ajuda de la web | Títol | WP |

- **Com:** `apps/core/search.py` amb un registre, com el del menú: cada mòdul hi declara què s'hi busca, amb quin permís i on porta. El servidor només consulta el que el compte pot obrir. `unaccent` i `pg_trgm`, amb índexs, per trobar «Garcia» amb «garcia» o «Gracia».
- **Privacitat:** el text va per `POST` i no queda ni a l'adreça ni al registre d'activitat. Mai no es diu que hi ha resultats amagats. El recent es desa al navegador només com a adreces, mentre dura la sessió.
- **Configurable:** `core.search_per_minute` (30 per compte; de 5 a 300), `core.search_results_per_group` (5; de 3 a 20) i els sinònims, una llista editable. El límit de la P-895 no canvia.
- **PR:** (a) registre, pantalles, accions i ajustos; (b) persones, activitats i diners; (c) la resta i els sinònims.
- **Regla del pla:** RN-M01-110 nova, amb la taula i la privacitat.
- **Criteris d'acceptació:** (1) una prova recorre cada font amb un compte sense permís i no en treu res; (2) un instructor no troba cap persona de fora de les seves sessions; (3) amb les dades de demostració, respon en menys de mig segon; (4) es fa servir només amb teclat i el lector diu quants resultats hi ha; (5) dins d'un camp de text, `Ctrl+K` també funciona i no perd el que s'hi ha escrit; (6) una persona anonimitzada només surt per la referència.

<a id="enc-154"></a>
## ENC-154 · La pàgina d'inici · DISSENY i PILOT · M · `risc:mitja` (migració petita)

![Proposta: la pàgina d'inici](../../../design/wireframes/millores-2026-12/h3.png)

- **Què cal fer:** el logotip, el cercador de l'ENC-153 amb el cursor a dins, **les teves dreceres** i, a sota, «Per fer ara» (P-1121). Marxen les targetes que repeteixen el menú.
- **Dades:** `accounts.Shortcut` (compte, nom, adreça interna, icona d'una llista, ordre). Fins a 24 per compte (`accounts.max_shortcuts`).
- **Crear-les:** enganxant un enllaç, o amb «Fes-ne una drecera» a qualsevol pantalla. Com que els filtres són a l'adreça (lot A), «Socis impagats» pot ser una drecera.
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
