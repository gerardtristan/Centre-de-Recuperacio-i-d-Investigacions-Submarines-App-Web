# Mapa de funcions per perfil i proposta de navegació

| | |
|---|---|
| **Estat** | Proposta per validar (no canvia cap regla del pla ni cap permís) |
| **Data i base** | 18/12/2026, sobre `master` 9fd2e827 |
| **Tasca** | T-DX-311 (sessió DISSENY), a petició del propietari (respostes del 18/12/2026, punt 2) |
| **Fonts** | `apps/accounts/navigation.py` i `apps/members/navigation.py` (menús), `apps/core/permission_catalog.py` (configuració inicial de la matriu), les 370 rutes de l'aplicació, les plantilles d'inici, `docs/planning.md`, `docs/estat/*.md` i el document del propietari «Problemes Plataforma CRIS» |
| **Referència visual** | Galeria v19: [administració](https://claude.ai/artifact/1zgzeRJfE9YMRobjx1zoaB) i [socis i web](https://claude.ai/artifact/JdREnCxrSXH2PPNXBaMhCy) (cada pantalla citada té la captura a 1280 i 390 px) |

## 0. En deu línies

1. **Les funcions hi són gairebé totes; el que falla és on són.** De les 241 rutes d'administració, només 24 (accions i punts d'entrada de formularis) no pengen d'una entrada del menú. Les funcions que **falten** de veritat són les de la secció 6.4: són al pla de la fase 2 o esperen una resposta al tauler.
2. **El menú d'administració té 56 entrades (sense «Inici»); l'administrador en veu 51** en 8 grups i el tresorer, 29 en 7 grups. Un menú així es recorre, no es llegeix.
3. **Els grups segueixen la llista de mòduls del programari, no la feina de qui els fa servir.** Els diners són a tres grups, el material a dos (i cap és «Material»), les titulacions a dos, el contacte de la web a dos.
4. **Els noms repeteixen el grup** («Tresoreria: moviments» dins de «Quotes i tresoreria»; «Pagaments: remeses» dins de «Pagaments») i alguns no diuen què fan («Sense responsable», «Llicències de la fitxa per confirmar»).
5. **L'inici de l'administració és el mateix per a tothom: el menú repetit en targetes** (més la safata «Per revisar», només de pagaments). Cap perfil no té «la meva cua de feina». Un compte amb només el Dashboard (Departament d'Història) veu «Aquest compte encara no té accés a cap secció», tot i tenir-lo. Defecte, que es corregeix a la PR 1 de la secció 8.1.
6. **El menú del soci és el correcte i només es pot afinar:** 4 entrades principals i «Més» amb cinc grups d'1 a 3 entrades; però les gestions de la quota són a **quatre grups** (Quotes, Configuració, Tràmits i Documents). El convidat no té menú, i és el correcte (fa una sola cosa).
7. **Un no soci amb compte no té «Què has de fer ara» a l'inici:** si s'inscriu a una activitat de pagament, el «Paga-la» és només a «Les meves activitats» (secció 3.2).
8. **Es proposa una navegació nova en tres fases:** (A) moure i canviar el nom d'entrades, sense pantalles noves; (B) fusionar entrades germanes en una pantalla amb pestanyes; (C) un inici amb cua de feina per perfil. La fase A són PR petites i reversibles; les fases B i C inclouen pantalles noves i passen pel tauler per si cal canviar-ne l'abast.
9. **La part visual del document del propietari (matriu amb color, botons a l'inici d'administració, «Aparença», ressaltat, menú del carnet, marca de versió)** s'ha de fer coherent amb això: són cinc PR de la secció 8.
10. **Res d'això toca permisos, dades ni regles del pla.** Les peticions que sí que els toquen (junta amb el Dashboard, comptes d'administrador, llistat de no socis…) són preguntes del tauler.

## 1. Com s'ha fet i què no cobreix

- **No és de memòria:** els menús són els de `master` (les mateixes llistes que fa servir l'aplicació); les entrades que veu cada rol s'han calculat amb la **configuració inicial de la matriu de permisos** (la que carreguen les migracions). La matriu real a producció és editable pels administradors i pot haver canviat: aquest document és la línia de base, no una foto de la base de dades.
- **Clics:** comptats des de l'Inici del perfil, a l'escriptori, amb els grups del menú plegats (a l'administració s'obre el grup, 1 clic, i després l'entrada, 1 clic). Al mòbil de l'administració s'hi suma 1 (obrir el menú). A l'àrea del soci, les entrades principals són 1 clic; les de «Més» són 2 a l'escriptori i 3 al mòbil (obrir «Més», obrir el grup, entrar). Una pantalla que només s'obre des d'una altra suma 1 clic per nivell.
- **Marques:** **E** repetida o escampada · **A** amagada o difícil de trobar · **L** menú massa llarg · **N** nom confús · **F** falta alguna cosa segons `docs/planning.md` o el document del propietari.
- **Què no cobreix:** no he mirat cada vista una a una (l'inventari de «funcions que falten» ve de buscar el servei i la ruta; cada fila de 6.4 cita la pregunta o la nota d'estat que ho explica). Les pantalles del 10, 11, 12 i 13 (missatges, Història, idees noves i botiga) no existeixen encara.
- **Preguntes P-1100 a P-1115:** el propietari les ha respost totes amb l'opció A el 18/12/2026 ([decisió 126](../decisions/126-respostes-del-propietari-del-18-12-2026-p-1100-a-p-1115.md), PR #845). On aquest document diu «falta (P-11xx)», vol dir «decidit i per construir» (ho construeix la sessió REVISIÓ, en PR petites); no vol dir «sense resposta».
- **Dues zones, dos comptes:** una persona amb funcions d'administració té un compte personal (àrea de socis) i un d'administrador (entrada `/gestio/`, amb el doble factor). Aquí, cada perfil d'administració s'ha descrit només amb el compte d'administrador; el compte personal d'aquella mateixa persona és el del perfil «soci».

## 2. Els perfils

| Perfil | Compte | Entra per | Inici | Menú |
|---|---|---|---|---|
| Visitant (sense compte) | — | cris1954.cat | Portada pública | Menú de la web |
| Convidat | cap | enllaç segur del correu | «El teu pagament» | cap |
| No soci amb compte | personal | `/entrar/` | «Plataforma del C.R.I.S.» amb «Encara no ets soci» | àrea de socis, 7 entrades |
| Soci | personal | `/entrar/` | «Plataforma del C.R.I.S.» amb la quota i el carnet | àrea de socis, 4 + 10 entrades |
| Secretaria | administrador | `/gestio/entrar/` + TOTP | «Administració del C.R.I.S.» | 15 entrades |
| Tresorer | administrador | `/gestio/entrar/` + TOTP | idem | 29 entrades |
| Responsable de cursos i sortides | administrador | idem | idem | 12 entrades |
| Instructor | administrador | idem | idem | 3 entrades |
| Responsable de material | administrador | idem | idem | 6 entrades |
| Responsable de la web | administrador | idem | idem | 7 entrades |
| Junta | administrador | idem | idem | 7 entrades |
| President | administrador | idem | idem | 22 entrades |
| Administrador | administrador | idem | idem | 51 entrades |

El rol «Departament d'Història» té només el Dashboard (mòdul 11, encara no construït) i el de «Responsable de botiga» no té cap permís (mòdul 13, fora d'abast): no s'han posat a la taula.

## 3. Zona pública, de socis i de convidats

### 3.1 Soci

Menú (a `apps/members/navigation.py`): **Inici, Activitats, El meu carnet i Les meves quotes** (principals) i **Més** amb cinc grups: El meu compte (Perfil, Seguretat i aparença), Configuració (Com pago la quota, Mandat de domiciliació, Butlletí), Tràmits (Canvi de tipus, Baixa), Documents (Les meves titulacions, Les meves factures) i Ajuda (Ajuda i tutorials).

| Funció | Avui: menú → pantalla | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Veure què he de fer ara (pagar, sol·licituds obertes) | Inici → «Què has de fer ara» | 0 (és l'inici) | Igual; que també hi surtin els pagaments d'activitats | **F** (només quotes) |
| Veure la quota, el carnet i els pagaments recents | Inici | 0 | Igual | |
| Pagar una quota | Inici → «Paga ara» (o Les meves quotes → quota → «Paga ara») | 1 o 3 | Igual | |
| Veure i descarregar el rebut d'un pagament | Les meves quotes → quota → rebut | 3 | Igual | |
| Fraccionar una quota en terminis | Les meves quotes → quota → terminis | 3 | Igual | |
| Mostrar el carnet (QR) | El meu carnet (o «Mostra el QR» al panell de l'escriptori) | 1 | Igual | |
| Demanar un carnet nou o físic | El meu carnet → «Demana un carnet nou» / carnet físic | 2 | Igual; el menú de «Més accions del carnet» amb un sol element ha de portar directament a la pàgina | **A** (p. 15) |
| Veure les meves activitats i les properes sessions | Activitats | 1 | Igual | |
| Apuntar-me a una activitat | Activitats → «Mira els cursos i les sortides» → fitxa → «Apunta'm» (l'enllaç al catàleg **només surt si encara no tens cap inscripció**) | 3 | Botó «Mira els cursos i les sortides» sempre visible a dalt de «Les meves activitats» | **A** |
| Calendari (.ics), certificat i progrés d'un curs | Activitats → inscripció | 2 | Igual | |
| Sortir d'una activitat | — | — | A la fitxa de la inscripció | **F** (P-1106) |
| Canviar dades, correu, data de naixement, consentiments | Més → El meu compte → Perfil | 2 (3 al mòbil) | Igual | |
| Declarar la caducitat de la llicència | Més → Perfil → llicència | 3 | Igual | |
| Exportar les meves dades o esborrar el compte (RGPD) | Més → Perfil | 3 | Perfil, apartat «Privacitat» | **A** |
| Contrasenya, doble factor, claus d'accés, Google | Més → Seguretat i aparença | 2 | Igual | |
| Tema clar o fosc | Més → Seguretat i aparença | 2 | Igual | |
| Triar com pago la quota (targeta guardada, domiciliació…) | Més → Configuració → Com pago la quota | 2 (3 al mòbil) | Sota «Les meves quotes» (pestanya) | **E** |
| Signar o revocar el mandat de domiciliació | Més → Configuració → Mandat | 2 (3) | Sota «Les meves quotes» (pestanya) | **E** |
| Veure les factures | Més → Documents → Les meves factures | 2 (3) | Sota «Les meves quotes» (pestanya) | **E** |
| Canviar de tipus de soci | Més → Tràmits → Canvi de tipus | 2 (3) | Perfil › «La meva pertinença» | **E** |
| Donar-me de baixa | Més → Tràmits → Baixa | 2 (3) | Perfil › «La meva pertinença» | **E** |
| Subscriure'm al butlletí | Més → Configuració → Butlletí | 2 (3) | Perfil › «Comunicacions» | |
| Veure i afegir titulacions | Més → Documents → Les meves titulacions | 2 (3) | Activitats (pestanya «Titulacions») | **E**, **F** (afegir-ne és P-1105) |
| Ajuda, tutorials, instal·lar a l'iPhone | Més → Ajuda | 2 (3) | Igual | |

**Resum del soci.** El menú és curt i l'inici és bo. Dos problemes: les gestions d'una sola cosa (la quota) són a **quatre grups** de «Més» (Configuració, Tràmits, Documents i la principal «Quotes»), i el menú de «Més accions del carnet» pot quedar-se amb un sol element. Les titulacions són d'activitats però són a «Documents».

### 3.2 No soci amb compte

És una persona amb compte personal i sense fitxa de soci (per exemple, qui es va apuntar a un curs i després va crear el compte). Veu **Inici, Activitats**, i a «Més»: El meu compte (Perfil, Seguretat), Butlletí (si és encès), Documents (Les meves titulacions, Les meves factures) i Ajuda. No veu Carnet, Quotes, Com pago la quota, Mandat, Tràmits.

| Funció | Avui | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Fer-se soci | Inici → «Encara no ets soci» → «Fes-te soci» | 1 | Igual; també al menú | |
| Veure les meves activitats i pagar una inscripció | Activitats → «Paga-la» | 2 | A l'Inici: «Què has de fer ara» amb aquest pagament | **A**, **F** (l'inici no mostra pendents als qui no són socis) |
| Veure els pagaments fets i els rebuts | Les meves factures; el rebut d'un pagament només des de «Paga-la» o el correu | 3 | Una pantalla «Els meus pagaments» també per a no socis | **A**, **F** |
| Veure i descarregar el certificat d'un curs | Activitats → inscripció → certificat | 2 | Igual | |
| Perfil, seguretat, RGPD | Més → Perfil / Seguretat | 2 (3) | Igual | |
| Titulacions | Més → Les meves titulacions | 2 (3) | Activitats (pestanya) | **E** |

**Falta (al tauler):** que els no socis surtin al llistat de la tresoreria amb els seus pagaments (P-1108), que és la petició de la p. 9 del document.

### 3.3 Convidat

No té compte ni menú. Arriba des d'un enllaç segur del correu i només fa una cosa: pagar un càrrec concret (o demanar un enllaç nou si ha caducat).

| Funció | Avui | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Veure què he de pagar | Enllaç del correu → «El teu pagament» | 0 | Igual | |
| Pagar amb targeta, Bizum o transferència | «Paga ara» → mètode | 2 | Igual | |
| Veure el rebut | «Veure el rebut» | 1 | Igual | |
| Demanar un enllaç nou | «Demana un enllaç nou» (enllaç caducat) | 1 | Igual | |
| Apuntar-se a una activitat o demanar una llicència d'un dia | Web pública → activitat → inscripció / «Llicències» | 2 | Igual | |
| Crear un compte | `compte/nou/` | 1 | Igual (opcional, decisió 021) | |

Cap canvi: és la mínima superfície que es pot oferir i no hi ha cap menú que escurçar.

### 3.4 Visitant (sense compte)

Web pública (cris1954.cat, des de la plataforma): portada, pàgines, activitats públiques, notícies, ajuda i tutorials, contacte, butlletí, «Fer-se soci», «Llicències» i entrar. El menú de la web el decideix el club des de «Web pública › Menú, capçalera i peu». No hi ha cap observació de navegació; el que falta és contingut (la web ja viva és darrere d'un interruptor apagat, P-1110).

## 4. Administració: catàleg d'entrades

Les 56 entrades del menú d'administració, com són avui. «Dins» són les pantalles que només s'obren des de l'entrada (3 o 4 clics des de l'inici). «Qui la veu» és segons la configuració inicial de la matriu.

| # | Entrada (avui) | Grup (avui) | Què s'hi fa | Dins | Qui la veu | Hauria de ser | Marques |
|---|---|---|---|---|---|---|---|
| 1 | Inici | (Inici) | Inici: safata «Per revisar», el mateix menú repetit en targetes i la targeta «Aparença» | — | Instr., Secr., Resp. cursos, Resp. material, Tres., Hist., Admin., Pres., Junta, Resp. web | Inici per perfil: «Què has de fer ara» del perfil i dreceres; sense repetir el menú (fase C) | **E** |
| 2 | Dashboard | (solt) | Indicadors de socis, economia i activitats | Panells (cada indicador) | Secr., Resp. cursos, Resp. material, Tres., Hist., Admin., Pres. | Es queda solt sota Inici |  |
| 3 | Llistat de socis | Socis | Llistat de socis i fitxa de cada soci | Fitxa: editar dades, data d'alta, afegir i editar llicència, baixa, revisar data de naixement, revocar carnet, quota (anul·lar, eximir, terminis), convidar, restablir el doble factor, exportar, pagament manual | Secr., Tres., Admin. | Persones › Socis | **A** |
| 4 | Altes pendents | Socis | Altes pendents d'aprovar o rebutjar | Fitxa de l'alta, aprovar, rebutjar | Secr., Tres., Admin., Pres. | Persones › Altes i sol·licituds (pestanya «Altes», fase B) | **E** |
| 5 | Alta presencial | Socis | Alta d'un soci present a la seu | — | Secr., Admin. | Persones › Altes i sol·licituds (botó «Alta presencial», fase B) | **E** |
| 6 | Sol·licituds de socis | Socis | Sol·licituds de canvi de tipus i de baixa | Fitxa de la sol·licitud | Secr., Tres., Admin., Pres. | Persones › Altes i sol·licituds (pestanya «Canvis i baixes», fase B) | **E** |
| 7 | Llicències de la fitxa per confirmar | Socis | Llicències declarades a la fitxa del soci, per confirmar | — | Secr., Admin. | Persones › Llicències (pestanya «De la fitxa», fase B) | **E, N** |
| 8 | Llicències | Socis | Llicències (federatives): llistat, per confirmar, activar, arxivar, exportar | Activar, arxivar, exportar, confirmar | Secr., Resp. cursos, Tres., Admin., Pres. | Persones › Llicències | **E** |
| 9 | Llicències: tipus i preus | Socis | Tipus i preus de les llicències | — | Tres., Admin., Pres., Junta | Configuració › Tipus i preus de llicència | **N** |
| 10 | Carnets físics | Socis | Comandes de carnets físics (només amb l'interruptor encès) (només amb l'interruptor encès) | Marcar com a lliurat | Secr. | Persones › Carnets físics |  |
| 11 | Importació de titulacions | Socis | Importar titulacions de Cluber | Desfer una importació | Secr., Resp. cursos, Admin. | Activitats › Titulacions (amb Homologacions) | **N** |
| 12 | Tipus de soci | Socis | Tipus de soci (editar) | Editar un tipus | Secr., Tres., Admin. | Configuració › Tipus de soci | **N** |
| 13 | Cursos i sortides | Activitats | Cursos i sortides: llistat, fitxa, alta i edició | Fitxa: participants, horari, medi ambient, missatge als inscrits, marge (previst, tancament); alta d'un curs o d'una sortida | Resp. cursos, Tres., Admin., Pres. | Activitats › Cursos i sortides | **A** |
| 14 | Passar llista | Activitats | Passar llista de les sessions | Llista de la sessió, fitxa d'avaluació, resultats del curs, certificat, reforços | Instr., Resp. cursos, Admin., Pres. | Activitats › Passar llista | **A** |
| 15 | Homologacions | Activitats | Homologacions de titulacions (tramitar a la federació) | Fitxa, presentada, feta, rebutjada, sol·licitar, foto de titulació, per curs, CSV | Secr., Admin., Pres. | Activitats › Titulacions |  |
| 16 | Llocs | Activitats | Llocs de sortida | Alta i fitxa d'un lloc | Resp. cursos, Resp. material, Tres., Admin., Pres. | Activitats › Catàleg i llocs (pestanya «Llocs», fase B) | **F (P-1100, P-1102)** |
| 17 | Catàleg de cursos | Activitats | Catàleg de cursos i especialitats | Fitxa nova, fitxa, projecte ambiental | Resp. cursos, Tres., Admin., Pres. | Activitats › Catàleg i llocs (pestanya «Catàleg», fase B) | **F (P-1103)** |
| 18 | Informes d'activitats | Activitats | Informes de participants i horaris | — | Instr., Resp. cursos, Resp. material, Tres., Admin., Pres., Junta | Activitats › Informes d'activitats |  |
| 19 | Resultats ambientals | Activitats | Resultats ambientals (consulta de la junta) | — | Resp. cursos, Admin., Pres., Junta | Activitats › Medi ambient (pestanya «Resultats», fase B) | **E** |
| 20 | Documents de recerca | Activitats | Pujar un document de recerca | — | Resp. cursos, Admin., Pres. | Activitats › Medi ambient (pestanya «Documents», fase B) | **E** |
| 21 | Material: informes | Activitats | Informes de material (estoc, revisions i costos) | Cost del material d'una activitat | Instr., Resp. cursos, Resp. material, Tres., Admin., Pres., Junta | Material › Informes | **E** |
| 22 | Quotes i impagats | Quotes i tresoreria | Quotes i impagats: marcar i desmarcar impagat, pagament revisat | Marcar impagat, desmarcar, pagament revisat | Secr., Tres., Admin. | Cobraments › Quotes i impagats | **N** |
| 23 | Tresoreria: comptes i saldos | Quotes i tresoreria | Comptes i saldos; traspàs, arqueig i liquidacions | Traspàs, arqueig, liquidacions, confirmar liquidació | Tres., Admin. | Tresoreria › Comptes i saldos | **N** |
| 24 | Tresoreria: moviments | Quotes i tresoreria | Moviments (immutables): consulta, exportació i anul·lació | Exportar, anul·lar | Tres., Admin. | Tresoreria › Moviments | **N** |
| 25 | Tresoreria: conciliació | Quotes i tresoreria | Conciliació de l'extracte amb els moviments | Confirmar, desfer, revisar, excloure, casar línia o moviments, liquidacions | Tres., Admin. | Tresoreria › Conciliació | **N, E** |
| 26 | Departaments, centres de cost i comptes | Quotes i tresoreria | Departaments, centres de cost i comptes | Crear i editar | Tres., Admin. | Tresoreria › Estructura | **N** |
| 27 | Despesa nova | Quotes i tresoreria | Registrar una despesa nova | Documents de la despesa | Tres., Admin., Pres. | Despeses i ajuts › Despeses (pestanya «Nova», fase B) |  |
| 28 | Despeses sense factura | Quotes i tresoreria | Despeses pendents de factura | Documents d'una despesa | Tres., Admin. | Despeses i ajuts › Despeses (pestanya «Sense factura», fase B) |  |
| 29 | Tancament de períodes | Quotes i tresoreria | Tancar i reobrir períodes de marge | Crear, tancar, reobrir | Tres., Admin. | Despeses i ajuts › Tancament de períodes |  |
| 30 | Calendari d'ajuts | Quotes i tresoreria | Calendari d'ajuts: justificació i responsable | Justificació, responsable | Tres., Admin., Junta | Despeses i ajuts › Calendari d'ajuts | **F** |
| 31 | Pagaments: llistat | Pagaments | Pagaments: llistat, intents a revisar, notificacions del proveïdor | Revisar un pagament, revisar un càrrec, revisar una notificació | Tres., Admin. | Cobraments › Pagaments | **N, E** |
| 32 | Pagaments: remeses | Pagaments | Remeses de domiciliacions i retornats | Remesa, fitxer, avisos, enviada, liquidar, retornats, decisió | Tres. | Cobraments › Remeses i retornats | **N** |
| 33 | Pagaments: mètodes i mandats | Pagaments | Mètodes de pagament i mandats dels socis | Revocar un mandat | Secr., Tres., Admin. | Cobraments › Mètodes i mandats | **N** |
| 34 | Pagaments: campanya de mandats | Pagaments | Campanya per recollir mandats nous | — | Secr., Tres., Admin. | Cobraments › Campanya de mandats | **N** |
| 35 | Tresoreria: extracte bancari | Importacions | Importar l'extracte bancari (Norma 43) | Confirmar, desfer | Tres. | Tresoreria › Conciliació (botó «Importa un extracte», ja hi és) | **E** |
| 36 | Importació de Cluber: prova | Importacions | Prova de la importació de Cluber (entrada aturada) | — | Admin. | Configuració › Importacions (només administrador) | **A** |
| 37 | Enllaços de convidat | Seguretat i RGPD | Enllaços de convidat: enviar i revocar | Enviar, revocar | Admin. | Persones › Enllaços de convidat | **N** |
| 38 | Sol·licituds RGPD | Seguretat i RGPD | Sol·licituds RGPD (accés, esborrat) | Fitxa, presencial, exportar notes | Admin. | Accés i RGPD › Sol·licituds RGPD |  |
| 39 | Dades bloquejades | Seguretat i RGPD | Dades bloquejades de persones donades de baixa | Detall | Tres., Admin. | Accés i RGPD › Dades bloquejades |  |
| 40 | Missatges de contacte bloquejats | Seguretat i RGPD | Missatges de contacte bloquejats (decisió 115, per minimització) | Detall | Admin. | Es queda a «Accés i RGPD» (decisió 115); s'enllaça des de Contacte | **E** |
| 41 | Comptes d'administrador | Seguretat i RGPD | Comptes d'administrador: llista, rols, restabliment, desactivar | Restablir credencials, rols d'un compte, desactivar | Admin. | Accés i RGPD › Comptes d'administrador | **F (P-1107)** |
| 42 | Sense responsable | Seguretat i RGPD | Elements que han quedat sense responsable | — | Admin. | Accés i RGPD › Elements sense responsable | **N** |
| 43 | Rols i permisos | Seguretat i RGPD | Matriu de rols i permisos (editor) | Resum abans de desar | Admin. | Accés i RGPD › Rols i permisos | **F (color i icona a «Sí»)** |
| 44 | Registre d'activitat | Seguretat i RGPD | Registre d'activitat (només s'hi afegeix) | — | Admin. | Accés i RGPD › Registre d'activitat |  |
| 45 | Pàgines | Web pública | Llista de pàgines de cris1954.cat i editor de blocs | Editor, previsualització, versions, programar, publicar, retirar i recuperar, qui edita | Admin., Pres., Resp. web | Web pública › Pàgines |  |
| 46 | Activitats destacades | Web pública | Triar les activitats destacades de la portada web | Afegir i canviar una destacada | Admin., Pres., Resp. web | Web pública › Pàgines (pestanya «Destacades», fase B) |  |
| 47 | Menú, capçalera i peu | Web pública | Menú, capçalera i peu de la web | Afegir, editar i treure un element | Admin., Pres., Resp. web | Web pública › Menú, capçalera i peu |  |
| 48 | Notícies | Web pública | Notícies de la web | Afegir, editar, publicar i retirar | Admin., Pres., Resp. web | Web pública › Notícies |  |
| 49 | Preguntes freqüents | Web pública | Preguntes freqüents (ajuda per a socis) | Afegir tema i pregunta, editar, publicar | Admin., Pres., Junta, Resp. web | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| 50 | Tutorials | Web pública | Tutorials de la plataforma | Afegir, editar, publicar | Admin., Pres., Junta, Resp. web | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| 51 | Missatges de contacte | Web pública | Safata de missatges del formulari de contacte, amb resposta i tancament | Fitxa del missatge, respondre, tancar | Secr., Admin. | Web pública › Contacte (pestanyes «Missatges», «Motius» i «Bloquejats», fase B) | **E** |
| 52 | Motius de contacte | Web pública | Motius que es poden triar al formulari de contacte | Afegir i editar un motiu | Admin. | Web pública › Contacte (pestanya «Motius», fase B) | **E** |
| 53 | Butlletí | Web pública | Butlletí: esborranys, recomptes i enviament (només amb l'interruptor encès) (només amb l'interruptor encès) | Afegir, editar, enviar | Admin., Pres., Resp. web | Web pública › Butlletí |  |
| 54 | Ajustos | Configuració | Ajustos: 12 apartats de valors configurables | Apartat, ajust (valor, data d'entrada en vigor, nota) | Secr., Resp. cursos, Resp. material, Tres., Admin., Pres., Resp. web | Configuració › Ajustos | **L** |
| 55 | Textos legals | Configuració | Textos legals: publicar versions | Detall, revisió | Admin. | Configuració › Textos legals |  |
| 56 | Cost d'ús del material | Configuració | Cost d'ús del material | — | Resp. material, Tres., Admin. | Material › Tarifes i plantilles (pestanya «Cost d'ús», fase B) | **E** |
| 57 | Pantalles en construcció | Configuració | Pantalles en construcció (només amb el permís DX1) | 19 pantalles de mostra | — | Es queda a Configuració |  |

**Lectura:** hi ha 57 entrades al catàleg (56 al menú més «Inici»). Les rutes que no pengen de cap entrada (24) són accions d'una pantalla (publicar una pàgina, lliurar un carnet, retirar una foto…), l'entrada i la sortida de la zona i els fitxers privats.


## 5. Administració: perfil per perfil

Cada taula té les entrades que aquell perfil veu avui (configuració inicial de la matriu). «Clics» és des de l'Inici, a l'escriptori. «Hauria de ser» és el lloc del menú nou de la secció 7.2; el **Dashboard** és solt sota «Inici» (1 clic).

### 5.1 Secretaria

**Avui:** 15 entrades (sense «Inici») en 6 grups, 44 permisos. **Inici:** les entrades del menú en targetes.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Dashboard | solt | 1 | Es queda solt sota Inici |  |
| Llistat de socis | Socis | 2 | Persones › Socis | **A** |
| Altes pendents | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Altes», fase B) | **E** |
| Alta presencial | Socis | 2 | Persones › Altes i sol·licituds (botó «Alta presencial», fase B) | **E** |
| Sol·licituds de socis | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Canvis i baixes», fase B) | **E** |
| Llicències de la fitxa per confirmar | Socis | 2 | Persones › Llicències (pestanya «De la fitxa», fase B) | **E, N** |
| Llicències | Socis | 2 | Persones › Llicències | **E** |
| Carnets físics *(amb l'interruptor)* | Socis | 2 | Persones › Carnets físics |  |
| Importació de titulacions | Socis | 2 | Activitats › Titulacions (amb Homologacions) | **N** |
| Tipus de soci | Socis | 2 | Configuració › Tipus de soci | **N** |
| Homologacions | Activitats | 2 | Activitats › Titulacions |  |
| Quotes i impagats | Quotes i tresoreria | 2 | Cobraments › Quotes i impagats | **N** |
| Pagaments: mètodes i mandats | Pagaments | 2 | Cobraments › Mètodes i mandats | **N** |
| Pagaments: campanya de mandats | Pagaments | 2 | Cobraments › Campanya de mandats | **N** |
| Missatges de contacte | Web pública | 2 | Web pública › Contacte (pestanyes «Missatges», «Motius» i «Bloquejats», fase B) | **E** |
| Ajustos | Configuració | 2 | Configuració › Ajustos | **L** |

**Inici proposat:** Cua de feina: altes pendents, sol·licituds de canvi i baixa, llicències per confirmar, homologacions pendents i missatges de contacte nous. Cada xifra és un enllaç a la llista ja filtrada.

**Què falla:**
- Treballa en sis grups (Socis 8, Activitats 1, Quotes 1, Pagaments 2, Web 1, Configuració 1) i, dins de «Socis», té **quatre cues d'entrada de persones** que s'assemblen (Altes pendents, Alta presencial, Sol·licituds de socis, Llicències de la fitxa per confirmar). **E, N**
- «Importació de titulacions» és de les titulacions (mòdul 02) però és a «Socis». **N**
- Veu «Pagaments: mètodes i mandats» i «campanya de mandats» però no el llistat de pagaments; el menú li ensenya dues de quatre pantalles del grup. **L**
- No veu «Enllaços de convidat» (només l'administrador), que és el que envia a qui s'apunta sense ser soci. **F**

### 5.2 Tresorer

**Avui:** 29 entrades (sense «Inici») en 7 grups, 131 permisos. **Inici:** les entrades del menú en targetes, més la safata «Per revisar» si té permís de pagaments.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Dashboard | solt | 1 | Es queda solt sota Inici |  |
| Llistat de socis | Socis | 2 | Persones › Socis | **A** |
| Altes pendents | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Altes», fase B) | **E** |
| Sol·licituds de socis | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Canvis i baixes», fase B) | **E** |
| Llicències | Socis | 2 | Persones › Llicències | **E** |
| Llicències: tipus i preus | Socis | 2 | Configuració › Tipus i preus de llicència | **N** |
| Tipus de soci | Socis | 2 | Configuració › Tipus de soci | **N** |
| Cursos i sortides | Activitats | 2 | Activitats › Cursos i sortides | **A** |
| Llocs | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Llocs», fase B) | **F (P-1100, P-1102)** |
| Catàleg de cursos | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Catàleg», fase B) | **F (P-1103)** |
| Informes d'activitats | Activitats | 2 | Activitats › Informes d'activitats |  |
| Material: informes | Activitats | 2 | Material › Informes | **E** |
| Quotes i impagats | Quotes i tresoreria | 2 | Cobraments › Quotes i impagats | **N** |
| Tresoreria: comptes i saldos | Quotes i tresoreria | 2 | Tresoreria › Comptes i saldos | **N** |
| Tresoreria: moviments | Quotes i tresoreria | 2 | Tresoreria › Moviments | **N** |
| Tresoreria: conciliació | Quotes i tresoreria | 2 | Tresoreria › Conciliació | **N, E** |
| Departaments, centres de cost i comptes | Quotes i tresoreria | 2 | Tresoreria › Estructura | **N** |
| Despesa nova | Quotes i tresoreria | 2 | Despeses i ajuts › Despeses (pestanya «Nova», fase B) |  |
| Despeses sense factura | Quotes i tresoreria | 2 | Despeses i ajuts › Despeses (pestanya «Sense factura», fase B) |  |
| Tancament de períodes | Quotes i tresoreria | 2 | Despeses i ajuts › Tancament de períodes |  |
| Calendari d'ajuts | Quotes i tresoreria | 2 | Despeses i ajuts › Calendari d'ajuts | **F** |
| Pagaments: llistat | Pagaments | 2 | Cobraments › Pagaments | **N, E** |
| Pagaments: remeses | Pagaments | 2 | Cobraments › Remeses i retornats | **N** |
| Pagaments: mètodes i mandats | Pagaments | 2 | Cobraments › Mètodes i mandats | **N** |
| Pagaments: campanya de mandats | Pagaments | 2 | Cobraments › Campanya de mandats | **N** |
| Tresoreria: extracte bancari | Importacions | 2 | Tresoreria › Conciliació (botó «Importa un extracte», ja hi és) | **E** |
| Dades bloquejades | Seguretat i RGPD | 2 | Accés i RGPD › Dades bloquejades |  |
| Ajustos | Configuració | 2 | Configuració › Ajustos | **L** |
| Cost d'ús del material | Configuració | 2 | Material › Tarifes i plantilles (pestanya «Cost d'ús», fase B) | **E** |

**Inici proposat:** Cua de feina: pagaments a revisar (ja hi és), retornats per decidir, impagats, línies sense conciliar, despeses sense factura i la propera remesa.

**Què falla:**
- 29 entrades en 7 grups: el menú més llarg després de l'administrador. Els diners són a **tres grups** («Quotes i tresoreria» 9, «Pagaments» 4, «Importacions» 1) i els noms repeteixen el grup («Tresoreria: …», «Pagaments: …»). **L, N**
- «Tresoreria: extracte bancari» (grup Importacions) i «Tresoreria: conciliació» són el mateix treball: la conciliació ja té el botó «Importa un extracte» (MILLORES D3). **E**
- «Calendari d'ajuts» és a «Quotes i tresoreria» i «Despeses sense factura» al costat de «Comptes i saldos»: tres tipus de feina barrejats. **E**
- «Registrar un pagament a mà» no és al llistat de pagaments: només s'obre des de la fitxa del soci (4 clics). **A** (P-1112)
- Falta: llistat de no socis amb els seus pagaments (P-1108), devolució d'un pagament (el servei és fet, no hi ha pantalla), alta de convocatòria d'ajut i resta del 09A. **F**

### 5.3 Responsable de cursos i sortides

**Avui:** 12 entrades (sense «Inici») en 3 grups, 49 permisos. **Inici:** les entrades del menú en targetes.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Dashboard | solt | 1 | Es queda solt sota Inici |  |
| Llicències | Socis | 2 | Persones › Llicències | **E** |
| Importació de titulacions | Socis | 2 | Activitats › Titulacions (amb Homologacions) | **N** |
| Cursos i sortides | Activitats | 2 | Activitats › Cursos i sortides | **A** |
| Passar llista | Activitats | 2 | Activitats › Passar llista | **A** |
| Llocs | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Llocs», fase B) | **F (P-1100, P-1102)** |
| Catàleg de cursos | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Catàleg», fase B) | **F (P-1103)** |
| Informes d'activitats | Activitats | 2 | Activitats › Informes d'activitats |  |
| Resultats ambientals | Activitats | 2 | Activitats › Medi ambient (pestanya «Resultats», fase B) | **E** |
| Documents de recerca | Activitats | 2 | Activitats › Medi ambient (pestanya «Documents», fase B) | **E** |
| Material: informes | Activitats | 2 | Material › Informes | **E** |
| Ajustos | Configuració | 2 | Configuració › Ajustos | **L** |

**Inici proposat:** Cua de feina: inscripcions per tramitar, activitats amb places lliures o sense instructor, homologacions pendents, passar llista pendent. Les activitats dels propers 14 dies.

**Què falla:**
- 12 entrades; vuit són al grup «Activitats», però «Resultats ambientals» i «Documents de recerca» són dues entrades per a una sola feina (medi ambient) i «Llocs» i «Catàleg de cursos» van separats. **E**
- Les eines de la feina de cada sessió (avaluació, resultats del curs, certificat, reforços) només s'obren des de «Passar llista». **A**
- El preu per sortida és al lloc i hauria de ser al centre de busseig (P-1100); ubicació del lloc i crear centre al moment (P-1102). **F**
- Falta: moure gent de la llista d'espera i oferir places (el servei existeix, sense pantalla); sortir d'una activitat (P-1106). **F**

### 5.4 Instructor

**Avui:** 3 entrades (sense «Inici») en 1 grup, 15 permisos. **Inici:** les entrades del menú en targetes.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Passar llista | Activitats | 2 | Activitats › Passar llista | **A** |
| Informes d'activitats | Activitats | 2 | Activitats › Informes d'activitats |  |
| Material: informes | Activitats | 2 | Material › Informes | **E** |

**Inici proposat:** Les meves sessions: avui i les properes, amb «Passa llista» directe; llistes pendents de les sessions passades. Res més.

**Què falla:**
- Només té tres entrades (Passar llista, Informes d'activitats i Material: informes) i el seu inici és la llista de targetes de l'administració, que repeteix aquestes tres. **E**
- L'inici no ensenya cap sessió: per veure les seves ha d'obrir «Passar llista». **A**
- El menú diu «Material: informes» a l'apartat Activitats, un lloc que no és el seu. **N**

### 5.5 Responsable de material

**Avui:** 6 entrades (sense «Inici») en 2 grups, 21 permisos. **Inici:** les entrades del menú en targetes.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Dashboard | solt | 1 | Es queda solt sota Inici |  |
| Llocs | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Llocs», fase B) | **F (P-1100, P-1102)** |
| Informes d'activitats | Activitats | 2 | Activitats › Informes d'activitats |  |
| Material: informes | Activitats | 2 | Material › Informes | **E** |
| Ajustos | Configuració | 2 | Configuració › Ajustos | **L** |
| Cost d'ús del material | Configuració | 2 | Material › Tarifes i plantilles (pestanya «Cost d'ús», fase B) | **E** |

**Inici proposat:** Cua de feina: material per revisar o amb avaria, préstecs sense retornar i el cost d'ús del mes. (Quan el 03 tingui inventari: aquí hi anirà.)

**Què falla:**
- Sis entrades en dos grups, però cap és de «Material»: «Material: informes» és a «Activitats» i «Cost d'ús del material» és a «Configuració». **E, N**
- Falta gairebé tot el mòdul 03: inventari i estoc, assignar, lliurar i retornar, llista de lloguer, revisions i importar l'inventari (els serveis són fets, no hi ha pantalles). **F**

### 5.6 Responsable de la web (rol «Responsable de comunicació»)

**Avui:** 7 entrades (sense «Inici») en 2 grups, 13 permisos. **Inici:** les entrades del menú en targetes.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Pàgines | Web pública | 2 | Web pública › Pàgines |  |
| Activitats destacades | Web pública | 2 | Web pública › Pàgines (pestanya «Destacades», fase B) |  |
| Menú, capçalera i peu | Web pública | 2 | Web pública › Menú, capçalera i peu |  |
| Notícies | Web pública | 2 | Web pública › Notícies |  |
| Preguntes freqüents | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| Tutorials | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| Butlletí *(amb l'interruptor)* | Web pública | 2 | Web pública › Butlletí |  |
| Ajustos | Configuració | 2 | Configuració › Ajustos | **L** |

**Inici proposat:** Cua de feina: pàgines en esborrany o pendents de revisió, publicacions programades, missatges de contacte nous i el butlletí en preparació.

**Què falla:**
- Set entrades en dos grups (vuit amb el butlletí, que depèn d'un interruptor). «Missatges de contacte» el veuen la secretaria i l'administrador, no el responsable de la web; «Motius de contacte» només l'administrador. **E**
- Preguntes freqüents i Tutorials són dues entrades per a la mateixa secció d'ajuda. **E**
- L'editor de pàgines és de nivell baix respecte de les peticions del propietari (slider, mapa, estructura dins d'estructura; P-1109), i la web ja viva és darrere d'un interruptor apagat (P-1110). **F**

### 5.7 Junta

**Avui:** 7 entrades (sense «Inici») en 4 grups, 20 permisos. **Inici:** les entrades del menú en targetes.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Llicències: tipus i preus | Socis | 2 | Configuració › Tipus i preus de llicència | **N** |
| Informes d'activitats | Activitats | 2 | Activitats › Informes d'activitats |  |
| Resultats ambientals | Activitats | 2 | Activitats › Medi ambient (pestanya «Resultats», fase B) | **E** |
| Material: informes | Activitats | 2 | Material › Informes | **E** |
| Calendari d'ajuts | Quotes i tresoreria | 2 | Despeses i ajuts › Calendari d'ajuts | **F** |
| Preguntes freqüents | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| Tutorials | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |

**Inici proposat:** El dashboard com a inici (és el que la junta mira) amb tres enllaços: resultats ambientals, calendari d'ajuts i informes d'activitats.

**Què falla:**
- Set entrades escampades en quatre grups perquè cada una és d'un mòdul diferent: «Socis › Llicències: tipus i preus», «Activitats › Informes, Resultats ambientals i Material: informes», «Quotes i tresoreria › Calendari d'ajuts», «Web pública › Preguntes freqüents i Tutorials». Un perfil de lectura que no té un lloc propi. **E, L**
- No té el Dashboard (és de la secretaria, els responsables, el tresorer, el president i l'administrador), tot i que és l'eina natural de la junta. Decisió de permisos: **al tauler**.

### 5.8 President

**Avui:** 22 entrades (sense «Inici») en 5 grups, 59 permisos. **Inici:** les entrades del menú en targetes.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Dashboard | solt | 1 | Es queda solt sota Inici |  |
| Altes pendents | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Altes», fase B) | **E** |
| Sol·licituds de socis | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Canvis i baixes», fase B) | **E** |
| Llicències | Socis | 2 | Persones › Llicències | **E** |
| Llicències: tipus i preus | Socis | 2 | Configuració › Tipus i preus de llicència | **N** |
| Cursos i sortides | Activitats | 2 | Activitats › Cursos i sortides | **A** |
| Passar llista | Activitats | 2 | Activitats › Passar llista | **A** |
| Homologacions | Activitats | 2 | Activitats › Titulacions |  |
| Llocs | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Llocs», fase B) | **F (P-1100, P-1102)** |
| Catàleg de cursos | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Catàleg», fase B) | **F (P-1103)** |
| Informes d'activitats | Activitats | 2 | Activitats › Informes d'activitats |  |
| Resultats ambientals | Activitats | 2 | Activitats › Medi ambient (pestanya «Resultats», fase B) | **E** |
| Documents de recerca | Activitats | 2 | Activitats › Medi ambient (pestanya «Documents», fase B) | **E** |
| Material: informes | Activitats | 2 | Material › Informes | **E** |
| Despesa nova | Quotes i tresoreria | 2 | Despeses i ajuts › Despeses (pestanya «Nova», fase B) |  |
| Pàgines | Web pública | 2 | Web pública › Pàgines |  |
| Activitats destacades | Web pública | 2 | Web pública › Pàgines (pestanya «Destacades», fase B) |  |
| Menú, capçalera i peu | Web pública | 2 | Web pública › Menú, capçalera i peu |  |
| Notícies | Web pública | 2 | Web pública › Notícies |  |
| Preguntes freqüents | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| Tutorials | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| Butlletí *(amb l'interruptor)* | Web pública | 2 | Web pública › Butlletí |  |
| Ajustos | Configuració | 2 | Configuració › Ajustos | **L** |

**Inici proposat:** Dashboard i cua de decisions: altes pendents, sol·licituds de canvi i baixa, i les despeses que ha d'aprovar. Amb la web, l'estat de la publicació.

**Què falla:**
- 22 entrades en cinc grups, però pocs són de feina diària: la decisió són les altes pendents, les sol·licituds i les despeses; la resta és consulta. **L**
- Gestiona la web sencera (6 entrades) i activitats completes: un perfil amb dues feines (direcció i comunicació) i un únic inici.

### 5.9 Administrador

**Avui:** 51 entrades (sense «Inici») en 8 grups, 202 permisos. **Inici:** les entrades del menú en targetes, més la safata «Per revisar» si té permís de pagaments.

| Entrada | Avui (grup) | Clics | Hauria de ser | Marques |
|---|---|---|---|---|
| Dashboard | solt | 1 | Es queda solt sota Inici |  |
| Llistat de socis | Socis | 2 | Persones › Socis | **A** |
| Altes pendents | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Altes», fase B) | **E** |
| Alta presencial | Socis | 2 | Persones › Altes i sol·licituds (botó «Alta presencial», fase B) | **E** |
| Sol·licituds de socis | Socis | 2 | Persones › Altes i sol·licituds (pestanya «Canvis i baixes», fase B) | **E** |
| Llicències de la fitxa per confirmar | Socis | 2 | Persones › Llicències (pestanya «De la fitxa», fase B) | **E, N** |
| Llicències | Socis | 2 | Persones › Llicències | **E** |
| Llicències: tipus i preus | Socis | 2 | Configuració › Tipus i preus de llicència | **N** |
| Importació de titulacions | Socis | 2 | Activitats › Titulacions (amb Homologacions) | **N** |
| Tipus de soci | Socis | 2 | Configuració › Tipus de soci | **N** |
| Cursos i sortides | Activitats | 2 | Activitats › Cursos i sortides | **A** |
| Passar llista | Activitats | 2 | Activitats › Passar llista | **A** |
| Homologacions | Activitats | 2 | Activitats › Titulacions |  |
| Llocs | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Llocs», fase B) | **F (P-1100, P-1102)** |
| Catàleg de cursos | Activitats | 2 | Activitats › Catàleg i llocs (pestanya «Catàleg», fase B) | **F (P-1103)** |
| Informes d'activitats | Activitats | 2 | Activitats › Informes d'activitats |  |
| Resultats ambientals | Activitats | 2 | Activitats › Medi ambient (pestanya «Resultats», fase B) | **E** |
| Documents de recerca | Activitats | 2 | Activitats › Medi ambient (pestanya «Documents», fase B) | **E** |
| Material: informes | Activitats | 2 | Material › Informes | **E** |
| Quotes i impagats | Quotes i tresoreria | 2 | Cobraments › Quotes i impagats | **N** |
| Tresoreria: comptes i saldos | Quotes i tresoreria | 2 | Tresoreria › Comptes i saldos | **N** |
| Tresoreria: moviments | Quotes i tresoreria | 2 | Tresoreria › Moviments | **N** |
| Tresoreria: conciliació | Quotes i tresoreria | 2 | Tresoreria › Conciliació | **N, E** |
| Departaments, centres de cost i comptes | Quotes i tresoreria | 2 | Tresoreria › Estructura | **N** |
| Despesa nova | Quotes i tresoreria | 2 | Despeses i ajuts › Despeses (pestanya «Nova», fase B) |  |
| Despeses sense factura | Quotes i tresoreria | 2 | Despeses i ajuts › Despeses (pestanya «Sense factura», fase B) |  |
| Tancament de períodes | Quotes i tresoreria | 2 | Despeses i ajuts › Tancament de períodes |  |
| Calendari d'ajuts | Quotes i tresoreria | 2 | Despeses i ajuts › Calendari d'ajuts | **F** |
| Pagaments: llistat | Pagaments | 2 | Cobraments › Pagaments | **N, E** |
| Pagaments: mètodes i mandats | Pagaments | 2 | Cobraments › Mètodes i mandats | **N** |
| Pagaments: campanya de mandats | Pagaments | 2 | Cobraments › Campanya de mandats | **N** |
| Importació de Cluber: prova | Importacions | 2 | Configuració › Importacions (només administrador) | **A** |
| Enllaços de convidat | Seguretat i RGPD | 2 | Persones › Enllaços de convidat | **N** |
| Sol·licituds RGPD | Seguretat i RGPD | 2 | Accés i RGPD › Sol·licituds RGPD |  |
| Dades bloquejades | Seguretat i RGPD | 2 | Accés i RGPD › Dades bloquejades |  |
| Missatges de contacte bloquejats | Seguretat i RGPD | 2 | Es queda a «Accés i RGPD» (decisió 115); s'enllaça des de Contacte | **E** |
| Comptes d'administrador | Seguretat i RGPD | 2 | Accés i RGPD › Comptes d'administrador | **F (P-1107)** |
| Sense responsable | Seguretat i RGPD | 2 | Accés i RGPD › Elements sense responsable | **N** |
| Rols i permisos | Seguretat i RGPD | 2 | Accés i RGPD › Rols i permisos | **F (color i icona a «Sí»)** |
| Registre d'activitat | Seguretat i RGPD | 2 | Accés i RGPD › Registre d'activitat |  |
| Pàgines | Web pública | 2 | Web pública › Pàgines |  |
| Activitats destacades | Web pública | 2 | Web pública › Pàgines (pestanya «Destacades», fase B) |  |
| Menú, capçalera i peu | Web pública | 2 | Web pública › Menú, capçalera i peu |  |
| Notícies | Web pública | 2 | Web pública › Notícies |  |
| Preguntes freqüents | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| Tutorials | Web pública | 2 | Web pública › Ajuda (pestanyes «Preguntes» i «Tutorials», fase B) | **E** |
| Missatges de contacte | Web pública | 2 | Web pública › Contacte (pestanyes «Missatges», «Motius» i «Bloquejats», fase B) | **E** |
| Motius de contacte | Web pública | 2 | Web pública › Contacte (pestanya «Motius», fase B) | **E** |
| Butlletí *(amb l'interruptor)* | Web pública | 2 | Web pública › Butlletí |  |
| Ajustos | Configuració | 2 | Configuració › Ajustos | **L** |
| Textos legals | Configuració | 2 | Configuració › Textos legals |  |
| Cost d'ús del material | Configuració | 2 | Material › Tarifes i plantilles (pestanya «Cost d'ús», fase B) | **E** |

**Inici proposat:** Avisos de la plataforma: menys de dos administradors operatius, elements sense responsable, sol·licituds RGPD properes al termini, comptes amb el doble factor pendent. Res del que ja és al menú.

**Què falla:**
- 51 entrades en 8 grups: el menú més llarg de la plataforma; tot el que és de la resta de perfils més la seguretat. **L**
- «Seguretat i RGPD» barreja tres coses: accés (comptes, rols, registre, sense responsable), RGPD (sol·licituds, dades bloquejades) i operativa (enllaços de convidat, missatges bloquejats). **E**
- No veu les remeses ni l'extracte bancari (són del tresorer), però sí els mandats i la campanya. **E**
- Falta: crear comptes d'administrador amb contrasenya temporal (P-1107); llistat de persones sense fitxa de soci (P-1108).  **F**


## 6. El que s'ha trobat

### 6.1 Funcions repetides o escampades

| Funció | On és avui | Proposta |
|---|---|---|
| Entrada de persones (alta, alta presencial, canvi i baixa, llicència per confirmar) | 4 entrades de «Socis» | Una entrada «Altes i sol·licituds» (fase B); mentrestant, les quatre seguides i amb noms diferents |
| Llicències | «Llicències», «Llicències de la fitxa per confirmar» (Socis), «Llicències: tipus i preus» (Socis) | Una sola entrada «Llicències» amb pestanyes (fase B); els tipus i preus a Configuració |
| Material | «Material: informes» (Activitats) i «Cost d'ús del material» (Configuració) | Un grup «Material» (fase A) |
| Titulacions | «Homologacions» (Activitats) i «Importació de titulacions» (Socis) | Totes dues a Activitats (fase A) |
| Medi ambient | «Resultats ambientals» i «Documents de recerca» (dues entrades d'Activitats) | Una entrada «Medi ambient» (fase B) |
| Contacte de la web | «Missatges de contacte», «Motius de contacte» (Web), «Missatges de contacte bloquejats» (Seguretat) | Una entrada «Contacte» (fase B); els bloquejats continuen separats (decisió 115) |
| Ajuda de la web | «Preguntes freqüents» i «Tutorials» | Una entrada «Ajuda» (fase B) |
| Importar l'extracte bancari | «Tresoreria: extracte bancari» (grup «Importacions») i el botó de la conciliació | Només la conciliació (fase A) |
| Diners | «Quotes i tresoreria» (9), «Pagaments» (4), «Importacions» (2) | Tres grups pel que fan: Cobraments, Tresoreria, Despeses i ajuts (fase A) |
| Pagaments a revisar | La safata de l'Inici, «Pagaments: llistat» i el llistat d'intents | Una cua única que l'Inici ensenya i el llistat filtra |
| Quota d'un soci (soci) | «Les meves quotes», «Com pago la quota», «Mandat», «Les meves factures», «Canvi de tipus» | Pestanyes sota «Les meves quotes» (fase B) |
| L'inici d'administració | El menú es repeteix en targetes | Cua de feina per perfil (fase C) |

### 6.2 Funcions amagades o difícils de trobar

- **Registrar un pagament a mà:** només s'obre des de la fitxa del soci (Llistat de socis → fitxa → pagament manual: 4 clics). Petició de la p. 3 del document; P-1112.
- **Les eines d'una sessió** (avaluació, resultats, certificat, reforços): només des de «Passar llista».
- **El marge, els participants i l'horari d'una activitat:** només des de la fitxa de l'activitat.
- **L'«ajust general»** d'un valor: l'enllaç existeix (MILLORES C1), però no es veu on porta (p. 6); cal el ressaltat de la secció 8.
- **Totes les accions d'una fitxa de soci** (17 pantalles): són dins d'una sola fitxa; és la fitxa més llarga de la plataforma.
- **«Aparença» de l'administració:** una targeta al final de l'Inici (p. 4).
- **Cluber (prova):** només l'administrador, dins d'un grup («Importacions») que té dues entrades.

### 6.3 Menús massa llargs

| Perfil | Entrades | Grups |
|---|---:|---:|
| Administrador | 51 | 8 |
| Tresorer | 29 | 7 |
| President | 22 | 5 |
| Secretaria | 15 | 6 |
| Responsable de cursos i sortides | 12 | 3 |
| Responsable de la web | 7 | 2 |
| Junta | 7 | 4 |
| Responsable de material | 6 | 2 |
| Instructor | 3 | 1 |

(Sense comptar «Inici».) Per sota de 8 entrades i 3 grups, el menú es veu d'una ullada; per sobre de 20, no. Només tres perfils passen de 20: tresorer, president i administrador.

### 6.4 Funcions que falten

Segons `docs/planning.md` i `docs/estat/*.md`, **sense pantalla** a `master`. És una llista del que no existeix, no del que s'ha de construir ara: moltes són de la fase 2 i són al pla; les bloquejades esperen una resposta del propietari.

| Funció | Mòdul | Perfil | Estat |
|---|---|---|---|
| Sortir d'una activitat; cancel·lar una inscripció | 02 | Soci, secretaria | Decidida (P-1106 A, decisió 126; provisional fins al tresorer); servei fet |
| Llista d'espera: moure gent i oferir places | 02 | Resp. cursos | No construïda |
| Devolució d'un pagament | 05b | Tresorer | No construïda (servei fet) |
| Botó de pagament a mà al llistat de pagaments | 04 / 05b | Tresorer | Parcial: només des de la fitxa del soci; P-1112 A decidida (enllaç a cada càrrec pendent) |
| Cancel·lar una llicència; decidir-ne la devolució | 06 | Secretaria, tresorer | No construïda |
| Importació final de Cluber (confirmar i desfer) | 01 | Administrador | Parcial: només prova |
| Inventari, estoc, assignar, lliurar i retornar, revisions | 03 | Resp. material | No construïda (serveis fets) |
| Categories de despesa, proveïdors, repartir una despesa entre activitats | 09 | Tresorer | No construïda |
| Ajuts, patrocinis i donatius; informe per departament | 09 / 09A | Tresorer, junta | Parcial (només calendari, justificació i responsable) |
| Factures i rectificatives | 09 | Tresorer | No construïda; facturació apagada |
| Ordenar i amagar blocs del dashboard | 08 | Junta | No construïda (P-647) |
| Safata d'avisos dins l'app | 01, 02, 03 | Tothom | Bloquejada: cap tasca no la crea |
| Crear comptes d'administrador | 00 | Administrador | Decidida (P-1107 A; RN-M01-108) |
| Llistat de no socis amb el que tenen per pagar | 01 / 04 | Secretaria, tresorer | Construïda (RN-M01-109, permís P24; ENC-138) |
| Titulacions que declara el soci; acceptar requisits que falten | 02 | Soci, secretaria | Decidida (P-1104 A i P-1105 A; RN-M02-65 i 66) |

### 6.5 Les peticions del document «Problemes Plataforma CRIS»

| # | Petició (resumida) | Estat a `master` | On és |
|---|---|---|---|
| 1 | Cap barra lateral a l'entrada | Fet (#821, #837) | Pantalles d'entrada |
| 2 | «Per revisar» sense zeros; ressaltar el que s'ha de mirar | Zeros fet; **ressaltat: falta** | Inici d'administració |
| 3 | Revisar un pagament (no només «fallit») i «Revisa» al llistat | Fet | Pagaments |
| 4 | Botó visible de pagament a mà | Existeix però amagat (P-1112) | Fitxa del soci |
| 5 | Lloc nou amb ubicació i centre | Centre habitual sí; ubicació i crear centre al moment, no (P-1102) | Llocs |
| 6 | Preu per sortida al centre, no al lloc | Falta (P-1100) | Fitxa del lloc |
| 7 | Enllaços blaus subratllats com a botons; «Aparença» no al final | **Falta** (secció 8, punt b) | Inici d'administració |
| 8 | Nom amb pop-up de perfil | Enllaç a la fitxa; el pop-up falta (P-1114) | Participants |
| 9 | Acceptar requisits que falten | Falta (P-1104) | Participants |
| 10 | Llicència omplerta a mà | Soci: sí; persona de fora: no | Fitxa del soci |
| 11 | Trobar i editar l'ajust general | Enllaç sí; **ressaltat: falta** | Ajust |
| 12 | Fitxa de curs amb nivells en llista i requisits acumulables | Falta (P-1103) | Catàleg |
| 13 | Una pantalla d'activitat editable | Existeix | Fitxa d'activitat |
| 14 | Medi ambient: què es registra | Existeix; a repensar (P-1111) | Fitxa d'activitat |
| 15 | Afegir documents | Existeix | Documents de recerca |
| 16 | Cada pestanya com a pantalla completa | **Falta: és la fase B** d'aquesta proposta | Tot el menú |
| 17 | Ajuts: dates, valor, accions, documents, estat | Falta (09A, `risc:alt`) | Calendari d'ajuts |
| 18 | Veure la informació i els fitxers d'una alta | Informació sí (#840); fitxers P-1115 | Fitxa de l'alta |
| 19 | No socis a tresoreria | Falta (P-1108) | — |
| 20 | Crear administrador amb contrasenya; instructor obligatori | Falta (P-1107, P-1101) | Comptes |
| 21 | Matriu de permisos amb color | **Falta** (secció 8, punt a) | Matriu |
| 22 | Web per defecte amb fotos | En part (P-1110) | Pàgines |
| 23 | Editor tipus WordPress | En part (P-1109) | Editor de pàgines |
| 24 | «Què has de fer ara» tot clicable | Fet (#830) | Inici del soci |
| 25 | Activitats del soci funcionals | Existeix; sortir-ne falta (P-1106) | Activitats |
| 26 | Titulacions afegides pel soci | Falta (P-1105) | Titulacions |
| 27 | Dades de demostració riques | En part (P-1110) | `seed_demo_data` |

## 7. Proposta de reestructuració

### 7.1 Principis

1. **Els grups són per a qui treballa, no per al programari:** el nom d'un grup és el nom de la feina («Cobraments», «Tresoreria»), no el del mòdul.
2. **Una feina, una entrada.** Quan tres entrades són vistes d'una mateixa llista, passen a ser pestanyes d'una sola pantalla (fase B).
3. **El nom no repeteix el grup.** «Remeses», no «Pagaments: remeses».
4. **Un grup té 3 a 7 entrades.** Un grup d'una entrada es fusiona; un de més de 7 es parteix.
5. **Cada perfil té un inici amb la seva cua de feina**, no el menú repetit (fase C).
6. **Cada llista té al costat el botó de l'acció més freqüent** (alta, registrar, importar), no només a la fitxa.
7. **Seguretat i privacitat no canvien:** el menú continua construint-se al servidor amb els permisos del compte, i cada vista torna a comprovar-los; cap canvi d'aquest document no dona ni treu cap permís.

### 7.2 Menú d'administració: abans i després

**Abans** (administrador, 51 entrades en 8 grups; l'ordre és el de `navigation.py`):

```
Inici
Dashboard
Socis (9)               Llistat de socis · Altes pendents · Alta presencial · Sol·licituds de socis
                        Llicències de la fitxa per confirmar · Llicències · Llicències: tipus i preus
                        Importació de titulacions · Tipus de soci          (+ Carnets físics, amb l'interruptor)
Activitats (9)          Cursos i sortides · Passar llista · Homologacions · Llocs · Catàleg de cursos
                        Informes d'activitats · Resultats ambientals · Documents de recerca · Material: informes
Quotes i tresoreria (9) Quotes i impagats · Tresoreria: comptes i saldos · Tresoreria: moviments
                        Tresoreria: conciliació · Departaments, centres de cost i comptes · Despesa nova
                        Despeses sense factura · Tancament de períodes · Calendari d'ajuts
Pagaments (3)           Pagaments: llistat · Pagaments: mètodes i mandats · Pagaments: campanya de mandats
                        (+ Pagaments: remeses, només el tresorer)
Importacions (1+1)      Importació de Cluber: prova           (+ Tresoreria: extracte bancari, només el tresorer)
Seguretat i RGPD (8)    Enllaços de convidat · Sol·licituds RGPD · Dades bloquejades
                        Missatges de contacte bloquejats · Comptes d'administrador · Sense responsable
                        Rols i permisos · Registre d'activitat
Web pública (8)         Pàgines · Activitats destacades · Menú, capçalera i peu · Notícies
                        Preguntes freqüents · Tutorials · Missatges de contacte · Motius de contacte
Configuració (3)        Ajustos · Textos legals · Cost d'ús del material
```

**Després, fase A** (només es mouen i es reanomenen entrades; cap pantalla nova; 9 grups de 2 a 9 entrades):

```
Inici · Dashboard
Persones (8)            Socis · Altes pendents · Alta presencial · Sol·licituds de canvi i baixa
                        Llicències per confirmar (fitxa) · Llicències · Carnets físics · Enllaços de convidat
Activitats (9)          Cursos i sortides · Passar llista · Catàleg de cursos · Llocs · Homologacions
                        Importació de titulacions · Resultats ambientals · Documents de recerca · Informes d'activitats
Material (2)            Informes · Cost d'ús
Cobraments (5)          Quotes i impagats · Pagaments · Remeses · Mètodes i mandats · Campanya de mandats
Tresoreria (5)          Comptes i saldos · Moviments · Conciliació · Extracte bancari · Estructura
Despeses i ajuts (5)    Despesa nova · Despeses sense factura · Tancament de períodes · Convocatòries d'ajut
                        Calendari d'ajuts
Web pública (9)         Pàgines · Activitats destacades · Menú, capçalera i peu · Notícies · Preguntes freqüents
                        Tutorials · Missatges de contacte · Motius de contacte · Butlletí
Accés i RGPD (7)        Comptes d'administrador · Rols i permisos · Elements sense responsable · Registre d'activitat
                        Sol·licituds RGPD · Dades bloquejades · Missatges de contacte bloquejats
Configuració (6)        Ajustos · Textos legals · Tipus de soci · Tipus i preus de llicència
                        Importació de Cluber (prova) · Pantalles en construcció
```

**Després, fase B** (pantalles amb pestanyes; cada pestanya és una pantalla completa, com demana el propietari):

```
Persones (5)            Socis · Altes i sol·licituds [Altes | Canvis i baixes | Alta presencial]
                        Llicències [Llistat | Per confirmar | De la fitxa] · Carnets físics · Enllaços de convidat
Activitats (6)          Cursos i sortides · Passar llista · Catàleg i llocs [Catàleg | Llocs]
                        Titulacions [Homologacions | Importació] · Medi ambient [Resultats | Documents]
                        Informes d'activitats
Material (2)            Informes · Cost d'ús
Cobraments (5)          Quotes i impagats · Pagaments [Llistat | Per revisar] · Devolucions · Remeses i retornats
                        Mètodes, mandats i campanya
Tresoreria (4)          Comptes i saldos · Moviments · Conciliació [amb extracte] · Estructura
Despeses i ajuts (3)    Despeses [Nova | Sense factura] · Tancament de períodes · Calendari d'ajuts
Web pública (6)         Pàgines [Pàgines | Destacades] · Menú, capçalera i peu · Notícies · Ajuda [Preguntes | Tutorials]
                        Contacte [Missatges | Motius] · Butlletí
Accés i RGPD (6)        Comptes · Rols i permisos · Elements sense responsable · Registre
                        Sol·licituds RGPD i dades bloquejades · Missatges de contacte bloquejats
Configuració (5)        Ajustos · Textos legals · Tipus de soci i llicència · Importació de Cluber · En construcció
```

Resultat per perfil (entrades sense «Inici», abans → després de la fase B): Admin. 51 → 40; Tres. 29 → 23; Pres. 22 → 18; Secr. 15 → 11; Resp. cursos 12 → 10; Resp. web 7 → 6. Després d'aquest càlcul, l'ENC-002 (#895) hi afegeix **«Devolucions»** a Cobraments, just darrere de «Pagaments» (és una pantalla a part, no una pestanya: les pestanyes de «Remeses i retornats» són retorns del banc, no devolucions als pagadors). Només la veu qui té B5 (avui, el tresorer): +1 a les entrades del tresorer (23 → 24); la resta de perfils no canvia.

**El que s'ha construït a «Despeses i ajuts» i «Material»** (P-1126 A i P-1127 B, 22/12/2026) no és el que dibuixa aquest bloc: les entrades afegides després del mapa (ENC-009, ENC-022) es queden al menú, i només passen a pestanyes «Despeses» [Llistat | Nova | Sense factura] i «Tarifes i plantilles» [Cost d'ús | Centres i tarifes | Material típic].

### 7.3 Menú del soci: abans i després

**Abans:**
```
Barra:   Inici · Activitats · [Més] · Carnet · Quotes
Més:     El meu compte (Perfil, Seguretat i aparença) · Configuració (Com pago la quota, Mandat, Butlletí)
         Tràmits (Canvi de tipus, Baixa) · Documents (Titulacions, Factures) · Ajuda
```
**Després** (fase B; la fase A no toca el menú del soci, que ja és curt):
```
Barra:   Inici · Activitats · [Més] · Carnet · Quotes
Quotes:  pestanyes Quotes | Com pago | Mandat | Factures
Activitats: pestanyes Les meves activitats | Les meves titulacions
Més:     El meu compte (Perfil [dades, privacitat, pertinença: canvi de tipus i baixa, comunicacions], Seguretat i aparença)
         Ajuda
```
De cinc grups de «Més» a dos; el soci troba tot el que fa amb diners a «Quotes».

### 7.4 L'inici de cada perfil

- **Soci:** es queda. Hi afegim que «Què has de fer ara» cobreixi també els pagaments d'activitats (avui només quotes).
- **No soci amb compte:** «Què has de fer ara» amb les seves inscripcions a pagar i els certificats disponibles; «Fes-te soci» com a invitació, no com a única cosa de la pàgina.
- **Convidat, visitant:** es queden.
- **Administració (fase C):** una **cua de feina per perfil**, amb xifres que són enllaços a la llista filtrada i el mateix criteri de permisos que la pantalla de destí (com la safata «Per revisar», que ja ho fa). La llista és a cada fitxa de la secció 5 («Inici proposat»). El menú deixa de repetir-se a l'Inici: queden només la cua, el Dashboard i, sota, «Aparença» fora de la pàgina (al peu del menú lateral).

### 7.5 Esquema de les tres fases

```
Avui            Fase A (moure i reanomenar)       Fase B (pestanyes)             Fase C (inici per perfil)
8 grups,        9 grups de 2 a 9 entrades,        9 grups de 2 a 7 entrades,     cua de feina per perfil,
51 entrades     noms nets                         menys entrades, pestanyes      el menú no es repeteix a l'Inici
                PR petita per canvi, reversible   pantalles noves, tauler        pantalla nova, tauler
```

## 8. Com s'executa

Per ordre: primer el que és reversible i petit (PR `risc:baix`, una per canvi, amb captures a 1280 i 390 px), després el que necessita una pregunta al tauler.

### 8.1 PR de la fase A (moure, agrupar, reanomenar)

| Ordre | Canvi | Fitxers |
|---|---|---|
| 0 | «Les meves activitats» ensenya sempre l'enllaç al catàleg (avui només si no hi ha cap inscripció) | `activities/my_activities.html` |
| 1 | Defecte: l'Inici d'un compte amb només el Dashboard no diu «cap secció» | `accounts/admin_home.html` |
| 2 | Grup «Material» (informes i cost d'ús) | `navigation.py` |
| 3 | «Importació de titulacions» passa a «Activitats» | `navigation.py` |
| 4 | Diners en tres grups (Cobraments, Tresoreria, Despeses i ajuts); l'extracte bancari a Tresoreria; sense els prefixos «Tresoreria:» i «Pagaments:» | `navigation.py`, proves de text |
| 5 | «Enllaços de convidat» a «Persones»; «Seguretat i RGPD» passa a «Accés i RGPD» | `navigation.py` |
| 6 | «Tipus de soci» i «Llicències: tipus i preus» a «Configuració» | `navigation.py` |
| 7 | Noms que no es confonen: «Elements sense responsable», «Sol·licituds de canvi i baixa», «Llicències per confirmar (fitxa)» | `navigation.py`, proves de text |
| 8 | Grup «Socis» passa a «Persones» | `navigation.py` |

**Estat (19/12/2026):** la fase A és feta. Ordre 0 = T-DX-321; 1 = T-DX-314; 2 = T-DX-322; 3 = T-DX-323; 4 = T-DX-324; 5 = T-DX-325; 6 = T-DX-326; 7 = T-DX-327; 8 = T-DX-328 (a `docs/estat/DX.md` i al diari de construcció). Diferències respecte de la taula: «Departaments, centres de cost i comptes» es manté amb el seu nom (descriu més que «Estructura»); amb l'extracte bancari a «Tresoreria», a «Importacions» només quedava la prova de Cluber, i el grup d'una sola entrada es va treure: la prova és a «Configuració» com «Importació de Cluber (prova)»; el grup «Persones» es diu així al menú i al grup de la pantalla, però l'avantítol de cada pàgina continua sent el nom del mòdul («Socis», «Pagaments», «Tresoreria»). El menú d'administració queda en 9 grups (sense comptar «Inici» i «Dashboard»); la fase B (pestanyes) i la C (inici per perfil) tenen el sí del propietari des del 19/12/2026 (P-1120 A i P-1121 A; §8.4).

### 8.4 Fase B (pestanyes) i fase C (inici per perfil): una PR per grup

El propietari va dir que sí el 19/12/2026 (P-1120 A i P-1121 A): les entrades germanes passen a pestanyes d'una sola pantalla, **un grup cada vegada** i sense canviar cap permís; i l'Inici d'administració passa a tenir una cua de feina per perfil, començant per la secretaria i el tresorer. Una PR per grup, amb captures a 1280 i 390 px. El mecanisme és `TAB_SETS` a `apps/accounts/navigation.py` (sistema de disseny §6.1, «Pestanyes d'una entrada»): una entrada del menú, una pantalla completa per pestanya, la tira només amb les pestanyes dels permisos del compte.

| Ordre | Grup | Entrades que passen a pestanyes | Estat |
|---|---|---|---|
| 1 | Persones | «Altes i sol·licituds» (Altes · Canvis i baixes · Alta presencial); «Llicències» (Llistat · Per confirmar · Registres de la fitxa) | T-DX-331 |
| 2 | Cobraments | «Remeses i retornats» (Remeses · Retornats); «Mandats i campanya» (Mètodes i mandats · Campanya de mandats). «Pagaments» (Llistat · Per revisar) no passa a pestanyes: «Per revisar» és una zona del mateix llistat, no una pantalla | T-DX-332 |
| 3 | Web pública | «Pàgines i destacades» (Pàgines · Activitats destacades); «Ajuda de la web» (Preguntes freqüents · Tutorials); «Contacte» (Missatges · Motius) | T-DX-333 |
| 4 | Despeses i ajuts (P-1126 A, 22/12/2026) | «Despeses» (Llistat · Nova · Sense factura), amb el botó «Despesa nova» sota la tira per a qui en pot crear | T-DX-341 |
| 5 | Material (P-1127 B, 22/12/2026) | «Tarifes i plantilles» (Cost d'ús · Centres i tarifes · Material típic). Inventari, Material dels participants, Revisions i Informes es queden com a entrades | T-DX-342 |
| C | Inici d'administració | Cua de feina: secretaria i tresorer (T-DX-334); president, parcial (T-DX-335); després la resta de perfils, un a un | T-DX-334 (secretaria, tresorer i els comptadors de pagaments de l'administrador); T-DX-335 (president: altes i canvis, encara amb targetes); T-DX-337 (secretaria: homologacions pendents, comptador d'ENC-014); T-DX-338 (tresorer: socis impagats, línies sense conciliar i remeses per enviar, comptadors d'ENC-014); la web espera una xifra que sigui feina (pàgines a revisió, quan la llista les mostri); la resta, pendent |

### 8.2 PR de la part visual del document del propietari (punt 3 de les respostes)

| Lletra | Canvi | Fitxers |
|---|---|---|
| a | Matriu de permisos: la cel·la «Sí» amb color i icona (p. 12) | `permission_matrix.html`, `matriu.css` |
| b | Inici d'administració: enllaços com a botons i «Aparença» fora del final (p. 4) | `admin_home.html`, `_admin_nav.html` |
| c | Ressaltar l'element al qual porta un avís o un enllaç (p. 1 i 6): peça nova al sistema de disseny | `design-system.md`, un CSS, un JS petit |
| d | El menú del carnet amb un sol element porta directament a la pàgina (p. 15) | `members/_ramillete.html` |
| e | Marca de versió (commit curt i data) al peu, només a la demo i al staging | `base.html`, context processor |

### 8.3 Al tauler (A a D, amb recomanació)

Només les peticions que canvien permisos, dades o regles del pla; no s'ha de construir res fins que contestin.

| ID | Pregunta | Recomanació |
|---|---|---|
| P-1120 | La fase B: pestanyes en una pantalla (pantalles noves, sense canviar cap permís) | A: sí, per ordre Persones, Cobraments, Web; una pantalla cada vegada |
| P-1121 | La fase C: inici amb cua de feina per perfil | A: sí, començant per secretaria i tresorer |
| P-1122 | Que la junta tingui el Dashboard (avui no el té) | A: sí, només lectura |
| P-1123 | Que els no socis amb compte vegin «Què has de fer ara» i «Els meus pagaments» | A: sí (és la mateixa pantalla amb un altre filtre) |
| P-1124 | Que la secretaria vegi «Enllaços de convidat» (avui només l'administrador) | A: sí (és qui els envia) |

## 9. Referència visual

La galeria v19 és la referència de com es veu cada pantalla citada. Algunes que importen per a aquesta proposta (administració): `socis-admin-menu-agrupat` i `socis-admin-carril-desplegat` (el menú actual), `tresoreria-conciliacio` (el botó d'importar), `seguretat-permisos-matriu` (la matriu), `activitats-activitats-llistat`, `pagaments-pagaments` i `web-admin-editor-pagines`. Les captures noves de cada PR es posen al diari de construcció.

