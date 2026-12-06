# 110. Respostes provisionals del propietari del 06/12/2026: fotos, YouTube, excepció de client, benvinguda, lloguer pagat i termini legal

- **Data:** 06/12/2026
- **Estat:** Acceptada com a **respostes provisionals del propietari** (sí escrit del 06/12/2026). Cap no és definitiva: cada pregunta continua a «Oberts» de [`pendents.md`](pendents.md) amb qui l'ha de confirmar per escrit, i **cap interruptor relacionat no s'encén a producció fins a aquesta confirmació**.
- **Completa:** [`pendents.md`](pendents.md) (les preguntes es queden a «Oberts», marcades), el [tauler](tauler-preguntes.yml) (no se'n treuen) i [`fase2-pendents-externs.md`](../estat/fase2-pendents-externs.md). La 108 (C.3 i C.4) i la 109 (P-693) queden precisades en els punts que diu la taula.

## Context

Després de la [109](109-respostes-del-propietari-del-06-12-2026.md), al tauler i a [`fase2-pendents-externs.md`](../estat/fase2-pendents-externs.md) quedaven les preguntes que esperen persones de fora del projecte: la junta, el tresorer, la gestoria, el banc i el proveïdor de pagaments. El 06/12/2026 el propietari en va donar una resposta provisional, per escrit, perquè la feina no s'aturi, i va dir quines no es poden respondre des d'aquí i què s'ha de fer mentrestant.

## Decisió

### 1. Respostes provisionals

| Pregunta | Resposta provisional | Confirma per escrit | Què queda apagat fins a la confirmació | Canvi al que hi ha construït |
|---|---|---|---|---|
| [P-41](pendents.md) | Les fotos del club es poden fer servir segons la [107](107-fotos-reals-del-club-per-a-plantilles-mostres-i-captures.md) (tothom va signar el permís d'imatge). Cada foto publicada porta autor i permís registrats; **si l'autor no se sap, el crèdit és «Foto: C.R.I.S.»**. El consentiment de qui hi surt es dona per la 107 | Junta | `website.public_images_enabled` (fotos a la web pública) i `activities.environment_photos_enabled` (fotos de les sortides de medi ambient) | **Sí** (T-M07-40 i T-M02-57): avui l'autor desconegut no té cap camí (la foto no es pot publicar sense autor) i el crèdit només surt a les notícies i als tutorials, no als blocs d'imatge i de galeria ni a les fotos d'activitats |
| [P-574](pendents.md) | Text de l'avís: «En prémer, es carrega el vídeo des de YouTube (Google), que pot desar galetes i saber que l'has vist.» És un text editable (`website.youtube_notice`) | Junta | `website.youtube_enabled` | **Sí** (T-M07-41): el text per defecte és encara el de l'encàrrec, «En prémer, es carrega YouTube (Google)» |
| [P-624](pendents.md) | **A**, com està (provisional del 27/11/2026, [108](108-respostes-del-propietari-del-27-11-2026-web-butlleti-i-compte-rapid.md)) | Junta | El formulari de contacte (`website.contact_enabled`) i el butlletí (`website.newsletter_enabled`) a producció | Cap |
| [P-592](pendents.md) | **C**, com està (provisional del 27/11/2026, [108](108-respostes-del-propietari-del-27-11-2026-web-butlleti-i-compte-rapid.md)): la factura a una empresa és del club, oberta només amb MG9 | Tresorer | Cap interruptor propi (fet a la T-M09-32); tornar a la A és canviar el propietari del fitxer | Cap |
| [P-531](pendents.md) | **A**: cap devolució automàtica; el càrrec de lloguer pagat queda pagat i el tresorer decideix la devolució amb el 05b | Tresorer | `equipment.rental_charges_enabled` | Cap: `apps/equipment/rental_charges.py` ja no toca un càrrec pagat |
| [P-710](pendents.md) | L'excepció de client s'aplica **als socis i a qui ha pagat una activitat, un curs o una llicència en els últims 12 mesos** (el termini és un ajust), sempre amb la casella per dir que no en donar les dades i la baixa d'un clic a cada correu | Gestoria | `website.client_exception_enabled` | **Sí** (T-M07-42): avui qui ha pagat una vegada continua a la llista sense límit de temps; el termini de 12 mesos no existeix ni com a ajust |
| [P-770](pendents.md) | La benvinguda és **un sol correu informatiu del compte** (què pot fer a la plataforma i un enllaç a «Fer-se soci»), **sense ofertes ni preus**; els correus de seguiment per fer-se soci, només als subscrits al butlletí | Gestoria | `website.join_emails_enabled` | **Sí** (T-M07-43, torn del nucli): el text per defecte de la benvinguda (`apps/core/texts.py`) parla de les quotes. El seguiment ja va només als subscrits amb consentiment (no als de l'excepció de client): cap canvi |
| Q-14 ([P-412](pendents.md)) | **6 anys** (Codi de comerç, art. 30), com està per defecte (`LOCKED_DATA_RETENTION_YEARS`, [085](085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md), G-1) | Gestoria | Cap interruptor: el termini és al codi i només canvia amb una decisió (P-412) | Cap |

**Precisions a les decisions anteriors.** La P-770 substitueix «amb què guanya si es fa soci» de la 108 (C.4): la benvinguda només explica què es pot fer a la plataforma i enllaça a «Fer-se soci». La P-710 afegeix a la 108 (C.3) el termini de 12 mesos per a qui no és soci. La resta de la 108 i de la 109 no canvia.

### 2. El que no es pot respondre des d'aquí

| Pregunta | Per què | Què es fa mentrestant |
|---|---|---|
| [P-774](pendents.md) (el vídeo propi a l'iPhone) | Cal un iPhone real | La vista de les fotos i dels vídeos (`website:media`) ha de respondre a les peticions per trossos (`Range`, `206 Partial Content`), amb proves (T-M07-44, l'opció B del tauler). Així hauria de funcionar a Safari; la prova en un iPhone real es fa al servidor de proves del portàtil ([`servidor-de-proves-al-portatil.md`](../guies/servidor-de-proves-al-portatil.md)) abans d'encendre `website.video_upload_enabled` |
| Q-23 (la mostra de dades de Cluber) | Només la pot donar la junta o la secretaria, amb Cluber | Es continua amb les dades inventades. La importació real (T-M01-25 i la de titulacions de la T-M02-31) **continua bloquejada fins al sí del propietari** |
| [P-44](pendents.md) i [P-45](pendents.md) (banc i proveïdor de pagaments) | Només les poden respondre el banc i el proveïdor | Es continua amb el proveïdor i el banc ficticis ([092](092-carril-extern-amb-proveidor-i-banc-ficticis.md)). Cap cobrament real (nivells 1 i 2 de producció) |

### 3. Revisió de les cinc guies

Les guies de la fase 2 (T-M02-27, T-M03-21, T-M06-18, T-M09-24 i T-M09A-14) les han de llegir els responsables de cada àrea. Es queden en esborrany; la llista, amb l'enllaç a cada una i qui l'ha de llegir, és a [`fase2-pendents-externs.md`](../estat/fase2-pendents-externs.md#guies-en-esborrany).

## Regles del pla

- **Cap regla congelada (D1) no canvia.** Les seccions del 01, el 04, el 05a i el 05b (etiqueta `spec-fase1-v1`) només en toquen el termini legal (Q-14), amb «[A validar: gestoria, Q-14]», i els 6 anys ja hi són (addenda de la 085 a M00 i M01: CA-19.5 i RN-90 de la spec 00). Els marcadors es queden fins que la gestoria ho confirmi.
- **No congelades (07), una edició al lloc de cada regla en una PR a part:** la P-574 contradiu el text literal de l'avís de l'[excepció de la RN-M07-09](../planning.md#M07-addenda-106) («En prémer, es carrega YouTube (Google)»), i la P-710 limita a 12 mesos el que la precisió de la [RN-M07-06](../planning.md#M07-7-regles) diu sense termini («qui ha pagat una activitat, un curs o una llicència»).
- **No contradiuen cap regla:** la P-41 (la RN-M07-05 i la RN-M02-23 demanen autor, permís i consentiment marcat; quan l'autor no se sap, l'autor registrat és «C.R.I.S.»), la P-770 (la RN-M07-06 no diu el contingut de la benvinguda), la P-531 (la RN-M03-11 no diu res de la devolució), la P-624 i la P-592.

## Conseqüències

- Tasques noves (estat, D1), que fan altres carrils: T-M07-40 (crèdit «Foto: C.R.I.S.» i crèdit als blocs), T-M02-57 (autor «C.R.I.S.» i autor a les fotos d'activitats que dona el 02), T-M07-41 (text per defecte de l'avís de YouTube), T-M07-42 (12 mesos de l'excepció de client, com a ajust), T-M07-43 (text de la benvinguda, torn del nucli) i T-M07-44 (`Range` a `website:media`).
- Si qui ha de confirmar diu una altra cosa, es canvia amb una decisió nova: totes són reversibles o continuen apagades.

## Font

Missatge escrit del propietari del 06/12/2026 («Respostes provisionals del propietari (06/12/2026) a les preguntes que esperaven persones de fora del projecte»).
