# Dades de demostració: administració i inici de cada perfil

Part de la guia [Dades de demostració](dades-demo-any.md), que n'és l'índex i en diu les regles. Les taules les llegeix la càrrega (`apps/core/demo_year_admin.py`) o la comprovació (`apps/core/tests/year_checks.py`): un número d'apartat és a un sol fitxer.

## 19. Administració i inici de cada perfil
El que fa que, en entrar amb cada compte de la taula 2.1, es vegi la feina de dues temporades i no una pantalla buida. Les dades de cada mòdul són als altres fitxers de la guia; aquí només hi ha el que és de l'administració.

Els interruptors són a la taula de cada mòdul: aquí no se n'encén cap.

### 19.1 Dreceres de l'Inici
Les que cada persona s'ha posat, en aquest ordre. Totes porten a pantalles que el seu rol pot obrir. Un panell del dashboard que no sigui el general no es pot fer drecera ni fixar.

| Compte | Nom | Pantalla | Icona |
|---|---|---|---|
| `admin-demo` | Sol·licituds RGPD | `/gestio/rgpd/` | shield-check |
| `admin-demo` | Registre d'activitat | `/gestio/registre/` | list |
| `admin-demo` | Comptes de l'equip | `/gestio/comptes/` | users |
| `admin-demo` | Ajustos | `/gestio/ajustos/` | settings |
| `secretaria-demo` | Altes per aprovar | `/gestio/socis/altes/` | id-card |
| `secretaria-demo` | Canvis i baixes | `/gestio/socis/sollicituds/` | list |
| `secretaria-demo` | Llicències per confirmar | `/gestio/llicencies/per-confirmar/` | calendar-days |
| `secretaria-demo` | Homologacions | `/gestio/homologacions/` | graduation-cap |
| `secretaria-demo` | No socis | `/gestio/no-socis/` | users |
| `tresorer-demo` | Quotes i impagats | `/gestio/quotes/` | coins |
| `tresorer-demo` | Conciliar el banc | `/gestio/tresoreria/conciliacio/` | credit-card |
| `tresorer-demo` | Despesa nova | `/gestio/despeses/nova/` | receipt |
| `tresorer-demo` | Qui ens deu diners | `/gestio/tresoreria/pendents/` | list |
| `tresorer-demo` | Ajuts que tanquen aviat | `/gestio/ajuts/calendari/?tram=avis` | calendar-days |
| `president-demo` | Dashboard | `/gestio/dashboard/` | layout-dashboard |
| `president-demo` | Despeses | `/gestio/despeses/` | receipt |
| `president-demo` | Altes per aprovar | `/gestio/socis/altes/` | id-card |
| `junta-demo` | Dashboard | `/gestio/dashboard/` | layout-dashboard |
| `junta-demo` | Impacte ambiental | `/gestio/medi-ambient/` | globe |
| `junta-demo` | Ajuts | `/gestio/ajuts/` | folder |
| `cursos-demo` | Cursos oberts | `/gestio/activitats/cursos/?estat=open` | graduation-cap |
| `cursos-demo` | Sortides amb places | `/gestio/activitats/?estat=open&places=lliures` | calendar-days |
| `cursos-demo` | Quadrant d'instructors | `/gestio/activitats/quadrant/` | users |
| `cursos-demo` | Baixes per respondre | `/gestio/activitats/baixes/` | list |
| `material-demo` | Inventari | `/gestio/material/inventari/` | sliders-horizontal |
| `material-demo` | Revisions | `/gestio/material/revisions/` | shield-check |
| `material-demo` | Material per activitat | `/gestio/material/assignacions/` | calendar-days |
| `instructor-demo` | Passar llista | `/gestio/activitats/llista/` | list |
| `instructor-demo` | La meva disponibilitat | `/gestio/activitats/disponibilitat/` | calendar-days |
| `instructor2-demo` | Passar llista | `/gestio/activitats/llista/` | list |
| `instructor2-demo` | El meu calendari | `/gestio/activitats/calendari/` | calendar-days |
| `instructor3-demo` | Passar llista | `/gestio/activitats/llista/` | list |
| `instructor3-demo` | La meva disponibilitat | `/gestio/activitats/disponibilitat/` | calendar-days |
| `historia-demo` | Missatges sobre l'arxiu | `/gestio/web/contacte/` | list |
| `historia-demo` | Les nostres pàgines | `/gestio/web/pagines/` | folder |
| `comunicacio-demo` | Notícies | `/gestio/web/noticies/` | list |
| `comunicacio-demo` | Butlletí | `/gestio/web/butlleti/` | receipt |
| `comunicacio-demo` | Biblioteca de fotos | `/gestio/web/biblioteca/` | folder |

### 19.2 Pestanyes fixades
Surten davant de tot a qualsevol ordinador. Entre claus, la fitxa d'algú: `{member:131}` és la del soci 131 i `{join:301}`, la sol·licitud d'alta amb el document `PROVA0301` (6.3).

| Compte | Pantalla |
|---|---|
| `admin-demo` | `/gestio/permisos/` |
| `admin-demo` | `/gestio/textos-legals/` |
| `secretaria-demo` | `/gestio/socis/` |
| `secretaria-demo` | `/gestio/socis/altes/{join:301}/` |
| `secretaria-demo` | `/gestio/socis/{member:137}/` |
| `tresorer-demo` | `/gestio/pagaments/` |
| `tresorer-demo` | `/gestio/quotes/?quota=candidat` |
| `tresorer-demo` | `/gestio/socis/{member:131}/` |
| `president-demo` | `/gestio/activitats/calendari/` |
| `junta-demo` | `/gestio/marges/informe/` |
| `cursos-demo` | `/gestio/activitats/calendari/` |
| `cursos-demo` | `/gestio/activitats/reforc/` |
| `material-demo` | `/gestio/material/llistes/` |
| `instructor-demo` | `/gestio/activitats/calendari/` |
| `instructor2-demo` | `/gestio/activitats/disponibilitat/` |
| `instructor3-demo` | `/gestio/activitats/calendari/` |
| `historia-demo` | `/gestio/dashboard/` |
| `comunicacio-demo` | `/gestio/web/pagines/` |

### 19.3 Ajustos
«Queda» diu si el canvi es desa o es refusa: qui només veu un apartat no en pot canviar els valors, i l'intent queda al registre. Un `<br>` és un salt de línia. El canvi de la quota encara no ha entrat en vigor: és el que l'app ensenya com a «canvi programat», i n'avisa el tresorer i la junta.

| Data | Ajust | Valor | En vigor des de | Nota | Qui | Queda |
|---|---|---|---|---|---|---|
| 02/09/2024 | core.club_postal_address | Moll de la Vela, 1 · 08930 Sant Adrià de Besòs | — | Per a les signatures de correu. | `secretaria-demo` | Desat |
| 16/09/2024 | dashboard.low_occupancy_pct | 30 | — | Comencem amb un llindar baix. | `cursos-demo` | Desat |
| 13/01/2025 | dashboard.low_occupancy_pct | 50 | — | Amb el 30 % ens n'adonàvem massa tard. | `cursos-demo` | Desat |
| 04/01/2026 | dashboard.default_period | last_12_months | — | Al gener, «Aquest any» surt gairebé buit. | `admin-demo` | Desat |
| 11/03/2026 | dashboard.default_period | month | — | — | `cursos-demo` | Refusat |
| 15/09/2026 | core.search_synonyms | cobrar = Pagaments<br>domiciliació = Mètodes i mandats<br>morós = Quotes i impagats<br>factura = Despeses | — | Hi afegim «factura», que és com ho busca tothom. | `admin-demo` | Desat |
| D−3 | members.annual_fee_cents.full | 95,00 € | D+150 | Acord de la junta: la quota de ple dret puja 5 € la temporada vinent. | `tresorer-demo` | Desat |

Textos d'ajuda del dashboard, que surten a sota de la definició:

| Data | Indicador | Text | Qui |
|---|---|---|---|
| 17/09/2024 | occupancy | Per sota del 50 %, Cursos decideix si l'activitat es fa o es canvia de dia. | `admin-demo` |
| 17/09/2024 | retention | La junta la mira a l'assemblea: per sota del 90 %, cal parlar amb qui marxa. | `admin-demo` |
| 20/01/2025 | expenses_without_invoice | Demaneu la factura al proveïdor el mateix dia: al tancament del mes costa més. | `admin-demo` |
| 20/01/2025 | equipment_to_review | Material envia les peces al taller el novembre i el setembre. | `admin-demo` |

### 19.4 Textos dels correus, ajudes i «Com va»
Un text buit torna al de sempre.

| Data | Text | Contingut | Qui |
|---|---|---|---|
| 05/09/2024 | texts-members.ajuda-perfil-nom | Per canviar el nom o el document, passa per la seu un dimarts o un dijous, de 18 a 21 h, amb el document nou. | `secretaria-demo` |
| 05/09/2024 | texts-members.recorregut-alta-revisada | La secretaria revisa les altes cada dimarts i cada dijous, i t'avisa per correu. | `secretaria-demo` |
| 08/10/2024 | texts-activities.recorregut-curs-homologacio | Enviem les titulacions a la federació quan s'acaba el curs. Normalment triguen unes quatre setmanes. | `admin-demo` |
| 12/11/2024 | texts-members.recordatori-quota | La teva quota del C.R.I.S. venç aviat<br><br>Hola,<br><br>La teva quota de soci, de {import}, venç el {data}. La pots pagar des de «Les meves quotes».<br><br>Si la tens domiciliada o ja l'has pagada, no cal que facis res.<br><br>Ens veiem a l'aigua! | `secretaria-demo` |
| 03/02/2025 | texts-members.alta-rebutjada | La teva sol·licitud d'alta al C.R.I.S.<br><br>Hola,<br><br>Hem revisat la sol·licitud d'alta i ara no l'hem pogut aprovar. Respon aquest correu i en parlem. | `secretaria-demo` |
| 10/03/2025 | texts-members.alta-rebutjada | — | `secretaria-demo` |

### 19.5 Textos legals
Cada fila publica una versió nova: el text vigent i, al final, el paràgraf que s'hi afegeix. Qui ja hi tenia donat el consentiment rep un avís i no ha de tornar a acceptar res.

| Data | Text | Paràgraf nou | Nota |
|---|---|---|---|
| 08/09/2025 | newsletter | Enviem com a molt un butlletí cada mes. | Hi diem cada quan s'envia. |
| 12/01/2026 | images | Si surts en una foto i vols que la traguem, escriu a cris@cris1954.cat i ho farem de seguida. | Hi diem com es demana que es tregui una foto. |

### 19.6 Permisos
Un permís que es prova dues setmanes i es torna enrere. La tornada és «Torna a la configuració inicial» amb el filtre d'aquell rol: la resta de la matriu no es toca, i queda exactament com era abans de la prova. Els permisos de la web que ja hi havia són a l'apartat 14.

| Data | Rol | Permís | Abast | Nota |
|---|---|---|---|---|
| 02/03/2026 | Responsable de material | activities.environment.manage | read | Prova de dues setmanes: Material mira els resultats dels censos per saber quantes càmeres calen. |
| 16/03/2026 | Responsable de material | — | Configuració inicial | S'acaba la prova: n'hi ha prou amb les necessitats de material de cada sortida. |

### 19.7 Avisos de la campana
Els que cap servei no crea i no són a la taula 14.4. Els de més de 30 dies queden llegits.

| Data | Per a | Avís | Pantalla |
|---|---|---|---|
| 14/10/2026 | admin-demo | Revisa qui té cada rol abans de l'assemblea | `/gestio/comptes/` |
| D−2 | admin-demo | Hi ha 2 sol·licituds RGPD per resoldre | `/gestio/rgpd/` |
| 05/10/2026 | secretaria-demo | Repassa les sol·licituds abans de la reunió de la junta | `/gestio/socis/altes/` |
| 05/10/2026 | material-demo | Prepara el material del curs de tardor | `/gestio/material/assignacions/` |
| 06/10/2026 | instructor-demo | Digues quins dies pots fer classe aquest trimestre | `/gestio/activitats/disponibilitat/` |
| 12/10/2026 | historia-demo | Revisa la pàgina «Setanta anys d'història» | `/gestio/web/pagines/` |
| 02/11/2026 | president-demo | Ja hi ha les xifres de l'octubre al dashboard | `/gestio/dashboard/` |
| D−1 | president-demo | Hi ha 5 altes per aprovar | `/gestio/socis/altes/` |
| 02/11/2026 | junta-demo | Ja hi ha les xifres de l'octubre al dashboard | `/gestio/dashboard/` |
| 06/10/2026 | instructor2-demo | Digues quins dies pots fer classe aquest trimestre | `/gestio/activitats/disponibilitat/` |
| D−1 | instructor2-demo | Portes el curs de bussejador 1 estrella de l'hivern | `/gestio/activitats/calendari/` |
| 06/10/2026 | instructor3-demo | Digues quins dies pots fer classe aquest trimestre | `/gestio/activitats/disponibilitat/` |
| D−1 | instructor3-demo | Portes el busseig nocturn del febrer | `/gestio/activitats/calendari/` |

### 19.8 Què troba cada compte en entrar
La feina pendent de cada perfil, que surt dels altres apartats, i quantes n'hi ha d'haver com a mínim. «cua» és una xifra de «Per fer ara», la targeta de l'Inici que tenen tots els perfils menys la junta; la resta de feina es troba a la pantalla que s'hi diu, a les dreceres i als avisos.

| Compte | Feina | Com es compta | Almenys | On |
|---|---|---|---|---|
| `secretaria-demo` | Altes per aprovar | cua joins | 5 | `/gestio/socis/altes/` |
| `secretaria-demo` | Un canvi de tipus i una baixa | cua changes | 2 | `/gestio/socis/sollicituds/` |
| `secretaria-demo` | Homologacions en marxa | cua homologations | 1 | `/gestio/homologacions/` |
| `secretaria-demo` | Baixes d'activitat per respondre | cua activity_leaves | 1 | `/gestio/activitats/baixes/` |
| `secretaria-demo` | Llicències per confirmar | cua licences | 1 | `/gestio/llicencies/per-confirmar/` |
| `secretaria-demo` | Missatges de la web | cua contact | 1 | `/gestio/web/contacte/` |
| `tresorer-demo` | Pagaments a revisar | cua review | 1 | `/gestio/pagaments/` |
| `tresorer-demo` | Una notificació sense intent | cua events | 1 | `/gestio/pagaments/` |
| `tresorer-demo` | Socis impagats | cua unpaid | 5 | `/gestio/socis/?estat=unpaid` |
| `tresorer-demo` | Línies del banc sense conciliar | cua unreconciled | 1 | `/gestio/tresoreria/conciliacio/` |
| `tresorer-demo` | Despeses sense factura | cua no_invoice | 1 | `/gestio/despeses/sense-factura/` |
| `tresorer-demo` | Remeses per enviar | cua to_send | 1 | `/gestio/pagaments/remeses/` |
| `tresorer-demo` | Devolucions d'activitats per decidir | activities.RefundProposal status=proposed | 1 | `/gestio/pagaments/devolucions/` |
| `tresorer-demo` | Factures per pagar | expenses.Expense status=to_pay | 2 | `/gestio/despeses/` |
| `admin-demo` | Sol·licituds RGPD | cua gdpr | 2 | `/gestio/rgpd/` |
| `admin-demo` | Pagaments a revisar | cua review | 1 | `/gestio/pagaments/` |
| `president-demo` | Altes per aprovar | cua joins | 5 | `/gestio/socis/altes/` |
| `president-demo` | Un canvi de tipus i una baixa | cua changes | 2 | `/gestio/socis/sollicituds/` |
| `junta-demo` | Porta l'ajut J2, en preparació | grants.GrantApplication status=preparing responsible__accounts__login=junta-demo | 1 | `/gestio/ajuts/` |
| `cursos-demo` | Activitats en esborrany | activities.Activity status=draft | 5 | `/gestio/activitats/?estat=draft` |
| `cursos-demo` | Gent en llista d'espera | activities.Enrolment status=waitlisted | 2 | `/gestio/activitats/` |
| `cursos-demo` | Baixes per respondre | activities.LeaveRequest status=pending | 1 | `/gestio/activitats/baixes/` |
| `cursos-demo` | Activitats fetes amb coses a mitges | activities.Activity status=done | 4 | `/gestio/activitats/?estat=done` |
| `cursos-demo` | Inscripcions per revisar | cua review_activity | 1 | `/gestio/activitats/?mostra=per-revisar` |
| `cursos-demo` | Una plaça lliure i gent en espera | cua waiting_activity | 1 | `/gestio/activitats/?mostra=en-espera` |
| `cursos-demo` | Una inscripció a un curs per revisar | cua review_course | 1 | `/gestio/activitats/cursos/?mostra=per-revisar` |
| `cursos-demo` | Un curs amb places lliures i gent en espera | cua waiting_course | 1 | `/gestio/activitats/cursos/?mostra=en-espera` |
| `material-demo` | Peces al taller | equipment.EquipmentItem status=in_review | 1 | `/gestio/material/revisions/` |
| `material-demo` | Material lliurat i sense tornar | equipment.EquipmentAssignment status=delivered | 2 | `/gestio/material/assignacions/` |
| `material-demo` | Una peça amb la revisió vençuda | cua overdue | 1 | `/gestio/material/revisions/?estat=vencudes` |
| `instructor-demo` | Sessions del curs C12 | activities.Session activity__status=in_progress instructors__accounts__login=instructor-demo | 5 | `/gestio/activitats/llista/` |
| `instructor-demo` | Una llista per passar | cua no_roll | 1 | `/gestio/activitats/llista/?estat=meves-sense-llista` |
| `instructor2-demo` | Sessions de cursos oberts | activities.Session activity__status=open instructors__accounts__login=instructor2-demo | 1 | `/gestio/activitats/llista/` |
| `instructor3-demo` | La sessió d'un curs amb les inscripcions tancades | activities.Session activity__status=registration_closed instructors__accounts__login=instructor3-demo | 1 | `/gestio/activitats/llista/` |
| `instructor3-demo` | Una pràctica per avaluar | cua to_assess | 1 | `/gestio/activitats/llista/?estat=per-avaluar` |
| `historia-demo` | Un missatge sobre l'arxiu del club | website.ContactMessage status=new reason__name='Història i arxiu' | 1 | `/gestio/web/contacte/` |
| `historia-demo` | Les pàgines que porta | website.PageEditor account__login=historia-demo | 1 | `/gestio/web/pagines/` |
| `historia-demo` | Una pàgina seva per publicar | cua page_drafts | 1 | `/gestio/web/pagines/?estat=esborrany` |
| `comunicacio-demo` | Missatges de la web | cua contact | 3 | `/gestio/web/contacte/` |
| `comunicacio-demo` | Un butlletí en esborrany | website.Newsletter status=draft | 1 | `/gestio/web/butlleti/` |
| `comunicacio-demo` | Una notícia en esborrany | website.NewsItem status=draft | 1 | `/gestio/web/noticies/` |

### 19.9 Conferències i Departament d'Història
Són les activitats de codi X de l'apartat 10 i les xerrades futures. Les que són d'Història, amb els seus assistents:

| Codi | Què és | Assistents, almenys |
|---|---|---|
| X07 | Xerrada sobre els primers bussos de Barcelona | 10 |
| X12 | Xerrada sobre la història dels vestits de bus | 10 |
| X01 | Xerrada sobre els derelictes de la Costa Brava | 10 |
| X02 | La volta al món de Magallanes i Elcano | 10 |

### 19.10 Interruptors encesos
Els únics que el conjunt «any» encén, sempre dins d'aquest conjunt i amb el servei d'ajustos. Qualsevol altre continua com en una instal·lació nova: cobrar el material, les còpies del DNI, exportar les notes RGPD, tot el que destrueix o anonimitza sol, la importació de Cluber i els cobraments reals queden apagats.

| Interruptor | Què encén |
|---|---|
| website.public_home_enabled | La portada de la web |
| website.public_images_enabled | Les fotos de la web |
| website.newsletter_enabled | El butlletí |
| website.contact_enabled | El formulari de contacte |
| website.pdf_uploads_enabled | Pujar PDF a la web |
| website.client_exception_enabled | El butlletí per a qui ha pagat i no és soci |
| website.join_emails_enabled | Els correus de benvinguda i de seguiment |
| members.cards.physical_and_number_enabled | El carnet físic |
| members.instalments.enabled | La quota en tres terminis |
| payments.card_unconfirmed_review_enabled | Revisar una targeta que el banc no confirma |
| payments.manual_payment_correction_enabled | Corregir un pagament apuntat a mà |
| payments.unmatched_notification_actions_enabled | Lligar o descartar una notificació sense intent |
| activities.card_photos_enabled | Les fotos dels carnets de titulació |
| activities.environment_photos_enabled | Les fotos de les sortides de medi ambient |
| activities.filing_fees_enabled | Cobrar les tramitacions a la federació |
| licences.non_members_enabled | La llicència per a qui no és soci |
| licences.day_enabled | La llicència d'un dia |

### 19.11 Departaments, centres de cost i comptes que canvien
Els de partida són a l'apartat 3.1. El que es desactiva no s'esborra: surt a la pantalla com a desactivat i ja no es pot triar. Els comptes de caixa són de l'últim dia, perquè fins aleshores el club només en té un.

| Data | Què | Nom | Nom nou | Qui |
|---|---|---|---|---|
| 07/10/2024 | Centre nou | Comunicació/Butlletí en paper | — | `admin-demo` |
| 04/11/2024 | Departament nou | Foto submarina | — | `admin-demo` |
| 04/11/2024 | Centre nou | Foto submarina/Concursos | — | `admin-demo` |
| 03/02/2025 | Centre amb un altre nom | Comunicació/Butlletí en paper | Cartells i butlletí en paper | `admin-demo` |
| 08/09/2025 | Centre desactivat | Comunicació/Butlletí en paper | — | `admin-demo` |
| 08/09/2025 | Departament amb un altre nom | Foto submarina | Fotografia submarina | `admin-demo` |
| 02/02/2026 | Centre desactivat | Foto submarina/Concursos | — | `admin-demo` |
| 02/02/2026 | Departament desactivat | Foto submarina | — | `admin-demo` |
| D | Caixa nova | Caixa de la fira | — | `tresorer-demo` |
| D | Caixa nova | Caixa de la fira (repetida) | — | `tresorer-demo` |
| D | Caixa desactivada | Caixa de la fira (repetida) | — | `tresorer-demo` |

### 19.12 El dashboard
Cada panell té xifres en dos períodes que es poden comparar: l'any 2025 sencer i els darrers 12 mesos. I els cinc tràmits de «Quant triga cada tràmit» tenen prou casos tots dos períodes per dir-ne els dies. No hi surten «Assistents a conferències», que encara no existeix, ni «Material en ús» en un any passat, perquè és una xifra d'avui. «Llicències per renovar» pot ser zero si es carrega al gener: les llicències són d'any natural i les del 2026 ja han caducat. «Despeses sense factura» és zero el 2025, perquè és un any tancat.
