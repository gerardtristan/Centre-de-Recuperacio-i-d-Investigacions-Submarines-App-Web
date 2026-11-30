# Pausa del carril de DISSENY (30/11/2026)

El propietari passa a un altre projecte a temps complet i aquest queda **en pausa** fins que digui el contrari. Aquesta nota és de la sessió de DISSENY; la del pilot és a [`pausa-2026-11-30-pilot.md`](pausa-2026-11-30-pilot.md). Els interruptors D1 a D6 i la decisió 100 no es toquen: continuen vigents per quan es reprengui.

- **Master:** `799e8c1b`, 30/11/2026 17:25 (Europa/Madrid), més la PR d'aquesta nota.
- **Regles del carril:** [`CLAUDE.md`](../../CLAUDE.md), [`docs/design-system.md`](../design-system.md) (§15, regles B, C i D) i [`DX.md`](DX.md). DISSENY és l'única sessió que toca `static/css/tokens.css`, el sistema de disseny, `design/extern/`, les plantilles base i la navegació comuna.

## Què s'ha fusionat des de la represa d'avui

| PR | Què |
|---|---|
| #628 | T-M07-31a: fotos reals del club, lot 1 (33), `fotos.yml` i la comprovació de metadades |
| #629 | T-M07-31b: fotos reals del club, lot 2 (60) |
| #632 | T-DX-160 part 1: l'editor de la web en pantalla partida i la llista de blocs amb la nansa |
| #631 | T-M07-33: wireframe de la baixa del butlletí d'un clic amb alternatives |
| #633 | T-DX-170 part 1: el menú desat de la web pública a la capçalera (pastilla de la 034). El primer CI fallava perquè la capçalera pública llegeix la base de dades: 6 proves antigues van necessitar `django_db` |
| #635 | T-DX-160 part 2, T-DX-114 i T-DX-161: la vista prèvia de l'editor a la dreta, dins del marc de Probador, amb els botons de mòbil, tauleta i escriptori, i l'entrada «Web pública › Pàgines» al menú |

## Què queda obert

| PR o branca | Què fa | Estat | Pas següent |
|---|---|---|---|
| #636 (draft, «[EN PAUSA]») · `tasca/T-DX-170b-capcalera-peu` | T-DX-170 part 2: el text de la capçalera desat (línia discreta sota la capçalera pública) i el peu desat (`<footer class="peu-public">`, amb `{% chrome_public %}`), text pla escapat i res amb sessió | Feta i provada en local (proves tocades i l'e2e del menú, captures mirades); sense CI: la base és d'abans de #635 | Posar-la al dia amb master (conflicte probable només a `DX.md`, `design-system.md` i l'índex del diari: unió), CI verd i fusionar. Ordre acordat amb el pilot: aquesta abans del seu lot 3 |

Cap altra branca de DISSENY queda sense pujar: els worktrees `D:/cris-night/DX-*` de les PR fusionades no tenen res de nou, i `wt-galeria` és una còpia de master sense canvis.

## Tasques que queden, per ordre

| Tasca | Què és | Què espera |
|---|---|---|
| T-DX-170 part 2 (#636) | Capçalera i peu desats | Res: només CI i fusionar |
| Menú «peu» | Pintar al `footer.peu-public` els enllaços del menú «peu» que porta el lot 3 del pilot | El lot 3 del pilot (`lot/30-11-web`, draft) a master |
| T-DX-171 | Entrada «Web pública › Menú, capçalera i peu» (WP9) i revisió: a `website/admin/menu.html`, la cel·la d'accions amb `td.cel-accions` sense `data-etiqueta` i la capçalera «Accions» amagada (§T-DX-88); avui, a 390 px, «Acció» surt sola en una línia. Mostrar-hi també el menú «peu» | El lot 3 del pilot (toca `menu.html`) |
| T-DX-165 | Entrada «Web pública › Activitats destacades» (WP1) i treure les tres rutes de `STANDALONE` | El lot 3 del pilot a master (afegeix rutes a `STANDALONE` del mateix fitxer de proves); la pantalla (T-M07-29) ja hi és |
| Revisió de pantalles noves | Compte ràpid (T-M01-53), casella del butlletí en crear el compte (T-M07-32), baixa d'un clic (T-M07-33), avís de subscripció a l'àrea del soci (T-M07-34), selector de fotos amb dues pestanyes (T-M07-30): regles B, C i D, captures a 1280, 1024, 390 i 320 px en clar i en fosc, treure «En construcció» si cal | Que el pilot les fusioni (són al seu lot 3) |
| Pantalla en construcció `editor_web` | La galeria de plantilles i Pregon: retirar-la o reduir-la quan les plantilles siguin dades (T-M07-20) | El pilot (T-M07-20) |
| T-DX-115 Parrilla (08) | El dashboard amb Parrilla més enllà de la xifra de cada bloc (T-DX-122) | La pantalla del pilot |
| «Foto del carnet» (T-M02-42b i 43) | Si «Veure-la» i «Esborra-la» van a la cel·la com ara (la zona d'arrossegament ja es va fer a la T-DX-117) | Res: decisió de disseny reversible |
| T-DX-108 Emisor (09) | El full d'una factura | La factura en PDF (T-M09-04b, bloquejada) |

## La galeria de pantalles

- [Administració](https://claude.ai/artifact/1zgzeRJfE9YMRobjx1zoaB) (versió 16, 139 pantalles) i [Àrea del soci i web pública](https://claude.ai/artifact/JdREnCxrSXH2PPNXBaMhCy) (versió 16, 82 pantalles), enllaçades entre elles. Publicades avui amb l'editor de pàgines, el menú d'administració i el menú públic. La segona és privada fins que el propietari la comparteixi.
- **Li falta:** l'editor amb Probador i les pantalles del lot 2 del pilot (vista prèvia, versions, «En compartir», «Revisar i publicar», patrons), la capçalera i el peu desats (#636) i les pantalles del lot 3 quan siguin a master. El constructor és fora del repositori (`D:/CRIS/tmp/interficie/construeix.py`).

## Com reprendre-ho (DISSENY)

1. Mirar les PR obertes i parlar amb el pilot (protocol «merging #N» / «merged #N»). Posar al dia la #636 amb master, passar el CI i fusionar-la.
2. Quan el lot 3 del pilot sigui a master: el menú «peu» al peu públic i la T-DX-171 (entrada i cel·la d'accions de `menu.html`); després, la T-DX-165.
3. Revisar les pantalles noves del lot 3 (compte ràpid, butlletí, baixa d'un clic, selector de fotos) amb les regles B, C i D i actualitzar la galeria. Abans de pujar un control nou, mesurar-lo a 320 px contra la seva targeta, no només contra la finestra: el CI fa servir fonts més amples (error del primer CI de #635).
