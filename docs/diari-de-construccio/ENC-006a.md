# ENC-006a · Inventari de peces del material

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 23:43 | 6b2a0045 | 11 unitàries noves, 1 e2e nova | [A comprovar] |

**En tres línies:** els serveis de l'inventari (T-M03-03) existien des del novembre, però no hi havia cap pantalla: una peça només es podia donar d'alta des de les dades inventades. Ara qui té MT3 (responsable de material, de cursos i sortides, tresorer, president i administrador) té «Material → Inventari»: la llista de peces, l'alta, la fitxa amb l'edició, el canvi d'estat, la baixa amb motiu i l'historial.

## Què s'ha fet
- Vistes `apps/equipment/views_inventory.py`: la llista amb el formulari de l'alta i la fitxa d'una peça amb tres formularis (dades, estat i baixa). Tot passa pels serveis d'`inventory` (`create_item`, `update_item`, `change_status`, `history`), que tornen a comprovar MT3 i deixen el registre.
- Plantilles `templates/equipment/inventory.html`, `item.html` i `_item_status.html`: només components que ja existien (taula, `dades-soci`, formulari, estat, `boto-perill`).
- Menú: entrada nova «Inventari» al grup «Material», amb MT3 de consulta (text i lloc provisionals per a DISSENY).
- Detall: [encàrrec ENC-006](../funcionalitats/encarrecs.md#enc-006), punt (a), i [M03](../planning.md#M03).

## Decisions i perquè
- **Només MT3, també per veure:** la llista de peces és feina de qui manté l'inventari. L'stock (MT4, també l'instructor i la junta en consulta) és una altra pantalla, que no és d'aquest encàrrec.
- **La baixa, a part i amb motiu:** no es desfà (RN-M03-04), per això porta el botó de perill en un formulari propi, sota de la resta, i el motiu és obligatori.
- **La mida segons el tipus:** a la fitxa, el formulari només ensenya la talla o els litres que el tipus porta. A l'alta, el tipus encara no es coneix: surten tots dos i el servei rebutja el que no toca.
- **Historial = registre d'activitat:** cada camp canviat té la seva fila amb el valor anterior i el nou; no es pot editar.
- **Sense migració ni valors al codi:** els tipus, el codi `MAT-NNNN` (format, VC-30) i els estats ja eren al model.

## Problemes trobats
- A la primera captura, l'historial deia «Estat · Estat» i el cost sortia com «120,5»: el camp «estat» ja és l'acció, i el cost es passa a euros amb dos decimals.
- El responsable de cursos i sortides també té MT3 a la matriu revisada: la primera versió de la prova el posava entre els que no hi poden entrar.

## Com se sap que funciona
- Primer la prova que falla: `test_inventory_views.py` fallava (la ruta no existia) abans del canvi.
- Proves de l'alta amb el codi següent, de l'error d'una ampolla sense litres, de l'edició amb el valor anterior a l'historial, de la baixa sense motiu (no es fa), d'un canvi d'estat no permès i de «no trobat» sense MT3 (instructor, junta i secretaria), també per POST.
- E2e `test_the_keeper_adds_edits_and_retires_a_piece`: alta, en revisió, baixa amb motiu i historial, a 1280, 390 i 320 px.

## Evidències
- Captura: `captures/2026-12-20_2343_ENC-006a_inventari-1280.png` i `-390.png`
  *20/12/2026 23:43 (Europa/Madrid) · local, dades inventades · commit 6b2a0045*
- Captura: `captures/2026-12-20_2343_ENC-006a_peca-1280.png` i `-390.png`
  *20/12/2026 23:43 (Europa/Madrid) · local, dades inventades · commit 6b2a0045*
