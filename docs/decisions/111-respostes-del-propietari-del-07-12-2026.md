# 111. Respostes del propietari del 07/12/2026: opcions per defecte confirmades, totals arrodonits al dashboard i fotos amb crèdit

- **Data:** 07/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 07/12/2026, punts 2 a 4). Els punts 2 i 3 són definitius. Els del punt 4 (P-845, P-846 i P-849) són **respostes provisionals del propietari**: continuen a «Oberts» de [`pendents.md`](pendents.md) amb qui les ha de confirmar per escrit, i **cap interruptor relacionat no s'encén a producció fins a aquesta confirmació**.
- **Completa:** [`pendents.md`](pendents.md) (les del punt 2 i la P-847 passen a «Resolts»; les del punt 4 es queden a «Oberts», marcades), el [tauler](tauler-preguntes.yml) (se'n treuen les resoltes) i [`fase2-pendents-externs.md`](../estat/fase2-pendents-externs.md).

## Context

Després de la [109](109-respostes-del-propietari-del-06-12-2026.md) i la [110](110-respostes-provisionals-del-propietari-del-06-12-2026.md), al tauler quedaven les preguntes del 06/12/2026 que ja tenien l'opció per defecte construïda (P-826, P-830 a P-833 i P-842 a P-844), la del dashboard (P-847) i les de l'RGPD de les fotos i de l'excepció de client (P-845, P-846 i P-849). El 07/12/2026 el propietari les va respondre per escrit, en un missatge de vuit punts.

## Decisió

### 1. Opcions per defecte confirmades (punt 2)

| Pregunta | Resposta | Tasca | Canvi |
|---|---|---|---|
| P-826 | A, com està construïda: a l'alta del doble factor, si el compte té claus d'accés, l'avís que hi entren sense el codi, amb l'enllaç per treure-les | T-M01-55c | Cap |
| P-830 | A, com està construïda: el camp «Àncora» també al bloc «Imatge amb text» | T-M07-39 | Cap |
| P-831 | A, com està construïda: «Galeria d'activitats» al final del menú principal (cau a «Més»); la pàgina es continua dient «Activitats» | T-M07-39 | Cap |
| P-832 | A, com està construïda: una xifra negativa no té barra; la fila i la taula diuen l'import amb el signe | T-M08-11 | Cap |
| P-833 | A, com està construïda: «Inscripcions per setmana» passa a mesos quan el període té més setmanes que `dashboard.weekly_max_weeks` (14) | T-M08-11b | Cap |
| P-842 | A, com està construïda: l'autor desconegut val «C.R.I.S.» i, al torn del nucli, l'editen els mateixos rols que la resta d'ajustos de la web | T-M07-40 | Cap |
| P-843 | A, com està construïda: cap pantalla nova; el selector de l'editor diu què cal per sortir-hi i quin crèdit porta | T-M07-40 | Cap |
| P-844 | A, com està construïda: el crèdit només als blocs d'imatge i de galeria | T-M07-40 | Cap |

### 2. Totals del dashboard amb grups amagats (punt 3, P-847)

Quan una vista del dashboard té algun grup amagat o «menys de N», **el seu total es mostra arrodonit al múltiple de 5 més proper, amb «≈»** (per exemple, «≈ 5»), i la taula alternativa del gràfic fa el mateix. Així no es pot deduir un grup amagat restant dos períodes. Els grups visibles no canvien. Va amb la seva prova. Ho fa la **T-M08-15**.

Un total d'1 o 2 arrodonit al múltiple de 5 més proper és «≈ 0», que es pot llegir com «cap». Es construeix així, al peu de la lletra, i queda com a dubte reversible a la [P-870](pendents.md).

### 3. Respostes provisionals (punt 4)

| Pregunta | Resposta provisional | Confirma per escrit | Què queda apagat fins a la confirmació | Canvi al que hi ha construït |
|---|---|---|---|---|
| [P-846](pendents.md) | **A**, com està: per l'excepció de client, només els socis **actius** i qui ha pagat una activitat, un curs o una llicència en els últims 12 mesos | Gestoria | `website.client_exception_enabled` | Cap (T-M07-42) |
| [P-845](pendents.md) | Canvien els textos de «Fotos de la sortida»: el permís de l'autor diu que la foto es pot publicar a la web del club amb el seu nom com a crèdit i que, si no vol el nom, sortirà «Foto: C.R.I.S.». Les fotos ja pujades amb el text antic **no es publiquen** fins que l'autor ho torni a autoritzar | Junta | `activities.environment_photos_enabled` i `website.public_images_enabled` | **Sí** (T-M02-58): avui la pantalla diu «Ús intern del club: aquestes fotos no es publiquen enlloc» i el permís, «perquè el club la faci servir internament»; no es distingeix amb quin text es va donar el permís |
| [P-849](pendents.md) | Quan l'autor d'una foto és una persona de la plataforma, la foto s'hi lliga (camp opcional). En esborrar les dades d'aquesta persona (RGPD), el crèdit passa a «Foto: C.R.I.S.», i la foto surt a la seva exportació. Un autor de fora queda com a text lliure | Junta i gestoria | `activities.environment_photos_enabled` i `website.public_images_enabled` | **Sí** (T-M02-59 per a `EnvironmentalPhoto` i T-M07-45 per a `MediaAsset`): avui l'autor només és text lliure i ni l'esborrat ni l'exportació el troben |

### 4. Context que no canvia res (punts 6 i 7)

- **Google i claus d'accés:** encara no hi ha producció, de manera que no s'encén res. Quan el propietari creï el client de Google, el donarà per al [servidor de proves del portàtil](../guies/servidor-de-proves-al-portatil.md).
- **Importació real de Cluber:** encara no. Es farà quan hi hagi el servidor de producció amb còpies de seguretat i la mostra de dades de la junta (Q-23).

### 5. El que va en PR pròpies (punts 1, 5 i 8)

- Punt 1: el «fusiona» de la #658 (regles del pla de la 109 i la 110).
- Punt 5: tres neteges (la clau `data` repetida de la P-545 al tauler, les files de `M07.md` que ja són fetes i la P-687 a `pendents.md`), en una PR `risc:baix`.
- Punt 8: la prova 089 i la decisió 100 continuen fins que comenci la producció; es registra a la [089](089-prova-d-acceleracio-interruptors-d1-a-d6.md), a la [100](100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md) i a la vigència de `CLAUDE.md`, en una PR `risc:alt`.

## Regles del pla

- **Cap regla congelada (D1) no canvia.** Les tres respostes que toquen el pla són del 02, el 07 i el 08, fora de les seccions del 01, el 04, el 05a i el 05b (etiqueta `spec-fase1-v1`).
- **Una edició al lloc de cada regla, en una PR `risc:alt` a part:** la P-847 a la [RN-M08-02](../planning.md#M08-7-regles) (grups petits); la P-845 a la [RN-M02-23](../planning.md#M02-7-regles) (publicació de les fotos del 02); la P-849 a les entitats `EnvironmentalPhoto` ([M02-6](../planning.md#M02-6-entitats)) i `MediaAsset` ([M07-6](../planning.md#M07-6-entitats)).
- Les del punt 2 confirmen el que és construït i no contradiuen cap regla.

## Conseqüències

- Tasques noves (estat, D1), que fan altres carrils: T-M08-15 (totals «≈», P-847), T-M02-58 (textos i reautorització de les fotos de la sortida, P-845), T-M02-59 i T-M07-45 (autor lligat a una persona, P-849).
- Si qui ha de confirmar una resposta provisional diu una altra cosa, es canvia amb una decisió nova: totes continuen apagades.

## Font

Missatge escrit del propietari del 07/12/2026, punts 1 a 8.
