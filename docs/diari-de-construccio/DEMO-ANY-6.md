# DEMO-ANY-6 · Un any de dades de demostració: el material

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 01:01 | b9e92f03 | 6 unitàries noves | [A comprovar] |

**En tres línies:** el conjunt «any» ja té les 77 peces de material del document, amb les revisions, els lots que es deixen i es tornen a cada pràctica, i els lloguers a un centre. A propòsit, hi ha feina pendent per a qui en porta la gestió: una revisió vençuda, dues peces al taller i dues que no han tornat.

## Què s'ha fet
- **L'inventari** de la taula 12.1, amb el cost, la data de compra i la propera revisió de cada peça.
- **Les revisions** de l'apartat 12.2: ampolles i reguladors el 2025, i quatre reguladors altra vegada el 2026.
- **Els lots** dels cursos C01 i C04, sessió per sessió, i els de quatre sortides; **els lloguers** de la S12 i la S21, amb la llista enviada al centre tres dies abans.
- **El material típic** de les pràctiques de piscina i de mar, i qui porta el seu equip a cada immersió.

## Decisions i perquè
- **Un lot per sessió i no per curs.** Una mateixa peça surt en una immersió de l'1/05/2026 mentre dura el C04; amb una sola assignació per a tot el curs, l'app no deixaria fer-ho, i amb raó.
- **Les peces que no han tornat són de la S29 i no de la S28.** L'app no deixa tancar una activitat amb material fora, i el document vol la S28 tancada. La persona té plaça a totes dues sortides, el mateix dia.

## Problemes trobats
- Cap. Les diferències amb el document són al cos de la PR.

## Com se sap que funciona
- Cada peça es compara amb la seva fila del document: tipus, estat, cost i propera revisió.
- Cada lot es torna el mateix dia que es lliura, i les úniques peces fora són NEO-06 i ORD-02.

## Evidències
- Sortida de proves · commit b9e92f03 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/equipment/tests/test_demo_year.py
  7 passed
  ```

## Termes nous
- **Lot:** el neoprè, el jaquet, el regulador i l'ampolla que es deixen a una persona per a una pràctica.
