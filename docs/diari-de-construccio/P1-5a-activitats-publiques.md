# P1-5a de l'auditoria · Activitats públiques: «Tipus», places lliures i cap «Curs · Curs»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 00:33 | e17f1eed | 6 unitàries noves, 1 e2e adaptada | [A comprovar] |

**En tres línies:** a /activitats/ el filtre deia «Classe» i filtrava per curs o sortida, però la xip de cada fila ensenyava el subtipus («Immersió»), i no hi havia places lliures. A la fitxa sortia «Curs · Curs», «Places 8» era el total i «Programa del dia» es llegia dues vegades. L'auditoria ([T-DX-220](../plans/auditoria-disseny-2026-12.md), 6c i P1-5) i la resposta P-988 A («Queden N de M places») ho resolen: ara el filtre és «Tipus», la xip mostra el mateix camp, hi ha la columna «Places lliures» i la fitxa diu «Queden N de M places».

## Què s'ha fet
- `templates/activities/public_list.html`: etiqueta «Tipus» (id `filtre-tipus`); la xip mostra `kind_label` (Curs o Sortida), el mateix camp que el filtre; columna «Places lliures» amb `data-etiqueta`: «Queden N de M» o, a 0, «Places exhaurides» (el mateix text que el bloc d'activitat de la web).
- `templates/activities/public_detail.html`: «Places» diu «Queden N de M places»; la taula del programa pren el nom del títol (`aria-labelledby`) i ja no té `caption`.
- `templates/activities/_convite_cap.html` (àrea del DISSENY): només la condició que no escriu el tipus quan és igual a la classe.
- Les places lliures surten de `public.free_places`, que ja feia servir `enrolment.free_places`: el mateix criteri que la inscripció. Cap servei nou, cap migració, cap CSS.

## Decisions i perquè
- **El camp del filtre i de la xip és la classe (curs o sortida)**, no el subtipus: és el que ja filtrava el servei i el que diu la fitxa. El paràmetre de l'adreça continua sent `classe`, perquè els enllaços que ja circulen funcionin. Reversible.
- **Programa del dia:** es manté el títol `h2` (navegació per títols) i la taula s'hi lliga amb `aria-labelledby`, en lloc de mostrar el `caption`, que en aquest sistema és text petit i gris i no faria de títol de secció. El text surt una sola vegada a l'HTML. Reversible.
- **Fora d'aquesta tasca:** la xip neutra (DISSENY), el text de cancel·lació (P1-5b), el preu al llistat i marcar «Activitats» al menú (DISSENY).

## Com se sap que funciona
- `apps/activities/tests/test_publiques_p15a.py`: el filtre diu «Tipus» i les xips són opcions del filtre; «Queden 4 de 5» al llistat i «Places exhaurides» quan és ple, al llistat i a la fitxa; «Queden 7 de 8 places» a la fitxa; un curs no diu «Curs · Curs» i una sortida continua dient «Sortida · Immersió»; «Programa del dia» surt una sola vegada, amb `aria-labelledby`.
- E2E `test_activitats_public.py`: filtra per «Tipus» i obre la fitxa; a 320 px, sense desbordar.

## Evidències
- Captura: `captures/2026-12-16_0033_P1-5a_llistat-1280.png`
  ![Cursos i sortides, 1280 px](captures/2026-12-16_0033_P1-5a_llistat-1280.png)
  *16/12/2026 00:33 (Europa/Madrid) · local, dades inventades (e2e) · commit e17f1eed*
- Captura: `captures/2026-12-16_0033_P1-5a_llistat-390.png`
  ![Cursos i sortides, 390 px](captures/2026-12-16_0033_P1-5a_llistat-390.png)
  *16/12/2026 00:33 (Europa/Madrid) · local, dades inventades (e2e) · commit e17f1eed*
- Captura: `captures/2026-12-16_0033_P1-5a_detall-1280.png`
  ![Fitxa d'una sortida, 1280 px](captures/2026-12-16_0033_P1-5a_detall-1280.png)
  *16/12/2026 00:33 (Europa/Madrid) · local, dades inventades (e2e) · commit e17f1eed*
- Captura: `captures/2026-12-16_0033_P1-5a_detall-390.png`
  ![Fitxa d'una sortida, 390 px](captures/2026-12-16_0033_P1-5a_detall-390.png)
  *16/12/2026 00:33 (Europa/Madrid) · local, dades inventades (e2e) · commit e17f1eed*
- Sortida de proves · commit e17f1eed · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/activities/tests apps/website/tests -q
  1801 passed
  $ pytest -m e2e apps/core/tests/e2e/test_activitats_public.py -q
  1 passed
  ```
