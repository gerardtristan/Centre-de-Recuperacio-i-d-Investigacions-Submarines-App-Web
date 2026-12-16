# MIL-C1 · Catàleg: la pàgina diu quin és «l'ajust general» dels requisits i enllaça la seva fitxa

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 22:40 | 389f1cc6 | 2 noves | [A comprovar] |

**En tres línies:** Al catàleg, a «Tipus de sortida», ara es veu quin és el valor de l'ajust general («Avís» o «Bloqueig») quan un tipus diu «El de l'ajust general». Si la persona pot veure els ajustos, hi ha un enllaç directe a la fitxa d'aquell ajust per canviar-lo.

## Què s'ha fet
- `catalogue_view` calcula el valor real de VC-24 (`business_settings.get` i `display_value`, el nom que té a la llista d'opcions) i l'enllaç.
- La plantilla `activities/catalogue.html` ho mostra en una frase sota l'explicació de la taula.
- L'enllaç només surt amb el permís de veure l'apartat «Activitats» dels ajustos; el text és «Canvia'l» amb permís d'edició i «Mira'l» amb només consulta.

## Decisions i perquè
- L'enllaç va directe a la fitxa de l'ajust (`administration:setting_detail`), que ja és una pantalla d'un sol ajust: no cal ressaltar res, i no s'ha tocat cap CSS.
- El valor surt per a qualsevol persona que ja veu el catàleg (no és cap dada personal); només l'enllaç depèn del permís.

## Problemes trobats
La clau de la URL de la fitxa és la clau completa (`activities.default_requirements_mode`), no la curta; la prova ho va enganxar.

## Com se sap que funciona
`apps/activities/tests/test_admin_catalogue.py`: amb permís (valor «Avís», enllaç, i després «Bloqueig» en canviar l'ajust) i sense permís (valor sense enllaç).

## Evidències
- Sense captures: la sessió MILLORES no ha pogut fer les captures a 1280 i 390 px (màquina justa de memòria); les fa el CI o la revisió.
- Sortida de proves · commit 389f1cc6 · executada el 16/12/2026 en local (PostgreSQL): `test_admin_catalogue.py` 13 passed

## Termes nous
Cap.
