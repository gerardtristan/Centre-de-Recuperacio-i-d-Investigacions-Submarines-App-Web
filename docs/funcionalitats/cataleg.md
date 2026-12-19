# Catàleg de funcionalitats: què es pot fer avui a la plataforma

| | |
|---|---|
| **Base** | `master` a `34e94f4b` (19/12/2026, després de la PR #876) |
| **Fonts** | El codi: menús (`apps/accounts/navigation.py`, `apps/members/navigation.py`), rutes (`config/urls.py` i les de cada mòdul), configuració inicial de la matriu de permisos (`apps/core/permission_catalog.py`), interruptors (ajustos creats a les migracions i variables de `config/settings/`) i adaptador de pagaments (`apps/payments/providers/`) |
| **Qui el manté** | Sessió CATÀLEG. Només documentació: no canvia cap regla del [pla](../planning.md) ni cap permís |
| **Altres fitxers** | [Historial](historial.md) · [Mancances](mancances.md) · [Encàrrecs](encarrecs.md) |

## Resum d'una pàgina

**Què fa l'app avui.** La plataforma ja fa tot el que avui fa Cluber i força més, però només en proves:

- **Socis:** fer-se soci per la web o a la seu, aprovar altes, número de soci, fitxa i historial, canvi de tipus, baixa, quotes anuals, impagats, carnet digital amb QR que es pot verificar, i l'àrea del soci (inici amb «Què has de fer ara», quotes, rebuts, carnet, perfil, seguretat i RGPD).
- **Diners:** càrrecs i pagaments, rebuts numerats, moviments que no es poden esborrar, comptes, departaments i centres de cost, conciliació amb l'extracte del banc, remeses de domiciliacions, retornats, mandats, despeses, marge de cada activitat, tancament de períodes i, des del 19/12, convocatòries i sol·licituds d'ajut.
- **Activitats:** catàleg de cursos, llocs i centres de busseig, cursos i sortides amb inscripcions (socis i no socis), requisits, passar llista, avaluacions i certificats, homologacions per a la federació, medi ambient i informes.
- **Llicències federatives:** llistat, tramitació (fitxer per a la FECDAS), confirmació i preus.
- **Web pública:** pàgines amb un editor de blocs, notícies, ajuda, tutorials, menú i peu, activitats destacades i formulari de contacte. **Dashboard** amb indicadors per a la junta i els responsables.
- **Seguretat:** dos comptes per a qui administra (personal i d'administrador, aquest amb doble factor), rols i permisos editables, registre de tot el que es fa i sol·licituds RGPD.

**Què li falta per fer-la servir de debò** (detall a [Mancances](mancances.md)):

1. **Un servidor de producció.** Avui l'app només corre en local i al servidor de proves del portàtil (decisió 099). Cal el servidor, les còpies de seguretat, el seguiment d'errors i el domini de correu autenticat ([checklist](../checklist-produccio.md)).
2. **El banc i el proveïdor de pagaments reals** (P-44, P-45). Els pagaments amb targeta i Bizum són d'un **proveïdor de proves**; les remeses i els extractes, d'un **banc de proves**. Cap cobrament és real.
3. **L'autorització de la junta** per als dos passos a producció: primer només recollir mandats (nivell 1) i després cobrar (nivell 2, quan es pot deixar Cluber; decisions 014 i 025).
4. **La importació final de Cluber** és feta però no té la pantalla per llançar-la (T-M05a-20) i només s'ha provat amb dades inventades.
5. **Algunes funcions tenen el servei fet però cap pantalla:** devolucions, llista d'espera, inventari i préstecs de material, cancel·lar una llicència, categories i proveïdors de despeses, altres ingressos, repartir una despesa i informes per departament.
6. **Moltes funcions són apagades** amb un interruptor fins que algú respongui una pregunta del [tauler](../decisions/tauler-preguntes.yml) o el propietari ho autoritzi (taula de sota).

## Com es llegeix

- **funciona**: es pot fer avui a la demostració i a l'entorn de proves, amb dades inventades. Res no és encara a producció.
- **apagat (interruptor X, espera P-N)**: la funció és feta però no es pot fer servir fins que s'encén. Els interruptors «Ajustos › …» els encén des de l'app qui té el permís; els de «variable» només es poden canviar al servidor.
- **fictici (proveïdor o banc de proves)**: funciona de cap a cap, però amb el proveïdor de pagaments o el banc de proves: no es mou cap diner real.
- Els menús són els de la **configuració inicial** de la matriu de permisos. L'administrador la pot canviar a «Accés i RGPD › Rols i permisos», i llavors un perfil pot veure més o menys entrades. Amagar una entrada no és cap control: cada pantalla torna a comprovar el permís.
- L'adreça de l'administració és `/gestio/` per defecte (es pot canviar a la instal·lació, `ADMIN_URL_PATH`). `<id>` vol dir el número de la fitxa.

## Interruptors

Tots comencen **apagats**. Les respostes ja donades que només esperen el sí per encendre-ho a producció són a [`fase2-pendents-externs.md`](../estat/fase2-pendents-externs.md).

| Interruptor | Què encén | Espera |
|---|---|---|
| Variable `MANDATE_SIGNING_ENABLED` | Que el soci signi el mandat de domiciliació | La junta (text del mandat) i el banc (P-24, P-123); nivell 1 de producció. Encès a la demo |
| Variable `SAVED_CARD_AUTO_CHARGE_ENABLED` | Cobrar sola la quota amb la targeta guardada | El proveïdor real (P-44, P-45) |
| Variable `PAYMENTS_LIVE_CHARGES_ALLOWED` | Qualsevol cobrament real | Nivell 2 i la junta (025) |
| Variable `CLUBER_FINAL_IMPORT_ALLOWED` | La importació final de Cluber (escriu els socis) | Producció, còpies i el sí del propietari (115); a més, falta la pantalla (T-M05a-20) |
| Variable `PERSONAL_EMAIL_LOGIN_ENABLED` | Entrar al compte personal amb un enllaç pel correu | P-707 |
| Variable `GDPR_ADMIN_NOTES_EXPORT_ENABLED` | Lliurar les notes de l'administració en una sol·licitud RGPD | P-416 |
| Ajustos › `accounts.google_login_enabled` | «Continua amb Google» | El client de Google del propietari |
| Ajustos › `accounts.passkeys_enabled` | Claus d'accés (empremta, cara) | El sí del propietari (108) |
| Ajustos › `members.instalments.enabled` | Pagar la quota en tres terminis (96 €) | Tresorer i junta (P-998, provisional) |
| Ajustos › `members.cards.physical_and_number_enabled` | Carnet físic i número de carnet | Decisió 119 (P-984, provisional) |
| Ajustos › `members.left_profile_anonymise_enabled` | Anonimitzar sol el perfil d'un exsoci passats 6 anys | RGPD (P-941, P-1002); no s'encén a producció sense el sí |
| Ajustos › `members.exempt_full_rights_blocked` | Que un soci exempt de quota no passi a ple dret | P-993 |
| Ajustos › `payments.card_unconfirmed_review_enabled` | Enviar a revisar un pagament amb targeta que el banc no confirma | P-982 (provisional) |
| Ajustos › `payments.unmatched_notification_actions_enabled` | Lligar o descartar una notificació del proveïdor sense intent | P-935, P-1001, P-1006 (tresorer) |
| Ajustos › `licences.non_members_enabled` | Pàgina pública de llicències i demanar-ne una sense ser soci | El sí de la secretaria i el propietari |
| Ajustos › `licences.day_enabled` | Llicència d'un dia | La T-M06-21, per fer (la 058 la volia encesa) |
| Ajustos › `activities.card_photos_enabled` | Foto de la titulació per a la federació | VC-56 |
| Ajustos › `activities.filing_fees_enabled` | Cobrar les tramitacions a la federació | P-427 (tresorer) |
| Ajustos › `activities.environment_photos_enabled` | Fotos de les sortides de medi ambient | P-41 (resposta definitiva; falta el sí per encendre-ho) |
| Ajustos › `equipment.rental_charges_enabled` | Cobrar el lloguer de material | P-531 (tresorer) |
| Ajustos › `billing.enabled_charge_kinds` (buit) | Emetre factures | P-02, P-47 (IVA i Verifactu) |
| Ajustos › `website.public_home_enabled` | La portada pública a `/` | P-772 (definitiva; falta el sí). Encès a la demo (R18-14) |
| Ajustos › `website.contact_enabled` | El formulari de contacte públic | El sí del propietari (115) |
| Ajustos › `website.newsletter_enabled` | El butlletí (alta, baixa, enviaments) | P-42 |
| Ajustos › `website.public_images_enabled` | Fotos a les pàgines públiques | P-663, P-1130 |
| Ajustos › `website.youtube_enabled` | Vídeos de YouTube a la web | P-574 |
| Ajustos › `website.video_upload_enabled` | Pujar vídeos propis | P-687, P-774 |
| Ajustos › `website.pdf_uploads_enabled` | Pujar PDF a la web | P-691 |
| Ajustos › `website.review_flow_enabled` | Que una altra persona revisi una pàgina abans de publicar-la | Decisió del club |
| Ajustos › `website.client_exception_enabled` | Correus de benvinguda a clients de 12 mesos (excepció de client) | P-710, P-846 |
| Ajustos › `website.join_emails_enabled` | Correus de benvinguda i seguiment a qui es fa soci | P-770 |

## Zona pública, de socis i de convidats

### Web pública (qualsevol persona, sense compte)

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 07 | Veure la portada | `/` | apagat (`website.public_home_enabled`, P-772); sense, `/` porta a l'entrada |
| 07 | Llegir les pàgines, les notícies, l'ajuda i els tutorials | `/<pàgina>/`, `/noticies/`, `/ajuda/` | funciona |
| 02 | Veure els cursos i les sortides obertes i apuntar-s'hi com a convidat | `/activitats/` → fitxa → `/activitats/<id>/inscripcio/` | funciona (pagament fictici) |
| 06 | Demanar una llicència federativa sense ser soci | `/llicencies/`, `/llicencies/demana/` | apagat (`licences.non_members_enabled`) |
| 01 | Fer-se soci | `/fer-se-soci/` | funciona |
| 07 | Escriure al club | `/contacte/` | apagat (`website.contact_enabled`) |
| 07 | Apuntar-se al butlletí | `/butlleti/` | apagat (`website.newsletter_enabled`, P-42) |
| 01 | Comprovar si un carnet és vàlid (QR) | `/carnet/verificar/<codi>/` | funciona |
| 00 | Política de privacitat, crear un compte, entrar | `/politica-de-privacitat/`, `/compte/nou/`, `/entrar/` | funciona |

### Convidat (sense compte)

No té menú. Arriba amb un enllaç segur del correu i només fa una cosa: pagar un càrrec concret.

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 00 | Obrir el seu pagament des de l'enllaç | `/convidat/<codi>/` → «El teu pagament» (`/pagaments/convidat/`) | funciona |
| 05b | Pagar amb targeta o Bizum | «Paga ara» → targeta o Bizum | fictici (proveïdor de proves) |
| 05b | Pagar per transferència amb referència | «Paga ara» → transferència | funciona (l'IBAN del club és una variable del servidor) |
| 05b | Veure i desar el rebut | «Veure el rebut» (`/pagaments/convidat/rebut/`) | funciona |
| 00 | Demanar un enllaç nou si ha caducat | `/convidat/enllac-nou/` | funciona |
| 02, 06 | Apuntar-se a una activitat o demanar una llicència | Web pública (vegeu més amunt) | com a la web pública |

### Soci (compte personal)

Menú: **Inici, Activitats, El meu carnet, Les meves quotes** i **Més** (El meu compte, Configuració, Tràmits, Documents i Ajuda).

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 01 | Veure què ha de fer ara, la quota, el carnet i els pagaments recents | Inici (`/`) | funciona |
| 05b | Pagar la quota amb targeta o Bizum | Inici → «Paga ara», o Les meves quotes → quota (`/socis/quotes/<id>/`) | fictici (proveïdor de proves) |
| 05b | Pagar la quota per transferència | Les meves quotes → quota → transferència | funciona |
| 05b | Veure i desar el rebut d'un pagament | Les meves quotes → quota → rebut | funciona |
| 01 | Pagar la quota en terminis | Les meves quotes → quota → terminis | apagat (`members.instalments.enabled`, P-998) |
| 01 | Mostrar el carnet amb el QR, també sense connexió | El meu carnet (`/socis/carnet/`) | funciona |
| 01 | Demanar un carnet nou (número nou) | El meu carnet → «Demana un carnet nou» | funciona |
| 01 | Demanar el carnet físic | El meu carnet → carnet físic | apagat (`members.cards.physical_and_number_enabled`) |
| 02 | Veure les seves activitats i les properes sessions | Activitats (`/socis/activitats/`) | funciona |
| 02 | Apuntar-se a un curs o una sortida | Activitats → catàleg → fitxa → «Apunta'm» (`/socis/activitats/<id>/inscripcio/`) | funciona (pagament fictici) |
| 02 | Calendari, certificat i progrés d'un curs | Activitats → inscripció | funciona |
| 02 | Cancel·lar una inscripció o demanar-ne la baixa | Activitats → inscripció → cancel·la | funciona (R18-10; qui rep la baixa, P-1136) |
| 02 | Veure les seves titulacions i declarar-ne una | Més → Documents → Les meves titulacions (`/socis/titulacions/`) | funciona (R18-09; P-1117) |
| 01 | Canviar les dades, el correu, la data de naixement i els consentiments | Més → El meu compte → Perfil (`/socis/perfil/`) | funciona |
| 06 | Veure la llicència i declarar-ne la caducitat | Més → Perfil → llicència (`/socis/llicencia/`) | funciona |
| 00 | Descarregar les seves dades o esborrar el compte (RGPD) | Més → Perfil → «Les teves dades» | funciona |
| 00 | Contrasenya, doble factor i tema clar o fosc | Més → Seguretat i aparença (`/compte/seguretat/`) | funciona |
| 00 | Claus d'accés i entrar amb Google | Més → Seguretat i aparença | apagat (`accounts.passkeys_enabled`, `accounts.google_login_enabled`) |
| 05a | Triar com paga la quota i guardar una targeta | Més → Configuració → Com pago la quota (`/socis/pagaments/metode/`) | fictici (proveïdor de proves); el cobrament automàtic, apagat (`SAVED_CARD_AUTO_CHARGE_ENABLED`) |
| 05a | Signar o revocar el mandat de domiciliació | Més → Configuració → Mandat (`/socis/pagaments/mandat/`) | apagat a producció (`MANDATE_SIGNING_ENABLED`); encès a la demo |
| 07 | Subscriure's al butlletí | Més → Configuració → Butlletí | apagat (`website.newsletter_enabled`, P-42) |
| 01 | Canviar de tipus de soci | Més → Tràmits → Canvi de tipus (`/socis/canvi-tipus/`) | funciona |
| 01 | Donar-se de baixa | Més → Tràmits → Baixa (`/socis/baixa/`) | funciona |
| 09 | Veure les seves factures | Més → Documents → Les meves factures (`/socis/factures/`) | apagat (`billing.enabled_charge_kinds`, P-02): la pàgina hi és, però no s'emet cap factura |
| 07 | Ajuda, tutorials i instal·lar l'app a l'iPhone | Més → Ajuda (`/ajuda/`) | funciona |

### No soci amb compte

Una persona amb compte personal però sense fitxa de soci (per exemple, qui va fer un curs). Té **Inici i Activitats**, i a «Més»: Perfil, Seguretat, Butlletí (si és encès), Les meves titulacions, Les meves factures i Ajuda. No té carnet, quotes, mandat ni tràmits.

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 01 | Veure per què l'inici és buit i fer-se soci | Inici → «Encara no ets soci» → «Fes-te soci» | funciona |
| 02 | Apuntar-se a una activitat i pagar-la | Activitats → «Paga-la» | fictici (targeta i Bizum); transferència, funciona |
| 02 | Certificat i titulacions | Activitats → inscripció; Més → Les meves titulacions | funciona |
| 00 | Perfil, seguretat i RGPD | Més → Perfil / Seguretat | funciona |
| 05b | Veure tots els seus pagaments en una pantalla | — | no existeix (P-1123) |

## Administració (compte d'administrador, amb doble factor)

Tots entren per `/gestio/entrar/` amb usuari, contrasenya i el codi del doble factor. L'**Inici** (`/gestio/`) mostra la safata «Per revisar» (si el compte té permís de pagaments) i les entrades del menú en targetes; l'aparença (clar o fosc) també hi és.

### Secretaria

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 08 | Indicadors de socis, economia i activitats | Dashboard (`/gestio/dashboard/`) | funciona |
| 01 | Llistat de socis i fitxa: editar dades, data d'alta, llicència, baixa, revisar la data de naixement, revocar el carnet, convidar a crear el compte, restablir el doble factor, exportar | Persones → Llistat de socis (`/gestio/socis/`, fitxa `/gestio/socis/<id>/`) | funciona |
| 01 | Quotes des de la fitxa: anul·lar, eximir, terminis | Fitxa del soci → quota | funciona; terminis apagats (P-998) |
| 01 | Aprovar o rebutjar una alta, amb les dades i els textos acceptats | Persones → Altes pendents (`/gestio/socis/altes/`) | funciona (sense adjunts, P-1115) |
| 01 | Donar d'alta un soci a la seu | Persones → Alta presencial (`/gestio/socis/altes/nova/`) | funciona |
| 01 | Resoldre canvis de tipus i baixes | Persones → Sol·licituds de canvi i baixa (`/gestio/socis/sollicituds/`) | funciona |
| 06 | Confirmar en bloc les llicències declarades a la fitxa | Persones → Llicències per confirmar (fitxa) (`/gestio/llicencies/pendents/`) | funciona |
| 06 | Llicències: llistat, tramitar, marcar vigent, exportar per a la FECDAS | Persones → Llicències (`/gestio/llicencies/`) | funciona (fitxer provisional, P-444) |
| 01 | Lliurar els carnets físics demanats | Persones → Carnets físics (`/gestio/socis/carnets-fisics/`) | apagat (`members.cards.physical_and_number_enabled`) |
| 02 | Tramitar homologacions a la federació (fitxa, presentada, feta, rebutjada, CSV) | Activitats → Homologacions (`/gestio/homologacions/`) | funciona; fotos i taxes apagades (VC-56, P-427) |
| 02 | Importar titulacions de Cluber i desfer-ho | Activitats → Importació de titulacions (`/gestio/titulacions/importacio-cluber/`) | funciona amb dades inventades; la real, només a producció (115) |
| 01 | Quotes i impagats: marcar i desmarcar impagat, pagament revisat | Cobraments → Quotes i impagats (`/gestio/quotes/`) | funciona |
| 05a | Mètodes de pagament i mandats dels socis; revocar un mandat | Cobraments → Mètodes i mandats (`/gestio/pagaments/mandats/`) | funciona amb dades de proves |
| 05a | Campanya per recollir mandats nous | Cobraments → Campanya de mandats (`/gestio/pagaments/campanya/`) | funciona a la demo; la real és el nivell 1 |
| 07 | Respondre i tancar els missatges del formulari de contacte | Web pública → Missatges de contacte (`/gestio/web/contacte/`) | funciona (el formulari públic, apagat) |
| 00 | Canviar els valors dels apartats que pot editar | Configuració → Ajustos (`/gestio/ajustos/`) | funciona |
| 01 | Editar els tipus de soci (preu, edat, ple dret) | Configuració → Tipus de soci (`/gestio/socis/tipus/`) | funciona |

### Tresorer

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 08 | Indicadors | Dashboard | funciona |
| 01 | Llistat de socis i fitxa (com la secretaria, sense alta presencial ni carnets) | Persones → Llistat de socis | funciona |
| 04 | Registrar un pagament a mà (efectiu, presencial) a cada càrrec pendent | Cobraments → Pagaments o Quotes i impagats → «Registra un pagament a mà», o des de la fitxa del soci (`/gestio/tresoreria/carrecs/<id>/pagament-a-ma/`) | funciona (R18-02); corregir-ne un d'equivocat, no (P-333) |
| 01 | Llistat de persones sense fitxa de soci (no socis) | Persones → Persones sense fitxa de soci (`/gestio/socis/sense-fitxa/`) | funciona, només lectura (R18-12; P-1118) |
| 01, 06 | Altes pendents, sol·licituds de canvi i baixa, llicències | Persones → … | funciona |
| 02 | Cursos i sortides (també el marge), llocs, catàleg i informes; no passa llista ni veu el medi ambient | Activitats → … | funciona |
| 03 | Informes de material i cost d'ús | Material → Informes / Cost d'ús | funciona |
| 01 | Quotes i impagats | Cobraments → Quotes i impagats | funciona |
| 05b | Pagaments: llistat, revisar un pagament (esperat i notificat), revisar un càrrec | Cobraments → Pagaments (`/gestio/pagaments/`) | fictici (proveïdor de proves) |
| 05b | Lligar o descartar una notificació del proveïdor sense intent | Cobraments → Pagaments → notificació | apagat (`payments.unmatched_notification_actions_enabled`, P-935) |
| 05b | Remeses: crear-la, fitxer SEPA, avisos previs, marcar enviada, liquidar; retornats i decisió | Cobraments → Remeses (`/gestio/pagaments/remeses/`, `/gestio/pagaments/retornats/`) | fictici (banc de proves; format real, P-233, P-237, P-291) |
| 05a | Mètodes i mandats; campanya de mandats | Cobraments → … | com la secretaria |
| 04 | Comptes i saldos: traspàs, arqueig, liquidacions del proveïdor | Tresoreria → Comptes i saldos (`/gestio/tresoreria/`) | funciona; liquidacions, fictici |
| 04 | Moviments: consultar, exportar, anul·lar amb motiu | Tresoreria → Moviments (`/gestio/tresoreria/moviments/`) | funciona |
| 04 | Conciliar l'extracte amb els moviments | Tresoreria → Conciliació (`/gestio/tresoreria/conciliacio/`) | funciona amb extractes de prova |
| 04 | Importar l'extracte del banc (Norma 43 o CSV), confirmar-lo i desfer-lo | Tresoreria → Extracte bancari (`/gestio/importacions/extracte/`) | funciona amb fitxers de prova (format real, P-89, P-103) |
| 04 | Departaments, centres de cost i comptes | Tresoreria → Departaments, centres de cost i comptes (`/gestio/tresoreria/estructura/`) | funciona |
| 09 | Registrar una despesa amb la factura | Despeses i ajuts → Despesa nova (`/gestio/despeses/nova/`) | funciona |
| 09 | Despeses pendents de factura i els seus documents | Despeses i ajuts → Despeses sense factura | funciona |
| 09 | Marge previst i real d'una activitat i tancament | Activitats → fitxa → marge (`/gestio/marges/<id>/`) | funciona |
| 09 | Tancar i reobrir períodes | Despeses i ajuts → Tancament de períodes (`/gestio/marges/periodes/`) | funciona |
| 09 | Convocatòries d'ajut: alta, edició, còpia, elegibilitat; sol·licituds i les seves accions (tancar, requeriments, pròrroga, ingrés, resolució) | Despeses i ajuts → Convocatòries d'ajut (`/gestio/ajuts/`) | funciona (19/12; qui obre la resolució, P-1040) |
| 09 | Calendari d'ajuts: justificació i responsable | Despeses i ajuts → Calendari d'ajuts (`/gestio/ajuts/calendari/`) | funciona |
| 00 | Dades bloquejades de persones donades de baixa | Accés i RGPD → Dades bloquejades | funciona |
| 00, 01, 06 | Ajustos, tipus de soci, tipus i preus de llicència | Configuració → … | funciona |

### Responsable de cursos i sortides

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 08 | Indicadors | Dashboard | funciona |
| 06 | Llicències (consultar i tramitar) | Persones → Llicències | funciona |
| 02 | Crear un curs o una sortida, editar-la, publicar-la (un curs, només amb instructor), participants, horari, missatge als inscrits, medi ambient, marge | Activitats → Cursos i sortides (`/gestio/activitats/`, `/gestio/activitats/curs/nou/`, `/gestio/activitats/sortida/nova/`) | funciona |
| 02 | Acceptar els requisits que falten a un participant i obrir-ne la fitxa resumida | Cursos i sortides → fitxa → Participants (`/gestio/activitats/<id>/participants/`) | funciona (R18-08, R18-03; P-1137) |
| 02 | Passar llista, avaluar, resultats del curs, certificat, reforços | Activitats → Passar llista (`/gestio/activitats/llista/`) | funciona |
| 02 | Importar titulacions de Cluber | Activitats → Importació de titulacions | funciona amb dades inventades |
| 02 | Llocs (amb ubicació i centre de busseig nou al moment) i preu base de cada centre | Activitats → Llocs (`/gestio/activitats/llocs/`, `/gestio/material/centres/preu-base/`) | funciona (R18-05, R18-06; P-1134) |
| 02 | Catàleg de cursos: nivells, requisits acumulables, projecte ambiental | Activitats → Catàleg de cursos (`/gestio/activitats/cataleg/`) | funciona |
| 02 | Informes de participants, horari imprimible i ocupació | Activitats → Informes d'activitats | funciona |
| 02 | Resultats ambientals i documents de recerca | Activitats → Resultats ambientals / Documents de recerca | funciona; fotos apagades (P-41) |
| 02 | Moure gent de la llista d'espera i oferir una plaça | — | sense pantalla (servei fet) |
| 03 | Informes de material | Material → Informes | funciona |
| 00 | Ajustos de les activitats | Configuració → Ajustos | funciona |

### Instructor

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 02 | Passar llista i avaluar, **només a les seves sessions** | Activitats → Passar llista (`/gestio/activitats/llista/`) | funciona |
| 02 | Informes de les activitats on fa classe | Activitats → Informes d'activitats | funciona |
| 03 | Informes de material | Material → Informes | funciona |

### Responsable de material

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 08 | Indicadors | Dashboard | funciona |
| 02 | Llocs i informes d'activitats | Activitats → Llocs / Informes d'activitats | funciona |
| 03 | Estoc, revisions i costos; cost del material d'una activitat | Material → Informes (`/gestio/material/informes/`) | funciona |
| 03 | Tarifes del cost d'ús | Material → Cost d'ús (`/gestio/material/cost-d-us/`) | funciona |
| 03 | Inventari, assignar, lliurar i retornar material, registrar revisions | — | sense pantalla (serveis fets) |
| 00 | Ajustos del material | Configuració → Ajustos | funciona |

### Responsable de la web (rol «Responsable de comunicació»)

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 07 | Pàgines: editor de blocs (també carrusel i mapa), vista prèvia, versions, programar, publicar, retirar, qui edita | Web pública → Pàgines (`/gestio/web/pagines/`) | funciona; a producció no es veuen fins que s'encén la portada (P-772); revisió per una altra persona, apagada |
| 07 | Activitats destacades de la portada | Web pública → Activitats destacades | funciona |
| 07 | Menú, capçalera i peu | Web pública → Menú, capçalera i peu (`/gestio/web/menu/`) | funciona |
| 07 | Notícies: escriure, publicar i retirar | Web pública → Notícies (`/gestio/web/noticies/`) | funciona; fotos apagades (P-663) |
| 07 | Preguntes freqüents i tutorials | Web pública → Preguntes freqüents / Tutorials | funciona; vídeo propi i YouTube apagats (P-687, P-574) |
| 07 | Butlletí: esborranys, recomptes i enviament | Web pública → Butlletí (`/gestio/web/butlleti/`) | apagat (`website.newsletter_enabled`, P-42); sense, no surt al menú |
| 00 | Ajustos de la web | Configuració → Ajustos | funciona |

### Junta

Perfil de consulta. No té el Dashboard (P-1122).

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 02 | Informes d'activitats i resultats ambientals | Activitats → … | funciona |
| 03 | Informes de material | Material → Informes | funciona |
| 09 | Convocatòries i calendari d'ajuts | Despeses i ajuts → … | funciona |
| 07 | Preguntes freqüents i tutorials | Web pública → … | funciona |
| 06 | Consultar els tipus i preus de llicència | Configuració → Tipus i preus de llicència | funciona |

### President

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 08 | Indicadors | Dashboard | funciona |
| 01, 06 | Altes pendents, sol·licituds de canvi i baixa, llicències | Persones → … | funciona |
| 02 | Activitats completes, com el responsable de cursos (sense la importació de titulacions), i homologacions | Activitats → … | funciona |
| 03 | Informes de material | Material → Informes | funciona |
| 09 | Registrar una despesa | Despeses i ajuts → Despesa nova | funciona |
| 07 | Tota la web, com el responsable de la web | Web pública → … | com el responsable de la web |
| 00, 06 | Ajustos; tipus i preus de llicència | Configuració → … | funciona |

El President no gestiona usuaris, rols ni permisos.

### Administrador

Veu el que veuen tots els altres perfils **menys les remeses i l'extracte bancari** (només del tresorer) **i els carnets físics** (només de la secretaria), i a més:

| Mòdul | Què pot fer | On | Estat |
|---|---|---|---|
| 00 | Enviar i revocar enllaços de convidat | Persones → Enllaços de convidat (`/gestio/enllacos-convidat/`) | funciona (la secretaria no el té, P-1124) |
| 07 | Motius del formulari de contacte | Web pública → Motius de contacte | funciona |
| 00 | Sol·licituds RGPD (accés i esborrat), també presencials | Accés i RGPD → Sol·licituds RGPD (`/gestio/rgpd/`) | funciona; lliurar les notes, apagat (P-416) |
| 00 | Missatges de contacte bloquejats | Accés i RGPD → Missatges de contacte bloquejats | funciona |
| 00 | Comptes d'administrador: rols, restablir credencials, desactivar | Accés i RGPD → Comptes d'administrador (`/gestio/comptes/`) | funciona |
| 00 | Crear un compte d'administrador amb contrasenya temporal | Accés i RGPD → Crea un compte d'administrador (`/gestio/comptes/nou/`) | funciona (R18-11) |
| 00 | Elements que han quedat sense responsable | Accés i RGPD → Elements sense responsable | funciona |
| 00 | Editar la matriu de rols i permisos (amb el doble factor i un resum dels afectats) | Accés i RGPD → Rols i permisos (`/gestio/permisos/`) | funciona |
| 00 | Registre d'activitat | Accés i RGPD → Registre d'activitat (`/gestio/registre/`) | funciona |
| 00 | Publicar versions dels textos legals | Configuració → Textos legals (`/gestio/textos-legals/`) | funciona |
| 01 | Prova de la importació de Cluber (sense escriure res) | Configuració → Importació de Cluber (prova) (`/gestio/importacions/cluber/`) | funciona; la importació final no té pantalla (T-M05a-20) |

Les **pantalles en construcció** (`/gestio/en-construccio/`) només les veu qui té el permís DX1, que cap rol no té d'entrada.

### Departament d'Història i Responsable de botiga

El Departament d'Història només té el Dashboard (el seu mòdul, l'11, no és construït). El Responsable de botiga no té cap permís (mòdul 13, fora d'abast).
