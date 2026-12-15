# T-DX-226b · Formació i galeria de les pàgines inicials sense repeticions ni restes de la importació

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 16:45 | 0b149f5c | 5 noves, 1 adaptada | [A comprovar] |

**En tres línies:** la pàgina de formació repetia cada curs (el text i un cartell amb el mateix text) i començava amb l'índex del PDF. La galeria feia servir el text alternatiu de les imatges d'Instagram com a títol, i aquests títols tan llargs la feien desbordar a 1280 i a 390 px. Ara cada curs surt una vegada, i la galeria té els títols del club i no desborda.

## Què s'ha fet
- `apps/website/initial_pages.json` (auditoria P1-11, apartat 5.3). Només es treu o es mou text del club; no se n'escriu de nou.
- **Formació:**
  - sense el títol «Informació dels cursos», l'índex amb els números de pàgina del PDF ni els 17 cartells;
  - cada «(continuació)» va dins del seu curs;
  - fora la primera línia en majúscules, que repetia el títol;
  - «i» en lloc de «y»;
  - un botó «Cursos i sortides» (`/activitats/`) al costat d'«Escriu-nos».
- **Galeria:**
  - sense els 12 blocs «(la imatge anterior enllaça a …)»;
  - on aquest text era el títol, el títol és ara la primera línia del text del club;
  - fora el text «[correu … no copiat]»;
  - fora els enllaços d'inscripció externs, les crides a inscriure's d'activitats que ja han passat i les línies d'etiquetes enllaçades.
- `test_initial_pages_37.py`: la prova de les fotos mira la galeria, perquè la formació ja no té imatges.

## Decisions i perquè
- **El títol és la primera línia del text del club.** Així no s'escriu cap títol inventat.
- **Les publicacions passades es queden** com a galeria del que ha fet el club. Se'n treu només el que demana una acció que ja no es pot fer.
- **Fora d'abast:**
  - la fitxa de cada curs, enllaçada a la seva activitat oberta, és un bloc de DISSENY;
  - `overflow-wrap: anywhere` al contingut ric és CSS de DISSENY. Va proposat a la PR: amb aquest contingut ja no cal, però una URL llarga que s'hi escrigui des de l'editor tornaria a fer desbordar la pàgina.
- Les bases de dades que ja tenen les pàgines no es tornen a carregar (`load()` no sobreescriu).

## Problemes trobats
- A la vista prèvia en local, les imatges dels blocs no es carreguen: es veu el peu «Foto: C.R.I.S.» sense la foto. Passa igual abans i després d'aquest canvi, i no s'ha investigat.

## Com se sap que funciona
- `test_formacio_galeria_dx226b.py` (5 proves). Abans de canviar el fitxer, fallaven totes 5.
- Proves d'`apps/website`: 736 en verd.
- Amplada del document a la vista prèvia de la galeria: de 1385 a 1280 px a 1280, i de 745 a 390 px a 390.

## Evidències
- Captura: `captures/2026-12-15_1645_T-DX-226b_formacio-1280.png` (vista prèvia de l'esborrany, part de dalt)
  ![Formació, 1280 px](captures/2026-12-15_1645_T-DX-226b_formacio-1280.png)
  *15/12/2026 16:45 (Europa/Madrid) · local, dades inventades (seed_demo_data) · commit 0b149f5c*
- Captura: `captures/2026-12-15_1645_T-DX-226b_formacio-390.png`
  ![Formació, 390 px](captures/2026-12-15_1645_T-DX-226b_formacio-390.png)
  *15/12/2026 16:45 (Europa/Madrid) · local, dades inventades (seed_demo_data) · commit 0b149f5c*
- Captura: `captures/2026-12-15_1645_T-DX-226b_galeria-1280.png`
  ![Galeria, 1280 px](captures/2026-12-15_1645_T-DX-226b_galeria-1280.png)
  *15/12/2026 16:45 (Europa/Madrid) · local, dades inventades (seed_demo_data) · commit 0b149f5c*
- Captura: `captures/2026-12-15_1645_T-DX-226b_galeria-390.png`
  ![Galeria, 390 px](captures/2026-12-15_1645_T-DX-226b_galeria-390.png)
  *15/12/2026 16:45 (Europa/Madrid) · local, dades inventades (seed_demo_data) · commit 0b149f5c*
- Sortida de proves · commit 0b149f5c · executada el 15/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/website/tests -q
  736 passed
  ```
