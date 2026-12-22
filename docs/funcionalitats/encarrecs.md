# Encàrrecs per a les sessions de codi

Feina que surt de les [mancances](mancances.md) i que alguna sessió ha de fer. La sessió CATÀLEG només els escriu: qui en pren un l'apunta a l'estat del seu mòdul ([`docs/estat/`](../estat/README.md)) amb el número ENC i, en acabar, se'n marca aquí la PR.

**Per a tots els encàrrecs:**
- Res no s'encén a producció ni toca diners o dades reals: es prova amb dades inventades i amb el proveïdor i el banc de proves (decisió 092). Una funció que encara espera una resposta es construeix darrere d'un interruptor apagat (D2).
- Es fa amb les regles que ja són al [pla](../planning.md): si n'hi falta una, no es decideix a la PR; s'obre la pregunta al [tauler](../decisions/tauler-preguntes.yml).
- Definició de fet de `CLAUDE.md`: proves, `pytest -m e2e` en verd, captures a 1280 i 390 px, només components del [sistema de disseny](../design-system.md), entrada al diari de construcció i, si hi ha una prova e2e nova, la seva línia a `.claude/hooks/e2e_map.py`.
- Una entrada nova del menú d'administració, a `apps/accounts/navigation.py` (el menú és de DISSENY: canvi mínim i avisar-la).

| ENC | Per a | Prioritat | Què | Espera | PR |
|---|---|---|---|---|---|
| [ENC-001](#enc-001) | PILOT | Bloqueja deixar Cluber | Pantalla per llançar la importació final de Cluber | — | fet a la #894 |
| [ENC-002](#enc-002) | PILOT | Bloqueja deixar Cluber | Devolucions i propostes de devolució | — (P-229 i P-251 per encendre-ho) |fet a la #895 |
| [ENC-003](#enc-003) | DISSENY | Important | Component i wireframe de la safata d'avisos | — (P-1200 = A, 19/12/2026) | fet a la #885 |
| [ENC-004](#enc-004) | PILOT | Important | Safata d'avisos i els quatre avisos que l'esperen | — (P-1200 = A; ENC-003 fet a la #885) | (a) #921 · (b) #923 |
| [ENC-005](#enc-005) | PILOT | Important | Llista d'espera, acceptar una plaça oferta i cancel·lar en nom del participant | — (P-1136 per a qui rep les baixes) | fet a la #918 |
| [ENC-006](#enc-006) | PILOT | Important | Pantalles del material (03) | — | fet a la #910 (a), #913 (b), #915 (c) i #916 (d) |
| [ENC-007](#enc-007) | PILOT | Important | Cancel·lar una llicència | — | fet a la #912 |
| [ENC-008](#enc-008) | PILOT | Important | Dades inicials de les llicències (T-M06-21) | — (P-1201 = A: la llicència d'un dia, apagada) | fet a la #911 |
| [ENC-009](#enc-009) | PILOT | Important | Pantalles del 09 que falten (primer, els proveïdors: sense, no es pot desar cap despesa) | — | fet: (a) #889 · (a3) #901 · (a2) #908 · (b) #920 · (c) #925 · (d) #929 · (e) #932 · (f) #934 |
| [ENC-010](#enc-010) | PILOT | Millora | Posar al dia documents desfasats (portes del nivell 2, P-691, comentaris) | — | fet a la #931 |
| [ENC-011](#enc-011) | PILOT | Important | Les llicències del 06 a l'exportació i l'esborrat RGPD | — | fet a la #898 |
| [ENC-012](#enc-012) | PILOT | Important | Pantalla del pas dels registres de llicència del 01 al 06 | — | fet a la #927 |
| [ENC-013](#enc-013) | PILOT | Important | Inscripció presencial d'una persona que ja existeix | — (P-1203 = A, decisió 123) | fet a la #914 |
| [ENC-014](#enc-014) | PILOT | Important | Quatre comptadors per a la cua de feina de l'Inici d'administració (#881) | — | fet a la #887, #890 i #892 |
| [ENC-015](#enc-015) | PILOT | Millora | Comptador de «candidats a impagat» per a la cua de feina del tresorer | — | fet a la #935 |
| [ENC-016](#enc-016) | PILOT | Important | Un soci impagat no compta com a soci per al preu ni per als correus de soci (error) | — | fet a la #904 |
| [ENC-017](#enc-017) | PILOT | Important | Corregir un pagament registrat a mà, anul·lant-lo amb motiu | P-333 (per encendre-ho) | — |
| [ENC-018](#enc-018) | PILOT | Important | Textos de tots els correus editables des de l'app | — | en part: (a) activitats, (b) llicències i material, (d) web |
| [ENC-019](#enc-019) | PILOT | Important | Protocol de menors i dades del representant | — | fet a la #938 |
| [ENC-020](#enc-020) | PILOT | Millora | Guies de cada responsable amb els noms reals dels botons | ENC-009 i ENC-012 (les pantalles; l'ENC-006 és fet) | — |
| [ENC-021](#enc-021) | PILOT | Important | El material (03), els ajuts (09) i la facturació a l'exportació i l'esborrat RGPD | — | fet a la #936 |
| [ENC-022](#enc-022) | PILOT | Important | Tarifes de lloguer dels centres i plantilles de material típic (03) | — | fet a la #928 (a) i #930 (b) |

<a id="enc-001"></a>
## ENC-001 · per a PILOT · bloqueja deixar Cluber

- **Què cal fer:** la T-M05a-20 fins on es pot sense producció: un pas «Confirma la importació» a continuació de la prova de Cluber, que cridi `final.confirm` i ensenyi el resultat (socis creats, files pendents o excloses, carnets emesos) i l'opció de desfer (`final.undo`, amb motiu). La importació continua tancada per `CLUBER_FINAL_IMPORT_ALLOWED` (variable, fals per defecte).
- **On:** 01 i 00; Configuració → Importació de Cluber (prova) (`/gestio/importacions/cluber/`); `apps/members/imports/final.py`, `apps/members/views/admin.py` (`cluber_preview_view`), la plantilla de la prova i `apps/members/admin_urls.py`.
- **Criteris d'acceptació:** (1) amb la variable apagada, la pantalla diu que la importació final és tancada i no escriu res; (2) amb la variable encesa en una prova, importa el fitxer d'exemple inventat i ensenya el resum; (3) desfer demana motiu i queda al registre d'activitat; (4) només l'administrador hi entra, amb el doble factor; (5) cap IBAN ni dada de salut a la pantalla ni als registres.
- **Regla o pregunta:** regles CA-M01-22, CA-M01-23 i CA-M05a-16 ([M05a, tasques](../planning.md#M05a-10-tasques)). La importació real, només a producció, amb còpies i el sí del propietari ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md), punt 6). Les dades que encara esperen el tresorer i la junta (P-62) no aturen la pantalla. PR `risc:alt` (importacions).

<a id="enc-002"></a>
## ENC-002 · per a PILOT · bloqueja deixar Cluber

- **Què cal fer:** (a) a la fitxa d'un pagament pagat, «Torna els diners» (total o parcial, amb motiu), que crida `payments.refunds.refund`; (b) una llista «Devolucions» amb les propostes pendents (`RefundProposal` del 02 i `LicenceRefundProposal` del 06) i les sol·licituds de devolució, amb «Fes la devolució» i «Descarta» (amb motiu, `refunds.discard`).
- **On:** 05b, 02 i 06; Cobraments → Pagaments (`/gestio/pagaments/`) i una entrada nova «Devolucions» al grup Cobraments; `apps/payments/refunds.py`, `apps/payments/payment_admin_views.py`, `templates/payments/payments.html`.
- **Criteris d'acceptació:** (1) només el tresorer (B5) veu els botons i la llista; la resta, «no trobat»; (2) la devolució fa un moviment nou a la tresoreria, no en modifica cap; (3) no es pot tornar més del que s'ha pagat; (4) tornar a enviar el formulari no fa una segona devolució (clau única); (5) prova de cap a cap amb el proveïdor de proves: inscripció pagada → cancel·lada → proposta → devolució feta → rebut anul·lat.
- **Regla o pregunta:** regles de T-M05b-13, T-M02-15 i T-M06-12 i decisió 095 (P-250). Es construeix amb l'opció per defecte que ja té el servei; abans d'encendre-ho a producció cal la resposta de P-229 (correu al pagador i nota al rebut) i P-251 (devolució total d'una quota i el soci). PR `risc:alt` (diners, encara que sigui amb el proveïdor de proves). La devolució tampoc no crida `invoicing.issue_rectification` ([D-47](arees/d-despeses-marge-ajuts.md#d-47)): amb la facturació apagada no cal; si el pla del [09](../planning.md#M09) ho demana en encendre-la, cal connectar-ho.

<a id="enc-003"></a>
## ENC-003 · per a DISSENY · important

- **Què cal fer:** la peça «safata d'avisos» al sistema de disseny (document i CSS) i el wireframe de les dues zones: el soci (inici i menú) i l'administració (inici). Estats: sense avisos, amb avisos sense llegir, llegit, error i sessió caducada.
- **On:** `docs/design-system.md`, `static/css/`, les plantilles d'inici del soci i de l'administració. Hi ha una pantalla en construcció que es pot reaprofitar (`/gestio/en-construccio/`, «avisos»).
- **Criteris d'acceptació:** wireframe a 1280, 390 i 320 px, clar i fosc; un avís no ensenya dades d'una altra persona; el comptador no diu res a qui no té avisos.
- **Regla o pregunta:** P-1200 = A (19/12/2026). **Fet a la #885** (T-DX-336): peça `safata` al sistema de disseny (§6.36), dos wireframes (`/en-construccio/safata-avisos/` i `safata-avisos-admin`) amb els cinc estats, i «Avisos per a tu» a la safata sencera («Avisos i novetats»). Per a l'ENC-004: obrir un avís no el marca com a llegit (és «Marca com a llegit», un POST); el comptador no existeix sense avisos i el menú porta un punt a cada contenidor tancat del camí (§6.36; al mòbil, el «+» de Ramillete amb el nom «hi ha avisos sense llegir»); seguiment: «Marca'ls tots com a llegits» (§6.36); el compte personal i el d'administrador no barregen avisos; una sessió caducada porta a la pantalla de sempre.

<a id="enc-004"></a>
## ENC-004 · per a PILOT · important

- **Què cal fer:** el servei d'avisos dins l'app (un avís per compte, llegit o no) i connectar-hi els quatre que l'esperen: l'avís de renovació de la quota (T-M01-43c), el de la campanya de mandats en fixar la remesa (T-M05a-13e), els avisos d'activitats (T-M02-21) i el de revisions de material (T-M03-14).
- **On:** 00 (servei comú) i 01, 05a, 02 i 03; les plantilles de l'ENC-003.
- **Criteris d'acceptació:** cada avís arriba només al compte que toca; marcar-lo com a llegit no l'esborra; un compte desactivat o anonimitzat no en rep; el correu continua com ara.
- **Regla o pregunta:** P-1200 = A (19/12/2026) i el disseny de l'ENC-003, fet a la #885: el servei segueix el §6.36 del [sistema de disseny](../design-system.md) i les dues pantalles en construcció (`/en-construccio/safata-avisos/` i `safata-avisos-admin`, [F-34](arees/f-dashboard-configuracio.md#f-34)). Ja no espera cap pregunta. Toca `apps/core` (una migració): cal agafar el torn del nucli. PR `risc:alt` (migració).

<a id="enc-005"></a>
## ENC-005 · per a PILOT · important

- **Què cal fer:** (a) a Participants d'una activitat, la llista d'espera amb la posició, «Mou» (canviar la posició, amb motiu) i «Ofereix la plaça» (amb motiu si se salta l'ordre); (b) a «Les meves activitats», «Accepta la plaça» i «No la vull» per a una plaça oferta: avui el correu `oferta-placa` diu que s'accepta allà i no hi ha cap botó, i la plaça caduca sola ([C-28](arees/c-activitats-llicencies-material.md#c-28)); per a un convidat, ho fa qui té AC5; (c) «Cancel·la en nom del participant» (AC5, amb motiu; [C-31](arees/c-activitats-llicencies-material.md#c-31)).
- **On:** 02; Activitats → Cursos i sortides → fitxa → Participants (`/gestio/activitats/<id>/participants/`); `apps/activities/waitlist.py` (`move`, `offer_to`), la vista i la plantilla de participants.
- **Criteris d'acceptació:** (1) només amb AC16 d'edició, i amb l'abast «les seves activitats» només a les seves; (2) cap forat a les posicions; (3) cada moviment al registre amb la posició anterior; (4) amb les inscripcions tancades no es pot oferir cap plaça; (5) e2e a 1280 i 390 px.
- **Regla o pregunta:** RN-M02-09, AC5 i AC16 ([M02](../planning.md#M02)). Qui rep la sol·licitud de baixa d'un soci a una activitat és la [P-1136](../decisions/pendents.md) (oberta): el punt (c) no en depèn.

<a id="enc-006"></a>
## ENC-006 · per a PILOT · important

- **Què cal fer:** en PR petites, una per pantalla: (a) inventari de peces (alta, edició, canvi d'estat i baixa amb motiu, historial); (b) assignar material a un participant i lliurar-lo, retornar-lo o marcar-lo com a no fet servir; (c) registrar una revisió i veure les peces vençudes; (d) llista de lloguer per centre (CSV i impressió). Un grup «Material» al menú ja existeix.
- **On:** 03; Material (`/gestio/material/…`); `apps/equipment/inventory.py`, `assignments.py`, `handover.py`, `reviews.py`, `rentals.py`, `views.py`, `admin_urls.py`.
- **Criteris d'acceptació:** els permisos MT de la matriu (MT3 a MT13) (responsable de material, i l'instructor només el que la matriu li dona); una peça no es pot assignar dues vegades els mateixos dies (la base de dades ja ho impedeix: la pantalla ha de dir-ho clar); cap preu ni llista escrit al codi; la guia del responsable de material (T-M03-21) es completa amb els noms reals dels botons.
- **Regla o pregunta:** regles del [03](../planning.md#M03). El cobrament del lloguer continua apagat (P-531). Cap pregunta nova.

<a id="enc-007"></a>
## ENC-007 · per a PILOT · important

- **Què cal fer:** «Cancel·la la llicència» (amb motiu) al llistat de llicències, per a les sol·licitades, pagades o tramitades. Si ja estava pagada, crea la proposta de devolució, que després es fa des de l'ENC-002.
- **On:** 06; Persones → Llicències (`/gestio/llicencies/`); `apps/licences/services.py` (`cancel`), `apps/licences/views.py`.
- **Criteris d'acceptació:** una llicència vigent no es pot cancel·lar (RN-M06-09); el càrrec pendent queda anul·lat; el motiu, al registre; només amb LC6.
- **Regla o pregunta:** T-M06-12 i RN-M06-09 ([M06](../planning.md#M06)). Cap pregunta.

<a id="enc-008"></a>
## ENC-008 · per a PILOT · important

- **Què cal fer:** la T-M06-21: les dades inicials de la decisió 058 (els sis tipus de llicència, el recàrrec de 2000 cèntims, l'obertura de la temporada l'1/12 i el camp `card_format`), com a dades editables des de l'app.
- **On:** 06; migracions de dades de `apps/licences/` i `models.py`; Configuració → Tipus i preus de llicència.
- **Criteris d'acceptació:** CA-M06-30 i CA-M06-31; cada valor es canvia des de l'app amb data d'entrada en vigor i registre; la migració es pot desfer.
- **Regla o pregunta:** decisió 058 i [M06, tasques](../planning.md#M06-10-tasques). **La llicència d'un dia:** P-1201 = A (decisió 123, 19/12/2026): l'interruptor `licences.day_enabled` queda apagat a les dades inicials i l'encén qui tingui el permís quan el club ho decideixi. PR `risc:alt` (migració).

<a id="enc-009"></a>
## ENC-009 · per a PILOT · important

- **Què cal fer:** en PR petites, començant per (a): (a) categories de despesa i proveïdors (crear, editar, desactivar; VC-33): avui una instal·lació nova no pot desar cap despesa, perquè el formulari demana un proveïdor actiu i no n'hi ha cap ni cap manera de crear-ne ([D-09](arees/d-despeses-marge-ajuts.md#d-09)); (a2) pagar, anul·lar i corregir una despesa ([D-06 a D-08](arees/d-despeses-marge-ajuts.md#d-06)): sense, cap despesa no arriba a la tresoreria; (a3) lligar despeses a un ajut ([D-35](arees/d-despeses-marge-ajuts.md#d-35)): sense, el paquet de justificació surt buit; (b) altres ingressos: patrocini i donatiu, amb el seu moviment; (c) repartir una despesa entre activitats (per participants, a parts iguals o a mà), des de la despesa; (d) informe per departament, subtipus i projecte, amb el CSV; (e) hores de voluntariat; (f) factura manual i rectificativa ([D-46, D-47](arees/d-despeses-marge-ajuts.md#d-46)), apagades amb la facturació.
- **On:** 09; Despeses i ajuts; `apps/expenses/views.py`, `income.py`, `allocation.py`, `volunteering.py`, `apps/margins/reports.py`, `apps/grants/` i `apps/invoicing/`.
- **Criteris d'acceptació:** els permisos MG de la matriu; la suma repartida no passa de l'import (CA-M09-06); el CSV en cèntims i protegit contra fórmules (CA-M09-20); un ajut no porta activitat (CA-M09-09); les hores de voluntariat, sense noms.
- **Regla o pregunta:** regles del [09](../planning.md#M09). Cap pregunta. PR `risc:alt` les de diners (a2, b, c i f). La facturació continua apagada (P-02, P-47).

<a id="enc-010"></a>
## ENC-010 · per a PILOT · millora

- **Què cal fer:** (a) tornar a revisar [`docs/estat/portes-nivell-2.md`](../estat/portes-nivell-2.md) amb el `master` d'avui: F1 (ara hi ha `sitemap.xml` i `robots.txt`), F3 (preguntes freqüents a `/ajuda/`), F7 i H2, i la web pública, que ja existeix; (b) la P-691 (pujar PDF a la web) es cita al codi i a l'ajust `website.pdf_uploads_enabled` però no té fila a [`pendents.md`](../decisions/pendents.md): afegir-la amb el número que ja té; (c) treure els comentaris desfasats de `website.join_emails_enabled` i `website.client_exception_enabled` (P-770 i P-710 ja són respostes; [E, notes](arees/e-web.md#notes)).
- **On:** documentació (`docs/estat/`, `docs/decisions/pendents.md`) i comentaris de `apps/website/`.
- **Criteris d'acceptació:** cada punt diu l'estat d'avui amb l'evidència (fitxer o prova); no se'n dona cap per superat.
- **Regla o pregunta:** cap.

<a id="enc-011"></a>
## ENC-011 · per a PILOT · important

- **Què cal fer:** `licences.export_personal_data(person)` i `licences.anonymise(person)`, registrats a la base de privacitat (`core.privacy.register`, com fan `activities`, `members`, `payments`, `treasury` i `website`). Avui l'app de llicències no s'hi registra: una persona que demana les seves dades no hi veu les llicències del 06, i en esborrar-la les llicències conserven les dades ([A-23, A-25](arees/a-base-socis.md#a-25)).
- **On:** 06 i 00; `apps/licences/apps.py`, un `apps/licences/privacy.py` nou.
- **Criteris d'acceptació:** (1) L-M06-06: la llicència queda anonimitzada i el càrrec i el cobrament es bloquegen, no s'esborren (028, 058 punt 7); (2) l'exportació inclou les llicències i les sol·licituds de la persona, sense dades d'una altra; (3) proves amb dades inventades per a soci, no soci i convidat.
- **Regla o pregunta:** contracte i L-M06-06 de [M06, serveis](../planning.md#M06-8-serveis) i [M06, seguretat i RGPD](../planning.md#M06-12-seguretat). Cap pregunta. PR `risc:alt` (RGPD). Abans d'enllestir-ho, mirar també si el 03 (assignacions de material), el 09 (responsables d'ajuts) i la facturació guarden dades personals que s'hi hagin de registrar.

<a id="enc-012"></a>
## ENC-012 · per a PILOT · important

- **Què cal fer:** la pantalla que falta de la T-M06-14 (LC11): la prova del pas dels registres mínims de llicència del 01 al 06, la confirmació i desfer, amb el servei que ja hi ha (`apps/licences/imports.py`). Avui els requisits d'una activitat només miren les llicències del 06 (`licences.current`), i una llicència registrada a la fitxa del soci (o que vindrà de Cluber) no hi compta fins que es fa aquest pas ([C-76](arees/c-activitats-llicencies-material.md#c-76), [C-24](arees/c-activitats-llicencies-material.md#c-24)).
- **On:** 06; Configuració o Persones → Llicències; `apps/licences/imports.py`, una vista i una plantilla noves.
- **Criteris d'acceptació:** (1) només l'administrador (LC11) amb doble factor; (2) la prova no escriu res i diu quantes són noves, ja passades, sense caducitat o de tipus desconegut; (3) confirmar i desfer amb motiu, al registre d'activitat; (4) e2e amb dades inventades.
- **Regla o pregunta:** P-M06-H i CA-M06-14 ([M06, tasques](../planning.md#M06-10-tasques)). Cap pregunta. PR `risc:alt` (importacions). Amb dades reals, només a producció i amb el sí del propietari.

<a id="enc-013"></a>
## ENC-013 · per a PILOT · important

- **Què cal fer:** a la inscripció presencial ([C-23](arees/c-activitats-llicencies-material.md#c-23)), poder triar una persona que ja existeix (soci o no soci amb fitxa) abans d'omplir el formulari de convidat, amb el preu que li toca; només si no hi és, es crea la persona nova.
- **On:** 02; Activitats → Cursos i sortides → fitxa → Participants; `apps/activities/guests.py`, la vista i la plantilla de la inscripció presencial; el selector de persones del 00 ([A-39](arees/a-base-socis.md#a-39)).
- **Criteris d'acceptació:** (1) inscriure un soci que ja existeix no crea cap persona nova; (2) el selector no ensenya més dades de les que AC5 permet; (3) el preu és el de soci si la persona és sòcia el dia de l'activitat; (4) e2e amb dades inventades.
- **Regla o pregunta:** P-1203 = A (decisió 123, 19/12/2026): primer es busca la persona amb el selector del 00; si hi és, s'inscriu amb el seu preu; si no, formulari de convidat. Ja no espera res.


<a id="enc-014"></a>
## ENC-014 · per a PILOT · important

- **Què cal fer:** quatre comptadors que avui no existeixen per a la cua de feina de l'Inici d'administració (T-DX-334, #881): homologacions pendents, socis impagats, remeses per enviar i línies del banc sense conciliar.
- **On:** un servei de lectura a cada app que té les dades (02, 01, 05b i 04); cap app no escriu als models d'una altra. La cua (`apps/accounts/work_queue.py`), les plantilles i el CSS són de DISSENY.
- **Criteris d'acceptació:** (1) cada servei retorna només el nombre; (2) respecta els permisos de rol i d'objecte: qui no pot veure la llista no veu el comptador; (3) proves de cada comptador i del cas zero; (4) cap plantilla ni CSS; (5) en fusionar-la, s'avisa DISSENY perquè els col·loqui a la cua de feina amb el mateix xip.
- **Regla o pregunta:** encàrrec del propietari del 19/12/2026. Cap pregunta. PR `risc:mitja`.
- **Fet:** els quatre comptadors, a la #887 (PILOT); posats a la cua de feina amb el mateix xip a la #890 (secretaria: homologacions pendents; T-DX-337) i a la #892 (tresorer: socis impagats, línies bancàries sense conciliar i remeses per enviar; T-DX-338), de DISSENY. No cal repetir-lo.

<a id="enc-015"></a>
## ENC-015 · per a PILOT · millora

- **Què cal fer:** un comptador amb el nombre de socis «candidats a impagat» (els que la plataforma proposa i el tresorer ha de marcar o no), per a la cua de feina de l'Inici d'administració del tresorer.
- **On:** 01 (`apps/members/fees.py`, a partir de `unpaid_candidates`); la cua (`apps/accounts/work_queue.py`), les plantilles i el CSS són de DISSENY.
- **Criteris d'acceptació:** (1) el servei retorna només el nombre i és el mateix que la pantalla «Quotes i impagats» marca com a «Candidat a impagat»; (2) respecta els permisos: qui no pot veure «Quotes i impagats» (P10) obté 0; (3) proves del comptador i del cas zero; (4) cap plantilla ni CSS; (5) en fusionar-la, s'avisa DISSENY perquè la posi a la cua del tresorer amb el mateix xip i portant a «Quotes i impagats», on s'actua (marcar i desmarcar l'impagat).
- **Regla o pregunta:** idea de DISSENY (T-DX-338), recollida pel propietari el 20/12/2026. És la xifra d'actuar-hi, a diferència de «socis impagats» (#892), que és una vista de consulta del llistat de socis. Cap pregunta. PR `risc:mitja`.

<a id="enc-016"></a>
## ENC-016 · per a PILOT · important

- **Què cal fer:** que un soci impagat ([A-70](arees/a-base-socis.md#a-70)) no compti com a soci per al preu de soci de les activitats i de les llicències, ni com a soci actiu per fer d'instructor. Els correus de fer-se soci de la web (benvinguda i seguiment) continuen sense anar a un impagat, que ja és soci. És un error ([MAN-31](mancances.md)): primer la prova que el reprodueix, que ha de fallar, i després l'arreglo, una sola vegada al servei comú.
- **On:** 01 (`members.is_member`, `apps/members/services.py`), que fan servir el 02 (`apps/activities/enrolment.py`, `sessions.py` i les vistes de la inscripció i de la pàgina pública), el 06 (`apps/licences/services.py` i `personal_views.py`) i el 07 (`apps/website/join_emails.py`).
- **Criteris d'acceptació:** (1) un impagat que s'inscriu a una activitat o demana una llicència paga el preu de no soci (o no s'hi pot inscriure, si l'activitat és només per a socis); (2) el preu ja copiat a una inscripció o a una llicència no canvia (RN-M02-04 i RN-M06-04); (3) un impagat no rep la benvinguda ni el seguiment de fer-se soci; (4) un impagat continua entrant a la seva àrea, veient el que deu i pagant-ho; (5) cap migració ni valor nou al codi.
- **Regla o pregunta:** P-71 resolta ([085](../decisions/085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md)): l'impagat el marca a mà el tresorer. Canvia el contracte de `members.is_member` de [M01-8](../planning.md#M01-8-serveis) («actiu o impagat»), congelat per la D1: decisió 125 i una sola edició al pla, a la mateixa PR del codi. PR `risc:alt` (diners: preus).

<a id="enc-017"></a>
## ENC-017 · per a PILOT · important

- **Què cal fer:** corregir un pagament registrat a mà per error ([MAN-18](mancances.md)) anul·lant-lo amb motiu, mai editant-lo: el pagament i el seu ingrés no es modifiquen; la correcció deixa els seus propis moviments i el rebut anul·lat.
- **On:** 04 i 05b, i el càrrec del 00; Cobraments → Pagaments, a la fitxa d'un pagament registrat a mà (`/gestio/pagaments/`); el registre manual de la P-12 i la correcció de la [045](../decisions/045-correccio-transferencia-conciliada-per-error.md), que resol el mateix cas per a una transferència conciliada.
- **Criteris d'acceptació:** (1) només qui pot fer el registre manual (M14) veu l'acció, i amb motiu obligatori; (2) cap pagament, ingrés ni rebut no s'edita ni s'esborra: es fan anul·lacions i contramoviments; (3) tot o res; (4) registre d'activitat amb qui, quan, el motiu i el valor anterior; (5) tornar a enviar el formulari no fa una segona correcció; (6) un pagament que no és manual no té l'acció.
- **Regla o pregunta:** «les correccions són anul·lacions amb motiu» (`CLAUDE.md`). Com queda el càrrec (torna a pendent, opció A, recomanada, o anul·lat, opció B) és la [P-333](../decisions/pendents.md), oberta: es construeix amb l'opció recomanada del [tauler](../decisions/tauler-preguntes.yml) darrere d'un interruptor apagat, que no s'encén a producció sense la resposta del tresorer (D2). PR `risc:alt` (diners).

<a id="enc-018"></a>
## ENC-018 · per a PILOT · important

- **Què cal fer:** que els textos de tots els correus es puguin canviar des de l'app, com ja es fa amb els de l'àrea de socis ([F-18](arees/f-dashboard-configuracio.md#f-18)): els de pagaments, activitats, llicències, material, ajuts i web ([MAN-32](mancances.md)). En PR petites, una per mòdul.
- **On:** el servei de textos editables del 00 (T-M00-08) i Configuració → Ajustos → Textos dels correus i de l'ajuda; els correus de cada mòdul (05a i 05b, 02, 06, 03, 09 i 07).
- **Criteris d'acceptació:** (1) cada correu té el seu text per defecte i la llista de variables, amb les obligatòries que no es poden treure; (2) vista prèvia amb dades inventades sense desar; (3) desar-lo buit torna al text per defecte; (4) permís «veure» i «veure i editar» per apartat, que assigna l'administrador, i registre del valor anterior; (5) el correu que surt fa servir el text desat.
- **Regla o pregunta:** regla «Valors i llistes de negoci» de `CLAUDE.md` (textos d'ajuda) i T-M00-08. Cap pregunta.

<a id="enc-019"></a>
## ENC-019 · per a PILOT · important

- **Què cal fer:** comprovar amb proves que la plataforma fa el que el [protocol de protecció de menors](../protocols/proteccio-de-menors.md) li demana (§5, imatges, i §8, dades dels menors) i que les dades del representant arriben on toca ([MAN-20](mancances.md)), i arreglar el que no ho faci: les comunicacions d'un menor van al representant (RN-M01-78, T-M01-41), un menor de 14 anys no té compte personal, la data de naixement només la veuen la secretaria i l'administrador, i la imatge d'un menor només amb el consentiment registrat. La recollida del contacte del representant dels menors donats d'alta abans de la `members/0017` (T-M01-44) és un procediment de la secretaria, sense codi ([085](../decisions/085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md), S-7).
- **On:** 01 (`apps/members/`: alta, fitxa i `members.recipients`) i els mòduls que envien correus o publiquen imatges de persones (02, 06 i 07).
- **Criteris d'acceptació:** (1) una prova per a cada punt del §8 del protocol i per al consentiment d'imatges d'un menor; (2) la resta de rols veu «menor d'edat», no la data; (3) cap dada de salut ni còpia de documents d'identitat; (4) proves amb dades inventades; (5) el que ja es complia es diu amb la prova que ho demostra.
- **Regla o pregunta:** P-33 resolta: protocol aprovat tal com és ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md)); H5 de la [checklist](../checklist-produccio.md). Abans d'admetre menors, la junta ha de fer els passos de l'apartat 10 del protocol, fora de l'app. Si alguna part toca l'RGPD i no la diuen el pla o el protocol, s'hi posa l'opció més conservadora darrere d'un interruptor apagat i es pregunta al [tauler](../decisions/tauler-preguntes.yml) (D2). PR `risc:alt` (RGPD).

<a id="enc-020"></a>
## ENC-020 · per a PILOT · millora

- **Què cal fer:** completar les guies en esborrany de cada responsable (T-M02-27, T-M03-21, T-M06-18, T-M09-24 i T-M09A-14; [guies en esborrany](../estat/fase2-pendents-externs.md#guies-en-esborrany)) amb els noms reals dels botons i de les pantalles ([MAN-19](mancances.md)). Al final, quan les pantalles de l'ENC-006, l'ENC-009 i l'ENC-012 existeixin.
- **On:** les guies dels mòduls 02, 03, 06 i 09 (documentació).
- **Criteris d'acceptació:** (1) cada pas diu el nom del botó i el camí del menú tal com surten a l'app; (2) cap ruta de l'administració ni cap dada real; (3) les guies continuen marcades «esborrany» fins que les revisa el responsable que les fa servir.
- **Regla o pregunta:** cap. La revisió de cada responsable és fora de l'app.

<a id="enc-021"></a>
## ENC-021 · per a PILOT · important

- **Què cal fer:** registrar el material (03), els ajuts (09) i la facturació a la base de privacitat (`core.privacy.register`), com ja fan el 01, el 02, el 05b, la 04, el 06 i el 07 ([MAN-43](mancances.md)). L'exportació ha d'incloure les necessitats i les assignacions de material de la persona, les sol·licituds i els requeriments d'ajut de què és responsable i les factures a nom seu; en esborrar-la, la nota de l'assignació de material passa a un text neutre, qui aprova l'esborrat veu un avís si la persona és responsable d'un ajut obert, i les factures es bloquegen com la resta de registres econòmics, sense esborrar-les. Detall de què guarda cada model al [diari de l'ENC-011](../diari-de-construccio/ENC-011.md).
- **On:** 03, 09 i facturació; un `privacy.py` a `apps/equipment/`, `apps/grants/`, `apps/expenses/` i `apps/invoicing/`, registrats des del `ready` de cada app. La 00 no canvia.
- **Criteris d'acceptació:** (1) l'exportació d'una persona inclou les dades de cada app, sense dades d'una altra persona; (2) en esborrar-la, cap registre econòmic (factura, despesa, càrrec) no s'esborra: les dades personals es bloquegen (decisions 028 i 058, punt 7); (3) el registre d'activitat d'aquests mòduls passa a la referència «A-NNNN»; (4) proves amb dades inventades per a soci, no soci i responsable d'un ajut.
- **Regla o pregunta:** «Esborrar les dades d'una persona» de `CLAUDE.md` i decisions 028 i 058, punt 7. Si alguna part no la diu el pla (per exemple, què passa amb un ajut obert del qual la persona és responsable), s'hi posa l'opció més conservadora darrere d'un interruptor apagat i es pregunta al [tauler](../decisions/tauler-preguntes.yml) (D2). PR `risc:alt` (RGPD), una per app si cal.

<a id="enc-022"></a>
## ENC-022 · per a PILOT · important

- **Què cal fer:** les dues pantalles del 03 que falten perquè el material dels participants (ENC-006) funcioni de cap a cap ([MAN-44](mancances.md)): (a) a cada centre de busseig, editar-lo, desactivar-lo i les tarifes de lloguer per tipus de material (cost, preu de soci i de no soci, des de, retirar-la amb nota; [C-07](arees/c-activitats-llicencies-material.md#c-07)); (b) les plantilles de material típic per fitxa del catàleg o tipus de sortida (tipus i quantitat; [C-80](arees/c-activitats-llicencies-material.md#c-80)), perquè el bloc «Material» de la inscripció ([C-81](arees/c-activitats-llicencies-material.md#c-81)) surti.
- **On:** 03; Material (`/gestio/material/…`); `apps/equipment/centres.py` (centres i tarifes amb versions), `apps/equipment/typical.py` (`set_template_line`), `views.py`, `admin_urls.py`; l'entrada del menú, a `apps/accounts/navigation.py` (avisar DISSENY, i la P-1127 si el grup Material creix).
- **Criteris d'acceptació:** (1) les tarifes, amb MT8 d'edició (el Responsable de cursos, només veure); les plantilles, amb MT5; sense, «no trobat»; (2) una tarifa nova és una versió amb data d'entrada en vigor, registre i l'avís de canvi de diners al tresorer (regla «Valors i llistes de negoci»); cap preu escrit al codi; (3) amb una tarifa vigent, «llogat a un centre» s'assigna a Material dels participants i la línia surt a la llista de lloguer (prova de cap a cap); (4) amb una plantilla, el bloc «Material» surt a la inscripció d'una activitat nova; (5) e2e a 1280 i 390 px.
- **Regla o pregunta:** regles del [03](../planning.md#M03) (T-M03-05 i T-M03-06). Cap pregunta. El càrrec del lloguer al participant continua apagat (P-531). PR `risc:alt` la de les tarifes (diners).
