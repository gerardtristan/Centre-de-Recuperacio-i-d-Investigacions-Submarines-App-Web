# ENC-121 (b) i ENC-145 · Activitats, homologacions i baixes, amb cercador

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 19:37 | 858ad30a | 8 unitàries noves, més les dels fitxers tocats i 28 de navegador | [A comprovar] |

**En tres línies:** a «Cursos i sortides», «Homologacions pendents» i les baixes ara es pot buscar un nom o un títol, triar unes dates i ordenar per columnes. Les sol·licituds de baixa ja tancades passen a una pestanya pròpia, «Historial». Ningú no veu res que abans no veiés.

## Què s'ha fet
- **Els tres llistats fan servir el servei comú de l'[ENC-120](ENC-120.md)** ([especificació](../plans/millores-2026-12/lot-a.md#enc-121)): la mateixa barra, les mateixes capçaleres i les mateixes pàgines que als socis i als pagaments.
- **Activitats:** es busca pel títol i pel lloc, amb la data d'inici.
- **Homologacions:** es busca per la persona i pel número de la titulació d'origen, amb la data de la petició. El filtre de les que fa dies que esperen la federació (ENC-135) és ara un desplegable, i l'adreça `?espera=1` continua valent.
- **Baixes ([ENC-145](../plans/millores-2026-12/lot-e.md#enc-145)):** «Per respondre», amb el nombre, i «Historial», amb filtre d'acceptades i no acceptades. Són les mateixes dues pestanyes que a les altes ([ENC-136](ENC-136-historial.md)).

## Decisions i perquè
- **Sense triar cap estat, les activitats continuen sent les que estan en preparació o en marxa.** «Totes» és una opció del desplegable. Els enllaços del tauler (`?estat=done`, `?estat=reforc`) no canvien.
- **Una persona anonimitzada no es troba amb la cerca**, ni pel nom ni pel número de titulació. A l'historial de baixes, la seva fila encara surt si es busca l'activitat.
- **Les llicències van en una altra PR**, perquè totes juntes passaven de 800 línies.

## Problemes trobats
- **A les homologacions, el nom no es podia clicar.** La capa que fa clicable tota la fila tapava l'enllaç a la fitxa del soci (ENC-122). Ara el nom porta al soci i el botó «Fitxa», a l'homologació.
- **L'avís de llista buida mentia si es combinava el filtre d'espera amb una cerca**: deia que cap homologació no esperava. Ara diu que cap no coincideix amb la cerca i els filtres.

## Com se sap que funciona
- `test_llistats_enc121.py`: per a cada llistat, una cerca, unes dates i un ordre; el filtre d'espera amb cerca i a l'adreça; la persona anonimitzada; les dues pestanyes i qui té el permís (AC31).
- Les proves que ja hi havia dels comptadors, el filtre d'espera, la duplicació i les baixes continuen passant.
- Al navegador: respondre una baixa i trobar-la a l'historial.

## Evidències
- Activitats, [1280 px](captures/2026-12-27_1936_ENC-121-b_activitats-llistat-1280.png) i [390 px](captures/2026-12-27_1936_ENC-121-b_activitats-llistat-390.png); homologacions, [1280 px](captures/2026-12-27_1936_ENC-121-b_homologacions-pendents-1280.png) i [390 px](captures/2026-12-27_1936_ENC-121-b_homologacions-pendents-390.png); baixes per respondre, [1280 px](captures/2026-12-27_1936_ENC-121-b_sollicituds-de-baixa-1280.png), i l'historial, [1280 px](captures/2026-12-27_1936_ENC-121-b_sollicituds-de-baixa-tancades-1280.png) i [390 px](captures/2026-12-27_1936_ENC-121-b_sollicituds-de-baixa-tancades-390.png).
  *27/12/2026 19:36 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 858ad30a*
- Sortida de proves · commit 858ad30a · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest (llistats, homologacions en espera)              30 passed
  $ pytest (permisos de rutes, menú, tauler, plantilles…)   1956 passed
  $ pytest -m e2e (9 fitxers)                               26 passed, 2 failed
  # Dues proves velles: una buscava el resum al títol de la taula i l'altra no esperava el filtre.
  $ pytest -m e2e (4 fitxers, amb els dos corregits)        15 passed
  ```

## Termes nous
Cap.
