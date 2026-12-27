# ENC-121 (b, segona part) · Les llicències, amb cercador i les que caduquen abans a dalt

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 19:58 | a8803a85 | 5 unitàries noves, més les del mòdul i 24 de navegador | [A comprovar] |

**En tres línies:** a «Llicències federatives» ara es pot buscar un titular o un número, triar unes dates de caducitat i ordenar per columnes. Les que caduquen abans surten primer. Qui no podia veure la caducitat ni el número tampoc no els pot endevinar buscant.

## Què s'ha fet
- **El llistat fa servir el servei comú de l'[ENC-120](ENC-120.md)** ([especificació](../plans/millores-2026-12/lot-a.md#enc-121)), com les [activitats, les homologacions i les baixes](ENC-121-b.md).
- **Els filtres d'abans hi són tots:** tipus, estat, categoria i «Caduca d'aquí a».
- **La consulta i les files s'han separat** (`listing.found` i `listing.rows`), perquè la pàgina només prepari les files que ensenya.

## Decisions i perquè
- **Les ja caducades, les cancel·lades i les no tramitades surten al final** ([P-1303](../decisions/pendents.md)). L'especificació deia «la que caduca abans»: al peu de la lletra, a dalt hi hauria les de fa anys.
- **Sense el permís de veure el detall (C6)** no hi ha ni el filtre de dates, ni l'ordre per caducitat, ni la cerca pel número. L'ordre és pel titular.
- **Una caducitat sense confirmar no filtra ni ordena**, perquè a la pantalla tampoc no surt la data.

## Problemes trobats
- **L'estat que es veu no és cap camp**: es calcula amb la data d'avui i un ajust. El filtre d'estat calcula primer quines hi entren, amb una sola consulta, i després es fan les pàgines.
- **La pantalla va tenir dos botons principals**, «Descarrega el fitxer» i «Filtra». La barra comuna ja s'ha corregit ([ENC-120 (c)](ENC-120c.md)) i en torna a haver un de sol. A les captures encara es veu com era abans.

## Després de la revisió (27/12/2026 21:17)
- **Les llicències tancades es queden al final en tots dos sentits.** En ordenar «Caduca» de més a menys, passaven a dalt.
- **Una adreça desada d'abans, `?estat=vives`, ja no ensenya cap error** a «Cursos i sortides». La llista ja era la bona.
- **Més proves:** l'ordre per estat, classe i lloc, i el pas de pàgina, a les activitats, les homologacions i l'historial de baixes.

## Com se sap que funciona
- `test_llistat_enc121.py`: l'ordre per defecte, la cerca, les dates, els filtres d'abans, un compte sense C6, la persona anonimitzada, les pàgines i el nombre de consultes.
- `test_permisos_06.py`: la cerca (`POST`) demana el mateix permís que el llistat.

## Evidències
- El llistat, [1280 px](captures/2026-12-27_1958_ENC-121-b_llicencies-1280.png) i [390 px](captures/2026-12-27_1958_ENC-121-b_llicencies-390.png).
  *27/12/2026 19:58 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit a8803a85*
- Sortida de proves · commit a8803a85 · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/licences apps/previews (i 5 fitxers més)   727 passed, 2 failed
  # Dues proves velles: una comptava un sol botó principal i l'altra llegia «form» del context.
  $ pytest (4 fitxers, amb els dos corregits)              133 passed
  $ pytest -m e2e (4 fitxers)                              23 passed, 1 failed
  # Va esgotar els 5 s d'espera amb l'ordinador molt carregat; repetida quatre vegades, bé.
  $ pytest -m e2e test_llicencies.py                       14 passed
  # Després de la revisió, commit 8cb7923e
  $ pytest (llicències, llistats, altes i plantilles)      746 passed
  $ pytest -m e2e (10 fitxers)                             45 passed
  ```

## Termes nous
Cap.
