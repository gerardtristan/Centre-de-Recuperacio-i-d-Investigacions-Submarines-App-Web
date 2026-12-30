# Fase 2: preguntes que esperen algú de fora del projecte

**La prova d'acceleració ([089](../decisions/089-prova-d-acceleracio-interruptors-d1-a-d6.md), interruptors D1 a D6) i la decisió [100](../decisions/100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md) valen fins que comenci la producció (pròrroga del propietari del 07/12/2026, [111](../decisions/111-respostes-del-propietari-del-07-12-2026.md), punt 8). Quan es prepari el primer pas a producció (nivell 1), el propietari les ha de tornar a decidir** (si no diu res, D4 torna a la [098](../decisions/098-risc-alt-nomes-amb-el-si-escrit-del-propietari.md)).

**Represa del 14/12/2026:** el propietari ha respost per escrit ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md)): el club no té gestoria i les preguntes que eren de la gestoria o de l'assessor de protecció de dades les respon ell, amb una proposta de l'equip basada en la llei; les respostes provisionals que quedaven de la junta i de la gestoria són definitives; la conservació de dades (actives, bloquejades i anonimitzades, cada termini un ajust); la regla «qui pot…» (permís editable, l'Administrador per defecte); i els importadors de Cluber es construeixen ara amb dades inventades. El domini del correu és cris1954.cat ([116](../decisions/116-domini-del-correu-cris1954-cat.md)). Cap interruptor no s'encén a producció sense el sí escrit del propietari.

Respostes provisionals del propietari del 23/11/2026 ([105](../decisions/105-respostes-del-propietari-a-les-preguntes-per-al-pilot-del-23-11-2026.md)), de la 104, del 27/11/2026 (108), del 06/12/2026 ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) i del 07/12/2026 ([111](../decisions/111-respostes-del-propietari-del-07-12-2026.md)) que només falta confirmar per escrit. Ja estan construïdes així, però no s'encén res a producció fins a la confirmació. Cada pregunta continua oberta a [`pendents.md`](../decisions/pendents.md), on hi ha el detall. Es fa servir el mateix format que a [la fase 1](fase1-pendents-externs.md).

Abans d'enviar res: cap dada personal (ni noms de socis, ni IBAN, ni exportacions reals).

## Què queda per tancar la fase 2 (represa, 07/12/2026)

El projecte es va reprendre el 05/12/2026 (pausa del 30/11: [`pausa-2026-11-30-pilot.md`](pausa-2026-11-30-pilot.md)). Des del 06/12, `master` té l'entrada amb Google i la clau d'accés (#644), la decisió 109 (#659) i el que en surt (#660: T-M01-55c, T-RP-02c, T-M07-36e i T-M07-39), els gràfics del dashboard (#663 i #667, T-M08-11 i T-M08-11b), els canvis de les respostes provisionals de la 110 (#670 i #672: T-M07-23b, que fa la T-M07-44, i T-M07-40 a T-M07-43 i T-M02-57), la #673 (T-M07-40b i T-M07-42b) i la feina de DISSENY (#665, #668, #669 i #671). El 07/12/2026 el propietari va respondre les preguntes que quedaven seves ([111](../decisions/111-respostes-del-propietari-del-07-12-2026.md)). L'estat de cada tasca és a la fila del seu mòdul (`M00.md`, `M01.md`, `M02.md`, `M03.md`, `M06.md`, `M07.md`, `M08.md`, `M09.md`, `DX.md`); aquí només hi ha el resum de qui ha de fer què.

| Mòdul | Què queda | Qui ho fa |
|---|---|---|
| 01 (de la 108 i la 109) | T-M01-54 (entrar amb Google), T-M01-55 (clau d'accés) i T-M01-55c (la clau d'accés amb verificació compta com a doble factor, P-792 B) són a `master` i apagades. Encara no hi ha producció i no s'encén res ([111](../decisions/111-respostes-del-propietari-del-07-12-2026.md)): quan el propietari creï el client de Google, el dona per al [servidor de proves del portàtil](../guies/servidor-de-proves-al-portatil.md) | Propietari (client de Google; sí per encendre-les a producció) |
| 02 | T-M02-21: la safata d'avisos de l'app (espera un centre d'avisos: mòdul 10, fora de la fase 2) | DISSENY i mòdul 10 |
| 02 | T-M02-31: la importació de titulacions des de Cluber, **per fer**: es construeix ara amb el format de la mostra (que ja es va veure) i només dades inventades; la importació real, només a producció i amb còpies de seguretat ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md), punt 6) | Un carril |
| 02 | T-M02-20 (fotos de les sortides de medi ambient), T-M02-57, T-M02-58 i T-M02-59 fetes i apagades. P-41, P-845 i P-849, definitives ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md)): encendre-les és una acció a producció | Propietari (sí escrit per encendre-les) |
| 02, 03, 06 i 09 | Guies en esborrany, pendents de la revisió de qui les fa servir: T-M02-27, T-M03-21, T-M06-18, T-M09-24 i T-M09A-14 (llista i enllaços a [Guies en esborrany](#guies-en-esborrany)) | Cada responsable |
| 03 | T-M03-14: l'avís de revisions a l'app (espera el lloc d'avisos de l'administració); T-M03-11, el càrrec del lloguer, apagat (P-531 B, resposta provisional del propietari, [132](../decisions/132-respostes-del-propietari-del-24-12-2026.md): una proposta de devolució al tresorer, construïda a l'ENC-106) | DISSENY i mòdul 10; tresorer (confirmar la P-531) |
| 07 | Wireframes de les pàgines públiques (portada, activitats, ajuda), la part que queda de la T-M07-01. La resta de la llista del 06/12 (T-M07-19, T-M07-16, T-DX-180, T-DX-171, T-DX-190, T-DX-185 i T-DX-165) és feta | DISSENY |
| 07 | T-M07-47: es queda pendent fins que es faci la pantalla de pujada de fotos de la web; no es comença ara ([114](../decisions/114-respostes-del-propietari-del-08-12-2026-nit-p-900.md)) | — |
| 07 | Encendre a producció la portada (P-772), l'excepció de client (P-710, P-846), la benvinguda i el seguiment (P-770), les fotos amb crèdit (P-41, P-845, P-849), el vídeo propi (P-687, P-774) i YouTube (P-574). Tot és construït i apagat; les respostes són definitives ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md)) menys la P-687 i la P-774 | Propietari (sí escrit per encendre-ho); equip (P-774) |
| 08 | Fets els wireframes (T-M08-01, #649) i els gràfics (T-M08-11 i T-M08-11b). P-847 resposta ([111](../decisions/111-respostes-del-propietari-del-07-12-2026.md)): T-M08-15, el total d'una vista amb algun grup amagat, arrodonit al múltiple de 5 amb «≈» (també a la taula alternativa) | Un carril (T-M08-15) |
| 09 | T-M09-32 feta (#637); la P-592 és provisional (C, ratificada el 06/12/2026, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | Tresorer (confirmar-la) |
| Tots | Cap cobrament real fins al banc i el proveïdor (nivells 1 i 2 de producció): es continua amb el proveïdor i el banc ficticis (092). Els importadors de Cluber es fan ara amb dades inventades; la importació real, només a producció, amb còpies de seguretat i el sí del propietari ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md), punt 6) | Banc i proveïdor de pagaments (P-44, P-45); propietari (sí a la importació real) |
| Tots (115) | Codi que demana la [115](../decisions/115-respostes-del-propietari-del-14-12-2026.md) (Conseqüències): el termini de bloqueig com a ajust (P-412); la conservació del contacte, 1 any actiu + 3 bloquejat i després anonimitzat (P-486, P-620, P-623); la data de naixement en lloc de la casella de major d'edat (P-458); canviar el ple dret i l'edat mínima d'un tipus amb socis (P-375); l'Administrador per defecte a la P-376, la P-386 i la P-504; la vista de consulta de la junta (P-545); els importadors de Cluber. Les regles del pla, en una PR `risc:alt` a part | Carrils de codi; DISSENY (pantalles de la P-458 i la P-545) |

## Preguntes obertes principals, per qui respon

El detall és a [`pendents.md`](../decisions/pendents.md) i les opcions, al [tauler](../decisions/tauler-preguntes.yml). El 14/12/2026 ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md)) el propietari va respondre o confirmar com a definitives les preguntes que esperaven la junta, la gestoria i l'assessor de protecció de dades: ja són a «Resolts». El club no té gestoria: les preguntes que hi anaven les respon el propietari. Aquí només queda el que encara espera algú.

| Qui | Preguntes |
|---|---|
| **Propietari** | Tornar a decidir la 089 i la 100 quan es prepari el primer pas a producció (nivell 1) ([111](../decisions/111-respostes-del-propietari-del-07-12-2026.md), punt 8). Tornar a confirmar per escrit, en preparar el nivell 1, l'autorització de la junta de passar a l'app els socis que ja tenen mandat a Cluber (P-21, [115](../decisions/115-respostes-del-propietari-del-14-12-2026.md)). El client de Google, quan el creï (per al servidor de proves del portàtil). Les que abans eren de la gestoria o de l'assessor, amb la proposta de l'equip: **P-02** i **P-47** (IVA), **P-49** (llengües i consentiment), **P-552** (fotos dels carnets a l'exportació RGPD; resposta provisional A) i **P-730** (textos de l'avís legal i de galetes de la web) |
| **Tresorer** | Confirmar per escrit les respostes provisionals del propietari **P-592** (C: la factura a una empresa és del club), **P-531** (B: una proposta de devolució d'un lloguer pagat que es cancel·la) i **P-427** (tramitacions a la federació gratuïtes de moment) |
| **Secretaria** | Confirmar per escrit **P-444** (model del fitxer de la FECDAS) i **P-446** (llicència «pendent de confirmar» al 02) |
| **Banc i proveïdor de pagaments** | **P-44** i **P-45** (no es poden respondre des d'aquí; proveïdor i banc ficticis mentrestant, 092) |
| **Equip** | **P-774**: provar el vídeo propi en un iPhone real, al [servidor de proves del portàtil](../guies/servidor-de-proves-al-portatil.md), abans d'encendre'n la pujada (**P-687**). La resposta per trossos (`Range`, 206) ja és a `master` (T-M07-23b, #670) |
| **Informàtica** | **P-474**: activar `btree_gist`, `unaccent` (ENC-120) i `pg_trgm` (ENC-153) a la base de dades de producció en desplegar |

## Respostes provisionals que només falta confirmar

| Qui respon | Pregunta | Resposta provisional | Què queda apagat o pendent fins a la confirmació |
|---|---|---|---|
| Secretaria (amb la FECDAS) | P-444: quin model de fitxer vol la FECDAS per tramitar les llicències (columnes i ordre)? | Un CSV provisional (UTF-8, «;») amb cognoms, nom, data de naixement, tipus de llicència, categoria i inici; cap document ni dada de contacte. Quan la secretaria porti el model, es fa servir aquest (C) | La tramitació real a producció |
| Secretaria | P-446: una llicència «pendent de confirmar» compleix el requisit «llicència vigent» d'una activitat? | No. En mode d'avís, la persona s'inscriu i surt marcada; en mode de bloqueig, no s'hi pot inscriure | Obrir el 02 a producció |
| Tresorer | P-427: preu i departament de les tramitacions a la federació | Gratuïtes de moment (preu 0, VC-59 apagat) (104) | Cobrar les tramitacions |
| Tresorer | P-592: de qui és el PDF d'una factura a una empresa | C, com està: del club, obert només amb MG9 (108; ratificada el 06/12/2026, [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | — (fet a la T-M09-32) |
| Tresorer | P-531: un càrrec de lloguer pagat quan es cancel·la l'assignació | B: una proposta de devolució, que el tresorer aprova o descarta ([132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)) | `equipment.rental_charges_enabled`, apagat |
| Informàtica | P-474: les extensions `btree_gist`, `unaccent` i `pg_trgm` a la base de dades de producció | Qui administra la base de dades les activa a mà abans de migrar `equipment/0009`, `core/0134` i `core/0149` (checklist, A8) | El desplegament d'aquestes migracions |

## Guies en esborrany

Les han de llegir els responsables de cada àrea abans de donar-les per bones ([110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md)). Fins llavors es queden en esborrany (ho diu l'«Estat» de dalt de cada guia).

| Tasca | Guia | Qui l'ha de llegir |
|---|---|---|
| T-M02-27 | [Guia del responsable de cursos i sortides i de l'instructor](../guies/guia-activitats.md) | Responsable de cursos i sortides |
| T-M03-21 | [Guia del responsable de material](../guies/guia-material.md) | Responsable de material |
| T-M06-18 | [Guia de la secretaria: llicències federatives](../guies/guia-secretaria-llicencies.md) | Secretaria |
| T-M09-24 | [Guia del tresorer: despeses, marges, tancaments i factures](../guies/guia-despeses-i-marges.md) | Tresorer |
| T-M09A-14 | [Guia d'ajuts per al tresorer i la junta](../guies/guia-ajuts.md) | Tresorer i junta |
