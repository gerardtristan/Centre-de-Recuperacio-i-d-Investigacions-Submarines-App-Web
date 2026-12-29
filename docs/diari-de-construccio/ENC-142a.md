# ENC-142 (a) · Tipus d'activitat amb característiques: model, migració i serveis

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 02:43 | 9ba4c8bc | Unes 4.500 unitàries i 122 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** per dins, la plataforma ja sap què és una reunió, una conferència o una fira: cada tipus d'activitat diu si és de busseig, si té inscripció, si té preu i si surt a la web. A les pantalles encara no es nota res: el formulari i els tipus nous venen a la part següent.

## Què s'ha fet
- **La classe `outing` passa a `activity`**, amb la migració `activities/0050`, que es pot desfer. Si en desfer-la hi ha res que abans no hi cabia, s'atura, diu què és i no canvia res.
- **Quatre característiques noves per tipus** (`is_diving`, `has_enrolment`, `has_price`, `on_web`), al costat d'`is_environmental`. Els tipus d'ara les tenen totes quatre: fan el mateix que feien.
- **Un sol lloc que les decideix**, `apps/activities/traits.py`, que fan servir la inscripció, el preu, la web, els informes, els requisits i el material.
- **El lloc en text lliure** (`place_text`), per a les que no són de busseig.
- **Canviar un tipus que ja es fa servir es rebutja** si alguna activitat seva té inscripcions o càrrecs.

Regla: [RN-M02-70](../planning.md#M02-7-regles) i [M02-6](../planning.md#M02-6-entitats), decisions [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md) i [137](../decisions/137-respostes-del-propietari-del-28-12-2026.md).

## L'inventari: qui depenia de què
| Què | On era | Què s'ha fet |
|---|---|---|
| `kind = outing`, perquè no té sessions | `states`, `programmed`, `notifications` (recordatoris), `stats` (assistència), `views/attendance` | Continua mirant la classe, ara `activity` |
| `kind = outing`, per una altra raó | lloc i preu del lloc (`services`, `states`), previsió marítima (`public`), medi ambient (`environment`) | Mira la característica |
| `is_environmental` | `environment` (i, a través seu, `research_documents` i les vistes), `catalogue`, formularis i catàleg | Les dues consultes, a `traits`; la resta, igual |
| `outing_type` | material típic (`equipment`), `duplicate`, `public`, formularis, dades de demostració | Conserva el nom de codi; el material mira si és de busseig |
| `place` | `public`, `ics`, `notifications`, cost del material, fitxes i llistats | Els textos que surten fora fan servir `place_name`; les plantilles, a la (b) |
| `outing` en una adreça | `?classe=outing` a la web i a l'administració | Continua valent (`Activity.Kind.read`) |
| `outing` desat en JSON | filtre `type` dels blocs de la web | No es toca el que hi ha desat: es llegeix igual, i l'editor ensenya «Sortida» triat |
| `outing` en una clau | ajust `activities.cancellation_text.outing` | La clau i el seu historial es queden; el nom continua sent «Sortida» |
| Restriccions | `activity_kind_valid`, `activity_outing_has_type`, `activity_outing_has_place`, `activity_places_positive` | Refetes a la 0050 |
| Restriccions amb «outing» només al nom | `attendance_one_per_outing`, `remindersent_once_per_outing`, `outingtype_default_mode_valid` | Miren si hi ha sessió, no la classe: no canvien |
| Índex `(kind, starts_on)` | `activity_kind_start_idx` | No canvia |
| Registre d'activitat | el detall `kind` de les altes d'abans | No es toca cap fila; cap pantalla no l'ensenya |

El butlletí, els correus, el JavaScript, el marge i el dashboard no en guarden res. No hi ha vistes desades.

## Decisions i perquè
- **El membre es diu `Kind.ACTIVITY`, sense àlies.** Només una línia de les proves feia servir `Kind.OUTING`: canviar-la era més curt i més clar que mantenir dos noms.
- **`OutingType` conserva el nom**, també el de les pantalles: «tipus de sortida» surt al registre d'activitat.
- **«Inscrits o càrrecs» vol dir qualsevol inscripció, també una d'acabada.** En són l'historial, i els càrrecs d'una activitat pengen sempre d'una inscripció.
- **El tipus no es pot canviar mentre algú s'hi inscriu:** primer es bloquegen les activitats, com fa la inscripció, i després el tipus.
- **La base de dades demana un lloc, sigui quin sigui;** quin toca ho comprova el servei, perquè una restricció no pot mirar una altra taula.

## Problemes trobats
- **La clau de l'ajust del text de cancel·lació es formava amb la classe.** Amb la classe nova, la política de cancel·lació hauria desaparegut de la fitxa pública sense cap error.
- **L'editor de la web hauria perdut el filtre d'un bloc desat amb `outing`** en tornar-lo a desar. Ara, si ningú no el toca, es desa tal com era.
- **Quatre proves en vermell a les dues passades.** Tres donaven per fets el nom `outing` o que zero places no hi cabien, i s'han posat al dia; l'altra, de les noves, mirava un preu amb la data equivocada.

## Com se sap que funciona
- `test_tipus_caracteristiques_enc142.py`: una reunió sense lloc de busseig, nivell ni material; el rebuig d'inscriure-hi ningú; un preu que no es cobra; el que no surt a la web; els permisos, el registre i la còpia; tot el que hi havia amb `outing`; la migració endavant i enrere, i un canvi de tipus alhora amb una inscripció.

## Evidències
- Sense captures noves: cap pantalla no canvia. Mirades, el llistat públic i el de l'administració amb el filtre.
- Sortida de proves · commit 9ba4c8bc · executada el 29/12/2026 en local (PostgreSQL 16):
  ```
  3583 passed, 2 failed   (activitats, material, web, marge i dashboard)
  1006 passed, 2 failed   (nucli, socis, llicències, pagaments, despeses i previsualitzacions)
  167 passed              (els quatre fitxers de les fallades, ja corregides)
  122 passed              (navegador)
  ```

## Termes nous
- **Característica** (*trait*, al codi): una casella d'un tipus d'activitat que decideix què demana i què fa.

## Arreglos després de la revisió
29/12/2026 03:49 · commit cf05ad7c

- **Canviar un tipus podia deixar activitats publicades incoherents:** amb un preu de 45 € que ningú no pagaria, o obertes amb 0 places. Ara es rebutja i es diu quina activitat no hi encaixa. Un esborrany no ho atura: es comprova en publicar-lo.
- **Editar o crear una activitat podia fer servir un tipus llegit abans d'un canvi.** Ara es rellegeix i es bloqueja després de l'activitat. Si algú posa el tipus a una activitat just mentre es canvia, es demana tornar-ho a provar.
- **Duplicar no es toca:** la còpia és un esborrany i no es publica si no encaixa.
- **En canviar «és busseig», el cost de material queda per recalcular.**
- **«És de medi ambient» no es treu si hi ha dades ambientals:** amagava els resultats i restava els residus dels totals. És més estricte que l'encàrrec, i per això és la [P-1281](../decisions/pendents.md).
- **Límit de desfer la migració:** no toca els blocs de la web desats mentrestant amb `activity`. El codi d'abans no els entén i caldria tornar-hi a triar «Sortida».
- **Dues proves fluixes, reforçades:** ara fallen si es treu la comprovació de les places lliures o la de publicar.

Dotze casos nous fallaven abans de l'arreglo. Després, al commit cf05ad7c, en local (PostgreSQL 16):
```
2509 passed   (activitats, material, marge, demostració i registre)
13 passed     (navegador)
```
