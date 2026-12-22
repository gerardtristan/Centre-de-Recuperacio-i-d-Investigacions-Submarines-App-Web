# DEMO-ANY-5 · Un any de dades de demostració: les sortides, les xerrades i les activitats futures

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:32 | aa4aade9 | 6 unitàries noves | [A comprovar] |

**En tres línies:** el conjunt «any» ja té les 38 activitats fetes entre el setembre del 2025 i el desembre del 2026, amb inscripcions, pagaments, assistència, incidències i resultats ambientals. També hi ha 12 activitats futures, amb dates que depenen del dia de la càrrega, perquè sempre n'hi hagi d'obertes, plenes, en esborrany i cancel·lades.

## Què s'ha fet
- **Les 38 activitats de l'apartat 10**: cada persona s'inscriu i paga el dia que li toca; el vespre de l'activitat es passa llista i es registren els resultats, i deu dies després es tanca.
- **Les cancel·lacions:** la sortida del 29/03/2026 per mala mar, amb la devolució a tothom, i dues persones que s'esborren a temps (304 € tornats en total).
- **Les 12 futures de l'apartat 11**, amb una de plena i llista d'espera, tres inscripcions pendents de pagar i tres devolucions que esperen el tresorer.

## Decisions i perquè
- **Les futures copien el lloc i el projecte d'una activitat feta igual**, com diu el document. La correspondència és una taula curta al codi.
- **Les inscripcions pendents de pagar tenen el termini màxim** (240 hores) i són del dia abans de la càrrega: amb les 72 hores de sempre caducarien soles al cap de tres dies.

## Problemes trobats
- Cap. Els recomptes i els imports del document han quadrat a la primera; les diferències de forma són al cos de la PR.

## Com se sap que funciona
- 320 participacions, activitat per activitat, amb 12 absències; 136,65 kg de residus i 30 espècies diferents.
- Els cobraments mes a mes són els de la columna «Sortides i trobades» de l'apartat 16.2: 6.734 €.

## Evidències
- Sortida de proves · commit aa4aade9 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/activities/tests/test_demo_year_outings.py
  6 passed
  ```

## Termes nous
- Cap.
