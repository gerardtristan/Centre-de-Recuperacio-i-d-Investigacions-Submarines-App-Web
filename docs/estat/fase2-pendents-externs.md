# Fase 2: preguntes que esperen algú de fora del projecte

Respostes provisionals del propietari del 23/11/2026 ([105](../decisions/105-respostes-del-propietari-a-les-preguntes-per-al-pilot-del-23-11-2026.md)) i de la 104 que només falta confirmar per escrit. Ja estan construïdes així, però no s'encén res a producció fins a la confirmació. Cada pregunta continua oberta a [`pendents.md`](../decisions/pendents.md), on hi ha el detall. Es fa servir el mateix format que a [la fase 1](fase1-pendents-externs.md).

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
| 02 | T-M02-20: les fotos de les sortides de medi ambient, apagades | Junta (P-41) |
| 02, 03, 06 i 09 | Guies en esborrany, pendents de la revisió de qui les fa servir: T-M02-27 (responsable de cursos i sortides), T-M03-21 (responsable de material), T-M06-18 (secretaria), T-M09-24 (tresorer) i T-M09A-14 (tresorer i junta) | Cada responsable |
| 03 | T-M03-14: l'avís de revisions a l'app (espera el lloc d'avisos de l'administració); T-M03-11, el càrrec del lloguer, apagat | DISSENY i mòdul 10; tresorer i junta (P-531) |
| 07 | Plantilles dels blocs que queden (T-M07-19: Mitjans, #642, i Dades del club, #643, amb l'estat buit de CA-M07-04), treure les pantalles «En construcció» de la web (T-M07-16), wireframes de les pàgines públiques (T-M07-01), miniatura real al selector de fotos (T-DX-180), menú del peu a l'administració (T-DX-171), plegable de la baixa (T-DX-190), `htmx-config` sense estils en línia i treure'n l'empremta de la CSP (T-DX-185), entrada de menú de les destacades (T-DX-165) | DISSENY |
| 07 | T-M07-36e: la casella per dir que no al formulari de crear el compte (P-693), després de la #644; T-M07-39: el menú «Activitats» cap a `/activitats/` i l'àncora del bloc de títol (P-751 B i P-720 A, provisionals fins que la junta ho vegi) | PILOT (la 36e, torn del nucli) |
| 07 | Encendre a producció la portada (P-772, resposta provisional del propietari), l'excepció de client (P-710), la benvinguda i el seguiment (P-770), el vídeo propi (P-687, P-774) i YouTube (P-574) | Junta, gestoria i equip (vegeu la taula de preguntes) |
| 08 | T-M08-01 (wireframes dels cinc panells; encara sense tasca T-DX) i T-M08-11 (gràfics amb taula alternativa, amb la T-DX-115 Parrilla) | DISSENY; després el PILOT, la plantilla del dashboard |
| 09 | T-M09-32 feta (#637); la P-592 és provisional | Tresorer (confirmar-la) |
| Tots | Cap cobrament real fins al banc i el proveïdor (nivells 1 i 2 de producció) | Banc i proveïdor de pagaments (P-44, P-45) |

## Preguntes obertes principals, per qui respon

El detall és a [`pendents.md`](../decisions/pendents.md) i les opcions, al [tauler](../decisions/tauler-preguntes.yml). El 06/12/2026 el propietari va respondre P-330, P-693, P-707, P-720, P-751, P-772, P-773, P-775, P-790 a P-794, P-800, P-801 i P-810 ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)): ja són a «Resolts».

| Qui | Preguntes |
|---|---|
| **Propietari** | Tornar a decidir la 089 i la 100 en acabar la fase 2. El «fusiona» de la **#658** (les regles del pla que canvia la 109: CA-05.1 de la spec 00 i, al 07, CA-M07-10, `MenuItem` i el bloc `heading`) |
| **Junta** | **Q-23**: la mostra de dades de Cluber. **P-41**: fotos i drets d'imatge. Veure les respostes provisionals del propietari P-720, P-751, P-772 i P-773 (taula de sota). **P-574**: text de l'avís abans de carregar un vídeo de YouTube. **P-624** (amb el responsable del projecte): quines adreces són d'una persona per a l'RGPD del 07 |
| **Tresorer** | **P-592**: de qui és el PDF d'una factura a una empresa (provisional C). **P-531** (amb la junta): un càrrec de lloguer pagat quan es cancel·la l'assignació |
| **Gestoria** | **P-710** i **P-770**: l'excepció de client de l'art. 21.2 LSSI i la benvinguda i el seguiment, són comunicació comercial? **Q-14**: termini legal per anonimitzar els registres econòmics (P-412) |
| **Banc i proveïdor de pagaments** | **P-44** i **P-45** |
| **Equip** | **P-774**: provar el vídeo propi en un iPhone real abans d'encendre'n la pujada (P-687). |

## Respostes provisionals que només falta confirmar

| Qui respon | Pregunta | Resposta provisional | Què queda apagat o pendent fins a la confirmació |
|---|---|---|---|
| Secretaria (amb la FECDAS) | P-444: quin model de fitxer vol la FECDAS per tramitar les llicències (columnes i ordre)? | Un CSV provisional (UTF-8, «;») amb cognoms, nom, data de naixement, tipus de llicència, categoria i inici; cap document ni dada de contacte. Quan la secretaria porti el model, es fa servir aquest (C) | La tramitació real a producció |
| Secretaria | P-446: una llicència «pendent de confirmar» compleix el requisit «llicència vigent» d'una activitat? | No. En mode d'avís, la persona s'inscriu i surt marcada; en mode de bloqueig, no s'hi pot inscriure | Obrir el 02 a producció |
| Junta | P-448: quines quotes de soci surten a la pàgina pública de llicències? | Tots els tipus de soci actius amb la seva quota vigent, de més barat a més car | La pàgina pública de llicències (apagada) |
| Junta | P-458: text de la casella «Soc major d'edat» dels convidats | La proposta, com a text legal editable | Cap versió publicada a producció: les inscripcions de convidats es rebutgen |
| Junta (i gestoria, per al termini) | P-486: a qui arriben els missatges de contacte de la web i quant temps es guarden | Tots a la Secretaria; els tancats s'esborren 6 mesos després (tots dos són ajustos) | El formulari de contacte (`website.contact_enabled`, apagat) |
| Gestoria (Q-14) | P-412: el termini de bloqueig de les dades personals dels registres econòmics | 6 anys, al codi (variable d'entorn), canviable només amb una decisió | L'anonimització d'aquests registres |
| Gestoria | P-425: quant temps es guarda la foto del carnet d'una titulació i amb quina base s'envia a la FECDAS | 3 mesos (ajust VC-57); la base és la petició del mateix soci (104) | Les fotos de titulacions (VC-56, apagat) |
| Junta i tresorer | P-426: el curs de primera estrella ja inclou la primera llicència? | Sí per defecte, configurable a cada versió de preu (104) | — |
| Tresorer | P-427: preu i departament de les tramitacions a la federació | Gratuïtes de moment (preu 0, VC-59 apagat) (104) | Cobrar les tramitacions |
| Assessor de protecció de dades | P-416: les notes de l'administració a l'exportació RGPD | Com s'ha construït | `GDPR_ADMIN_NOTES_EXPORT_ENABLED`, apagat a producció fins a la confirmació i el sí escrit del propietari |
| Assessor de protecció de dades | P-418: com es lliura l'exportació d'un menor de 14 anys | Fora de la plataforma; la plataforma només registra la petició | — |
| Assessor de protecció de dades | P-420: les referències dels pagaments d'una persona esborrada | Es queden en clar; només el nom i el document es bloquegen | El nivell 2 (revisió RGPD, H1) |
| Junta | P-751 i P-720: «Activitats» i les àncores del menú de la web | El menú «Activitats» porta a la llista del 02 (`/activitats/`) i la galeria de cartells es queda a `/galeria-d-activitats/`; «Qui som», «Serveis» i «On som» porten a la seva secció de la portada ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)) | Res: la web pública encara no és oberta (T-M07-39) |
| Junta | P-772: qui veu la portada pública a `/` i quina pàgina és | Qui té sessió veu l'àrea del soci; qui no en té, la pàgina publicada amb la plantilla «Portada» ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)) | `website.public_home_enabled`, apagat |
| Junta | P-773: què pot fer qui té WP1a o WP1b «per pàgina» | Només les pàgines assignades; crear pàgines, les destacades i els blocs compartits demanen l'abast «Sí» ([109](../decisions/109-respostes-del-propietari-del-06-12-2026.md)) | Res: ningú no té l'abast «per pàgina» a la matriu inicial |
| Informàtica | P-474: l'extensió `btree_gist` a la base de dades de producció | Qui administra la base de dades l'activa a mà abans de migrar `equipment/0009` (checklist, A8) | El desplegament d'aquesta migració |
