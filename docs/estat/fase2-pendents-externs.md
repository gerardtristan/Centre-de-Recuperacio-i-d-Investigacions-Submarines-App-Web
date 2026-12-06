# Fase 2: preguntes que esperen algú de fora del projecte

Respostes provisionals del propietari del 23/11/2026 ([105](../decisions/105-respostes-del-propietari-a-les-preguntes-per-al-pilot-del-23-11-2026.md)), de la 104, del 27/11/2026 (108) i del 06/12/2026 ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) que només falta confirmar per escrit. Ja estan construïdes així, però no s'encén res a producció fins a la confirmació. Cada pregunta continua oberta a [`pendents.md`](../decisions/pendents.md), on hi ha el detall. Es fa servir el mateix format que a [la fase 1](fase1-pendents-externs.md).

Abans d'enviar res: cap dada personal (ni noms de socis, ni IBAN, ni exportacions reals).

## Què queda per tancar la fase 2 (represa, 06/12/2026)

El projecte es va reprendre el 05/12/2026 (pausa del 30/11: [`pausa-2026-11-30-pilot.md`](pausa-2026-11-30-pilot.md)). `master` té el lot 3 de la web (#637, amb la revisió de l'excepció de client, #638) i el menú i el peu públics de DISSENY (#636, #641). L'estat de cada tasca és a la fila del seu mòdul (`M02.md`, `M03.md`, `M06.md`, `M07.md`, `M08.md`, `M09.md`, `M00.md`); aquí només hi ha el resum de qui ha de fer què.

**La prova d'acceleració (089, interruptors D1 a D6) i la decisió [100](../decisions/100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md) valen fins al final de la fase 2: en acabar-la, el propietari les ha de tornar a decidir** (si no diu res, D4 torna a la [098](../decisions/098-risc-alt-nomes-amb-el-si-escrit-del-propietari.md)).

| Mòdul | Què queda | Qui ho fa |
|---|---|---|
| 00 | T-RP-02c (tancar les sessions en assignar qualsevol rol; P-330 C, [109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)) | PILOT (torn del nucli) |
| 01 (de la 108) | T-M01-54 (entrar amb Google) i T-M01-55 (clau d'accés), a `master` (#644) i apagades; P-790 a P-794 respostes ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)). Queda la T-M01-55c (P-792 B: la clau d'accés amb verificació compta com a doble factor), torn del nucli. Per encendre-les a producció cal el client de Google (variables d'entorn sense valor al repositori) i el sí del propietari | PILOT (T-M01-55c); propietari (sí per encendre-les) |
| 02 | T-M02-21: la safata d'avisos de l'app (espera un centre d'avisos: mòdul 10, fora de la fase 2) | DISSENY i mòdul 10 |
| 02 | T-M02-31: la importació de titulacions des de Cluber | Junta i secretaria (Q-23, la mostra de dades) |
| 02 | T-M02-20: les fotos de les sortides de medi ambient, apagades; T-M02-57: l'autor «C.R.I.S.» quan no se sap i l'autor a les fotos d'activitats que dona el 02 (P-41, resposta provisional del propietari, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | Un carril (T-M02-57); junta (confirmar la P-41) |
| 02, 03, 06 i 09 | Guies en esborrany, pendents de la revisió de qui les fa servir: T-M02-27, T-M03-21, T-M06-18, T-M09-24 i T-M09A-14 (llista i enllaços a [Guies en esborrany](#guies-en-esborrany)) | Cada responsable |
| 03 | T-M03-14: l'avís de revisions a l'app (espera el lloc d'avisos de l'administració); T-M03-11, el càrrec del lloguer, apagat (P-531 A, resposta provisional del propietari, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md): cap devolució automàtica, com és construït) | DISSENY i mòdul 10; tresorer (confirmar la P-531) |
| 07 | Plantilles dels blocs que queden (T-M07-19: Mitjans, #642, i Dades del club, #643, amb l'estat buit de CA-M07-04), treure les pantalles «En construcció» de la web (T-M07-16), wireframes de les pàgines públiques (T-M07-01), miniatura real al selector de fotos (T-DX-180), menú del peu a l'administració (T-DX-171), plegable de la baixa (T-DX-190), `htmx-config` sense estils en línia i treure'n l'empremta de la CSP (T-DX-185), entrada de menú de les destacades (T-DX-165) | DISSENY |
| 07 | T-M07-36e: la casella per dir que no al formulari de crear el compte (P-693), després de la #644; T-M07-39: el menú «Activitats» cap a `/activitats/` i l'àncora del bloc de títol (P-751 B i P-720 A, provisionals fins que la junta ho vegi) | PILOT (la 36e, torn del nucli) |
| 07 | Canvis de les respostes provisionals del 06/12/2026 ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)): T-M07-40 (crèdit «Foto: C.R.I.S.» i crèdit als blocs d'imatge i de galeria, P-41), T-M07-41 (text per defecte de l'avís de YouTube, P-574), T-M07-42 (excepció de client limitada als últims 12 mesos, com a ajust, P-710), T-M07-43 (benvinguda sense ofertes ni preus, P-770; torn del nucli) i T-M07-44 (`Range` i 206 a `website:media`, P-774) | Altres carrils (la 43, torn del nucli) |
| 07 | Encendre a producció la portada (P-772), l'excepció de client (P-710), la benvinguda i el seguiment (P-770), el vídeo propi (P-687, P-774) i YouTube (P-574): totes amb resposta provisional del propietari, menys la P-687 i la P-774 | Junta, gestoria i equip (vegeu la taula de preguntes) |
| 08 | T-M08-01 (wireframes dels cinc panells; encara sense tasca T-DX) i T-M08-11 (gràfics amb taula alternativa, amb la T-DX-115 Parrilla) | DISSENY; després el PILOT, la plantilla del dashboard |
| 09 | T-M09-32 feta (#637); la P-592 és provisional (C, ratificada el 06/12/2026, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | Tresorer (confirmar-la) |
| Tots | Cap cobrament real fins al banc i el proveïdor (nivells 1 i 2 de producció): es continua amb el proveïdor i el banc ficticis (092). Cap importació real de Cluber (Q-23) sense el sí del propietari ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | Banc i proveïdor de pagaments (P-44, P-45); junta i secretaria (Q-23); propietari (sí a la importació) |

## Preguntes obertes principals, per qui respon

El detall és a [`pendents.md`](../decisions/pendents.md) i les opcions, al [tauler](../decisions/tauler-preguntes.yml). El 06/12/2026 el propietari va respondre P-330, P-693, P-707, P-720, P-751, P-772, P-773, P-775, P-790 a P-794, P-800, P-801 i P-810 ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)): ja són a «Resolts». El mateix dia va donar una resposta provisional a P-41, P-574, P-624, P-592, P-531, P-710, P-770 i Q-14 ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)): continuen obertes fins que les confirmi qui diu la taula, i són a la taula de respostes provisionals de sota.

| Qui | Preguntes |
|---|---|
| **Propietari** | Tornar a decidir la 089 i la 100 en acabar la fase 2. El «fusiona» de la **#658** (les regles del pla que canvia la 109: CA-05.1 de la spec 00 i, al 07, CA-M07-10, `MenuItem` i el bloc `heading`) |
| **Junta** | **Q-23**: la mostra de dades de Cluber (no es pot respondre des d'aquí; dades inventades mentrestant). Confirmar per escrit les respostes provisionals del propietari **P-41** (fotos), **P-574** (avís de YouTube), **P-624** (adreces d'una persona per a l'RGPD del 07), P-720, P-751, P-772 i P-773 (taula de sota) |
| **Tresorer** | Confirmar per escrit les respostes provisionals del propietari **P-592** (C: la factura a una empresa és del club) i **P-531** (A: cap devolució automàtica d'un lloguer pagat) |
| **Gestoria** | Confirmar per escrit les respostes provisionals del propietari **P-710** (excepció de client, 12 mesos), **P-770** (benvinguda informativa i seguiment només als subscrits) i **Q-14** (6 anys, P-412) |
| **Banc i proveïdor de pagaments** | **P-44** i **P-45** (no es poden respondre des d'aquí; proveïdor i banc ficticis mentrestant, 092) |
| **Equip** | **P-774**: provar el vídeo propi en un iPhone real, al servidor de proves del portàtil, abans d'encendre'n la pujada (P-687), després de la T-M07-44 (`Range`) |

## Respostes provisionals que només falta confirmar

| Qui respon | Pregunta | Resposta provisional | Què queda apagat o pendent fins a la confirmació |
|---|---|---|---|
| Secretaria (amb la FECDAS) | P-444: quin model de fitxer vol la FECDAS per tramitar les llicències (columnes i ordre)? | Un CSV provisional (UTF-8, «;») amb cognoms, nom, data de naixement, tipus de llicència, categoria i inici; cap document ni dada de contacte. Quan la secretaria porti el model, es fa servir aquest (C) | La tramitació real a producció |
| Secretaria | P-446: una llicència «pendent de confirmar» compleix el requisit «llicència vigent» d'una activitat? | No. En mode d'avís, la persona s'inscriu i surt marcada; en mode de bloqueig, no s'hi pot inscriure | Obrir el 02 a producció |
| Junta | P-448: quines quotes de soci surten a la pàgina pública de llicències? | Tots els tipus de soci actius amb la seva quota vigent, de més barat a més car | La pàgina pública de llicències (apagada) |
| Junta | P-458: text de la casella «Soc major d'edat» dels convidats | La proposta, com a text legal editable | Cap versió publicada a producció: les inscripcions de convidats es rebutgen |
| Junta (i gestoria, per al termini) | P-486: a qui arriben els missatges de contacte de la web i quant temps es guarden | Tots a la Secretaria; els tancats s'esborren 6 mesos després (tots dos són ajustos) | El formulari de contacte (`website.contact_enabled`, apagat) |
| Gestoria (Q-14) | P-412: el termini de bloqueig de les dades personals dels registres econòmics | 6 anys (Codi de comerç, art. 30), al codi (variable d'entorn), canviable només amb una decisió (105; ratificat el 06/12/2026, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | L'anonimització d'aquests registres |
| Gestoria | P-425: quant temps es guarda la foto del carnet d'una titulació i amb quina base s'envia a la FECDAS | 3 mesos (ajust VC-57); la base és la petició del mateix soci (104) | Les fotos de titulacions (VC-56, apagat) |
| Junta i tresorer | P-426: el curs de primera estrella ja inclou la primera llicència? | Sí per defecte, configurable a cada versió de preu (104) | — |
| Tresorer | P-427: preu i departament de les tramitacions a la federació | Gratuïtes de moment (preu 0, VC-59 apagat) (104) | Cobrar les tramitacions |
| Assessor de protecció de dades | P-416: les notes de l'administració a l'exportació RGPD | Com s'ha construït | `GDPR_ADMIN_NOTES_EXPORT_ENABLED`, apagat a producció fins a la confirmació i el sí escrit del propietari |
| Assessor de protecció de dades | P-418: com es lliura l'exportació d'un menor de 14 anys | Fora de la plataforma; la plataforma només registra la petició | — |
| Assessor de protecció de dades | P-420: les referències dels pagaments d'una persona esborrada | Es queden en clar; només el nom i el document es bloquegen | El nivell 2 (revisió RGPD, H1) |
| Junta | P-751 i P-720: «Activitats» i les àncores del menú de la web | El menú «Activitats» porta a la llista del 02 (`/activitats/`) i la galeria de cartells es queda a `/galeria-d-activitats/`; «Qui som», «Serveis» i «On som» porten a la seva secció de la portada ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)) | Res: la web pública encara no és oberta (T-M07-39) |
| Junta | P-772: qui veu la portada pública a `/` i quina pàgina és | Qui té sessió veu l'àrea del soci; qui no en té, la pàgina publicada amb la plantilla «Portada» ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)) | `website.public_home_enabled`, apagat |
| Junta | P-773: què pot fer qui té WP1a o WP1b «per pàgina» | Només les pàgines assignades; crear pàgines, les destacades i els blocs compartits demanen l'abast «Sí» ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)) | Res: ningú no té l'abast «per pàgina» a la matriu inicial |
| Junta | P-41: fotos i drets d'imatge | Les fotos del club segons la 107; autor i permís registrats a cada foto publicada; si l'autor no se sap, el crèdit és «Foto: C.R.I.S.»; el consentiment de qui hi surt, per la 107 ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | `website.public_images_enabled` i `activities.environment_photos_enabled`, apagats (T-M07-40 i T-M02-57, per fer) |
| Junta | P-574: text de l'avís abans de carregar un vídeo de YouTube | «En prémer, es carrega el vídeo des de YouTube (Google), que pot desar galetes i saber que l'has vist.», text editable ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | `website.youtube_enabled`, apagat (T-M07-41, per fer) |
| Junta | P-624: quines adreces són d'una persona per a l'RGPD del 07 | A, com està (108; ratificada el 06/12/2026, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | El contacte i el butlletí a producció |
| Tresorer | P-592: de qui és el PDF d'una factura a una empresa | C, com està: del club, obert només amb MG9 (108; ratificada el 06/12/2026, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | — (fet a la T-M09-32) |
| Tresorer | P-531: un càrrec de lloguer pagat quan es cancel·la l'assignació | A: cap devolució automàtica; el tresorer la decideix amb el 05b ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | `equipment.rental_charges_enabled`, apagat |
| Gestoria | P-710: l'excepció de client de l'art. 21.2 LSSI | Socis i qui ha pagat una activitat, un curs o una llicència en els últims 12 mesos (ajust), amb la casella per dir que no i la baixa d'un clic ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | `website.client_exception_enabled`, apagat (T-M07-42, per fer) |
| Gestoria | P-770: la benvinguda i el seguiment per fer-se soci | La benvinguda, un sol correu informatiu del compte sense ofertes ni preus; el seguiment, només als subscrits al butlletí ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | `website.join_emails_enabled`, apagat (T-M07-43, per fer) |
| Informàtica | P-474: l'extensió `btree_gist` a la base de dades de producció | Qui administra la base de dades l'activa a mà abans de migrar `equipment/0009` (checklist, A8) | El desplegament d'aquesta migració |

## Guies en esborrany

Les han de llegir els responsables de cada àrea abans de donar-les per bones ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)). Fins llavors es queden en esborrany (ho diu l'«Estat» de dalt de cada guia).

| Tasca | Guia | Qui l'ha de llegir |
|---|---|---|
| T-M02-27 | [Guia del responsable de cursos i sortides i de l'instructor](../guies/guia-activitats.md) | Responsable de cursos i sortides |
| T-M03-21 | [Guia del responsable de material](../guies/guia-material.md) | Responsable de material |
| T-M06-18 | [Guia de la secretaria: llicències federatives](../guies/guia-secretaria-llicencies.md) | Secretaria |
| T-M09-24 | [Guia del tresorer: despeses, marges, tancaments i factures](../guies/guia-despeses-i-marges.md) | Tresorer |
| T-M09A-14 | [Guia d'ajuts per al tresorer i la junta](../guies/guia-ajuts.md) | Tresorer i junta |
