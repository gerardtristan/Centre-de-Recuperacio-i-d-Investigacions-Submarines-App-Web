# Mancances: el que l'app necessita i encara no té

Comparació del [catàleg](cataleg.md) (el que hi ha a `master` el 19/12/2026, `34e94f4b`) amb el [pla](../planning.md), les [preguntes obertes](../decisions/pendents.md), el document del propietari «Problemes Plataforma CRIS» (resumit a la [decisió 126](../decisions/126-respostes-del-propietari-del-18-12-2026-p-1100-a-p-1115.md) i al [mapa de funcions](../plans/mapa-funcions-per-perfil.md#65-les-peticions-del-document-problemes-plataforma-cris)), el mapa de funcions per perfil i el que fa avui Cluber ([arquitectura, §9.1](../arquitectura-integracions.md)).

**Prioritats.** **Bloqueja deixar Cluber**: sense això no es pot passar a producció completa (nivell 2, decisions 014 i 025). **Important**: algú del club ho necessita per fer la seva feina a l'app. **Millora**: fa la feina més fàcil o és per més endavant.

**Un patró que cal saber.** Diverses tasques del pla consten com a «feta» a [`docs/estat/`](../estat/README.md) perquè el **servei** (la lògica, provada) és fet, però **ningú no ha fet la pantalla** i cap tasca no la demana. És el cas de les devolucions, la llista d'espera, l'inventari i els préstecs de material, la cancel·lació d'una llicència i diverses funcions del 09. Aquí surten com a mancances i a [Encàrrecs](encarrecs.md) hi ha la feina per fer-les.

## Bloqueja deixar Cluber

| # | Què falta | Per què cal (qui) | D'on surt | Com s'hauria de fer |
|---|---|---|---|---|
| MAN-01 | **Servidor de producció**: instal·lació, còpies i restauració, seguiment d'errors, monitoratge, dos usuaris de base de dades i l'extensió `btree_gist` | Tothom: avui l'app només corre en local i al servidor de proves del portàtil | [Checklist](../checklist-produccio.md), portes 0 a 2; E4b i P-80 a [M00](../estat/M00.md); P-474 | Ho decideix i ho encarrega el propietari (Hetzner i Coolify ja són a l'[arquitectura](../arquitectura-integracions.md)). No és feina de cap sessió de codi |
| MAN-02 | **Banc i proveïdor de pagaments reals**: avui targeta i Bizum són del proveïdor de proves i les remeses i els extractes, del banc de proves | Tresorer: cobrar quotes, inscripcions i llicències | P-44, P-45 ([fase 1, pendents externs](../estat/fase1-pendents-externs.md)); decisió 092 | Respostes del banc i de PaynoPain. Després, les tasques fetes en branques que els esperen (T-M05a-23, T-M05a-26, T-M05a-27, T-M05b-24) |
| MAN-03 | **Autorització de la junta** per als dos nivells de producció, amb el text del mandat, l'identificador de creditor i els països de l'IBAN | Junta, tresorer | Decisions 025 i 042; T-M05a-01; P-21, P-24, P-123 | Junta i banc. Quan es prepari el nivell 1, el propietari també ha de tornar a decidir la prova d'acceleració ([fase 2, pendents externs](../estat/fase2-pendents-externs.md)) |
| MAN-04 | **Importació final de Cluber**: el servei és fet (T-M01-25 i T-M01-25b), però no hi ha cap pantalla per llançar-la (T-M05a-20) i encara falten dades de Cluber | Secretaria i administrador: passar els socis, les quotes, els carnets i les llicències d'un sol cop | [Arquitectura, §9.1](../arquitectura-integracions.md); [M01](../estat/M01.md); P-62; decisió 115, punt 6 | [ENC-001](encarrecs.md#enc-001): la pantalla, apagada i provada amb dades inventades. La importació real, només a producció, amb còpies i el sí del propietari |
| MAN-05 | **Devolucions sense pantalla**: tornar diners d'un pagament (B5), i les propostes de devolució que creen la cancel·lació d'una inscripció o d'una llicència | Tresorer: avui no pot tornar els diners d'una activitat cancel·lada | T-M05b-13, T-M02-15, T-M06-12; el 05b ha d'estar «acabat i provat» (014) i les devolucions en són part ([arquitectura, §9.1](../arquitectura-integracions.md)) | [ENC-002](encarrecs.md#enc-002), amb el proveïdor de proves; P-229 i P-251 per encendre-ho a producció |
| MAN-06 | **Correu de producció**: el domini cris1954.cat autenticat a Brevo (SPF i DKIM) | Tothom: altes, rebuts, avisos previs, recordatoris | Checklist G1 (#807); decisió 116 | Propietari, amb els passos de la checklist |
| MAN-07 | **Textos que han d'aprovar la junta i el tresorer**: recordatoris de la quota, mandat i correu de la campanya | Socis: és el que rebran | T-M01-18b, T-M05a-01 ([fase 1, pendents externs](../estat/fase1-pendents-externs.md#junta)) | Junta i tresorer |
| MAN-08 | **Proves en mòbils reals i revisió amb lector de pantalla** | Socis amb mòbil; accessibilitat | T-F1-02, T-M01-21b, T-M01-28b, T-M05a-18b; P-284, P-301 | Les fa el propietari, al [servidor de proves del portàtil](../guies/servidor-de-proves-al-portatil.md) |

## Important

| # | Què falta | Per què cal (qui) | D'on surt | Com s'hauria de fer |
|---|---|---|---|---|
| MAN-09 | **Avisos dins l'app**: cap tasca no crea la safata, i quatre funcions l'esperen (avís de renovació, avís de la campanya de mandats, avisos d'activitats, revisions del material) | Socis, secretaria, responsable de material: avui tot va només per correu | T-M01-43c, T-M05a-13e, T-M02-21, T-M03-14; [mapa, §6.4](../plans/mapa-funcions-per-perfil.md#64-funcions-que-falten) | Pregunta nova **P-1200**; si es tria A, [ENC-003](encarrecs.md#enc-003) i [ENC-004](encarrecs.md#enc-004) |
| MAN-10 | **Llista d'espera**: moure gent i oferir una plaça (AC16); el servei és fet | Responsable de cursos i sortides: omplir les places que es buiden | T-M02-12b ([M02](../estat/M02.md)) | [ENC-005](encarrecs.md#enc-005) |
| MAN-11 | **Material (03)**: inventari de peces, assignar, lliurar i retornar, revisions i llista de lloguer per centre; els serveis són fets | Responsable de material: avui només té informes | T-M03-03, T-M03-08, T-M03-09, T-M03-10, T-M03-14 ([M03](../estat/M03.md)) | [ENC-006](encarrecs.md#enc-006), en PR petites |
| MAN-12 | **Cancel·lar una llicència** des de l'administració; el servei és fet | Secretaria (i el tresorer, per la devolució) | T-M06-12 ([M06](../estat/M06.md)); [mapa, §6.4](../plans/mapa-funcions-per-perfil.md#64-funcions-que-falten) | [ENC-007](encarrecs.md#enc-007) |
| MAN-13 | **Dades inicials de les llicències** (sis tipus, recàrrec, obertura de la temporada l'1/12, format del carnet) i **llicència d'un dia** | Secretaria: sense, cal crear cada tipus a mà | T-M06-21, que no consta a l'estat ni té codi (`card_format` no existeix); decisió 058 | Pregunta nova **P-1201** (la llicència d'un dia, encesa o no); [ENC-008](encarrecs.md#enc-008) |
| MAN-14 | **Pantalles del 09**: categories i proveïdors de despesa, altres ingressos (patrocinis, donatius), repartir una despesa entre activitats, informe per departament amb CSV i hores de voluntariat; els serveis són fets | Tresorer i junta: el marge i la justificació d'ajuts per departament | T-M09-03, T-M09-07, T-M09-08, T-M09-14, T-M09-17 ([M09](../estat/M09.md)) | [ENC-009](encarrecs.md#enc-009) |
| MAN-15 | **Facturació**: el servei i les factures del soci són fets, però és apagada | Tresorer; socis i empreses que demanin factura | P-02, P-47 (IVA i Verifactu) | Resposta del propietari (el club no té gestoria, 115); no cal cap encàrrec fins llavors |
| MAN-16 | **Un no soci amb compte no veu els seus pagaments** ni «Què has de fer ara» | No socis que paguen cursos | P-1123 (oberta per DISSENY); [mapa, §3.2](../plans/mapa-funcions-per-perfil.md#32-no-soci-amb-compte) | Espera la P-1123; si es tria A, ho fa DISSENY |
| MAN-17 | **La secretaria no pot enviar enllaços de convidat** (només l'administrador) | Secretaria: inscriu els qui no són socis | P-1124 | Espera la P-1124 (una fila de la matriu) |
| MAN-18 | **Corregir un pagament registrat a mà per error** | Tresorer | P-12c a [M04](../estat/M04.md); P-333 | Espera el tresorer |
| MAN-19 | **Guies per a cada responsable**, en esborrany | Cada responsable, per aprendre a fer servir l'app | T-M02-27, T-M03-21, T-M06-18, T-M09-24, T-M09A-14 ([guies en esborrany](../estat/fase2-pendents-externs.md#guies-en-esborrany)) | Les ha de llegir cada responsable; s'han de completar amb les pantalles de MAN-10 a MAN-14 quan existeixin |
| MAN-20 | **Protocol de menors** i dades del representant | Secretaria; socis menors | P-33, H5 de la checklist; T-M01-44 | La junta aprova el protocol (esborrany a `docs/protocols/`) |

## Millora

| # | Què falta | Per què cal (qui) | D'on surt | Com s'hauria de fer |
|---|---|---|---|---|
| MAN-21 | **Pantalles amb pestanyes** (fase B) i **inici amb la cua de feina de cada perfil** (fase C) | Tresorer, president i administrador tenen menús de més de 20 entrades | P-1120, P-1121; [mapa, §7](../plans/mapa-funcions-per-perfil.md#7-proposta-de-reestructuració) | Espera les P-1120 i P-1121 (DISSENY) |
| MAN-22 | **La junta no té el Dashboard** | Junta | P-1122 | Espera la P-1122 |
| MAN-23 | **Ordenar i amagar blocs del dashboard** | Junta, responsables | P-647 | Espera la P-647 |
| MAN-24 | **Entrar sense contrasenya**: enllaç pel correu, Google, claus d'accés (fets, apagats) | Socis | P-707; el client de Google; decisió 108 | El propietari decideix quan s'encenen |
| MAN-25 | **Wireframes de les pàgines públiques** (portada, activitats, ajuda) | Responsable de la web | T-M07-01b ([M07](../estat/M07.md)) | Ja és una tasca de DISSENY, per fer |
| MAN-26 | **Botiga**: avui el menú de la web de Cluber enllaça tres botigues | Club | P-722; mòdul 13 (fora d'abast) | Res ara |
| MAN-27 | **Mòduls 10, 11 i 12** (missatges i xat per activitat, Departament d'Història, avatars i bitàcola) | Socis, Departament d'Història | [Pla, estat](../planning.md#estat) | Després de la fase 2 |
| MAN-28 | **La revisió de les portes del nivell 2 és del 17/11/2026** i ja no és certa en part: F1 (sitemap i robots) i F3 (preguntes freqüents) ara tenen codi | Qui prepari el nivell 2 | [`portes-nivell-2.md`](../estat/portes-nivell-2.md) | [ENC-010](encarrecs.md#enc-010) |

## Ja resolt del document «Problemes Plataforma CRIS»

Fet a `master` entre el 16 i el 19/12/2026 (vegeu l'[historial](historial.md)): cap menú a l'entrada, «Per revisar» sense zeros i amb ressaltat, revisar un pagament, botó de pagament a mà, lloc amb ubicació i centre, preu per sortida al centre, enllaços com a botons, fitxa resumida del participant, acceptar requisits, catàleg amb nivells i requisits acumulables, medi ambient repensat, informació d'una alta, no socis a la tresoreria (només lectura), crear administradors i instructor obligatori, matriu amb color, web viva a la demo, blocs nous de l'editor, «Què has de fer ara» clicable, sortir d'una activitat i titulacions declarades pel soci. Queden: les pestanyes (MAN-21) i els fitxers adjunts d'una alta (P-1115, decidit sense adjunts).
