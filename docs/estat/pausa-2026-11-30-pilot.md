# Pausa del projecte: nota del PILOT (30/11/2026)

El propietari ha posat el projecte en pausa el 30/11/2026 (passa a un altre projecte a temps complet) fins que digui el contrari. Els interruptors D1 a D6 de la decisió [089](../decisions/089-prova-d-acceleracio-interruptors-d1-a-d6.md) i la decisió [100](../decisions/100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md) **no s'han tocat**: continuen vigents per quan es reprengui. La sessió de DISSENY té la seva nota a [`pausa-2026-11-30-disseny.md`](pausa-2026-11-30-disseny.md).

## On queda tot

- **`master`:** `799e8c1b` (fusió de la #635 de DISSENY, després de la #634), 30/11/2026, abans de la PR d'aquesta nota.
- Cap feina no ha quedat només a l'ordinador: les branques locals de tots els arbres de treball de `D:/cris-night` (482 entre branques, caps sense branca i el que hi havia sense commit) i les 10 entrades de `git stash` són a GitHub amb el prefix **`arxiu/pausa-2026-11-30/`** (mateix nom de branca al darrere; `detached-<arbre>` i `stash-<n>` per als que no en tenien). La majoria són branques velles ja plegades en lots: són una còpia de seguretat, no feina pendent. El que és feina pendent té PR (vegeu més avall).
- Fora del repositori, a l'arbre principal (OneDrive), hi ha sense seguiment `.vscode/` i tres fitxers de `docs/entregues/` (la proposta i la presentació del 05/11, PDF i PPTX): són del propietari i no s'han pujat.

## Què s'ha fusionat des de la represa d'avui (30/11)

| PR | Què | Qui |
|---|---|---|
| #619 | Dependències authlib 1.9.5, requests i webauthn 3.0 per entrar amb Google i amb clau d'accés (decisió 108; la #621 s'hi va plegar i es va tancar) | PILOT, `risc:alt`, decisió 100 |
| #634 | Lot 2: editor de la web (pila E: vista prèvia, desat automàtic, versions i programació, revisor, vídeo, patrons i blocs compartits, plantilles, guia), blocs d'activitats, avís del butlletí, excepció de client (apagada), preu i foto públics del 02, compte ràpid i les cinc correccions de seguretat de la T-M01-53c (nucli), T-M09-33 i T-M07-21c. Amb dues correccions d'una revisió independent de les fusions | PILOT, `risc:alt`, decisió 100 |
| #628, #629, #631, #632, #633, #635 | Fotos reals del club (lots 1 i 2), wireframe de la baixa del butlletí, editor en pantalla partida (parts 1 i 2, amb el Probador i l'entrada «Web pública › Pàgines») i menú públic a la capçalera (part 1) | DISSENY |

## PR obertes i branques pujades

| PR o branca | Què fa | Estat | Pas següent |
|---|---|---|---|
| **#637** `lot/30-11-web` (esborrany, «[EN PAUSA]») | Lot 3: SEO (mapa del lloc, robots, canònica, 301), CSP de la web pública, paginació de notícies, baixa d'un clic (RFC 8058), benvinguda i seguiment (apagats), permisos del Resp. comunicació, WP1a/WP1b/WP10, abast «per pàgina» i pantalla «Qui edita», portada `/` i pàgines a `/<slug>/` (portada apagada), fotos del 02 a la web, selector de fotos, e2e de l'editor, pàgines inicials de cris1954.cat, vídeo dels tutorials, T-M09-32, i les correccions d'una revisió de seguretat | Fet i provat en local (verificació sencera: 14.322 proves i 255 e2e, i després les proves del que es va corregir); **sense CI** | Fusionar-hi `master` (conflicte previsible a `page_editor.html` i `test_navigation_subpages.py` amb la #635, i després amb la #636 si es fusiona abans), CI sencer (vigilar l'e2e `test_editor_web_principi_a_fi.py`: un error del navegador en tancar-la dins la tanda sencera, que sola passa), treure l'esborrany i fusionar-la (decisió 100) |
| **#638** `tasca/T-M07-36c-revisio-proves` (esborrany) | Quatre proves de revisió de l'excepció de client que el carril B va deixar sense commit (dos correus de la persona, exportació RGPD, clau anterior) | Proves sense arreglo; sense CI | Passar-les sobre `master`, arreglar `apps/website/clients.py` el que falli, diari i CI |
| #636 (esborrany, DISSENY) | T-DX-170 part 2: menú i peu públics amb `{% chrome_public %}` | En pausa, sense fusionar | Vegeu la nota de DISSENY |
| `arxiu/pausa-2026-11-30/*` | Còpia de seguretat de branques locals, caps i stash | Arxiu | Res; es poden esborrar quan es comprovi que no cal res |

## Què queda per tancar la fase 2, per mòdul (per ordre)

**07 Web pública i editor de la web**
1. Fusionar el lot 3 (#637) i la #638.
2. DISSENY: miniatura real al selector de fotos (T-DX-180), mides de mòbil, tauleta i escriptori a la vista prèvia (T-DX-161), menú i peu públics amb el menú «peu» (T-DX-170, T-DX-171), plegable de la baixa (T-DX-190), `htmx-config` sense estils en línia i treure'n el hash de la CSP (T-DX-185), entrada de menú de les destacades (T-DX-165), plantilles dels blocs que queden (T-M07-19), treure les previsualitzacions «En construcció» de la web (T-M07-16) i wireframes que falten (T-M07-01).
3. T-M07-05: l'estat buit de la portada (CA-M07-04) és de la plantilla del bloc (DISSENY); l'enllaç a `/llicencies/` i el butlletí a la portada els posa qui edita la portada.
4. Encendre res a producció només amb les respostes: portada (P-772), excepció de client (P-710), benvinguda i seguiment (P-770, P-771), vídeo propi (P-687, P-774), PDF (P-691).

**02 Activitats:** T-M02-21, la safata d'avisos de l'app (espera un centre d'avisos: DISSENY i mòdul 10); T-M02-31, la importació de titulacions des de Cluber (espera la mostra de dades, Q-23: junta i secretaria); la guia del responsable (T-M02-27, la valida el responsable de cursos i sortides).

**03 Material:** T-M03-14, l'avís a l'app (espera el lloc d'avisos de l'administració); T-M03-21, completar i validar la guia del responsable de material; T-M03-11 (càrrec del lloguer) és apagada fins a RN-M03-11 i la P-531.

**06 Llicències:** cap tasca oberta a `M06.md`.

**08 Dashboard:** T-M08-01 (wireframes dels cinc panells), T-M08-11 (gràfics amb taula alternativa) i T-M08-13 (treure `dashboard` de previsualitzacions): les tres són de DISSENY (amb la T-DX-115 Parrilla).

**09 Marge, despeses, ajuts i facturació:** T-M09-32 feta al lot 3 (#637); la P-592 és provisional fins que el tresorer la confirmi.

**Fora de la llista però de la mateixa decisió 108:** T-M01-54 (entrar amb Google) i T-M01-55 (clau d'accés), torn del nucli; les dependències ja són a `master` (#619). Per encendre-les a producció cal el client de Google (variables d'entorn).

## Què esperen els de fora (les preguntes obertes més importants)

| Qui | Preguntes |
|---|---|
| **Propietari** | Si la prova 089 i la decisió 100 continuen en reprendre-ho (en acabar la fase 2 s'havien de tornar a decidir; si no diu res, D4 torna a la 098). **P-775**: la baixa del butlletí funciona amb l'interruptor apagat, a diferència de la lletra del CA-M07-10 (regla del pla). **P-772**: qui veu la portada a `/` i quina pàgina és. **P-773**: què pot fer qui té «per pàgina». **P-707**: entrar per correu amb enllaç o codi, i quan s'encén. **P-751** (reversible): on porta «Activitats» del menú. Les línies de `CLAUDE.md` que la 108 ha deixat antigues (còpia emmascarada de la 051, dades només a la UE amb Google): necessiten el seu sí |
| **Junta** | **Q-23**: la mostra de dades de Cluber (importació de titulacions, T-M02-31). **P-41**: fotos i drets d'imatge (fotos de les sortides de medi ambient, apagades). **P-771**: quants seguiments per fer-se soci i amb quin text. **P-43**: qui manté el contingut de la web (resposta provisional B, P-43) |
| **Tresorer** | **P-592**: de qui és el PDF d'una factura a una empresa (provisional C). **P-531**: un càrrec de lloguer pagat quan es cancel·la l'assignació |
| **Gestoria** | **P-770** i **P-710**: si la benvinguda, el seguiment i l'excepció de client de l'art. 21.2 LSSI són comunicació comercial i com s'han de fer. **Q-14**: termini legal per anonimitzar els registres econòmics |
| **Banc i proveïdor de pagaments** | **P-44** i **P-45**: banc i TPV del club, preguntes per al banc i per a PaynoPain. Sense això no hi ha cap cobrament real (nivells 1 i 2 de producció) |
| **Equip (prova)** | **P-774**: provar el vídeo propi en un iPhone real abans d'encendre la pujada de vídeos. **P-687** i **P-691**: treure les metadades dels MP4 i dels PDF abans d'encendre'n la pujada |

## Com reprendre-ho (el PILOT, en tornar)

1. Llegir `CLAUDE.md` d'`origin/master` i preguntar al propietari si la prova 089 i la decisió 100 continuen. Mirar les PR obertes (`gh pr list`) i parlar amb DISSENY abans de fusionar res: «merging #N» i «merged #N».
2. Posar al dia el lot 3 (#637) amb `master`, passar-hi `python tools/verifica.py`, treure'n l'esborrany, esperar el CI i fusionar-lo. Després, la #638 (primer les proves, després l'arreglo).
3. Repassar aquesta nota i `docs/decisions/pendents.md` per veure quines respostes han arribat; amb les respostes, fer les tasques que desbloquegen (T-M02-31 amb la mostra de Cluber, les T-DX de DISSENY, T-M01-54 i 55) i, quan no quedi res de la fase 2, l'informe de tancament.
