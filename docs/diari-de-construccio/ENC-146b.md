# ENC-146 (a) · La pestanya «Impacte ambiental» de l'activitat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 07:00 | 707af19d | 833 unitàries i 16 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** els resultats, els documents i les fotos d'una sortida de medi ambient ja no són una pantalla a part: són una pestanya de la fitxa de l'activitat. Abans del dia, la pestanya diu a partir de quan s'hi podran posar els resultats.

## Què s'ha fet
- **Dues pestanyes a la fitxa:** «Resum», que és la fitxa de sempre, i «Impacte ambiental». Només surten a les activitats de medi ambient.
- **Els resultats i els documents, de costat.** Al mòbil, l'un sota l'altre. Les fotos, a sota.
- **L'adreça no canvia:** els enllaços antics porten a la pestanya.

Encàrrec: [ENC-146](../plans/millores-2026-12/lot-e.md#enc-146) (decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)).

## Decisions i perquè
- **La data que es diu és l'últim dia de l'activitat,** no el primer: fins llavors no es pot marcar com a feta, i sense això no s'hi poden posar resultats.
- **La junta la veu sense pestanyes:** pot llegir els resultats, però no obrir la fitxa. Una sola pestanya no portaria enlloc.
- **Els comentaris no s'hi anuncien.** Són la part següent.

## Problemes trobats
- A la fitxa hi queda, de moment, el botó «Resultats ambientals», que porta al mateix lloc. Altres feines tocaven aquell fitxer i es traurà després.
- Una prova de navegador del llistat d'activitats, que no té a veure amb això, va fallar un cop i va passar en repetir-la.

## Com se sap que funciona
- Proves: l'enllaç antic porta a la pestanya; qui no hi té permís no la veu; i el text canvia segons si el dia ha arribat, si l'activitat és feta o si s'ha cancel·lat.
- Una prova al navegador hi entra des de la fitxa, abans i després del dia, i amb un compte de la junta.

## Evidències
- ![Abans del dia, a 1280 px](captures/2026-12-29_0651_ENC-146b_abans-1280.png)
- ![Abans del dia, a 390 px](captures/2026-12-29_0651_ENC-146b_abans-390.png)
- ![Amb resultats, a 1280 px](captures/2026-12-29_0651_ENC-146b_amb-resultats-1280.png)
- ![Amb resultats, a 390 px](captures/2026-12-29_0651_ENC-146b_amb-resultats-390.png)
- ![Només lectura, amb un compte de la junta, a 1280 px](captures/2026-12-29_0651_ENC-146b_nomes-lectura-1280.png)
- ![Només lectura, amb un compte de la junta, a 390 px](captures/2026-12-29_0651_ENC-146b_nomes-lectura-390.png)
  *29/12/2026 06:51 (Europa/Madrid) · entorn de proves, dades inventades · commit 707af19d*
- Sortida de proves · commit 707af19d · executada el 29/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (fitxers tocats i plantilles)
  833 passed
  $ pytest -m e2e (medi ambient, fotos, llistat i estats)
  1 failed, 15 passed
  $ pytest -m e2e (el fitxer que va fallar, sol)
  1 passed
  ```

## Termes nous
Cap.
