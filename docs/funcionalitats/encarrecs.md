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
| [ENC-004](#enc-004) | PILOT | Important | Safata d'avisos i els quatre avisos que l'esperen | — (P-1200 = A; ENC-003 fet a la #885) | — |
| [ENC-005](#enc-005) | PILOT | Important | Llista d'espera, acceptar una plaça oferta i cancel·lar en nom del participant | — (P-1136 per a qui rep les baixes) | — |
| [ENC-006](#enc-006) | PILOT | Important | Pantalles del material (03) | — | — |
| [ENC-007](#enc-007) | PILOT | Important | Cancel·lar una llicència | — | — |
| [ENC-008](#enc-008) | PILOT | Important | Dades inicials de les llicències (T-M06-21) | P-1201 (només la llicència d'un dia) | — |
| [ENC-009](#enc-009) | PILOT | Important | Pantalles del 09 que falten (primer, els proveïdors: sense, no es pot desar cap despesa) | — | (a) #889 · (a3) #901 · (a2) #N |
| [ENC-010](#enc-010) | PILOT | Millora | Posar al dia documents desfasats (portes del nivell 2, P-691, comentaris) | — | — |
| [ENC-011](#enc-011) | PILOT | Important | Les llicències del 06 a l'exportació i l'esborrat RGPD | — | fet a la #898 |
| [ENC-012](#enc-012) | PILOT | Important | Pantalla del pas dels registres de llicència del 01 al 06 | — | — |
| [ENC-013](#enc-013) | PILOT | Important | Inscripció presencial d'una persona que ja existeix | P-1203 | — |
| [ENC-014](#enc-014) | PILOT | Important | Quatre comptadors per a la cua de feina de l'Inici d'administració (#881) | — | fet a la #887, #890 i #892 |
| [ENC-015](#enc-015) | PILOT | Millora | Comptador de «candidats a impagat» per a la cua de feina del tresorer | — | — |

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
- **Regla o pregunta:** decisió 058 i [M06, tasques](../planning.md#M06-10-tasques). **La llicència d'un dia espera P-1201:** mentrestant, l'interruptor `licences.day_enabled` es queda apagat. PR `risc:alt` (migració).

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
- **Regla o pregunta:** **espera P-1203.** Si la resposta és B, l'encàrrec es tanca sense fer.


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
