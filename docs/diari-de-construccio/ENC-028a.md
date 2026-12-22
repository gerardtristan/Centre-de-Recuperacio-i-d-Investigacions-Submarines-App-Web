# ENC-028 (a) · El pas de la fitxa a llicències conserva la caducitat que ha declarat el soci

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 19:15 | c6332ff4 | 6 unitàries noves | [A comprovar] |

**En tres línies:** un soci pot dir quan caduca la seva llicència, i la secretaria ho confirma després. Quan l'administrador passava els registres de la fitxa al mòdul de llicències, aquella data es perdia sense cap avís. Ara passa amb la llicència, encara «per confirmar», i no es perd tampoc si el pas es desfà.

## Què s'ha fet
- `apps/licences/imports.py`: la llicència del pas únic neix amb la data declarada i `expiry_confirmed = false`, l'estat que ja té una data que el titular declara al 06 (RN-M06-24 i 26).
- `apps/members/licence_copy.py`: mentre el 06 no té cap data confirmada, el registre de la fitxa conserva la del soci com a declarada (RN-M01-77), en rebre l'esdeveniment i a la comprovació diària (054).
- Cap migració, cap pantalla nova i cap permís canviat.

## Decisions i perquè
- **L'esdeveniment del 06 no canvia:** continua dient que la caducitat és desconeguda. Qui escolta no pot prendre una data declarada per una de confirmada; és el 01 qui sap que ja en tenia una de declarada.
- **Desfer el pas no ha de tornar res:** com que la data ja no s'esborra, el registre queda igual que abans.

## Problemes trobats
- L'error es va trobar llegint el codi, en comparar les dues llistes de l'ENC-028. Amb la data conservada, la comprovació diària l'hauria buidat i hauria deixat la marca «declarada» sense data, que la base de dades no accepta: la prova del pas i la comprovació diària junts ho cobreix.
- Un pas fet abans d'aquest arreglo no recupera les dates sol; la data continua al registre d'activitat (`members.licence_record.expiry_declared`). Encara no hi ha producció.

## Com se sap que funciona
- Cinc de les sis proves fallaven abans de l'arreglo. Comproven: el pas amb una data declarada, amb una de confirmada i sense; desfer-lo, amb la comprovació diària i sense, deixa els registres exactament iguals; la comprovació no esborra la declarada i sí que hi porta la confirmada; i ningú la tracta com a vigent (esdeveniment, `licence_record`, `licences.current`, avisos i les dues confirmacions en bloc).

## Evidències
- Sense captures: la tasca no toca cap pantalla.
- Sortida de proves · commit c6332ff4 · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (les proves noves i les dels registres, la còpia, el pas i la confirmació: 13 fitxers)
  152 passed
  ```
