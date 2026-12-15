# Auditoria del disseny de la plataforma (desembre de 2026)

Tasca T-DX-220 (sessió REVISIÓ DE DISSENY). Feta el 15/12/2026 sobre `master` b00ef338, amb una base de dades local i només dades inventades (`seed_demo_data`). No s'hi ha canviat cap fitxer de codi ni cap plantilla. Les correccions s'apliquen quan el propietari digui «aplica», PR a PR, en l'ordre de l'apartat 6.

**Abast.** S'han capturat 786 combinacions d'adreça i perfil pantalles a 1280 i a 390 px, amb 13 perfils: la web pública, 9 socis de proves en estats diferents, i l'administrador, la secretaria, el tresorer, el president, l'instructor i la coordinació de cursos. A més, hi ha 74 captures especials: tema clar i fosc, el ventall i el menú «Més», la sessió caducada, els errors 404 i 403 i el flux d'inscripció. Les captures i la fulla de contactes són a `tmp/auditoria-disseny/` (fora de git, T-DX-210) i no es pugen al repositori. També s'hi revisen els problemes del document del propietari «Problemes de l'app fase 1.5» (apartat 3).

## 1. Resum

1. **Estat general.** La plataforma fa la feina i les parts sensibles es comporten bé: el 404 neutre, la revocació d'un mandat, la nota i el TOTP en els canvis delicats i els estats buits de l'RGPD. Però la pantalla no ajuda prou a fer cada tasca: el color no marca la jerarquia, a la vista hi ha codis interns i alguns estats diuen coses contradictòries.
2. **Notes.** Les 286 files de l'apartat 5 donen 37 referències, 214 millorables i 31 sense sentit. Una fila pot agrupar pantalles iguals. Hi ha 4 captures més que no mostraven la pantalla real, i no compten.
3. **CF1, el color no diu la jerarquia.** Al tema clar, les targetes són més fosques que la pàgina i porten relleu. Els avisos, les insígnies i les xips fan servir el mateix daurat que el botó principal.
4. **CF2, text intern a la pantalla.** Es veuen codis RN-, VC-, P-, CA- i T-, claus d'ajust, valors en anglès (`fake`, `paid`, `warn`, `year`) i el contingut de la web antiga sense netejar.
5. **CF3, peces base sense acabar.**
   - Els botons d'opció surten com a òvals grans.
   - Els enllaços ocupen tota l'amplada.
   - La taula apilada escampa les dates a 390 px.
   - Hi ha «---------», «Choose File» i fitxes en `cos-ample`.
6. **CF4, navegació repetida i sense grups.** El soci té tres menús, amb les mateixes condicions copiades, i un ventall de nou entrades sense ordre. A l'administració, el menú marca una entrada equivocada, i la capçalera diu «Àrea de socis» per defecte, també a la web pública.
7. **CF5, l'estat es calcula a llocs diferents.**
   - L'inici diu «Al dia» i alhora «Paga ara».
   - El carnet diu «Pagada fins al…» i la mateixa quota surt «Retornada».
   - El canvi de tipus entra en bucle.
   - Un pagament amb targeta queda «Estem confirmant» per sempre.
   - Un soci amb sessió que obre l'administració veu «La sessió ha caducat».
8. **Què es conserva.** Les referències de l'apartat 4: els llistats de quotes, llicències i llocs; les fitxes de correcció amb motiu; la confirmació de la revocació; la fitxa de textos d'ajuda; els errors neutres; i, al soci, la tria del mètode de pagament, la fitxa d'un pagament o d'una quota, el carnet i el tema fosc.
9. **P0.** Vuit PR petites:
   - quatre de funcionament: el canvi de tipus, l'inici del soci, la falsa sessió caducada i els requisits abans d'inscriure's;
   - dues del tresorer: la safata «Per revisar» i el pagament amb targeta que no es confirma;
   - dues de base, del DISSENY: els botons d'opció i el color dels avisos.
10. **Dubtes.** Hi ha 13 dubtes nous (P-980 a P-992) al tauler i a `pendents.md`. Els irreversibles (diners, el carnet físic, les factures i els permisos) es construeixen apagats i no s'encenen sense resposta.

## 2. Causes de fons

| Causa | Què passa | D'on ve | Pantalles | Qui |
|---|---|---|---|---|
| **CF1a, paleta (CF-PALETA)** | Al tema clar, el fons de la pàgina és #CCD0CF i el de les targetes #9BA8AB, més fosc. La targeta no destaca: s'enfonsa. El §2.1 del sistema de disseny encara documenta #f2f5f8 i #fff, i la paleta «està pendent de registrar com a decisió» | `static/css/tokens.css:30-33` (`--c-fons`, `--c-superficie`) | Totes les targetes, a tot arreu | DISSENY (P-980) |
| **CF1b, relleu (neumorfisme)** | Ombres de relleu a les targetes, als botons i al segmentat (peces de Moxen). Sumades al gris sobre gris, fan que tot tingui el mateix pes | `tokens.css:494-504` (`.neu-*`, `.targeta`), `:541-556` (`.boto`), `:650-655` (`.segmentat`) | Totes | DISSENY |
| **CF1c, avís daurat (CF-AVIS-DAURAT)** | `.avis-avis`, `.estat-avis`, les xips de tipus i els comptadors fan servir l'accent daurat del botó principal. Un avís sembla un botó i el principal perd el sentit | `tokens.css:745`, `:761`; `comptes.css` (xips) | Inici del soci, activitats, ajuda, llicències, avís legal, sessió | DISSENY (P-981) |
| **CF2a, codis interns (CF-CODIS)** | Al dashboard, «Què vol dir?» mostra RN-M01-07, VC-41 i CA-M03-15. Les etiquetes dels ajustos porten VC-60, P-487 i P-530. Les remeses diuen P-230 i el registre, T-M07-37. També surten Q-16 i Q-028 (alta presencial), DX1 i M2 (permisos), T-M05b-16b (pagaments) i P-727, P-728 i P-730 (web) | `apps/core/permission_catalog.py` (descripcions), `apps/dashboard/indicators.py:116-184`, `templates/payments/payments.html:42`, `apps/website/initial_pages.json` | 20 o més | PILOT |
| **CF2b, valors tècnics** | Hi surten les claus d'ajust, les opcions en anglès (`year`, `warn`/`block`, `monthly`), el proveïdor `fake`/`paid`, el registre `auth.login_succeeded` amb True/False i el tipus de soci `supporter/full` | `apps/core/views/business_settings.py` (`_label`, `_show`), `templates/core/settings_section.html:21`, `setting_detail.html:13` | Ajustos (58), pagaments, registre | PILOT |
| **CF2c, contingut importat** | A les pàgines públiques inicials hi ha text de la web antiga: castellà, galetes de WordPress, títols fets de text alternatiu, «[A validar]» i preus escrits en text | `apps/website/initial_pages.json` | Portada, formació, galeria, avís legal, galetes | PILOT (contingut) |
| **CF3a, botons d'opció (CF-RADIO)** | `.camp input` dona `width:100%`, `min-height` i l'ombra enfonsada a tots els `input`, també als `radio` i `checkbox`: cada opció surt com un òval gran | `tokens.css:780` | Inscripció (material), comptes, socis, pagaments i web: tot `RadioSelect` | DISSENY |
| **CF3b, enllaços estirats (CF-ENLLACOS)** | La graella de `.enllacos` estira cada enllaç a tota l'amplada: «Les meves quotes» es pot clicar de vora a vora | `static/css/comptes.css:37-38`, `:106-107` | Carnet, perfil, peus | DISSENY |
| **CF3c, taula apilada** | A 390 px, `td {display:flex; justify-content:space-between}` separa cada `<time>` i el guionet: les dates i els horaris queden escampats | `comptes.css:56` | Activitats, sessions, taules d'administració | DISSENY |
| **CF3d, valors per defecte de Django** | Hi ha «---------» com a opció buida, «Choose File» i «dd/mm/yyyy» en anglès, i camps «Ordre» numèrics | Formularis de les apps | 9 o més | PILOT |
| **CF3e, fitxa a l'amplada de llistat** | Les fitxes d'ajust i alguns formularis fan servir `cos-ample`, i la `capcalera-pagina` no és regular | `templates/core/setting_detail.html:5` i altres | 46 fitxes d'ajust | PILOT |
| **CF4a, tres menús del soci** | El ventall, el panell lateral i la navegació sense JavaScript repeteixen les mateixes condicions `current ==`. El ventall té 9 o més entrades, en ordre invers i sense grups | `templates/members/_ramillete.html`, `_personal_nav.html` | Tot el soci | DISSENY |
| **CF4b, entrada del menú d'administració** | L'entrada marcada no és la de la pantalla, o no n'hi ha cap (7 pantalles o més). «Llocs» i «Textos legals» no surten al menú | `apps/accounts/navigation.py` | Administració | DISSENY |
| **CF4c, zona de la capçalera** | `{% block titol_zona %}` diu «Àrea de socis» per defecte, també a pàgines públiques i a 11 previsualitzacions | `templates/base.html:51` | 404 públic, ajuda, entrada, previsualitzacions | DISSENY |
| **CF5, estat calculat a llocs diferents** | Hi ha cinc errors de funcionament (apartat 3) | `templates/core/home.html:25-78`, `apps/members/member_requests.py:109-126`, `apps/payments/checkout.py:106-111`, `apps/accounts/middleware.py:78` | Inici, canvi de tipus, pagament, sessió | PILOT o aquesta sessió |
| **CF6, sistema de disseny per capes** | `design-system.md` té 1128 línies i ha crescut versió a versió (1.15 a 1.37), amb 38 peces externes amb nom propi. Les famílies no comparteixen capçalera ni filtres, i dues previsualitzacions són catàlegs de components | `docs/design-system.md` | Totes | DISSENY (P2) |

Al servidor no hi ha cap `style=`. Els atributs `style` que compta el rastrejador els afegeix el JavaScript en temps d'execució. La regla es compleix.

## 3. Els problemes de la fase 1.5 (document del propietari)

Cada punt del document, amb què se n'ha vist a l'auditoria i on es resol.

| Punt del document | Què s'ha vist | Causa | On es resol |
|---|---|---|---|
| 1. El tresorer no sap com es valida un pagament i al validador no li arriba cap avís | El pagament queda «Estem confirmant». Al tresorer, «Pagaments i «a revisar»» té el títol doble i un sol botó, «Tanca». Les notificacions sense intent surten com a `fake`/`paid` amb l'ordre en cru i sense cap acció. Els elements per revisar són a 4 llocs sense comptador al menú. L'administrador només pot posar «Fallit»: «Pagat» necessita M14, que és del tresorer. L'únic avís és un correu, i només per a les anomalies | `apps/payments/processing.py` (`_mail_review`); `payments/reviews.py:120`; `templates/payments/payments.html` | P0-6 i P-983 |
| 2. Carnet físic amb cost i número nou si es perd; doble confirmació; primer el digital; termini d'entrega | Avui «Demana un carnet nou» no diu que l'antic deixa de valer, no canvia el número i no ofereix el físic | Funció nova; el mòdul 01 és congelat (D1) | P-984 (irreversible: diners i número de carnet). P1, després de la resposta |
| 3. La columna d'ajuda del perfil no serveix; cal una secció «Ajuda» al menú, amb tutorials | És una columna de 2 preguntes; a 390 px surt al final de tot. `/ajuda/` i els tutorials ja existeixen, però no són al menú del soci | Navegació (CF4a) | P1-3 i P-985 |
| 5a. El ventall del botó central (mòbil) és desordenat | 9 pastilles sense grups, en ordre invers al de l'escriptori, que tapen dos terços de la pantalla. En clar, el vel deixa llegir el text de sota | `templates/members/_ramillete.html:17-25` | P1-3 i P-986 |
| 5b. Canvi de tipus en bucle | Amb un canvi a ple dret aprovat i el suplement pendent, la pantalla diu «Tens una quota sense pagar…»: la quota que no està pagada és el mateix suplement | `apps/members/member_requests.py:109-126`: `has_unpaid_fees` compta el suplement | P0-1 |
| 5c. «Configuració» dins de «Més» | «Més» té 7 entrades soltes. L'aparença és a «Seguretat» i les dades personals i els consentiments, al perfil llarg | CF4a | P1-3 i P-986 |
| 5d. Pagament de 55 € encallat a «Estem confirmant», sense sortida, i l'inici encara diu «Paga ara» | Un intent amb targeta en curs no caduca mai: `_timed_out` només ho mira per al Bizum. Tampoc hi ha cap escombrada per als pagaments amb targeta en curs | `apps/payments/checkout.py:106-111` | P0-5 i P-982 |
| 5e. L'inici diu «Al dia», «1 pagament pendent» i «Paga ara» alhora | Vist amb el soci 510: «✓ Al dia», «Paga ara» com a botó principal i la franja daurada «1 pagament pendent». La targeta de la quota només mira la quota anual | `templates/core/home.html:25-78` (lligat a P-71) | P0-2 |
| 5f. La sortida de prova demana llicència, nivell i especialitat; el soci no els té i es pot inscriure | La fitxa els llista com a dades neutres i ofereix «Inscriu-te com a soci». Els avisos «Es revisarà» arriben al pas 2. A més, la llicència caduca abans de la sortida | Mode «avisa» (`RequirementsMode.WARN`, RN-M02-29) sense avís previ | P0-4 i P-987 |
| 6a. Amagar «Mandat de domiciliació» fins que hi hagi les dades del banc | **Ja ho fa.** L'entrada depèn de `MANDATE_SIGNING_ENABLED` (P-127, decisió 095), que a la base local és encès i a producció serà apagat fins que hi hagi el creditor. Queda pendent que l'identificador de creditor de mostra («ES00ZZZ…») surti d'«Ajustos» | `_ramillete.html:19,55` | P2 (identificador de creditor) |
| 6b. Carnet: «Les meves quotes» clicable a tota l'amplada; «Desa com a PDF» i «Demana un carnet nou» desalineats | Vist. A més, «Mostra el QR» hi surt 3 vegades | CF3b (`comptes.css:37`); `personal_card.html:80-91` | P1-4 |
| 6c. Activitats: «Places 12» sense les lliures, «Curs · Curs», «Programa del dia» dues vegades i el filtre «Classe» | Vist tot. «Programa del dia» surt dues vegades a l'HTML (`h2` i `caption`), i un lector de pantalla el llegeix dos cops | `_convite_cap.html:12`; `public_detail.html:25,50-52`; `public_list.html:12,32` | P1-5 |
| 6d. «Les meves titulacions» porta l'etiqueta «Activitats» | Vist | `activities/my_certifications.html:7` | P1-6 |
| 6e. Una quota de 35 € pagada i «Les meves factures» buida | Vist. La facturació no s'aplica a cap tipus de càrrec (`billing.enabled_charge_kinds` és buit), i la pàgina no diu on és el rebut | M09 | P1-6 i P-989 |
| 7. Competència: MyBSAC, la web com a font de socis, places lliures i política de cancel·lació, bateigs en línia | La web no diu les places lliures ni el preu al llistat, no explica què inclou ni la cancel·lació, i no hi ha cap bateig reservable. Una activitat tancada no ofereix sortida, i la capçalera pública no porta a «Cursos i sortides» ni a «Fes-te soci» | Web pública (lot `publica-estats`, apartat E) | P2 i P-988 |

## 4. Referències per família

Són les pantalles que es conserven com a model. Una correcció de la mateixa família les ha de copiar.

| Família | Pantalla de referència | Què cal copiar-ne |
|---|---|---|
| Llistats d'administració | `/gestio/quotes/`, `/gestio/llicencies/`, `/gestio/despeses/sense-factura/`, `/gestio/activitats/llocs/` | `capcalera-pagina`, filtres compactes, taula amb `enllac-fila`, el recompte i l'estat buit |
| Correccions i decisions | `/gestio/socis/1/data-alta/`, `/gestio/socis/sollicituds/8/` | El valor anterior a la vista, el motiu obligatori i un sol botó principal |
| Confirmació | `/gestio/pagaments/mandats/2/revoca/`, `/socis/pagaments/mandat/revoca/` | La conseqüència en dues frases i «Sí, …» / «Torna» |
| Diners | `/gestio/tresoreria/`, el bloc «Saldos de tresoreria» del dashboard | Els imports alineats a la dreta, el total i «Veure-ho en una taula» |
| Ajustos | La fitxa de textos de socis (`texts-members.ajuda-edicio-soci`); les fitxes `payments.provider.*_enabled` | El camp omplert amb el valor vigent, la vista prèvia secundària, la nota obligatòria i el TOTP en els canvis delicats |
| Web (administració) | El llistat de notícies i tutorials; el butlletí (Redactar → Vista prèvia → Enviar) | Els passos visibles i una sola acció per pas |
| Estats buits i errors | `/gestio/rgpd/`, `/gestio/dades-bloquejades/`, `/socis/activitats/`, `/compte/correu/` (error) | Què passa i on anar, sense culpar ningú |
| Soci: formulari | `/socis/pagaments/metode/` | L'estat actual a dalt, els botons d'opció ben fets (etiqueta i ajuda) i un sol botó principal |
| Soci: fitxa | `/socis/pagaments/16/`, `/socis/quotes/2/` | La `dl` alineada, l'estat amb insígnia i «No cal que facis res més» |
| Soci: tema | El tema fosc (inici, carnet, perfil, quotes) | El contrast entre la targeta i el fons que el tema clar no té (CF1a) |
| Web pública | `/ajuda/iphone/`; `/convidat/` (enllaç caducat) i `/convidat/enllac-nou/`; `/entrar/` | Columna estreta i passos numerats; error recuperable amb una sola acció; un botó principal amb les accions secundàries com a enllaços |
| Denegació | 404 del soci, el pagament d'una altra persona | El missatge idèntic, que no diu si l'objecte existeix, amb el menú i l'entrada marcada |

## 5. Pantalles per família

Columnes: adreça (la pantalla), nota, problema, criteri (1 a 9 del brief), correcció, mida (S, M, L), qui la fa i fitxers. «Captura no vàlida» vol dir que la captura no mostra la pantalla real: no compta a les notes.

### 5.1 Àrea del soci: pantalles principals

Rol: soci de ple dret al dia (504); les especials, amb el tema clar i el fosc.

| Adreça | Nota | Problema | Criteri | Correcció proposada | Mida | Qui | Fitxers |
|---|---|---|---|---|---|---|---|
| /activitats/ | Millorable | El filtre diu «Classe» i la xip mostra el subtipus («Immersió»). No hi ha places lliures. Cap entrada del menú queda marcada. A 390 la data «12/12/2026 – 19/12/2026» es parteix en 3 trossos (CF-TAULA-MOBIL). | 5, 9, 6 | Etiqueta «Tipus» i el mateix camp al filtre i a la xip. Columna «Places lliures». Marcar «Activitats» també a public_list i public_detail. | M | PILOT (llista); DISSENY (menú) | templates/activities/public_list.html:12,32; templates/members/_ramillete.html:12,52 |
| /activitats/5/ | Millorable | «Curs · Curs». «Places 8» sense les lliures. Avís «no són obertes» daurat (CF-AVIS-DAURAT). Capçalera gris sobre gris (CF-PALETA). Horari partit a 390 (CF-TAULA-MOBIL). | 5, 8 | No mostrar el tipus quan és igual a la classe; afegir les places lliures. | S | DISSENY (_convite_cap); PILOT (public.py) | templates/activities/_convite_cap.html:12; public_detail.html:25 |
| /butlleti/ | Sense sentit | Demana el correu a un soci que ja ha entrat. Ja existeix /socis/butlleti/. | 1 | Redirigir el soci a /socis/butlleti/. | S | PILOT | vista website newsletter |
| /compte/contrasenya/ | Sense sentit | Error d'enllaç caducat amb «Anar a l'entrada» per a un soci que ja ha entrat. Columna centrada, diferent de la resta de l'àrea. | 1, 3 | Si ha entrat, redirigir a «Seguretat»; columna alineada a l'esquerra com la resta. | S | PILOT | templates/accounts/password_reset.html |
| /compte/contrasenya/oblidada/ | Sense sentit | «He oblidat la contrasenya» i «Tornar a l'entrada» quan ja ha entrat; columna centrada. | 1, 3 | Redirigir a «Seguretat». | S | PILOT | accounts/password_reset_request.html |
| /compte/correu/ | Referència | — | 7 | Copiar l'estat d'error: diu què ha passat, què no ha canviat i porta al perfil. | — | — | accounts/change_email.html |
| /compte/invitacio/ | Sense sentit | «Crear el compte» per a algú que ja té compte. | 1 | Redirigir a l'inici. | S | PILOT | accounts/invitation.html |
| /compte/nou/ | Captura no vàlida | Redirigeix a l'inici (captura idèntica). La redirecció és correcta; no cal revisar-la com a pantalla. | — | Treure-la del lot. | S | — | — |
| /compte/seguretat/ | Millorable | «No actiu» dues vegades (insígnia i text). Targetes grises sobre fons gris (CF-PALETA). L'aparença és dins de «Seguretat» (punt 3). | 5, 8 | Treure la repetició; moure-la a «Configuració». | S | DISSENY | accounts/security.html |
| /compte/seguretat/doble-factor/ | Millorable | Diu «A partir d'ara… caldrà» abans d'activar-lo. Columna centrada. Targeta del QR gris sobre gris. | 5, 3 | «Quan l'activis, et demanarem…»; alinear la columna. | S | PILOT | accounts/totp_enrol.html |
| /compte/verificar/ | Sense sentit | El soci ja té el correu confirmat i surt «Anar a l'entrada». | 1 | Redirigir a l'inici. | S | PILOT | accounts/verify_email.html |
| /compte/verificar/reenviar/ | Sense sentit | Avís daurat just a sobre d'un botó daurat: semblen dos botons (CF-AVIS-DAURAT). Demana tornar a entrar. | 1, 8 | Redirigir a l'inici. | S | PILOT | accounts/resend_verification.html |
| /pagaments/convidat/ (i /bizum, /estat, /rebut, /targeta, /transferencia) | Sense sentit | 6 captures iguals: «enllaç no vàlid» i botó principal «Demana un enllaç nou» per a un soci. A 390 la capçalera diu «Pagaments». | 1 | El soci paga des de «Les meves quotes»: redirigir-hi. | S | PILOT | templates/core/guest*.html, vistes payments guest |
| /socis/activitats/ | Referència | — | 7 | Copiar l'estat buit: diu què passa i on anar. | — | — | activities/my_activities.html |
| /socis/baixa/ | Millorable | Targeta d'informació a tota l'amplada i formulari a 40rem a la mateixa pàgina. «Torna al perfil» quan s'hi arriba des de «Més». CF-PALETA. | 3, 9 | Mateixa amplada (`cos-compte`); enllaç de tornada a l'inici. | S | PILOT | members/personal_leave.html |
| /socis/butlleti/ | Millorable | L'etiqueta «Textos legals» queda sola sobre una sola casella; repeteix el bàner de l'inici. | 5 | Treure l'etiqueta. | S | PILOT | website/my_newsletter.html |
| /socis/canvi-tipus/ | Millorable | «T'avisarem… perquè puguis sol·licitar el canvi» al costat del botó que ja el sol·licita. | 5 | Treure la frase de l'avís. | S | PILOT | members/personal_change_type.html |
| /socis/carnet/ | Millorable | Punt 6 (CF-ENLLACOS). Columna dreta desalineada. «Mostra el QR» surt 3 vegades (menú, pista i botó). Segell «VÀLID» girat, decoratiu. | 2, 4 | Posar «Desa com a PDF» dins d'una secció amb títol, com «Has perdut el carnet?»; treure la pista o el botó. | S | DISSENY | members/personal_card.html:80-91; members/_card_renew.html |
| /socis/factures/ | Millorable | Punt 9: buida sense explicació, amb la quota pagada. | 7 | Estat buit que digui on és el rebut de la quota i quan hi haurà factura (text configurable). | S | PILOT | templates/invoicing (my_invoices) |
| /socis/llicencia/ | Millorable | Diu «Encara no tens cap llicència» (contradicció, vegeu D). La targeta «Demana o renova» no té cap acció. | 1, 7 | Mostrar la llicència registrada; amagar la targeta buida. | M | PILOT | templates/licences (mine) |
| /socis/pagaments/16/ | Referència | — | 1 | Copiar l'estat «Pagat» amb passos i «No cal que facis res més». | — | — | payments (charge) |
| /socis/pagaments/mandat/ | Millorable | Punt 5. Identificador de creditor de mostra («ES00ZZZ00000000»). CF-PALETA. | 8 | Identificador de creditor des d'«Ajustos». | S | PILOT | payments/mandate.html |
| /socis/pagaments/mandat/revoca/ | Referència | — | 2 | Copiar la confirmació: conseqüència en dues frases i «Sí» / «Torna». | — | — | payments (mandate_revoke) |
| /socis/pagaments/metode/ | Referència | — | 2, 3 | Copiar les ràdios ben fetes (20 px, etiqueta i ajuda) i l'estat actual a dalt; un sol principal. | — | — | payments (fee_method) |
| /socis/pagaments/targeta/ | Millorable | Avís lila dins d'una targeta gris, un color que no fa servir cap altra pantalla del lot. CF-PALETA. | 3 | Avís d'informació estàndard. | S | DISSENY | payments (saved_card) |
| /socis/pagaments/targeta/esborra/ | Captura no vàlida | És una acció POST: per GET mostra «Com pago la quota» (captura idèntica). | — | Treure-la del lot. | S | — | — |
| /socis/perfil/ | Millorable | Punt 1: columna «Ajuda» amb 2 preguntes. Pàgina molt llarga, amb 6 blocs barrejats (dades, correu, consentiments, llicència, sol·licituds, exportació i esborrat). Jerga «fitxer JSON». CF-PALETA. | 1, 5 | Repartir-ho a «Configuració» (punt 3); treure la columna d'ajuda; «fitxer amb les teves dades». | L | DISSENY i PILOT | members/personal_profile.html:151-156 |
| /socis/perfil/esborrar/ | Millorable | «Tens pagaments pendents» quan l'inici diu «Al dia» (vegeu D). Avís daurat (CF-AVIS-DAURAT). Targetes d'amplades diferents. | 8, 3 | Mateixa regla de «pendent» a tot arreu; avís no daurat. | S | PILOT | members/personal_erase.html |
| /socis/politiques/ | Sense sentit | «Accepta les polítiques» i «No tens cap text pendent». | 1 | Sense pendents, redirigir a l'inici. | S | PILOT | members/accept_policies.html |
| /socis/quotes/ | Millorable | «Pagada fins al 14/12/2027» i alhora «Quota de soci 2027 · Retornada», sense dir què fer. La barra «Queden 365 dies» no ajuda a la tasca. | 1, 7 | Una quota retornada ha de portar «Paga ara» i una explicació. | M | PILOT | members/personal_fees.html |
| /socis/quotes/2/ | Referència | — | 3 | Copiar la fitxa en `dl` alineada i l'enllaç al pagament. | — | — | members/personal_fee_detail.html |
| /socis/titulacions/ | Millorable | Punt 8: etiqueta «Activitats». L'estat buit no ofereix cap acció. | 5, 9 | Etiqueta «Formació» o «Titulacions». | S | PILOT | activities/my_certifications.html:7 |
| especial inici (clar i fosc, 1280 i 390) | Millorable | El bàner del butlletí va abans de la quota. A «La teva quota», el botó principal és «El meu carnet». Les dades del carnet surten duplicades (bloc i botó). Enllaç solt «Seguretat del compte» a baix de tot. La quota 2027 retornada no surt enlloc. Capçalera amb ones, decorativa. | 1, 2, 4 | Primer l'estat de la quota; principal «Les meves quotes» o res si no hi ha res a fer; bàner a baix. | M | PILOT (home); DISSENY (capçalera) | templates/core/home.html:25-75 |
| especial tema fosc (inici, carnet, perfil, quotes) | Referència | — | 8 | Copiar el contrast targeta/fons que hauria de tenir el tema clar (resol CF-PALETA). Única pega: el carnet fosc es confon amb el fons. | — | — | static/css/tokens.css |
| especial ventall-obert (390, clar i fosc) | Millorable | Punt 2: 9 pastilles sense grups que tapen el 60 % de la pantalla, en ordre invers al menú de l'escriptori, amb «Baixa» al mig de les entrades freqüents. En clar, el vel deixa llegir el text de sota. | 2, 6 | Ventall de 4 o 5 entrades amb el mateix ordre que l'escriptori, i «Configuració»; vel opac. | M | DISSENY | templates/members/_ramillete.html:17-25; CSS ramillete |
| especial menu-qr (1280) | Millorable | El desplegable tapa l'entrada «Inici», i el botó partit només hi té una acció rara («Demana un carnet nou»). | 2 | Treure el desplegable quan només hi ha una acció rara (ja és a la pàgina del carnet). | S | DISSENY | _ramillete.html:41-48 |
| especial mes-obert (1280) | Millorable | Amb «Més» obert, el bloc de l'usuari i «Surt» queden fora del panell. | 9 | Panell amb desplaçament propi, o «Configuració» agrupada perquè hi càpiga. | S | DISSENY | _ramillete.html, CSS del panell |
| especial activitat-2 | Millorable | Punts 7 i 10. Mostra «Inscriu-te sense ser soci» a un soci. «Briefing» en anglès. | 5, 1 | Requisits que no compleix en un avís abans del botó; amagar l'opció de convidat al soci; «Explicació prèvia». | M | PILOT | activities/public_detail.html:14-15 |
| especial activitat-5 | Millorable | Igual que /activitats/5/ (la 1280 és la mateixa captura). | — | — | — | — | — |
| especial inscripcio-2 | Millorable | CF-RADIO: 10 ràdios com a òvals de ~640×44 px, amb l'etiqueta a sota. «Talla» és text lliure. Requisits amb 3 xips daurades «Es revisarà» que semblen botons. Casella de baixa del butlletí en negatiu. | 8, 4 | Vegeu C (CF-RADIO); talles com a llista d'«Ajustos». | M | DISSENY (CSS); PILOT (formulari) | static/css/tokens.css:780; apps/equipment/needs.py:36 |
| especial inscripcio-5 | Millorable | Activitat tancada però mostra els passos al pas 2, sense cap enllaç de tornada. Avís daurat. | 7, 9 | Sense passos i amb «Torna a les activitats». | S | PILOT | activities/member_enrol.html, _passos_inscripcio.html |

### 5.2 Àrea del soci: socis en estats diferents

Rol: socis de proves 502 (polítiques pendents), 505 (exempt per edat), 509 (canvi pendent), 510 (suplement pendent), 511 (suplement vençut), 512 (baixa pendent).

| Adreça | Nota | Problema | Criteri | Correcció proposada | Mida | Qui | Fitxers |
|---|---|---|---|---|---|---|---|
| 502 · les 18 adreces i l'inici | Millorable | Totes porten a la porta de polítiques. Hi diu «la Condicions de soci» i «obligatori» no concorda. L'estat del 502 (llicència declarada) no s'ha pogut auditar. | 5, 7 | Posar l'article dins de cada text legal («la Política…», «les Condicions…»). Tornar a fer les captures amb les polítiques acceptades. | S | PILOT | templates/members/accept_policies.html; script de captures |
| inici 504 | Referència | — | 1 | Copiar-ne «Es renova el…, per domiciliació» (estat, data i mètode en una línia) i la llicència amb els dies que queden. Li falta una acció per renovar la llicència, que caduca d'aquí a 17 dies. | — | — | templates/core/home.html |
| inici 505 (exempt per edat) | Millorable | «Sense quota» no diu per què. El botó principal «El meu carnet» és dins del bloc «La teva quota». L'avís del butlletí surt tot i que al perfil hi ha el consentiment «Atorgat». | 1, 2, 5 | Mostrar «Exempt de quota fins al…». La plantilla ja té el text «Eximida fins al» (home.html:30), però l'exempció del 505 no hi arriba. | M | PILOT | templates/core/home.html; apps/website/newsletter.py |
| inici 509 (canvi pendent) | Sense sentit | Es veuen alhora «Al dia», «Es renova el 14/12/2027», «1 pagament pendent: Quota 2027» i «Paga ara» dues vegades. «Com pago» diu que paga per domiciliació. El canvi pendent no s'esmenta. | 1, 8 | Una sola franja «Què has de fer ara», calculada amb tots els pendents i sol·licituds. Si el soci paga per domiciliació, no mostrar «Paga ara». | M | PILOT | templates/core/home.html |
| inici 510 (suplement pendent) | Sense sentit | Ja ho sabíeu: «Al dia», «Paga ara» i «1 pagament pendent» alhora. No diu que el pagament completa el canvi aprovat ni fins quan es pot pagar. | 1, 5 | «Canvi a ple dret aprovat: paga el suplement de 55 € abans del DD/MM», amb un sol «Paga ara». | M | PILOT | templates/core/home.html |
| inici 511 (suplement vençut) | Sense sentit | És idèntic al del 510: el venciment no es veu enlloc ni es diu què passa ara. | 1, 7 | Estat «Vençut el DD/MM» i la conseqüència (el canvi caduca o encara es pot pagar). | M | PILOT | templates/core/home.html |
| inici 512 (baixa pendent) | Millorable | No diu res de la baixa pendent. «Es renova el 14/12/2027» enganya algú que se'n va. | 1, 5 | Afegir la franja «Baixa sol·licitada el DD/MM, pendent de la secretaria» i amagar el text de renovació. | S | PILOT | templates/core/home.html |
| /socis/quotes/ 505 | Millorable | «Encara no tens cap quota» insinua que n'arribarà una. | 5, 7 | «Estàs exempt de quota fins al… (per edat)». | S | PILOT | templates/members/personal_fees.html |
| /socis/quotes/ 509 | Sense sentit | «Pagada fins al 14/12/2027 · Queden 365 dies» a sobre d'una «Quota 2027 Pendent» que venç avui. No hi ha cap acció per pagar a la pàgina. | 1, 8 | L'estat de capçalera ha de tenir en compte els pendents. Un pendent ha de tenir «Paga ara» al costat. | M | PILOT | templates/members/personal_fees.html, _vigencia.html |
| /socis/quotes/ 510 i 511 | Millorable | El suplement surt «Pendent» en tots dos casos (al 511 hauria de dir «Vençut»). No hi ha cap acció per pagar. Hi diu «a Ple dret», amb majúscula. | 7, 5 | Mostrar l'estat vençut, el venciment i el botó per pagar. Posar el nom del tipus en minúscula. | S | PILOT | templates/members/personal_fees.html |
| /socis/quotes/ 512 | Millorable | Llistat net, però no diu res de la baixa pendent. | 1 | Afegir una línia d'avís si hi ha una baixa pendent. | S | PILOT | templates/members/personal_fees.html |
| /socis/canvi-tipus/ 505 | Sense sentit | Ofereix a un menor de 14 anys exempt passar a ple dret amb un suplement de 55 €. | 1, 7 | Va a pendents com a [A validar]: un menor o exempt pot ser de ple dret? Quin suplement pagaria? | M | PILOT | apps/members/member_requests.py:109 |
| /socis/canvi-tipus/ 509 (i la captura especial) | Millorable | «Ja tens una sol·licitud pendent» no diu quin canvi ni quin import, ni dona cap manera de retirar-la. | 1, 7 | Mostrar el canvi, l'import i el pas següent. Retirar-la depèn de P-72. | S | PILOT | templates/members/personal_change_type.html |
| /socis/canvi-tipus/ 510 i 511 (i les especials) | Sense sentit | Bucle: «Tens una quota sense pagar…», quan aquesta quota és el suplement del mateix canvi ja aprovat. | 5, 1 | Abans de mirar els impagats, detectar el canvi aprovat amb el suplement pendent i mostrar «Paga el suplement» o «Vençut». | M | PILOT | apps/members/member_requests.py:114 |
| /socis/canvi-tipus/ 512 | Sense sentit | Amb la baixa pendent, ofereix passar a simpatitzant «en la pròxima renovació». A més, el text diu «t'avisarem perquè puguis sol·licitar-lo» i el botó l'envia ara mateix. | 5, 7 | Bloquejar-lo amb una baixa pendent i aclarir el text. | S | PILOT | apps/members/member_requests.py:223; personal_downgrade.html |
| /socis/carnet/ 505 i 509 a 512 | Referència | — | 1, 2 | Copiar-ne un sol principal, l'explicació de què veu qui escaneja i les accions rares en secundari. Detall: el botó «Demana un carnet nou» queda enganxat al text. | — | — | templates/members/ (carnet) |
| /socis/llicencia/ 505 i 509 a 512 | Millorable | La targeta «Demana o renova la llicència» és buida («no hi ha cap llicència…»). El menú marca «El meu perfil». No hi ha cap botó principal. | 1, 9 | Amagar la targeta quan no hi ha oferta. Fer «Registra-la» principal. | S | PILOT | templates/licences/mine.html |
| /socis/pagaments/mandat/ i /revoca/ (tots) | Sense sentit | Mostra al soci un text de configuració del club («Falta el text… o l'identificador de creditor») i una fila «Encara no disponible» que no serveix de res. | 5, 7 | Si no es pot signar, treure l'entrada del menú i l'opció de domiciliació. Si hi ha un mandat caducat, revocat o bloquejat, explicar-ho. | M | PILOT | templates/payments/mandate.html; apps/payments/mandate_views.py |
| /socis/pagaments/metode/ i /targeta/esborra/ (505, 511, 512) | Millorable | Ofereix «Domiciliació bancària», que porta a un mandat que no es pot signar. Al 505, exempt, li demana triar com paga. Hi conviuen «Tornar a» i «Torna a». | 1, 5 | No mostrar les opcions que no es poden completar. Amagar la pàgina als exempts. Fer servir sempre «Torna a». | S | PILOT | templates/payments/fee_method.html |
| /socis/pagaments/metode/ 509 | Sense sentit | «Ara pagues per domiciliació (mandat CRIS000509M01)», però el mandat no és actiu i la pàgina del mandat diu que no es pot signar. | 5, 8 | Llegir el mètode del servei `fee_payment_method` i dir «El banc ha bloquejat el mandat: tria un altre mètode». | S | PILOT | templates/payments/fee_method.html:17; apps/payments/preferences.py:54 |
| /socis/pagaments/metode/ 510 | Millorable | Diu bé «cada vegada», però ofereix la mateixa domiciliació, que no porta enlloc. | 1 | El mateix que la fila del 505, 511 i 512. | S | PILOT | templates/payments/fee_method.html |
| /socis/pagaments/targeta/ (tots) | Referència | — | 1, 2 | Copiar-ne la targeta única, el botó principal, l'avís de seguretat curt i l'enllaç de tornada. | — | — | templates/payments/saved_card.html |
| /socis/perfil/ 505 i 509 a 512 | Millorable | «Desa els canvis» queda a mig formulari. Les sol·licituds surten com a text sense pas següent (el 510 i 511 hi diuen «Aprovada» i el suplement és pendent; el 512, «Baixa Pendent»). Hi diu «fitxer JSON». Al 505 no hi surten les files de les polítiques. | 1, 5 | Donar a cada sol·licitud el seu estat real i un enllaç. Dir «un fitxer» en lloc de «fitxer JSON». | M | PILOT | templates/members/personal_profile.html |
| /socis/perfil/esborrar/ (tots) | Millorable | Diu «Si ets soci actiu…» en condicional, quan la plataforma ja ho sap. Al 512 no esmenta la baixa pendent. L'acció destructiva fa servir el botó groc principal. Hi ha un encert: l'avís «Tens pagaments pendents» (509 a 511). | 5, 2 | Fer el text a mida de l'estat. Crear una variant de botó de perill. | S | PILOT + DISSENY | templates/members/personal_erase.html; docs/design-system.md |
| /socis/baixa/ 505 i 509 a 511 | Millorable | No avisa del suplement pendent ni del canvi aprovat o pendent, cosa que «Esborra el compte» sí que fa. El botó és groc. | 1, 3 | Copiar-hi l'avís de pagaments pendents de personal_erase i dir què passa amb el canvi pendent. | S | PILOT | templates/members/personal_leave.html |
| /socis/baixa/ 512 | Millorable | El títol continua dient «Sol·licita la baixa» amb la baixa ja demanada, i no hi ha motiu, data ni manera de retirar-la. | 5, 7 | Títol «La teva baixa», amb l'estat i el pas següent. | S | PILOT | templates/members/personal_leave.html |

### 5.3 Web pública, errors i sessió

Rol: visitant sense sessió; soci per als errors.

| Adreça | Nota | Problema | Criteri | Correcció proposada | Mida | Qui | Fitxers |
|---|---|---|---|---|---|---|---|
| `/` | Millorable | El títol és «Inici», no hi ha cap botó principal ni cap activitat propera, i a sobre del plec hi ha història del 1954. Es veuen P-728 i P-727. «Escriu-nos» surt dues vegades i l'adreça i el telèfon també. | 1, 2, 5, 8 | Posar a dalt les properes activitats (el bloc de la galeria ja ho fa), «Fes-te soci» com a botó principal i «Bateig». Treure els codis P- i el contacte duplicat. | M | PILOT (contingut) + DISSENY (bloc) | `apps/website/initial_pages.json`, `initial_pages.py` |
| `/activitats/` | Millorable | No ensenya preu, places lliures ni nivell, que és el que decideix qui busca. Les xips de tipus són grogues com el botó principal. A 390 px, «12/12/2026 – 19/12/2026» queda escampat per tota l'amplada. | 1, 6, 8 | Afegir columnes de preu i places lliures (ja hi són a `website/blocs/_activitat.html`). Xip neutra. Arreglar la taula apilada (vegeu C3). | M | PILOT (llistat) + DISSENY (xip, taula) | `templates/activities/public_list.html`, `static/css/comptes.css:56` |
| `/activitats/5/` | Millorable | Diu «Curs · Curs» repetit. «Places 8» és el total, no les lliures. L'avís «inscripcions no obertes» és daurat (CF-AVIS-DAURAT) i no proposa cap alternativa (propera edició, avisa'm, contacte). Targeta gris sobre gris (CF-PALETA). No diu què inclou ni la política de cancel·lació. A 390 px, l'horari de la sessió queda escampat. | 1, 5, 7 | Mostrar «Queden N de M places». Treure el tipus repetit. Avís neutre amb un enllaç «Escriu-nos per a la propera edició». Afegir els camps «Inclou» i «Cancel·lació». | M | PILOT | `templates/activities/public_detail.html`, `_convite_cap.html` |
| `/ajuda/` | Millorable | Ensenya el cercador amb 0 preguntes. L'estat buit és un avís daurat dins d'una targeta gris (CF-AVIS-DAURAT, CF-PALETA). No enllaça la guia de l'iPhone, que sí existeix. | 7, 4 | Amagar el cercador quan no hi ha preguntes. Estat buit en text pla com a `/noticies/`, amb els enllaços «Escriu al club» i «Instal·lar a l'iPhone». | S | PILOT | `templates/website/help.html` |
| `/ajuda/iphone/` | Referència | — (només la capçalera diu «Àrea de socis» en una pàgina pública, vegeu C4) | 3, 9 | Cal copiar-ne: etiqueta de secció, títol concret, columna estreta, passos numerats i «Tornar a l'inici». | — | — | `templates/core/install_help_iphone.html` |
| `/avis-legal/` | Sense sentit | Text de la web antiga: «Text a revisar [A validar: gestoria] (P-730)» en un avís daurat (CF-CODIS, CF-AVIS-DAURAT), dos títols seguits, castellà («12 de diciembre»), domini www.cris.barcelona, allotjament Nominalia, i enllaços a Twitter, LinkedIn i YouTube. | 5, 8 | No publicar-lo fins que el text sigui el bo. Treure l'avís intern de la pàgina pública. | M | PILOT (contingut) | `apps/website/initial_pages.json` |
| `/butlleti/` | Millorable | «Textos legals» i «(versió 1) obligatori» és vocabulari intern. No diu què s'hi rebrà ni cada quan. | 5 | «Accepto rebre el butlletí (llegeix-ne les condicions)» sense número de versió. Una línia sobre el contingut i la freqüència. | S | DISSENY (camp de consentiment comú) | `templates/website/newsletter.html` + widget de consentiment |
| `/contacte/` | Millorable | Té el mateix «Textos legals (versió 2) obligatori». No hi ha telèfon, adreça ni horari al costat del formulari, i són a la portada. | 1, 5 | Columna o bloc amb telèfon, horari i adreça. Consentiment amb el text pla. | S | PILOT | `templates/website/contact.html` |
| `/convidat/` (i 6 redireccions `/pagaments/convidat/*`) | Referència | — (l'avís vermell ocupa tota l'amplada i el text és estret) | 7 | Cal copiar-ne: diu què ha passat i dona una sola acció («Demana un enllaç nou»). Atenció: la pantalla real de pagament de convidat (resum i mètodes) no s'ha capturat perquè no hi havia testimoni. | — | — | — |
| `/convidat/enllac-nou/` | Referència | — | 3 | Cal copiar-ne: formulari d'un camp en `cos-compte`, centrat, amb un sol principal. | — | — | — |
| `/entrar/` (= `/entrar/codi/`) | Referència | — (falta un enllaç a «Fes-te soci») | 2, 3 | Cal copiar-ne: un principal i les accions secundàries com a enllaços sota. | — | — | — |
| `/fer-se-soci/` | Millorable | El preu de la quota s'amaga fins que es crea un compte, i qui decideix si es fa soci no sap què costa ni què inclou. Està alineat a l'esquerra, no centrat com `/entrar/`. | 1, 3 | Mostrar els preus de la quota (dada dels Ajustos) i què inclou abans de demanar el compte. `cos-compte`. | M | PILOT | `templates/members/` (vista d'alta pública) |
| `/formacio/` | Sense sentit | 14.500 px. Cada curs surt dues vegades (text i cartell amb el mateix text). L'índex té números de pàgina del PDF («… 12»). Hi ha tres títols seguits («Formació i cursos», «Informació dels cursos», «Portada»), peus «Foto: C.R.I.S.» sense foto, castellà («ESTRELLAS», «y»). Té preus (bateig 100 €), però cap enllaç per inscriure's. | 1, 4, 5 | Una fitxa per curs (preu, requisits, inclou), cada una enllaçada a la seva activitat oberta. Treure els cartells duplicats i l'índex. | L | PILOT (contingut) + DISSENY (bloc fitxa) | `apps/website/initial_pages.json` |
| `/galeria-d-activitats/` | Sense sentit | Desborda a 1280 px (1385 px d'amplada) i a 390 px (745 px). Hi ha 4 títols H2 «(la imatge anterior enllaça a <https://www.instagram…>)», imatges perdudes amb el peu «Foto: C.R.I.S.» orfe, el text «[correu de la coordinació de cursos, no copiat]», publicacions caducades amb «Places limitades!» i inscripcions a una web externa. | 4, 5, 6 | Arreglar la importació (el text alternatiu no pot ser un títol), `overflow-wrap:anywhere` al contingut ric, i arxivar les publicacions passades. Les notícies, a `/noticies/`. | L | PILOT (importació) + DISSENY (CSS del contingut) | `apps/website/initial_pages.*`, CSS de `website/blocs` |
| `/noticies/` | Millorable | Diu «0 notícies» i a sota «Encara no hi ha cap notícia»: el mateix dues vegades. No proposa cap pas següent. Mentrestant, les notícies són a la galeria. | 5, 7 | Una sola frase amb enllaços a «Cursos i sortides» i al butlletí. | S | PILOT | `templates/website/news_list.html` |
| `/politica-de-galetes/` | Sense sentit | Llista de galetes de WordPress, mixpanel, cmplz i Google Maps que la plataforma no fa servir, amb text en anglès («Functional», «expires immediately»), el codi P-730 i un desbordament a 390 px per un nom de galeta llarg. La taula s'ha convertit en una llista pla. | 5, 6 | Text nou amb les galetes reals (sessió, tema), en forma de taula. És un risc RGPD: el text actual descriu un altre lloc web. | M | PILOT (contingut) | `apps/website/initial_pages.json` |
| 404 públic | Millorable | La capçalera diu «Àrea de socis» en una pàgina pública. Només ofereix «Tornar a l'inici». | 9, 7 | Zona pública, amb els enllaços «Cursos i sortides» i «Contacte». | S | DISSENY | `templates/404.html`, `base.html:51` |
| 404 soci | Referència | — | 7, 9 | Cal copiar-ne: el missatge és neutre, conserva el menú del soci i dona una sola sortida. | — | — | `templates/404.html` |
| Pagament d'un altre | Referència | — («Tornar a l'inici» podria ser «Les meves quotes») | 7 | Cal copiar-ne: és idèntic al 404, no diu si el pagament existeix (CA-M01-25) i deixa marcada l'entrada «Les meves quotes». | — | — | — |
| Soci que obre `/gestio/` | Sense sentit | Diu «La sessió ha caducat», que és fals (vegeu D1). A 390 px, la capçalera diu «Administració» amb la barra inferior del soci. Avís daurat i botó principal groc, l'un sobre l'altre (CF-AVIS-DAURAT). | 5, 7 | Vegeu D1. | S | PILOT (middleware) | `apps/accounts/middleware.py:78` |
| Sessió caducada, soci | Millorable | Surt l'entrada sense cap avís que la sessió ha caducat (vegeu D3). | 7 | Avís «La sessió ha caducat» sobre el formulari d'entrada, o la pàgina pròpia. | S | PILOT | `apps/accounts/middleware.py`, `templates/accounts/session_expired.html` |
| Sessió caducada, administració | Millorable | Igual que la del soci, i a més l'entrada d'administració porta el menú de la web pública (Qui som, Serveis…) i no diu què fer si no es pot entrar. | 7, 9 | Sense menú públic. Una línia: «Si no pots entrar, demana-ho a un altre administrador». | S | DISSENY | `templates/base.html` (bloc `menu_public`), plantilla de l'entrada d'administració |
| 403 instructor a Socis i a Tresoreria (`especial__403-*`) | Captura no vàlida | Ensenya la pàgina tècnica de Django (DEBUG=True) amb totes les rutes de `/gestio/`. És la denegació que respon «no trobat», però la pàgina que veurà l'usuari no s'ha capturat. | 7 | Tornar a capturar amb DEBUG=False. Assegurar que el servidor d'auditoria i producció no exposen DEBUG. | S | PILOT (eina de captura) | script de captures |
| 403 instructor (`especial__error-403-*`) | Captura no vàlida | Ensenya l'entrada d'administració, o sigui que la sessió de l'instructor no s'ha obert. No prova res. | 7 | Tornar a capturar amb l'inici de sessió i el codi TOTP de l'instructor. | S | PILOT (eina de captura) | script de captures |

### 5.4 Administració: socis, llicències i seguretat

Rol: administrador.

| Adreça | Nota | Problema | Criteri | Correcció proposada | Mida | Qui | Fitxers |
|---|---|---|---|---|---|---|---|
| /gestio/ | Millorable | És una llista d'enllaços dins de targetes grises que s'estiren fins a l'alçada de la fila, i no diu què hi ha pendent. «Has entrat com a…» repeteix la barra lateral. El selector de tema és a la portada (CF-PALETA, CF-ENLLACOS). | 1, 4, 8 | Posar primer els comptadors de feina pendent (altes, sol·licituds, impagats, llicències per confirmar), treure el selector de tema a «Seguretat» i fer servir targetes d'alçada natural. | M | DISSENY | accounts/admin_home.html, _selector_tema.html |
| /gestio/comptes/ | Millorable | La insígnia «✓ Actiu» es parteix en dues línies a 1280. Els botons porten el nom de l'objecte («Restablir l'accés de cursos-demo») i fan la columna enorme. No hi ha etiqueta de capçalera. | 3, 8 | No deixar partir les insígnies dins de les taules. Botons «Rols» i «Restableix» amb el nom de l'objecte només per al lector de pantalla. | S | DISSENY (css) + PILOT | accounts/admin_accounts.html, static/css/comptes.css:61 |
| /gestio/comptes/1/desactiva/ | Millorable | Explica «Què canviarà» abans de dir que no es pot fer: el bloqueig surt al final. Hi ha solapes «Soci 501 / Canvi de tipus 8» fora de context. Avís daurat (CF-AVIS-DAURAT). | 1, 7 | Si està bloquejat, posar l'error a dalt i plegar l'explicació. | S | PILOT | core/account_deactivate.html |
| /gestio/comptes/1/rols/ | Millorable | Ofereix «Desactiva el teu compte…» quan l'acció està bloquejada (porta a un carreró sense sortida). No hi ha cap acció principal (CF-AVIS-DAURAT). | 2, 7 | Amagar el botó o desactivar-lo amb el motiu. «Mostra el resum» com a acció principal. | S | PILOT | core/account_roles.html |
| /gestio/comptes/5/restablir/ | Millorable | Formulari estret i centrat, mentre que la resta de formularis van alineats a l'esquerra. No té etiqueta de capçalera. CF-AVIS-DAURAT. | 3 | Fer servir `cos-compte` alineat com la resta i la `capcalera-pagina` amb l'etiqueta «Comptes d'administrador». | S | PILOT | accounts/admin_reset.html |
| /gestio/dades-bloquejades/ | Referència | — | 7 | Copiar-ne l'estat buit: una frase del perquè, «No hi ha cap…» i la tornada. | — | — | core/locked_data_list.html |
| /gestio/enllacos-convidat/ | Millorable | «Vigent fins al…» es parteix en dues línies a 1280. Les insígnies «Pendent» són daurades com el botó principal. És al menú «Seguretat i RGPD», però tracta de càrrecs. | 6, 8, 9 | Insígnies en una sola línia, «Pendent» amb un altre to, i moure l'entrada a «Pagaments». | S | DISSENY + PILOT | core/guest_links_admin.html, accounts/_admin_nav.html, comptes.css:142 |
| /gestio/entrar/ | Millorable | Amb la sessió oberta mostra el formulari d'entrada amb tot el menú i «Surt». No diu què fer si has perdut l'accés. | 7, 9 | Redirigir qui ja ha entrat. Base sense menú. Una línia «Si has perdut l'accés, demana-ho a un altre administrador». | S | PILOT | accounts/login.html, vista login_view |
| /gestio/entrar/codi/ | Millorable | Sense un inici de sessió a mig fer, torna en silenci al pas 1: la captura és idèntica a `entrar`. | 7 | Missatge «La sessió d'entrada ha caducat, torna a començar». Tornar a capturar amb un inici de sessió a mig fer. | S | PILOT | accounts/login_totp.html, vistes |
| /gestio/entrar/contrasenya-nova/ | Millorable | Igual que l'anterior: la captura no mostra el pas real. | 7 | Igual que l'anterior. | S | PILOT | accounts/temporary_password_change.html |
| /gestio/entrar/doble-factor/ | Millorable | Igual que l'anterior. | 7 | Igual que l'anterior. | S | PILOT | accounts/totp_enrol.html |
| /gestio/importacions/cluber/ | Millorable | Control de fitxer natiu en anglès («Choose File / No file chosen»). Targeta gris (CF-PALETA). No té etiqueta de capçalera. | 5, 3 | Component de pujada amb el text en català (input amagat i etiqueta pròpia). | S | DISSENY | members/cluber_preview.html, tokens.css |
| /gestio/llicencies/ | Referència | — | 3, 6 | Copiar-ne la capçalera amb etiqueta, la `barra-filtres` amb «Filtra» secundari, el comptador, la taula i les fitxes a 390. | — | — | licences/list.html |
| /gestio/llicencies/pendents/ | Millorable | Fa la mateixa feina que `/llicencies/per-confirmar/` amb peces diferents. A 390, la casella queda sola a la dreta, separada de la fila. La taula fa 920 px, no `cos-ample`. | 3, 6 | Fusionar-la amb per-confirmar i posar la casella al costat del nom a 390. | M | PILOT | members/licence_bulk_confirm.html |
| /gestio/llicencies/per-confirmar/ | Sense sentit | És germana de «pendents», amb un nom gairebé igual i el comptador contrari (0 contra 1). No és al menu: el menú marca «Llicències». | 3, 9 | Eliminar-la o fusionar-la amb `/pendents/`, amb un sol nom i un sol comptador. | M | PILOT | licences/unconfirmed.html |
| /gestio/llicencies/preus/ | Millorable | Una taula, dos formularis sempre oberts i l'historial, tot en una pàgina. «Sense preu» i «—» per a la mateixa absència. | 1, 2 | «Un tipus nou» darrere de «Més» o d'un desplegable; el preu nou en forma de tràmit. | M | PILOT | licences/prices.html |
| /gestio/permisos/ | Millorable | Tota la pàgina va dins d'una targeta gris. La matriu queda tancada en uns 600 px i els rols de la dreta (Administrador, President…) no es veuen. Codis visibles («DX1», «M2», «M3b», «decisió 059», «059, punt 4.13»). A 390 fa 8.700 px tot i l'avís «tria un sol rol». | 4, 5, 6 | Matriu a tota l'amplada, sense targeta. Codis fora del text. A 390, filtre per un rol per defecte. | L | DISSENY (avisador) + PILOT | core/permission_matrix.html, static/css/avisador.css |
| /gestio/quotes/ | Referència | — | 1, 3 | Copiar-ne el llistat: etiqueta, filtres, comptador, insígnies de quota i d'estat i fitxes a 390. Excepció: «Filtra» és groc (vegeu C). | — | — | members/fees.html |
| /gestio/registre/ | Millorable | Mostra codis tècnics en cru: «auth.login_succeeded», «website.page_published», «core.setting 111», «False/True», motiu «(T-M07-37)». Les columnes trenquen paraules a mitges. A 390 fa 15.000 px (CF-CODIS). | 5, 6 | Traduir les accions i els objectes a text («Ha publicat la pàgina X»), Sí/No, menys columnes i el detall plegable. | L | PILOT | core/audit_log.html |
| /gestio/rgpd/ | Referència | — | 7 | Copiar-ne l'agrupació «Pendents (0) / Resoltes» amb estat buit per secció. | — | — | core/gdpr_requests.html |
| /gestio/sense-responsable/ | Millorable | Estat buit dins d'una taula amb capçaleres buides. L'etiqueta diu «Comptes d'administrador», però el menú marca «Sense responsable». «Objecte» és argot tècnic. | 3, 5, 7 | Estat buit com a /rgpd/, amb l'etiqueta «Seguretat i RGPD». | S | PILOT | core/orphans.html |
| /gestio/socis/ | Millorable | Filtres desquadrats: les caselles parteixen el text en tres línies i «Exporta» queda solt. La columna «Dades» és tota «—». Un botó «Fitxa» per fila en lloc de l'enllaç al nom. | 2, 3 | Caselles en una fila sota els selectors, enllaç al nom i treure la columna buida. | M | PILOT | members/member_list.html |
| /gestio/socis/1/ | Millorable | «Quota: Pagada fins al 15/10/2027» i, al costat, «Quotes: Encara no té cap quota». «Envia la invitació» va abans de les dades clau. Historial amb un cercle buit decoratiu. | 1, 8 | Dades i estat primer, la invitació a «Més» o a un avís, i el resum de quota coherent amb la secció «Quotes». | M | PILOT | members/member_detail.html |
| /gestio/socis/1/baixa/nova/ | Millorable | S'hi arriba des de la fitxa, però torna «a les sol·licituds». El soci només surt dins del paràgraf. | 9 | «Tornar a la fitxa» i subtítol «Nom · Soci 501» com a la correcció de la data d'alta. | S | PILOT | members/leave_create.html |
| /gestio/socis/1/data-alta/ | Referència | — | 3 | Copiar-ne el formulari de correcció: subtítol amb l'objecte, valor actual, motiu amb ajuda, nota de traçabilitat i acció principal. (Treure el duplicat «Cancel·la» / «Tornar a la fitxa».) | — | — | members/member_join_date.html |
| /gestio/socis/1/edita/ | Millorable | El botó principal ocupa tota l'amplada i «Cancel·la» va centrat a sota, al contrari dels formularis germans. «Cancel·la» i «Tornar a la fitxa» fan el mateix. | 3 | Accions alineades com a la correcció de la data d'alta i treure el «Tornar» duplicat. | S | PILOT | members/member_edit.html |
| /gestio/socis/1/llicencies/1/ | Millorable | Corregeix sense motiu, mentre que la correcció de la data d'alta el demana. El tipus és text lliure, no el catàleg de tipus. | 3, 8 | Afegir un camp de motiu com a la data d'alta. Valorar un selector del catàleg. | S | PILOT | members/licence_form.html |
| /gestio/socis/1/llicencies/nova/ | Millorable | En crear-ne una, diu «Cada canvi queda… amb el valor anterior». El tipus és text lliure, paral·lel a «Tipus i preus». | 5, 3 | Text propi per a l'alta; tipus des del catàleg. | S | PILOT | members/licence_form.html |
| /gestio/socis/altes/ | Millorable | Un botó groc per targeta (2 principals). Sis línies de regles abans de la feina. Targetes grises amb les dades tancades a 640 px. Insígnia i comptador daurats. | 1, 2, 8 | Regles en un desplegable «Com funciona»; el botó principal només a la primera, o «Aprova» secundari. | M | PILOT + DISSENY | members/join_requests.html |
| /gestio/socis/altes/nova/ | Millorable | Codis visibles («A validar: … (Q-16)», «(Q-16 i Q-028)»). Diu que la sol·licitud anirà a «Sol·licituds», però surt a «Altes pendents». «No vull rebre informació» va en primera persona i duplica el consentiment del butlletí. | 5 | Treure les insígnies de codi, corregir el destí i unificar el butlletí en una sola casella en tercera persona. | M | PILOT | members/join_in_person.html, members/_join_form.html |
| /gestio/socis/sollicituds/ | Millorable | A 390 l'etiqueta «Número» surt en lletra monoespaiada. Els comptadors tenen vora daurada. | 6, 8 | Etiqueta en lletra normal i comptador neutre. | S | PILOT | members/requests_list.html, members/_requests_table.html |
| /gestio/socis/sollicituds/8/ | Referència | — | 1, 2 | Copiar-ne la decisió: dades en llista, efecte en una frase, motiu amb regla d'obligatorietat, Aprova (principal) i Rebutja. | — | — | members/request_detail.html |
| /gestio/socis/tipus/ | Millorable | Codis interns en anglès visibles («supporter», «full») i camp «Codi» per inventar-ne. El formulari «Nou tipus» és sempre obert, en targeta gris. L'ajuda de «De ple dret» és confusa. | 5, 2 | Amagar el codi (generat del nom), «Nou tipus» darrere d'un botó i ajuda en una frase. | M | PILOT | members/membership_types.html |
| /gestio/socis/tipus/1/ | Millorable | Mostra «Codi: supporter». L'avís diu que l'edat mínima no es pot canviar, però el camp sembla editable. No té enllaç de tornada. CF-AVIS-DAURAT. | 5, 7, 9 | Camps bloquejats en lectura (com a la branca sense socis) i «Tornar als tipus». | S | PILOT | members/membership_type_edit.html, formulari del tipus |
| /gestio/textos-legals/ | Millorable | Identificadors en anglès visibles («privacy», «sepa_mandate»…). Enllaços llargs «Versions: …». No destaca el text que encara no s'ha publicat. | 5, 8 | Treure els identificadors, enllaç al nom del text i insígnia «Sense publicar». | S | PILOT | core/legal_texts.html |
| /gestio/textos-legals/privacy/ | Millorable | El primer que es veu és l'editor (un quadre de text enorme dins d'una targeta grisa), no el text vigent. «Llengua: ca» és un codi. | 1, 4, 5 | Mostrar primer la versió vigent i el botó «Nova versió» que obri l'editor; «Català». | M | PILOT | core/legal_text_detail.html |
| /gestio/textos-legals/adult_declaration/ | Millorable | Igual que `privacy` (mateixa plantilla). | 1, 4 | Igual que `privacy`. | — | PILOT | core/legal_text_detail.html |
| /gestio/textos-legals/guardian_authorization/ | Millorable | Igual que `privacy`. | 1, 4 | Igual. | — | PILOT | ídem |
| /gestio/textos-legals/images/ | Millorable | Igual que `privacy`. | 1, 4 | Igual. | — | PILOT | ídem |
| /gestio/textos-legals/membership_terms/ | Millorable | Igual que `privacy`. | 1, 4 | Igual. | — | PILOT | ídem |
| /gestio/textos-legals/newsletter/ | Millorable | Igual que `privacy`. El text va en primera persona, i l'alta presencial té a més «No vull rebre informació». | 1, 5 | Igual, i unificar amb l'alta presencial. | — | PILOT | ídem |
| /gestio/textos-legals/sepa_mandate/ | Millorable | Igual que `privacy`. | 1, 4 | Igual. | — | PILOT | ídem |

### 5.5 Administració: diners, pagaments i activitats

Rol: administrador (la revisió de pagaments també s'ha mirat amb el tresorer).

| Adreça | Nota | Problema | Criteri | Correcció proposada | Mida | Qui | Fitxers |
|---|---|---|---|---|---|---|---|
| /gestio/pagaments/ | Sense sentit | La fila «a revisar» només té «Tanca»; les notificacions sense intent no tenen cap acció; «fake», «paid» i l'ordre en brut són visibles; hi ha dos títols seguits («Pagaments i "a revisar"» i «A revisar»). | 1, 5, 2 | El títol ha de dir quants n'hi ha («1 pagament per revisar»). Botó «Revisa i decideix…». A les notificacions, una acció o un text que digui qui ho ha de resoldre. Tipus i proveïdor traduïts. | M | PILOT | payments/payments.html |
| /gestio/pagaments/revisar/9/tanca/ | Sense sentit | A l'administrador només li surt l'opció «Fallit». El text parla de «permís de registrar pagaments a mà» sense dir el rol. No es veu què ha notificat el proveïdor. Els botons diuen «Sí, tanca'l» i no «Accepta el pagament». | 1, 5, 7 | Mostrar l'ordre i l'import notificats al costat de l'import esperat. Si falta el permís: «Només el tresorer pot donar-lo per pagat». Les dues opcions amb verb clar: «Dona'l per pagat» i «Marca'l com a fallit». | M | PILOT | payments/review_close.html, apps/payments/payment_admin_views.py |
| /gestio/tresoreria/revisar/ | Millorable | La pàgina no té entrada pròpia al menú (marca «conciliació»). La insígnia daurada «Cap cobrament…» sembla un botó. L'enllaç «Revisa-les a "Liquidacions"» és redundant. Els pagaments «a revisar» es remeten a una altra pàgina. | 9, 3, 8 | Una sola safata «A revisar» al menú, amb comptador, que agrupi pagaments, liquidacions i línies. Treure l'enllaç redundant. | M | PILOT | treasury/review.html, base_admin.html |
| /gestio/tresoreria/revisar/liquidacio/3/tanca/ | Millorable | Títol de targeta «fake · LIQ-PROVA-003» en lletra de codi. No es diu qui ha de casar la línia ni hi ha cap enllaç a la conciliació. | 5, 1 | Títol amb el nom del proveïdor i la data. Enllaç directe a «Concilia aquesta línia». | S | PILOT | treasury/settlement_review_close.html |
| /gestio/tresoreria/ | Referència | — | — | Copiar-ne el text curt que explica la xifra, la taula amb el saldo alineat a la dreta i la data triable. Defecte menor: el nom «Trànsit del proveïdor "fake"». | S | PILOT | treasury/accounts.html |
| /gestio/tresoreria/conciliacio/ | Millorable | L'administrador no veu la columna «Acció»: veu «Proposada» però no pot confirmar, i la pantalla no ho explica. Es veu `sepa_remittance`. Les fitxes de comptadors semblen filtres però no filtren. | 1, 5, 7 | Si falta el permís, una línia que digui que només el tresorer confirma. Traduir l'origen. Fer filtres de veritat de les fitxes o convertir-les en text. | M | PILOT | treasury/reconciliation.html |
| /gestio/tresoreria/moviments/ | Millorable | 41 files sense paginació (10.000 px a 390 px). «Anul·la…» va dins la columna Estat i queda tallat. Es veu `sepa_remittance`. | 6, 2, 5 | Paginar com la conciliació. Columna «Acció» pròpia. Traduir els codis d'origen. | M | PILOT | treasury/movements.html |
| /gestio/tresoreria/moviments/41/anulla/ | Millorable | No fa servir targetes, a diferència de les pantalles germanes de confirmació (revoca, tanca). El títol va en infinitiu («Anul·lar»). | 3, 5 | Copiar l'estructura de «Revoca el mandat»: targeta de dades, targeta amb motiu i «Sí, anul·la'l». | S | PILOT | treasury/reverse.html |
| /gestio/tresoreria/liquidacions/ | Millorable | El text diu «Confirmar-ne una…», però la fila «Rebuda» no té botó (en aquest compte no hi ha permís) i no s'explica. «A revisar» surt en vermell amb ✕, mentre que a la resta de pantalles surt daurat amb «!». | 1, 3, 8 | Missatge de permís. Unificar l'estat «A revisar» amb `estat-avis`. Codis de proveïdor llegibles. | S | PILOT | treasury/settlements.html:37 |
| /gestio/tresoreria/traspas/ | Millorable | Desplegables buits amb «---------» per defecte. | 5 | Text buit «Tria un compte», com a «Despesa nova». | S | PILOT | treasury/transfer.html (formulari) |
| /gestio/tresoreria/arqueig/ | Millorable | Desplegable amb «---------». No mostra el saldo calculat abans de comptar. | 5, 1 | «Tria una caixa» i el saldo calculat de la caixa triada. | S | PILOT | treasury/cash_count.html |
| /gestio/tresoreria/estructura/ | Millorable | Tres formularis de creació inline i dues taules en una sola pàgina. Els enllaços «Canvia…» fan 62×21 px. «Tornar» al final, però «Torna» a les pantalles germanes. | 2, 6, 5 | Llistat amb «Nou…» com a acció de la capçalera, formularis a pàgina pròpia, «Canvia» com a botó petit. | M | PILOT | treasury/structure.html |
| /gestio/tresoreria/estructura/centre/2/ | Millorable | El títol «Canvia "Llicències"» no diu què és (centre, compte o departament). «Desactiva» va al costat del principal, sense motiu ni confirmació a la vista. | 5, 2 | Etiqueta «Centre de cost» a la capçalera; «Desactiva» dins de «Més» o en una zona de perill. | S | PILOT | treasury/structure_edit.html |
| /gestio/tresoreria/estructura/compte/2/ | Millorable | El mateix que el centre (plantilla idèntica). | 5, 2 | El mateix. | S | PILOT | treasury/structure_edit.html |
| /gestio/tresoreria/estructura/departament/2/ | Millorable | El mateix que el centre (plantilla idèntica). | 5, 2 | El mateix. | S | PILOT | treasury/structure_edit.html |
| /gestio/pagaments/mandats/ | Millorable | «Sense resposta» és una insígnia daurada (sembla un botó) i surt en 10 files. «Revoca…» va enganxat a la insígnia. «Soci 0501» en lletra de codi. | 8, 2 | Insígnia neutra. Acció a la columna «Acció». Número de soci amb la lletra normal. | S | PILOT | payments/mandates.html |
| /gestio/pagaments/campanya/ | Millorable | Mostra «RN-M05a-04». L'avís de bloqueig és daurat. No hi ha cap enllaç a on s'omple l'identificador. Targetes gris sobre gris. | 5, 7 | Treure el codi i afegir l'enllaç «Posa l'identificador a Ajustos». CF-CODIS, CF-AVIS-DAURAT, CF-PALETA. | S | PILOT | apps/payments/campaigns.py:113, payments/campaign.html |
| /gestio/pagaments/mandats/2/revoca/ | Referència | — | — | Copiar-ne la targeta de dades, la targeta amb la conseqüència, el motiu obligatori i el botó «Sí, revoca'l» + «Torna». | — | — | payments/mandate_admin_revoke.html |
| /gestio/despeses/nova/ | Millorable | L'avís daurat a tota l'amplada sembla un botó i és més ample que el formulari. | 8 | CF-AVIS-DAURAT; avís dins de l'amplada del formulari. | S | DISSENY | expenses/new.html, tokens.css |
| /gestio/despeses/sense-factura/ | Referència | — | — | Copiar-ne el principal a la dreta de la capçalera, la frase de per què importa i l'estat buit dins la taula. | — | — | expenses/without_invoice.html |
| /gestio/ajuts/calendari/ | Millorable | L'estat buit no diu què fer (cap enllaç a convocatòries). Targetes gris sobre gris. | 7, 8 | Enllaç «Afegeix una convocatòria». CF-PALETA. | S | PILOT | grants/calendar.html |
| /gestio/marges/5/ | Millorable | El menú marca «Despeses sense factura». El «Marge» no destaca. La targeta ocupa tota l'amplada amb la llista a mitja targeta. | 9, 2 | Entrada de menú correcta. Marge com a xifra principal. | S | PILOT | margins/activity.html |
| /gestio/marges/periodes/ | Millorable | «Crea el període següent» quan encara no n'hi ha cap. | 5 | Si no n'hi ha cap: «Crea el primer període». | S | PILOT | margins/periods.html |
| /gestio/homologacions/ | Millorable | «Descarrega el CSV per a la federació» està actiu amb 0 homologacions. | 7 | Amagar-lo o desactivar-lo quan no n'hi ha cap. | S | PILOT | activities/filings.html |
| /gestio/homologacions/curs/ | Millorable | Pantalla germana d'Homologacions, enllaçada només en un sentit i al final. | 9, 3 | Pestanyes locals entre les dues llistes. | S | PILOT | activities/course_filings.html |
| /gestio/titulacions/persona/18/ | Millorable | «Nivell» i «O bé una especialitat» són dos desplegables excloents. No hi ha cap enllaç a la fitxa del soci. | 1, 9 | Primer una opció única (nivell o especialitat), i després el desplegable corresponent. Enllaç «Torna a la fitxa». | M | PILOT | activities/person_certifications.html |
| /gestio/material/cost-d-us/ | Sense sentit | Pàgina d'ajustos sense cap control per canviar el cost, encara que el text parla de «canvi». Tots els valors són 0,00 €. | 1, 7 | Acció «Canvia…» per fila, o text de permís si no se'n té. | M | PILOT | equipment/usage_rates.html |
| /gestio/material/informes/ | Millorable | «Imprimeix» és el primer element, abans de cap dada. Tres informes apilats. «Cost per activitat» és una llista de punts i no una taula. | 2, 3 | «Imprimeix» a la dreta de la capçalera. Taula `taula` per a les activitats. | S | PILOT | equipment/reports.html |
| /gestio/material/informes/activitat/2/ | Millorable | Un «·» solt en una línia pròpia, entre «Descarrega el CSV» i «Torna». | 5, 4 | CF-ENLLACOS; enllaços en una llista o en `accions`. | S | DISSENY | equipment/activity_cost.html:29, css de `.enllacos` |
| /gestio/activitats/ | Referència | — | — | Copiar-ne el principal a la capçalera, els filtres, la taula amb estat i l'acció «Fitxa». Defectes menors: «Llocs» i «Catàleg» com a text entre botons; «Filtra» secundari aquí però daurat a Pagaments i Mandats. | S | PILOT | activities/activity_list.html |
| /gestio/activitats/5/ | Millorable | El principal és «Edita», però el curs ja és en marxa. 5 botons i 6 seccions apilades. Mostra «calcula el 03». «Cancel·la…» en un control desplegable de 24 px. | 2, 5, 6 | Principal segons l'estat (en marxa: «Passa llista»). Rares a «Més». Treure «el 03». | M | PILOT | activities/activity_detail.html, apps/activities/forms.py:311 |
| /gestio/activitats/5/edita/ | Millorable | 22 camps seguits, sense grups. «Nivell mínim» amb «---------». Hi ha alhora «Cancel·la» i «Tornar a les activitats». | 2, 5 | Fieldsets (Dates i lloc, Preus, Requisits, Responsable) i un sol «Cancel·la». | M | PILOT | activities/activity_form.html |
| /gestio/activitats/curs/nou/ | Millorable | El mateix que «Edita» (plantilla idèntica). | 2, 5 | El mateix. | M | PILOT | activities/activity_form.html |
| /gestio/activitats/sortida/nova/ | Millorable | El mateix que «Edita», a més de «Subtipus» i «Projecte» sempre visibles encara que només serveixen per a medi ambient. | 2 | Mostrar-los només si el tipus és de medi ambient. | M | PILOT | activities/activity_form.html |
| /gestio/activitats/5/missatge/ | Referència | — | — | Copiar-ne la frase d'abast («Arribarà a 2 persones…»), el formulari curt, el principal únic i la tornada a la fitxa. | — | — | activities/activity_message.html |
| /gestio/activitats/2/participants/ | Millorable | El menú marca «Informes» i la tornada porta als informes encara que s'hi entra des de la fitxa. Els requisits surten concatenats amb «.;». La columna «Posició a la llista d'espera» és buida. | 9, 5 | Tornar a la fitxa. Requisits com a llista. Amagar la columna buida. | S | PILOT | activities/report_participants.html |
| /gestio/activitats/2/horari/ | Millorable | Diu «Imprès el 14/12/2026» sense haver-se imprès. A 390 px surten files «Lloc» buides. | 5, 6 | «Generat el…». Ometre els camps buits. | S | PILOT | activities/report_schedule.html |
| /gestio/activitats/2/llista/ | Millorable | «Pendents de pagament… Resol-ho abans de començar» no porta enllaç ni acció. Targeta gris sobre gris. | 1, 7 | Enllaç al cobrament de cada persona pendent. | S | PILOT | activities/attendance_roll.html |
| /gestio/activitats/3/medi-ambient/ | Millorable | El menú marca «Cursos i sortides». Text repetit: «Projecte "Projecte de prova…"». | 5, 9 | Enllaç només amb el nom del projecte. | S | PILOT | activities/environment_results.html |
| /gestio/activitats/cataleg/ | Sense sentit | Sota el títol «Catàleg de cursos» hi ha també tipus de sortida, subtipus i projectes, amb tres formularis i molts «Desa» i «Desactiva». La ruta de navegació diu «Ajustos», però el menú hi entra des d'Activitats. | 3, 2, 9 | Separar-ho en tres llistats (Catàleg, Tipus de sortida, Projectes), cadascun amb «Nou…». | L | PILOT | activities/catalogue.html |
| /gestio/activitats/cataleg/2/ | Millorable | Tres blocs (preus nous, dades i historial) amb dos «Desa». «Desactiva la fitxa» surt abans dels formularis. | 2 | «Desactiva» a «Més». Dades primer, «Preus nous» com a acció pròpia. | M | PILOT | activities/catalogue_entry.html |
| /gestio/activitats/cataleg/nova/ | Millorable | Desplegables amb «---------», un formulari llarg sense grups i cap text d'introducció. | 5, 2 | Text buit «Tria…» i fieldsets. | S | PILOT | activities/catalogue_entry_add.html |
| /gestio/activitats/informes/ | Millorable | «Participants» i «Horari» queden esglaonats a la cel·la a 1280 px. «Imprimeix» va abans de les dades. | 2, 3 | Accions en una fila (o a «Més»). «Imprimeix» a la capçalera. | S | PILOT | activities/reports.html |
| /gestio/activitats/llista/ | Millorable | Només llista la sortida de gener, que encara no es pot passar. No surt el curs en marxa (sessió del 12/12). No hi ha text d'introducció. | 1 | Ordenar per «es pot passar avui» i mostrar l'estat de cada sessió (vegeu D). | S | PILOT | activities/attendance_sessions.html |
| /gestio/activitats/llocs/ | Referència | — | — | Copiar-ne el text curt, el principal únic, la taula amb preus alineats a la dreta i «Fitxa». | — | — | activities/places.html |
| /gestio/activitats/llocs/2/ | Millorable | Dos formularis i dos «Desa» a la mateixa pàgina. «Desactiva el lloc» va abans. «Centre habitual» amb «---------». | 2 | El mateix patró que la fitxa del catàleg (desactivar a «Més»). | S | PILOT | activities/place_detail.html |
| /gestio/activitats/llocs/nou/ | Millorable | «Centre habitual» amb «---------». Per la resta, és correcta. | 5 | Text buit «Cap». | S | PILOT | activities/place_add.html |
| /gestio/activitats/projectes/1/ | Millorable | El menú marca «Catàleg de cursos». «Estat: Actiu» és text pla, mentre que a la resta és una insígnia. Enllaç de 21 px. | 3, 9 | Insígnia d'estat. Entrada de menú coherent. | S | PILOT | activities/project_detail.html |

### 5.6 Administració: ajustos i dashboard

Rol: administrador.

| Adreça | Nota | Problema | Criteri | Correcció proposada | Mida | Qui | Fitxers |
|---|---|---|---|---|---|---|---|
| /gestio/ajustos/ | Millorable | Llista amb vinyetes sense descripció de cada apartat; a 390 px els enllaços fan uns 24 px d'alt; el menu diu «Ajustos › Ajustos», «Cost d'ús del material» no surt a la llista, i «Llocs» i «Textos legals» no surten al menú | 3, 6, 9 | Graella d'enllaços de 44 px amb una línia de què hi ha a cada apartat; el menú i l'índex han de tenir les mateixes entrades | M | PILOT (llista) / DISSENY (menú) | templates/core/settings_index.html; apps/accounts/navigation.py |
| /gestio/ajustos/activities/ | Millorable | Codis VC-61, VC-60 i VC-23 a les etiquetes; una fila té la clau com a nom (`activities.environment_photos_enabled`); `warn` i `block` surten en anglès (C1, C2, C6, C7) | 5 | Treure els codis de les descripcions, donar etiqueta i noms catalans a les opcions | M | PILOT | apps/core/permission_catalog.py; apps/core/views/business_settings.py |
| /gestio/ajustos/activities/activities.card_photo_retention_months/ | Millorable | L'administrador veu «Pots veure aquest valor, però no canviar-lo.» sense saber qui el pot canviar (C5, C1, C3) | 7 | Dir quin rol el pot canviar i, si cal, com demanar-ho | S | PILOT | templates/core/setting_detail.html l.41 |
| /gestio/ajustos/billing/ | Millorable | Un sol valor (una llista de tipus de càrrec) buit, amb el rang «fins a 100 caràcters» (C1) | 1 | Mostrar els tipus actius com a llista i «cap» quan és buida | S | PILOT | templates/core/settings_section.html |
| /gestio/ajustos/billing/billing.enabled_charge_kinds/ | Sense sentit | Text lliure per a una llista de tipus de càrrec intern sense dir quins valors es poden posar: no es pot omplir bé | 1, 7 | Caselles de selecció amb els tipus de càrrec que existeixen | M | PILOT | apps/core/views/business_settings.py; apps/invoicing/services.py |
| /gestio/ajustos/dashboard/ | Millorable | Codis P-487, P-847 i P-833 a les etiquetes; `month, quarter, year, last_12_months` en anglès; 25 files gairebé iguals de textos d'ajuda (C1, C2, C7) | 5, 2 | Treure els codis; agrupar els textos d'ajuda en un subapartat plegat | M | PILOT | apps/core/permission_catalog.py; templates/core/settings_section.html |
| /gestio/ajustos/dashboard/dashboard.default_period/ | Millorable | El desplegable ofereix `year`, `month`… en anglès (C2, C1, C3) | 5 | Noms d'opció en català, com a dades | S | PILOT | apps/core/views/business_settings.py (`_range`, `_show`) |
| /gestio/ajustos/dashboard/dashboard.help_text.active_by_type/ | Millorable | «Vigent» i «Inicial» en blanc i el camp de text buit: l'administrador no veu el text que surt ara al dashboard (C1, C3, C4) | 1, 7 | Omplir el camp amb el text per defecte, com fa la fitxa de textos de socis, i afegir-hi «Vista prèvia» | M | PILOT | templates/core/setting_detail.html; apps/dashboard/indicators.py |
| `/gestio/ajustos/dashboard/dashboard.help_text.*/` (les altres 25 fitxes de text d'ajuda) | Millorable | Igual que la fila anterior | 1, 7 | Igual | — | PILOT | Igual |
| /gestio/ajustos/equipment/ | Millorable | Dos dels tres valors només es poden consultar i no diu per què (C1, C5) | 7 | Una nota a la capçalera de l'apartat amb qui en pot editar els valors | S | PILOT | templates/core/settings_section.html |
| /gestio/ajustos/equipment/equipment.rental_charges_enabled/ | Millorable | Un desplegable Sí/No sense dir què passa quan s'encén (C1, C3) | 1 | Una línia d'ajuda amb l'efecte, en lloc de la clau | S | PILOT | templates/core/setting_detail.html |
| /gestio/ajustos/grants/ | Millorable | Tots els valors són només de consulta («Historial») i no s'explica (C1, C5) | 7 | Igual que l'apartat de material | S | PILOT | templates/core/settings_section.html |
| /gestio/ajustos/grants/grants.deadline_reminder_days/ | Millorable | Només de consulta sense dir qui el canvia (C5, C1, C3) | 7 | Igual que la fitxa de `card_photo_retention_months` | S | PILOT | templates/core/setting_detail.html |
| /gestio/ajustos/licences/ | Millorable | Codi P-530 visible a una etiqueta (C1, C7) | 5 | Treure el codi de la descripció | S | PILOT | apps/core/permission_catalog.py |
| /gestio/ajustos/licences/licences.day_enabled/ | Millorable | El títol «Llicència d'un dia» no diu què vol dir «no» (C1, C3) | 5 | Títol en forma d'estat: «Es pot vendre la llicència d'un dia» | S | PILOT | apps/core/permission_catalog.py |
| /gestio/ajustos/margin/ | Millorable | Tot és només de consulta; `monthly` i `quarterly` en anglès (C2, C5) | 5, 7 | Noms en català; explicar qui ho edita | S | PILOT | apps/core/views/business_settings.py |
| /gestio/ajustos/margin/margin.low_margin_threshold_cents/ | Millorable | Un valor de diners només de consulta per a l'administrador, sense rang ni motiu (C5) | 7 | Igual que les altres fitxes només de consulta | S | PILOT | templates/core/setting_detail.html |
| /gestio/ajustos/members/ | Millorable | Claus visibles; xifres alineades a l'esquerra; «Canvia» i «Historial» barrejats sense motiu; a 390 px es llegeix bé (C1, C5) | 8, 5 | Xifres a la dreta; claus amagades; una nota sobre els valors que no es poden editar | M | PILOT | templates/core/settings_section.html |
| /gestio/ajustos/members/accounts.google_login_enabled/ | Millorable | Plantilla comuna sense ajuda de l'efecte (C1, C3, C4) | 1 | Ajuda de l'efecte en lloc de la clau | S | PILOT | templates/core/setting_detail.html |
| /gestio/ajustos/members/members.annual_fee_cents.full/ | Millorable | Al camp hi ha «90» i a la fitxa «90,00 €»; la resta va bé: data d'entrada en vigor i nota obligatòria (C1, C3) | 5 | Valor inicial amb decimals i el sufix € dins del camp | S | PILOT | apps/core/views/business_settings.py |
| /gestio/ajustos/members/members.annual_fee_cents.supporter/ | Millorable | Igual que la quota de ple dret | 5 | Igual | S | PILOT | Igual |
| /gestio/ajustos/members/members.instalments.enabled/ | Millorable | El títol acaba en «: activat» i el valor és «no»: es llegeix com una contradicció | 5 | Títol «Pagament a terminis disponible» | S | PILOT | apps/core/permission_catalog.py |
| /gestio/ajustos/members/members.instalments.surcharge_cents/ | Millorable | Recàrrec de 0,00 € mentre el total dels terminis és de 96 € (vegeu l'apartat D); patrons comuns | 1 | Mostrar al costat la quota, el recàrrec i el total | S | PILOT | templates/core/setting_detail.html |
| /gestio/ajustos/members/members.instalments.total_cents/ | Millorable | Igual (vegeu l'apartat D) | 1 | Igual | S | PILOT | Igual |
| /gestio/ajustos/members/members.instalments.unpaid_candidate_days/ | Millorable | A 390 px, títol de 5 línies i clau tallada a mig mot («candidate_da / ys»), perquè la fitxa no fa servir el `<wbr>` de la llista (C1) | 6 | Títol més curt; la clau, amagada o partida com a la llista | S | PILOT | templates/core/setting_detail.html l.13 |
| /gestio/ajustos/payments/ | Millorable | La columna «Valor» és estreta i les claus llargues s'hi parteixen; la llista de 30 països ocupa 5 línies (C1, C5) | 3, 8 | Amagar les claus; resumir les llistes llargues («30 països», amb «Veure») | M | PILOT | templates/core/settings_section.html |
| /gestio/ajustos/payments/payments.bizum_ui_timeout_minutes/ | Millorable | Plantilla comuna (C1, C3, C4) | 3 | Patrons comuns | S | PILOT | templates/core/setting_detail.html |
| /gestio/ajustos/payments/payments.provider.bizum_enabled/ | Referència | — (excepte C1, C3 i C4) | 2, 7 | Copiar-ne que un canvi delicat demani una nota obligatòria i el codi TOTP abans d'un sol botó principal | — | PILOT | — |
| /gestio/ajustos/payments/payments.provider.card_enabled/ | Referència | Igual que la del Bizum | — | Igual | — | PILOT | — |
| /gestio/ajustos/payments/payments.provider.saved_card_enabled/ | Referència | Igual que la del Bizum | — | Igual | — | PILOT | — |
| /gestio/ajustos/texts-members/ | Millorable | «Text per defecte», en negreta, es repeteix a «Vigent» i a «Inicial»; la columna «Programat» és sempre buida (C1) | 2 | Una sola columna d'estat: «Per defecte» o «Personalitzat» | S | PILOT | templates/core/settings_section.html |
| /gestio/ajustos/texts-members/texts-members.ajuda-edicio-soci/ | Referència | — (excepte C1, C3 i C4) | 1, 2 | Copiar-ne el camp omplert amb el text vigent, l'ajuda (text pla, si el deixes buit torna el per defecte), la vista prèvia secundària i un sol botó principal | — | PILOT | — |
| /gestio/ajustos/website/ | Millorable (greu) | 10 de les 23 files tenen la clau com a nom (`website.autosave_seconds`, `youtube_notice`…); tots són només de consulta (C6) | 5 | Donar-los etiqueta i entrada al catàleg de permisos (vegeu l'apartat D) | M | PILOT | apps/core/views/business_settings.py l.63-67; apps/core/permission_catalog.py |
| /gestio/ajustos/website/website.autosave_seconds/ | Millorable | El títol de la pàgina (h1) és la clau `website.autosave_seconds` (C6, C5) | 5 | Igual que l'apartat de la web pública | S | PILOT | Igual |
| /gestio/dashboard/ | Millorable | Codis RN-M01-07, RN-M02-07, RN-M08-07, VC-41, RN-M03-15 i VC-36 a «Què vol dir?»; targetes grises; filtre d'un sol desplegable a tota l'amplada; a 390 px no es veu la pestanya «Comunicació» (C4, C7, C8) | 5, 8, 6 | Treure els codis; `barra-filtres` compacta; «Què vol dir?» plegable perquè la xifra domini | M | PILOT (textos, filtre) / DISSENY (C4, C8) | apps/dashboard/indicators.py l.116-184; templates/dashboard/dashboard.html |
| /gestio/dashboard/activity/ | Millorable | «Inscripcions per setmana» mostra «Inscripcions per mes»; 12 files totes «menys de 3» no diuen res; «amagat» i «menys de 3» per al mateix fenomen; codi CA-M03-15 | 5, 1 | Títol segons l'agrupació; si totes les files estan amagades, una sola línia («Massa poques inscripcions per mostrar-les»); una sola paraula per a una xifra amagada | M | PILOT | apps/dashboard/panels.py l.251-257; apps/dashboard/views.py l.127 |
| /gestio/dashboard/communication/ | Millorable | A 390 px la pestanya activa queda fora de pantalla; «Missatges de contacte pendents: 1» no enllaça enlloc on respondre'ls (C8) | 9, 1 | Fer visible la pestanya activa en carregar; enllaçar el bloc a la safata de contacte | S | DISSENY (pestanyes) / PILOT (enllaç) | static/css/tokens.css l.847-851; static/js/pestanyes.js; apps/dashboard/indicators.py |
| /gestio/dashboard/economic/ | Millorable | El bloc «Saldos de tresoreria» és bo, però surt «Trànsit del proveïdor «fake»» (anglès); el saldo negatiu no té barra ni senyal; alguns títols són enllaços i d'altres no, sense cap pista (C4, C8) | 5, 8 | Nom català del compte; marcar els negatius; el mateix estil de títol tant si enllaça com si no | M | PILOT | templates/dashboard/dashboard.html; dades del compte del proveïdor fals |
| /gestio/dashboard/general/ | Millorable | Duplicat exacte de /gestio/dashboard/, amb els mateixos problemes | 3 | Una sola adreça (redirigir l'altra) | S | PILOT | apps/dashboard/views.py |
| /gestio/dashboard/members/ | Millorable | Codis RN-M01-07 i VC-41; «Altes per mes» té 11 files «menys de 3» i una barra; títols «Panell Socis» en majúscula inicial genèrics (C4, C7, C8) | 5, 8 | Treure els codis; plegar les files amagades; títols concrets («13 socis actius») | M | PILOT | apps/dashboard/indicators.py; templates/dashboard/dashboard.html l.9 |

### 5.7 Administració: web, previsualitzacions i construcció

Rol: administrador.

| Adreça | Nota | Problema | Criteri | Correcció proposada | Mida | Qui | Fitxers |
|---|---|---|---|---|---|---|---|
| /gestio/en-construccio/ | Millorable | És una llista de punts sense `capcalera-pagina`. La capçalera diu «Àrea de socis» i cap entrada del menú queda marcada. | 3, 9 | Fer servir `capcalera-pagina` i una `taula` (pantalla, mòdul futur, què cal validar), amb `titol_zona` «Administració». | S | DISSENY | templates/previews/index.html |
| …/avaries-material/ | Millorable | La tasca té sentit, però hi ha un segmentat neumòrfic, una targeta amb halo i «Choose Files» en anglès. El botó principal es veu discontinu (desactivat). També hi ha un metatext: «Pantalla proposada: el pla té…». | 4, 5, 2 | Treure el metatext i el relleu, i que el principal es vegi groc encara que estigui desactivat (patró P3). | M | DISSENY | previews/avaries_material.html, css/averia.css |
| …/avisos-junta/ | Millorable | És una pantalla del soci dins de /gestio (capçalera «Àrea de socis»). Té 2 `boto-principal` i la pastilla «Cal confirmar» és daurada. Fa la mateixa feina que «Novetats». | 2, 3, CF-AVIS-DAURAT | Ajuntar-la amb «Novetats» en una sola safata del soci, amb un sol principal. | M | DISSENY | previews/avisos_junta.html, previews/novetats.html |
| …/blocs-web/ | Sense sentit | És un catàleg de 6.300 px dels blocs de la web, no una tasca de l'administració. A 1280 les imatges surten buides. | 1, 4 | Passar-lo al Probador / design-system com a mostrari de l'editor. | S | DISSENY | previews/blocs_web.html, css/blocs-web.css |
| …/calendari-dia/ | Millorable | La tasca és bona (excepció i conflictes), però el segmentat és neumòrfic i a 390 la franja talla les etiquetes («Re…»). Els 4 botons es veuen iguals i el títol és genèric. | 2, 6, 8 | Títol concret («Dimecres 14/04: 2 activitats no hi caben»), etiquetes sota la franja al mòbil i principal visible. | M | DISSENY | previews/calendari_dia.html, css/horario.css |
| …/calendari/ | Millorable | A 1280 la graella de 08:00 a 22:00 és gairebé buida, «Cap activitat» queda surant al mig i els blocs encavalcats es tapen. L'avís és daurat i les pastilles de tipus també (només a 390). Capçalera «Àrea de socis». | 1, 4, CF-AVIS-DAURAT | Fer servir a 1280 la llista per dies de 390, o retallar les hores sense activitat. Tipus sense daurat. | M | DISSENY | previews/calendari.html |
| …/comprovant-transferencia/ | Referència | — | — | Copiar-ne: `capcalera-pagina` amb etiqueta, passos Tramite, cap targeta que embolcalli la pàgina i una frase que diu què passa després. | — | — | previews/comprovant_transferencia.html |
| …/factures/ | Millorable | L'avís daurat de dalt competeix amb el botó. La targeta blanca de la vista prèvia és l'única superfície blanca. El xip discontinu «dades fiscals del club» sembla un control. Hi ha un formulari actiu tot i que diu «facturació desactivada». | 8, 4, CF-AVIS-DAURAT, CF-PALETA | Avís neutre, vista prèvia amb la superfície estàndard i el formulari amagat mentre la facturació estigui desactivada. | M | DISSENY | previews/factures.html, css/emisor.css |
| …/finances-ambit/ | Millorable | La taula, que és la resposta, queda arraconada a mitja amplada. La rosca només repeteix la columna Despeses. «Registra una despesa» sura al mig. | 1, 4 | Primer la taula a tota l'amplada, amb el resultat a la dreta. La rosca, opcional i a sota. El botó, a la capçalera. | M | DISSENY | previews/finances_ambit.html, css/grafic.css |
| …/fotos/ | Millorable | Les etiquetes són pastilles daurades i les fotos d'exemple són taques amb degradat. És molt llarga a 390. Capçalera «Àrea de socis» (és feina de gestió). | 4, 6, CF-AVIS-DAURAT | Etiquetes neutres, `titol_zona` d'administració i detall plegable al mòbil. | M | DISSENY | previews/fotos.html, css/fototeca.css |
| …/guardades/ | Millorable | «Guardada» es marca dues vegades (cinta daurada i botó «✓ Guardada»). Les targetes tenen halo neumòrfic. | 4 | Treure la cinta i l'halo. | S | DISSENY | previews/guardades.html, css/marcador.css |
| …/novetats/ | Millorable | Les novetats no tenen data ni contingut ni acció visible, i la pastilla del comptador és decorativa. Duplica «Avisos». | 1, 3 | Ajuntar-la amb «Avisos» (vegeu la fila de dalt). | S | DISSENY | previews/novetats.html |
| …/pendents-antiguitat/ | Millorable | Respon la pregunta (els totals quadren), però posa targetes dins de cel·les de taula i la majoria de cel·les són «—». A 390 cada soci repeteix 3 files «—». Hi ha metatext («Pantalla proposada…»). | 3, 6, 8 | Una fila per càrrec (soci, concepte, import alineat a la dreta, dies, estat), ordenada per antiguitat, i els trams com a `barra-filtres`. | M | DISSENY | previews/pendents_antiguitat.html |
| …/projectes/ | Sense sentit | Índex editorial amb una imatge que surt en passar el ratolí (no funciona en pantalla tàctil). No té estat, responsable ni acció: no serveix per gestionar projectes. | 1, 4 | `taula` de projectes amb estat, responsable i darrera actualització. L'efecte de la imatge, fora. | M | DISSENY | previews/projectes.html |
| …/publicar-activitat/ | Millorable | La idea és bona (vistes prèvies per canal i comprovacions), però «Publica» no es distingeix (botó discontinu). La llista de comprovacions queda lluny del botó. Segmentat neumòrfic i «Choose File». | 2, 4, 5 | Posar les comprovacions just damunt de «Publica» i fer visible el principal. | M | DISSENY | previews/publicar_activitat.html |
| …/reassignar/ | Millorable | A 1280 la columna Hora es parteix («09:0 / 0»): la taula viu en mitja amplada i l'altra meitat queda buida. El tauler té halo. | 6, 4 | Graella 2/3 + 1/3, la columna d'hora sense salt de línia (`nowrap`) i sense halo. | S | DISSENY | previews/reassignar.html, css/reasigna.css |
| …/selector-persones/ | Sense sentit | És un mostrari dels estats d'un component (11 còpies), no una pantalla. Comença per «Persona inventada 0». L'avís de sessió caducada és daurat. | 1, 5 | Passar-lo al Probador / design-system §6. | S | DISSENY | previews/selector_persones.html |
| …/signatures/ | Millorable | Útil, però els 3 botons es veuen iguals (el principal no destaca) i «Veure el codi» és jerga tècnica. | 2, 5 | Fer visible el principal i canviar el text per «Mostra l'HTML per copiar» o posar-lo a «Més». | S | DISSENY | previews/signatures.html |
| …/social/ | Millorable | La idea té sentit (mòdul 12). Sobra la jerga «llavor a l'atzar» i no diu quin avatar està triat. | 5 | «Es genera a l'atzar, mai a partir del teu nom», i l'avatar triat amb text. | S | DISSENY | previews/social.html, css/seguir.css |
| …/xats/ | Millorable | Mostra «J i K per passar de missatge» també a 390 (no hi ha teclat). La llista de xats és fosca dins la targeta grisa. El comptador diu 3 però només 2 missatges porten el punt de nou. | 6, 4 | Amagar la drecera al mòbil i fer servir la superfície estàndard. | S | DISSENY | previews/xats.html, css/amanuense.css |
| /gestio/web/ajuda/ | Millorable | El buit s'explica bé, però no hi ha principal («Crea el tema» és un botó normal). Mostra el camp tècnic «Ordre 0». Tampoc segueix el patró de les germanes (botó «nou» a la capçalera). | 2, 3 | «Crea el tema» com a principal; ordre amb Amunt/Avall com a l'editor de pàgines. | S | PILOT | website/admin/help_list.html |
| /gestio/web/ajuda/nova/ | Millorable | Desplegable «---------» de Django i camp «Ordre». | 5 | `empty_label` «Tria un tema» i ordre automàtic. | S | PILOT | website/admin/help_form.html |
| /gestio/web/butlleti/ | Millorable | El principal va sota el text, i a Notícies/Tutorials va a la dreta. La pastilla «Esborrany» és daurada. | 3, CF-AVIS-DAURAT | Copiar la capçalera de Notícies. | S | PILOT | website/admin/newsletters.html |
| /gestio/web/butlleti/1/ | Referència | — | — | Copiar-ne el flux Redactar → Vista prèvia → Enviar, amb el recompte de destinataris i la confirmació d'una acció irreversible, i un sol principal. | — | — | website/admin/newsletter_form.html |
| /gestio/web/butlleti/nou/ | Millorable | No té «Cancel·la / Torna a la llista», i les germanes sí. | 9 | Afegir l'enllaç de tornada. | S | PILOT | website/admin/newsletter_form.html |
| /gestio/web/contacte/ | Millorable | Diu a l'administrador «l'administració els reparteix als rols» (és ell mateix; cap motiu no té el rol Administrador). L'enllaç «Motius de contacte» sura sense aspecte de botó. | 7, 5 | «No reps cap motiu: assigna-te'n a Motius de contacte», amb l'enllaç dins el text. | S | PILOT | website/admin/contact_inbox.html |
| /gestio/web/contacte/motius/ | Referència | — | — | Copiar-ne la `taula` amb l'estat en text i icona i la columna de rols llegible. La posició del botó s'ha d'igualar a la de Notícies. | — | — | website/admin/contact_reasons.html |
| /gestio/web/contacte/motius/1/ | Millorable | 11 caselles de rol en una sola columna, el camp «Ordre» i la barra de solapes «Soci 501 / Canvi de tipus 8», que no hi té res a veure. | 1, 4 | Caselles en 2-3 columnes dins un `fieldset`; ordre amb Amunt/Avall. | S | PILOT | website/admin/contact_reason_form.html |
| /gestio/web/contacte/motius/nou/ | Millorable | Mateixa plantilla que /1, amb els mateixos problemes. | 1 | Com /1. | S | PILOT | website/admin/contact_reason_form.html |
| /gestio/web/destacades/ | Millorable | Taula buida amb capçaleres dins d'una targeta. Les dates diuen «dd/mm/yyyy» (anglès). A 390 el desplegable talla el nom de l'activitat. | 7, 5, 6 | Si està buit, una frase sense taula; dates amb ajuda en català. | S | PILOT | website/admin/featured.html |
| /gestio/web/menu/ | Millorable | 16 botons «Treu «X»» (una acció destructiva repetida a cada fila). Els URL llargs en lletra monoespaiada eixamplen la taula. Hi ha dues tasques a la mateixa pàgina, i el principal és de la segona (capçalera i peu) mentre «Enllaç nou» és secundari. | 2, 4 | Treure «Treu» de la llista i posar-lo dins de l'edició de l'enllaç. Del destí, mostrar només el domini. Capçalera i peu a una secció o pàgina pròpia. | M | PILOT | website/admin/menu.html |
| /gestio/web/menu/1/ | Millorable | Desplegables «---------» i camp «Ordre». «Pàgina» i «Adreça» són dues maneres de dir el mateix i no queda clar quina val. | 5 | Un selector «Destí: pàgina / adreça» i `empty_label` en català. | S | PILOT | website/admin/menu_item.html |
| /gestio/web/menu/nou/ | Millorable | Mateixa plantilla que /1. | 5 | Com /1. | S | PILOT | website/admin/menu_item.html |
| /gestio/web/noticies/ | Referència | — | — | Copiar-ne `capcalera-pagina` amb el principal a la dreta, la `taula` i el buit en una línia. | — | — | website/admin/news_list.html |
| /gestio/web/noticies/nova/ | Millorable | Demana l'«Adreça» (la part final de l'URL), que és jerga. Dates «dd/mm/yyyy», desplegable «---------» i cap enllaç per cancel·lar. | 5, 9 | Generar l'adreça a partir del títol (editable a «Més») i afegir «Cancel·la». | S | PILOT | website/admin/news_form.html |
| /gestio/web/pagines/ | Millorable | Nom, adreça i «Qui l'edita» van amuntegats en una sola cel·la, i «Qui l'edita» es repeteix 12 vegades. El formulari «Pàgina nova» va al peu i no hi ha botó a la capçalera. | 3, 2 | Columnes separades, «Qui l'edita» a «Més» de cada fila i «Pàgina nova» com a principal a la capçalera. | M | PILOT | website/admin/pages.html |
| /gestio/web/pagines/10/ | Millorable | La llista de 48 blocs mostra el text en brut (emojis, «(la imatge anterior enllaça a <https://www.instagram…»). A 1280 la vista prèvia és minúscula. 3.800 px de llarg i «Publica» només al final. | 1, 5, 6 | Resum del bloc amb tipus i títol net, vista prèvia més gran i barra fixa amb «Publica». | L | PILOT | website/admin/page_editor.html, css/editor-web.css |
| /gestio/web/pagines/10/editors/ | Millorable | Mostra els codis «WP1a o WP1b» a l'usuari (CF-CODIS). El menú no marca «Pàgines». No enllaça a la matriu de permisos. | 5, 9 | Noms de permís en català, enllaç a la matriu i entrada del menú marcada. | S | PILOT | website/admin/page_editors.html |
| /gestio/web/pagines/10/versions/ | Millorable | La comparació llista els 48 blocs, tots «Igual» (10.000 px a 390). La data i hora diu «dd/mm/yyyy --:--». | 1, 6 | Mostrar només els blocs canviats, o «Cap canvi». | M | PILOT | website/admin/page_versions.html |
| /gestio/web/tutorials/ | Referència | — | — | Igual que Notícies; la columna «Acció» sense contingut sobra quan la taula és buida. | — | — | website/admin/tutorial_list.html |
| /gestio/web/tutorials/nou/ | Millorable | «Pantalla (p. ex. payments:charge)» és un nom intern de ruta (CF-CODIS). També hi ha jerga («MP4») i desplegables «---------». | 5 | Desplegable amb els noms de les pantalles en català. | S | PILOT | website/admin/tutorial_form.html |

## 6. Errors de funcionament trobats

Cap d'aquests errors depèn del disseny. A l'arreglar-los, primer s'escriu la prova que reprodueix l'error (CLAUDE.md, «Error → primer la prova»). **[Diners]** marca els que toquen diners o pagaments: van en una PR `risc:alt` i, si cal encendre res, darrere d'un interruptor apagat, sense encendre res a producció sense resposta.

| # | Error | Causa | PR |
|---|---|---|---|
| F1 | Canvi de tipus en bucle (510 i 511). El 511, amb el suplement vençut, es veu igual que el 510 | `type_change_problem` mira `has_unpaid_fees` abans de mirar si hi ha un canvi aprovat amb suplement (`apps/members/member_requests.py:114`) | P0-1 |
| F2 | L'inici i les quotes diuen «Al dia» o «Pagada fins al…» al costat d'un pendent, amb dos «Paga ara» (509, 510, 511) | La insígnia només mira la quota anual (`templates/core/home.html:29`, `templates/members/_vigencia.html`) | P0-2 |
| F3 | **[Diners]** Un pagament amb targeta queda «en curs» per sempre | `_timed_out` només val per al Bizum (`apps/payments/checkout.py:106-111`), i no hi ha cap escombrada per a les targetes | P0-5 |
| F4 | Un soci amb sessió que obre l'administració veu «La sessió ha caducat». A més, la galeta auxiliar s'esborra, i la caducitat de debò ja no s'avisarà | `expired = session_expired(request) or had_session(request)` (`apps/accounts/middleware.py:78`) | P0-3 |
| F5 | **[Diners]** L'administrador només pot posar «Fallit» a un pagament per revisar, i el botó diu «Tanca» | «Pagat» necessita M14 (`permission_catalog.py:197-205`, `payments/reviews.py:120`) | P0-6 |
| F6 | El soci pot passar a simpatitzant amb la baixa pendent (512) | `downgrade_problem` no mira si hi ha una baixa pendent (`member_requests.py:223`) | P1-6 |
| F7 | **[Diners]** Un menor exempt (505) pot demanar ple dret amb un suplement de 55 € | Ningú no mira l'edat ni l'exempció | P-993 |
| F8 | «Ara pagues per domiciliació» amb un mandat que no és actiu (509) | `fee_method.html:17` mostra `preference.mandate`, però el servei torna «sense mètode» (`payments/preferences.py:59`) | P1-6 |
| F9 | `/socis/llicencia/` diu «Encara no tens cap llicència» quan l'inici mostra la llicència de prova | Les llicències es llegeixen de dues fonts. A l'administració també hi ha `/gestio/llicencies/per-confirmar/` i `/pendents/`, amb comptadors contraris | P1-6 |
| F10 | «Pagada fins al 14/12/2027» i la quota 2027 «Retornada» sense cap «Paga ara» (504) | `has_pending_fee` no compta les retornades (`apps/members/templatetags/member_nav.py:33`) | P1-6 |
| F11 | «Esborra el compte» diu «Tens pagaments pendents» i l'inici, no | Dues regles diferents de «pendent» (P-71) | P0-2 |
| F12 | A un soci que ha entrat se li ofereix «Inscriu-te sense ser soci». Una activitat tancada arriba al pas 2 de la inscripció | `public_detail.html:15`, `member_enrol.html` | P0-4 |
| F13 | 8 pàgines de compte o de convidat ensenyen «Anar a l'entrada» a un soci que ja ha entrat | Les vistes no redirigeixen qui ja ha entrat | P1-7 |
| F14 | 11 ajustos sense etiqueta ni permís d'edició (10 de la web i `activities.environment_photos_enabled`) | Falta `settings.edit.<clau>` al catàleg (`business_settings.py:63-67`) | P-992 |
| F15 | **[Diners]** Terminis: el total és de 96 €, la quota de 90 € i el recàrrec de 0,00 € | Tres ajustos que no lliguen | P-991 |
| F16 | «Inscripcions per setmana» mostra dades mensuals | `apps/dashboard/panels.py:251-257` | P2 |
| F17 | L'avís del butlletí surt amb el consentiment donat (505) | `show_member_notice` mira la subscripció i la llavor només crea el consentiment (`apps/website/newsletter.py:261`) | P2 (llavor) |
| F18 | Llavor barrejada: el 509 té una quota 2027 que venç avui i un mandat a la remesa; el 510 i el 512 tenen mandats revocats o caducats | `apps/treasury/demo_data.py:242-251`, `apps/payments/demo_data.py:118,195` | P2 (cada estat, un soci de prova propi) |

## 7. Pla prioritzat

**Regles de les PR.**
- Una PR per correcció, amb menys de 800 línies, de les quals un màxim de 400 de codi d'aplicació.
- Cada PR porta prova e2e, captures abans i després a 1280 i 390, ruff, gitleaks, una fila a `docs/estat/DX.md` i una entrada al diari.
- Hi ha fins a tres carrils alhora, sense cap fitxer compartit:
  - **D**, DISSENY: CSS, tokens, sistema de disseny, plantilles base i navegació;
  - **A**, socis i compte: `apps/members`, `apps/accounts`, `templates/core/home.html`;
  - **B**, pagaments i activitats: `apps/payments`, `apps/activities`.

Mentre DISSENY treballa, aquesta sessió no toca els seus fitxers. Per a les PR del carril D, el canvi exacte és a l'apartat 7.1.

### P0: bloquegen una tasca o confonen un soci o el tresorer

| PR | Què | Carril i qui | Fitxers | Mida | Risc |
|---|---|---|---|---|---|
| P0-1 | **Canvi de tipus sense bucle (F1).** Amb un canvi aprovat i el suplement pendent, la pantalla diu «El canvi a ple dret és aprovat: paga el suplement de N € abans del DD/MM», amb un sol «Paga ara»; si ha vençut, ho diu i n'explica la conseqüència. La regla dels impagats es manté per a la resta de quotes | A · aquesta sessió | `apps/members/member_requests.py`, `templates/members/personal_change_type.html`, prova | S | mitjà |
| P0-2 | **Inici del soci: un sol estat i un sol «Paga ara» (F2, F11).** El bloc «Què has de fer ara» es calcula amb tots els pendents i les sol·licituds (el canvi, la baixa i el suplement amb el venciment). «Al dia» només surt si no hi ha res pendent. Amb domiciliació no surt «Paga ara». La franja no repeteix el botó. Es fa servir la mateixa regla de «pendent» que a «Esborra el compte» (sense resoldre la P-71: la que ja hi ha) | A · aquesta sessió | `templates/core/home.html`, la vista de l'inici, prova | M | baix |
| P0-3 | **Falsa «sessió caducada» (F4).** `expired = session_expired(request) or (had_session(request) and not request.user.is_authenticated)`, amb una prova que reprodueix el cas. Si un soci obre l'administració, veu l'entrada d'administració sense l'avís de caducitat | A · aquesta sessió | `apps/accounts/middleware.py`, prova | S | alt (autenticació; es fusiona sol per la 100) |
| P0-4 | **Requisits abans d'inscriure's (F12, punt 5f).** La fitxa diu al soci quins requisits li falten (llicència vigent el dia de l'activitat, nivell, especialitat) abans del botó. En mode «avisa», el botó hi és amb l'avís; en mode «bloqueja», el botó no hi és i el servidor ho continua rebutjant. Al soci no se li ofereix «sense ser soci», i una activitat tancada no deixa entrar a la inscripció | B · aquesta sessió | `apps/activities/public.py` (o el servei de requisits), `templates/activities/public_detail.html`, `member_enrol.html`, prova | M | mitjà |
| P0-5 | **Pagament amb targeta que no es confirma (F3).** Opció prudent de la P-982, darrere d'un interruptor apagat: passats N minuts (un ajust nou, 30), la pantalla diu «Encara no hem rebut la confirmació del banc. No tornis a pagar: ho revisem i t'avisem», i l'intent passa a «a revisar» (avís al tresorer). No hi ha reintent fins a la resposta | B · PILOT (pagaments) | `apps/payments/checkout.py`, plantilla de l'estat, migració de l'ajust, prova | M | alt (diners; no s'encén sense resposta) |
| P0-6a | **Safata «Per revisar» (F5, punt 1).** A l'inici de l'administració, un comptador per a cada cosa per revisar, visible només per a qui en té el permís: pagaments a revisar, notificacions sense intent, transferències per confirmar i retornats. Tot porta a una sola pàgina | B · PILOT | `apps/payments/reviews.py` (vista), plantilla de l'inici de l'administració, prova | M | mitjà |
| P0-6b | **Revisar un pagament.** Un títol, l'import i l'ordre notificats al costat dels esperats, i «Marca com a pagat» (M14) o «Marca com a fallit», amb motiu. A qui no té M14: «Això ho fa el tresorer». Les notificacions sense intent porten «Lliga-la a un càrrec» o «Descarta-la», amb motiu | B · PILOT | `templates/payments/payments.html`, `payments/reviews.py`, prova | M | alt (diners) |
| P0-7 | **Botons d'opció (CF3a).** Vegeu 7.1-a | D · DISSENY | `static/css/tokens.css` | S | baix |
| P0-8 | **Color dels avisos (CF1c).** Vegeu 7.1-b i P-981 | D · DISSENY | `static/css/tokens.css`, `docs/design-system.md` §2 | S | baix |

### P1: tota una família es veu o es llegeix malament

| PR | Què | Carril i qui | Fitxers | Mida |
|---|---|---|---|---|
| P1-1 | Paleta clara: les targetes més clares que el fons, sense relleu, i registrar la paleta (P-980) | D · DISSENY | `tokens.css:30-33`, `:494-504`; `design-system.md` §2.1 | M |
| P1-2a | Ajustos sense codis: clau dins de «Detalls tècnics», opcions en català com a dada, i etiquetes i entrades al catàleg per als 11 ajustos sense nom (P-992) | A · PILOT | `apps/core/views/business_settings.py`, `permission_catalog.py`, `settings_section.html`, `setting_detail.html` | M |
| P1-2b | Codis fora del dashboard, dels pagaments, de les remeses, del registre (accions llegibles, Sí/No), de l'alta presencial i dels permisos | B · PILOT | `apps/dashboard/indicators.py`, `payments.html:42`, plantilles del registre, de les remeses i dels permisos | M |
| P1-3 | Navegació del soci: el ventall amb 4 o 5 entrades, en el mateix ordre que a l'escriptori; «Més» agrupat (El meu compte, Configuració, Tràmits, Documents, Ajuda); una sola llista per als tres menús; vel opac; el panell amb desplaçament propi; «Activitats» marcada també a les pàgines públiques. Fora la columna d'ajuda del perfil (P-985, P-986) | D · DISSENY (+ PILOT, perfil) | `templates/members/_ramillete.html`, `_personal_nav.html`, CSS de Ramillete; `personal_profile.html:151-156` en una PR a part | M |
| P1-4 | Carnet: enllaços (7.1-c), «Desa com a PDF» dins d'una secció amb títol, i un sol «Mostra el QR» | D · DISSENY | `comptes.css:37-38`, `members/personal_card.html:80-91` | S |
| P1-5 | Activitats: el filtre «Tipus» (el mateix camp que la xip), cap tipus repetit, «Queden N de M places», el `caption` del programa, xip neutra | B · PILOT (+ D, xip) | `activities/public_list.html`, `public_detail.html`, `_convite_cap.html` | M |
| P1-6 | Estats del soci (F6, F8, F9, F10): titulacions (etiqueta i acció), factures (on és el rebut; text configurable, P-989), llicència, quotes retornades amb «Paga ara», mètode amb mandat inactiu, baixa i canvi amb el seu estat | A · PILOT | `members/personal_fees.html`, `personal_leave.html`, `my_certifications.html`, `licences/mine.html`, `payments/fee_method.html`, `member_requests.py:223` | M (2 PR) |
| P1-7 | Pàgines de compte o de convidat obertes per un soci amb sessió: redirecció (F13) | A · PILOT | vistes d'`apps/accounts` i les de convidat | S (risc alt) |
| P1-8 | Taula apilada a 390 px (7.1-d) | D · DISSENY | `comptes.css:56` | S |
| P1-9 | La zona de la capçalera diu el nom del club a la web pública; 404 «No existeix o no hi tens accés», amb enllaços (P-990) | D · DISSENY | `templates/base.html:51`, `templates/404.html` | S |
| P1-10 | Menú d'administració: l'entrada marcada és la de la pantalla; «Llocs» i «Textos legals» hi són; una sola llista d'ajustos | D · DISSENY | `apps/accounts/navigation.py`, `core/settings_index.html` | S |
| P1-11 | Contingut públic inicial: l'avís legal i les galetes (descriuen un altre lloc web: risc RGPD; no es publiquen fins que la junta doni el text), formació, galeria (desbordament i text alternatiu com a títol) | A · PILOT (+ junta) | `apps/website/initial_pages.json` | L (2 o 3 PR) |
| P1-12 | Carnet nou o físic, després de la resposta a la P-984 | A · PILOT | mòdul 01 (decisió numerada, D1) | L |
| P1-13 | Variant de botó de perill per a la baixa i per esborrar el compte | D · DISSENY | `tokens.css`, `design-system.md` | S |

### P2: neteja i coherència

- **Relleu i previsualitzacions.**
  - Treure el relleu del que queda (CF1b).
  - Moure «blocs-web» i «selector-persones» de les previsualitzacions al Probador.
  - «Projectes», amb estat i sense imatges que només es veuen en passar-hi el ratolí.
- **Formularis.**
  - «---------», «Choose File» i les dates natives en català (CF3d).
  - Les fitxes d'ajust en `cos-compte` (CF3e).
  - Els formularis públics en una sola amplada.
  - La llegenda del consentiment sense «Textos legals (versió N)».
- **Sistema de disseny.** Consolidar `docs/design-system.md` per famílies (CF6): una capçalera, uns filtres i una taula per família.
- **Dashboard.**
  - Pestanyes visibles a 390 px.
  - «Què vol dir?» plegable.
  - Una sola adreça per a `/gestio/dashboard/general/`.
  - F16.
- **Administració.**
  - Registre d'activitat llegible.
  - La matriu de permisos a tota l'amplada.
  - Un sol lloc per a les llicències per confirmar (F9).
  - El cost d'ús del material, editable.
  - Els comptadors de la conciliació, que filtrin.
  - Les solapes antigues.
- **Web pública.**
  - Capçalera amb «Cursos i sortides», «Fes-te soci» i «Entra».
  - Les activitats properes a la portada.
  - El preu de la quota abans del compte.
  - Les places lliures, què inclou i la cancel·lació (P-988).
  - Un bateig que es pugui reservar.
  - «Avisa'm» quan una activitat és tancada.
- **Mandat.** L'identificador de creditor des d'«Ajustos», i no mostrar la configuració del club al soci.
- **Llavor.** Un soci de prova propi per a cada estat (F17, F18). Tornar a capturar el 502 amb les polítiques acceptades i els 403 de l'instructor sense DEBUG.

### 7.1 Canvis exactes per al DISSENY

a) **Botons d'opció** (`static/css/tokens.css:780`). Els `radio` i els `checkbox` deixen de ser pous:
```css
.camp input:not([type="radio"], [type="checkbox"]), .camp select, .camp textarea { /* les mateixes regles que ara */ }
```
Un `RadioSelect` dins de `.camp` es pinta com els de `/socis/pagaments/metode/`, la referència: etiqueta al costat i 20 px.

b) **Avisos** (`tokens.css:78` i `:761`, P-981 A). `--c-avis-fons` deixa de ser `var(--llauto)`: passa a ser un fons neutre (`--c-superficie-2`). L'avís conserva la barra esquerra `--c-avis` i el text `--c-text`. Les insígnies `.estat-avis` i les xips de tipus fan servir la vora i el text, no el fons daurat. El daurat queda només per al botó principal i per a l'entrada activa del menú.

c) **Enllaços** (`static/css/comptes.css:37`, i el mateix a `:106`):
```css
.enllacos { display: grid; gap: var(--e-1); justify-items: start; }
```

d) **Taula apilada** (`comptes.css:56`). El valor no es parteix en columnes:
```css
.taula td { display: block; text-align: end; }
.taula td::before { float: inline-start; }
```
Cal tornar a fer les captures de `/activitats/` i de la fitxa d'una activitat a 320 i a 390 px.

## 8. Dubtes

Són al tauler (`docs/decisions/tauler-preguntes.yml`), amb les opcions A a D, i a `docs/decisions/pendents.md`. Sense resposta, es construeix l'opció per defecte. Els irreversibles van darrere d'un interruptor apagat.

| ID | Dubte | Tipus | Opció per defecte | Respon |
|---|---|---|---|---|
| P-980 | Paleta del tema clar | reversible | A: targetes més clares que el fons, sense relleu; es registra com a decisió | propietari |
| P-981 | Color dels avisos i de les insígnies | reversible | A: fons neutre amb barra o vora ambre; el daurat només per a l'acció principal | propietari |
| P-982 | Què passa quan un pagament amb targeta no es confirma | irreversible (diners) | A: a revisar, sense reintent; interruptor apagat | junta (tresorer) |
| P-983 | Com arriba al validador un pagament per revisar | reversible | A: safata amb comptadors a l'inici de l'administració, més el correu que ja hi ha | tresorer |
| P-984 | Carnet nou o físic, amb cost i número nou | irreversible (diners i número de carnet) | A: el flux del document de la fase 1.5, amb un interruptor apagat, i el preu i el termini com a ajustos | junta |
| P-985 | Secció «Ajuda» al menú del soci | reversible | A: entrada «Ajuda» a «Més» amb `/ajuda/` i els tutorials; fora la columna del perfil | propietari |
| P-986 | Ordre del ventall i grups de «Més» | reversible | A: 4 o 5 entrades al ventall; «Més» agrupat, amb «Configuració» | propietari |
| P-987 | On s'avisa dels requisits d'una activitat | reversible | A: a la fitxa, abans del botó, amb el que falta a aquell soci | propietari |
| P-988 | Places lliures, què inclou i política de cancel·lació | configurable | A: «Queden N de M places» i text de cancel·lació per tipus d'activitat, editable | junta |
| P-989 | Les quotes generen factura? | irreversible (fiscal) | A: la pàgina diu on és el rebut i quins pagaments tenen factura; cap canvi de facturació | junta i gestoria |
| P-990 | Text de la denegació (404) | reversible | A: 404 «No existeix o no hi tens accés» (no revela res) | propietari |
| P-991 | Quin valor mana en el pagament a terminis | irreversible (diners) | A: el total es calcula (quota + recàrrec) i deixa de ser un ajust a part; cap terminis fins a la resposta | junta (tresorer) |
| P-992 | Permisos d'edició dels ajustos sense entrada al catàleg | irreversible (permisos) | A: etiqueta i entrada al catàleg, assignada només a qui ja té «Sí» a tot l'apartat | propietari |
| P-993 | Un menor exempt de quota pot demanar ple dret? | irreversible (diners) | A: no; la pantalla diu per què i qui ho pot fer | junta |

## 9. Com s'ha fet

- **Entorn.** Una base local buida, `migrate` i `seed_demo_data`, només amb dades inventades. Per veure la web, a la base local s'han encès els quatre ajustos de la web pública i s'han publicat les 12 pàgines inicials. Per això surt «Auditoria (base local)» a les versions; a una base nova, les pàgines són esborranys.
- **Captures.** Un rastrejador de Playwright per perfil fa un recorregut en amplada per enllaços de la mateixa web, més totes les adreces sense paràmetres (360 rutes, 196 sense paràmetres). Agrupa les adreces per forma (`{id}`) i, per a cadascuna, desa la captura de pàgina sencera a 1280 i 390, el títol, els botons principals, els codis visibles, el desbordament a 390, els controls petits i els errors de consola o 4xx.
- **Revisió.** Set lots: socis i seguretat; diners i activitats; ajustos i dashboard; web i previsualitzacions; soci principal; soci per estats; web pública i errors. Cada captura s'ha mirat a totes dues mides, i les causes s'han comprovat al codi.
- **No comprovat.**
  - El tema fosc de l'administració.
  - Els formularis amb errors de validació.
  - La pantalla real de pagament de convidat (no hi havia testimoni).
  - L'estat del soci 502, perquè la porta de polítiques el tapa.
  - La pantalla 403 que veuria l'instructor sense DEBUG.
- **Fila de la taula.** Una fila pot agrupar diverses adreces iguals: per exemple, les 26 fitxes de text d'ajuda del dashboard o les 6 adreces de convidat.
