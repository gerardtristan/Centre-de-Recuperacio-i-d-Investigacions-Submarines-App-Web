# T-DX-170 · Capçalera i peu desats de la web pública (part 2)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/11/2026 16:25 | 8fc77209 | 3 noves i l'e2e del menú ampliada | [A comprovar] |

**En tres línies:** el pilot ja desa el text de la capçalera i del peu de la web (WP9) i, amb el lot 2, va posar l'etiqueta `{% chrome_public %}`. Faltava ensenyar-los. Ara qui visita la web veu el text de la capçalera en una línia discreta sota el menú i, al final de cada pàgina, el peu, amb els salts de línia que hi hagi posat qui l'edita.

## Què s'ha fet
- `templates/website/_menu_public.html`: el text de la capçalera (`capcalera-lema`), fora de la condició del menú, perquè surti encara que no hi hagi cap enllaç.
- `templates/website/_chrome_peu.html`: el peu dins de `<footer class="peu-public">`; sense text, no surt cap peu buit.
- `templates/base.html`: `{% chrome_public %}` després del contingut, només per a qui no ha entrat, dins del bloc `peu_public` (una pantalla el pot buidar).
- `static/css/menu-public.css`: `capcalera-lema` (fila pròpia a sota de la capçalera) i `peu-public`.
- Proves: 3 noves a `apps/core/tests/test_menu_public_dx170.py` i l'e2e `test_menu_public.py` amb el text desat. `docs/design-system.md` §6.29 i `docs/estat/DX.md`.

## Decisions i perquè
- **El text de la capçalera, a sota i petit:** és un lema; la marca i el menú es queden a la fila de dalt i res no es mou quan el text és llarg. Reversible.
- **Text pla escapat** (RN-M07-10): una etiqueta HTML desada surt com a text; el peu converteix els salts de línia en `<br>`.
- **Res amb sessió:** com el menú, el soci té la seva navegació.

## Com se sap que funciona
- Les proves noves: el visitant veu el text escapat a la capçalera i el peu amb el salt de línia; amb sessió no surt; sense text no hi ha `<footer>` buit. Passen les del menú del pilot (`test_menus_07.py`), les de plantilles i les de pàgines d'`apps/accounts`, i l'e2e del menú amb la capçalera i el peu visibles.

## Comprovació §15.5
- **B:** cap animació ni element interactiu nou.
- **C:** vora superior del peu amb `--c-linia`; text secundari `--c-text-2`.
- **D:** cap botó; el text no competeix amb el menú.
- **Tokens:** cap color ni mida fora de `tokens.css`; cap `style=`.
- **Captures mirades** a 1280, 1024, 390 i 320 px, en clar i en fosc.

## Queda
- El menú «peu» (enllaços al peu) que porta el lot 3 del pilot: pintar-lo al peu públic quan sigui a master (petició del carril E).

## Evidències
- Una pàgina pública a 1280 px amb el text de la capçalera i el peu. `captures/2026-11-30_1625_T-DX-170b_capcalera-peu-1280.png`

  ![Notícies a 1280 px: a dalt, la marca, el menú en pastilla i l'interruptor del tema; a sota, centrat i petit, «Club de busseig de Barcelona (inventat)»; al final de la pàgina, separat per una línia, el peu amb l'adreça i el telèfon inventats en dues línies](captures/2026-11-30_1625_T-DX-170b_capcalera-peu-1280.png)

  *30/11/2026 16:25 (Europa/Madrid) · local, prova e2e, dades inventades · commit 8fc77209*

- A 390 px, en fosc. `captures/2026-11-30_1625_T-DX-170b_capcalera-peu-390-fosc.png`

  ![La mateixa pàgina a 390 px en fosc: el menú amb tres enllaços i «Més», el lema a sota i el peu al final](captures/2026-11-30_1625_T-DX-170b_capcalera-peu-390-fosc.png)

  *30/11/2026 16:25 (Europa/Madrid) · local, prova e2e, dades inventades · commit 8fc77209*
