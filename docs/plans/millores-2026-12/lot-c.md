# Lot C. Persones: socis i no socis

**Què s'hi guanya:** qui no és soci deixa de ser una fila de només lectura: té fitxa, compte i historial, com un soci.
**Peticions:** C1 a C4 · **Respostes:** 2 = A, 3 = B i 4 = A (com a excepció) · **Depèn de:** l'ENC-119, l'ENC-120 i l'ENC-122. L'ENC-136 no depèn de res.

## Regles del lot

1. **Tothom qui interactua amb el C.R.I.S. té compte** i les seves dades documentades. És la norma; l'enllaç de pagament sense entrar és l'excepció.
2. **Qui no és soci es diu «no soci»** ([decisió 136](../../decisions/136-qui-no-es-soci-es-diu-no-soci.md)): «Preu de soci» i «Preu no soci», «Oberta a no socis», «No socis». «Usuari» és qualsevol compte, socis inclosos. Al codi els noms no canvien.
3. **Dos casos sense compte propi:** un menor de 14 anys (Q-012, RN-M01-87) i qui no té correu. Pel primer, totes les comunicacions van al representant, com ara.

<a id="enc-136"></a>
## ENC-136 · Aprovar o rebutjar des de la fitxa de l'alta · PILOT · S · `risc:alt` (dades de socis)

![Proposta: la fitxa d'una alta amb les accions](../../../design/wireframes/millores-2026-12/c1.png)

- **Què cal fer:** a la capçalera de `socis/altes/<id>/`, «Aprova» i «Rebutja» (amb el motiu obligatori), i l'avís de possible duplicat a dalt, abans dels botons. Mateixes rutes, servei, permís (P3) i control de conflicte d'interès que la llista.
- **On:** `templates/members/join_request_detail.html` i la seva vista. També: la pestanya de l'alta deixa de dir el nom (avui el desa al navegador, contra la P-96) i diu «Alta» i el número.
- **Criteris d'acceptació:** (1) el resultat és el mateix que des de la llista; (2) sense P3 no hi ha botons i la ruta respon «no trobat»; (3) ningú no aprova la seva; (4) una alta ja resolta no ensenya botons, i diu de qui era, qui l'ha resolta i quan; (5) `sessionStorage` no conté cap nom; (6) «Altes pendents» té les pestanyes «Per respondre», amb el nombre, i «Historial», amb les aprovades i les rebutjades, la més recent primer.
- **Precisions en construir-lo:** fins ara la fitxa d'una alta resolta responia «no trobat»; pel criteri 4 passa a obrir-se amb el nom, l'estat, qui i quan, el motiu, el tipus demanat i, amb P4, el número de soci, sense cap altra dada de la persona ([P-1290](../../decisions/pendents.md), decisió [135](../../decisions/135-respostes-del-propietari-del-27-12-2026.md)). En resoldre des de la fitxa es torna a la fitxa. Els botons i l'avís són els de la llista («Aprova l'alta» i «Rebutja», que obre el motiu; sense punts suspensius, ENC-119); l'enllaç a l'altra persona i «Compara'ls» de la imatge no existeixen i no s'hi fan.
- **L'historial (complement, decisió 135):** `socis/altes/historial/`, amb el mateix permís (P3a) i el servei de llistats de l'[ENC-120](lot-a.md#enc-120). Es busca pel nom i, amb P4, pel número de soci; es filtra per estat i per la data de la resolució, i s'ordena per persona, tipus, estat i data. El nom porta a la fitxa del soci amb l'etiqueta `{% persona %}`, i «Veure l'alta», a la de l'alta. Una persona anonimitzada hi surt amb la referència, sense el número, i cap cerca no la troba. Les cancel·lades no hi surten.

<a id="enc-137"></a>
## ENC-137 · «Usuaris» i «Preu general» a tots els textos · DISSENY · S · `risc:baix`

**Substituït per la [decisió 136](../../decisions/136-qui-no-es-soci-es-diu-no-soci.md) (27/12/2026):** els textos tornen a dir «no soci».

- **Criteri d'acceptació:** una prova recorre plantilles i textos traduïbles i no troba «Preu general», «Recàrrec general» ni «Oberta a usuaris».

<a id="enc-138"></a>
## ENC-138 · Llistat i fitxa de no soci · PILOT i DISSENY · L, en dues PR · `risc:alt` (dades personals i permisos)

![Proposta: el llistat d'usuaris](../../../design/wireframes/millores-2026-12/c2a.png)
![Proposta: la fitxa d'un usuari](../../../design/wireframes/millores-2026-12/c2b.png)

- **Què cal fer:** (a) «No socis» al grup Persones, amb el patró del lot A: nom, correu, data d'alta (`Person.created_at`), pagaments pendents i el filtre «Sense compte»; (b) la fitxa: resum, dades, compte, activitats i cursos, pagaments i càrrecs, llicències d'un dia, titulacions, consentiments i butlletí, en seccions plegables. «Edita les dades» (M2) i «Fes-lo soci», que obre l'alta presencial ja omplerta amb el flux de sempre.
- **On:** `apps/members/views/admin_non_members.py`, `templates/members/non_members.html` i una plantilla de fitxa que reutilitza les peces de la del soci. Cap model nou. L'adreça antiga porta a la nova.
- **Permisos:** P24 passa a dir «No socis: llistat i fitxa» i la **secretaria** el té (avui, tresorer i administrador). **P25 nou** (`members.users.contact`, «Telèfon i adreça dels no socis»): secretaria i administrador, tot; responsable de cursos, «les seves activitats», i només hi arriba des dels participants. Document, C2; data de naixement, C1.
- **Regla del pla (RN-M01-109), text nou:** «**No socis.** Les persones que no són sòcies (alumnes, assistents, llicències d'un dia, comptes sense fitxa) tenen llistat i fitxa amb P24. El telèfon i l'adreça demanen P25; el document, C2, i la data de naixement, C1. S'editen amb M2, i «Fes-lo soci» fa servir el flux d'alta. No hi surt qui té un compte d'administrador (P-1118). Les dades segueixen el bloqueig i l'anonimització de la P-941 (decisió 134).»
- **Com s'ha fet la (a) (28/12/2026):** l'adreça és `no-socis/`, i `socis/sense-fitxa/` hi porta. Manen les columnes del text i no les de la imatge: les activitats surten del llistat i seran a la fitxa, amb AC7 i AC8, com a la del soci (P-1275). «Pagaments» diu el total pendent o retornat, o «Al dia», i també filtra. «Sense compte» fa servir la mateixa condició que «Enllaços de convidat»: persona activa sense cap compte personal. Una persona anonimitzada surt amb la referència i cap cerca no la troba. «Crea un usuari», de la imatge, no és d'aquest encàrrec.
- **Com s'ha fet la (b) (28/12/2026):** la fitxa és `no-socis/<número>/`. Diu si té compte i no el convida (ENC-140). «Pagaments» demana B6 i hi afegeix el que té per pagar; «Activitats i cursos», AC7 i AC8; «Consentiments», C2: com a la fitxa del soci. Sense P24, P25 només obre la de qui té una inscripció viva a una activitat de qui mira, i només amb aquestes inscripcions; un intent sobre una altra persona és «no trobat» i queda al registre (CA-M02-16). El nom d'un no soci enllaça la fitxa a tots els llistats de l'ENC-122. Queden per a la (c): llicències, titulacions, «Edita les dades», «Fes-lo soci» i el butlletí.
- **Com s'ha fet la (c) (28/12/2026):** «Llicències» demana LC4 (i C6 per a la caducitat i el número federatiu), i «Titulacions», AC29. «Edita les dades» demana M2 i P24, i només hi surten els camps que el compte pot veure; el que la persona encara no té (cognoms, correu o telèfon) es pot deixar buit, i el que té no es buida. «Fes-lo soci» (P2) obre `…/altes/nova/?persona=<número>`, sense cap altra dada a l'adreça. L'alta va a la persona que ja hi és i només n'omple el que li falta (cognoms, telèfon, adreça i document), amb els mateixos avisos de possible duplicat que l'alta presencial: si el nom, el document o l'adreça escrits no són els de la fitxa, es rebutja i diu quins. El correu i el telèfon diferents queden a la sol·licitud (Q-042). Si ja és sòcia, porta a la fitxa de soci; si ja té una alta pendent, no en crea cap altra, no omple res i no envia cap altre rebut. «Butlletí» surt amb `website.newsletter_enabled` encès i WP7 ([P-1279](../../decisions/pendents.md)).
- **Criteris d'acceptació:** (1) sense P25, l'HTML no porta ni telèfon ni adreça; (2) el responsable de cursos no pot obrir la fitxa de qui no és a cap activitat seva; (3) «Fes-lo soci» no crea cap persona nova ni en perd l'historial; (4) qui ja és soci porta a la fitxa de soci; (5) una persona anonimitzada surt amb «A-NNNN» i sense accions; (6) editar deixa el valor anterior al registre.

<a id="enc-139"></a>
## ENC-139 · El butlletí, a la seva pantalla · PILOT · S · `risc:mitja` · després de l'ENC-121

- **Què cal fer:** «Subscriptors» es queda com a pantalla a part, al grup de la web (resposta 3 = B, 26/12/2026). S'hi posa el patró del lot A: cercador per correu, estat, dates i ordre. Si el correu és el d'una persona, la fila enllaça a la seva fitxa; i la fitxa de l'usuari diu si rep el butlletí.
- **On:** `website_subscribers` i `apps/website/newsletter.py`. Cap model nou.
- **Criteris d'acceptació:** (1) la pantalla continua demanant WP7; (2) una subscripció no crea cap persona ni s'hi ajunta (P-492; RGPD art. 5.1.b); (3) sense permís per a la fitxa, no es diu que hi ha coincidència; (4) només s'hi veu el correu, l'estat i la data; (5) l'exportació CSV porta les files filtrades, només confirmades, i queda al registre.
- **Què ja hi era (ENC-030 i ENC-121):** la pantalla amb WP7, la cerca pel correu, el filtre de dates, l'ordre, les pàgines i el CSV amb registre, que portava sempre tots els subscriptors.
- **Com s'ha fet (28/12/2026):** el filtre «Estat» té «Confirmada» (d'inici, com fins ara) i «Pendent de confirmar» ([P-1287](../../decisions/pendents.md)); mai surten barrejades. Els pendents no surten mai al CSV: ningú no hi ha consentit. Una baixa no surt: ja no en queda el correu (M07-12). La data és la de confirmació o, si és pendent, la de la petició. La preferència deixa de sortir a la pantalla i es queda al CSV; els recomptes per preferència continuen a la pantalla d'enviar el butlletí.
- **L'enllaç a la fitxa:** va sobre el correu, amb l'etiqueta `{% persona %}` de l'[ENC-122](lot-a.md#enc-122), sense el nom. Si més d'una persona fa servir el correu, no n'hi ha. Amb «dades mínimes» tampoc, perquè aquella fitxa no ensenya el correu. Que la fitxa digui si es rep el butlletí es fa a l'[ENC-138](#enc-138), amb `newsletter.receives_newsletter(email)`.

<a id="enc-140"></a>
## ENC-140 · El compte és la norma · PILOT · L, en dues PR · `risc:alt` (autenticació i dades personals)

- **Què cal fer:**
  - (a) En crear un usuari (inscripció presencial o llicència de fora; «Crea un usuari» encara no existeix i és de l'[ENC-144](lot-e.md#enc-144)), rep sola la invitació per activar el compte (`invitations.send`, un sol ús i caducitat). La fitxa diu «Encara no té compte», quan es va enviar l'última i deixa tornar-la a enviar.
  - (b) «Enllaços de convidat» passa a dir-se **«Pagaments de persones sense compte»** i va a Cobraments. L'enllaç de pagament (7 dies, V-02: un termini de seguretat escrit al codi, no un ajust) continua, com a acció secundària, amb M5; després de pagar, la pàgina convida a crear el compte.
- **On:** `apps/accounts/invitations.py`, `apps/activities/guests.py`, `apps/licences/guests.py`, `apps/core/guest_links.py` i `views/guest.py`; `navigation.py`.
- **Configurable:** `accounts.invite_new_users` (encès) i el text del correu, editable com la resta.
- **Regla del pla:** substitueix la 021. Les frases de M02 que diuen «Inscriure'm sense compte» (M02-5, pas 2) passen a dir que inscriure's demana compte (108, C.1) i que a l'usuari inscrit al taulell se li envia la invitació.
- **Criteris d'acceptació:** (1) crear un usuari amb correu envia una sola invitació, encara que s'apunti a dues activitats el mateix dia; (2) un menor de 14 anys o qui no té correu no en rep cap, i la fitxa diu per què; (3) si el correu ja és d'un compte, no se'n crea cap altre i no es revela a qui ho demana; (4) en activar el compte, hi troba les inscripcions i els pagaments pendents; (5) l'enllaç de pagament no obre res més que aquell càrrec; (6) «Sense compte» compta el mateix al llistat i a la pantalla de pagaments, per a qui té un càrrec pendent.
- **Com s'ha fet la (a) (28/12/2026):** `invitations.invite_new(persona)` és l'única porta, i la criden la inscripció presencial (persona nova o ja existent, `apps/activities/guests.py`) i la llicència per a qui no és soci (`apps/licences/guests.py`). «Crea un usuari» l'haurà de cridar.
  - **Ho decideix la cua:** qui inscriu només hi posa una tasca amb l'identificador de la persona, dins de la transacció. Així el formulari públic triga igual tant si el correu ja és d'algú com si no.
  - **Una de vigent** per persona, i **cap si el correu també és d'una altra persona activa**: el compte quedaria lligat a la persona equivocada (un soci sense compte apuntat al taulell com si fos nou). Cada inscripció amb dades noves crea una altra persona (RN-07), i per tant no rep un segon correu. No hi compten els menors de 14 anys, que no poden tenir compte; el correu del representant d'un menor tampoc no serveix per al menor (RN-M01-87). Si el club té dues fitxes amb el mateix correu, no en rep cap ni es pot enviar a mà fins que es canvia el correu d'una (la fitxa no deixa buidar-lo). Si l'última ja ha caducat i la persona encara no té compte, una inscripció nova n'envia una altra, mai dues de vigents alhora (P-1288, decisió [137](../../decisions/137-respostes-del-propietari-del-28-12-2026.md)).
  - **Un soci pendent, actiu o impagat** no la rep per aquí: té la de l'alta o la campanya de mandats. Un soci **de baixa** sí, amb el text de qui no és soci. Tampoc no la rep qui té un compte d'administrador (P-1118).
  - **El text** és propi i editable (`invitacio-no-soci`, a «Textos dels correus: socis») i no diu «soci». També el rep qui, sense ser soci, fa servir «Crea el compte» o Google amb un correu que el club ja té: fins ara li deia que la seva alta de soci estava aprovada.
  - **Per a la fitxa** (es connecta amb l'[ENC-138](#enc-138) b): `invitations.account_status(persona)`, `can_resend(compte)` i la ruta `administration:person_invite` (POST, M2 i P24, amb els límits de RN-M01-58). Quan el correu no serveix, el motiu és sempre el mateix: diu què ha de fer la secretaria i no diu de qui és.
- **Com s'ha fet la (b) (28/12/2026):** les adreces, els permisos i els noms de codi no canvien (`administration:guest_links`, M5). Canvia també el nom que la gent llegeix al catàleg de permisos, al registre d'activitat i a «Reenvia un enllaç de pagament».
  - **L'acció principal és el compte:** a la llista, el nom porta a la fitxa, on hi ha la invitació; l'enllaç de pagament és un botó petit.
  - **Després de pagar,** la pàgina del pagament i la de l'enllaç conviden a crear el compte només quan el servidor té el càrrec pagat. El text és el mateix per a tothom i porta a «Crea el compte», que tampoc no diu si el correu ja en té. No surt a un menor de 14 anys, a qui no té correu a la fitxa ni a qui ja ha entrat amb un compte.
  - **A la fitxa,** la data de l'última invitació la veu qui té P24. El motiu pel qual no se'n pot enviar cap, només qui la podria enviar (M2 i P24): i sense C1 no diu que és per l'edat (RN-M01-48). Dos clics seguits envien un sol correu. Sense P24, la fitxa no diu res del compte.
  - **Criteri 6:** una sola condició, `guest_links.without_account()`, per a les dues pantalles. La de pagaments porta, a més, els socis i els administradors que encara no tenen compte personal.

<a id="enc-141"></a>
## ENC-141 · CLAUDE.md, la frase dels comptes · PILOT · S · `risc:alt` (CLAUDE.md) · **espera el «fusiona la #N» del propietari**

- **Què cal fer:** una PR que només toca una frase de «Regles que sempre s'han de complir». Avui: «Un no soci (…) també és una persona: no té compte per defecte, s'inscriu i paga com a convidat amb un enllaç segur, i el compte és opcional (decisió 021).»
- **Text nou:** «Un usuari que no és soci (alumne, assistent, llicència d'un dia) també és una persona, amb les seves dades i un compte: en crear-lo rep la invitació per activar-lo. L'enllaç segur per pagar sense entrar es manté com a excepció, per a qui només ha de pagar. Un menor de 14 anys no té compte propi (decisió 134, que substitueix la 021).»
- **Quan:** just abans de l'ENC-140.
