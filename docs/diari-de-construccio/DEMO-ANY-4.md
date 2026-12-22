# DEMO-ANY-4 · Un any de dades de demostració: altes, quotes, remeses, baixes i llicències

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:38 | 58f53299 i 9d1072dd | 10 unitàries noves | [A comprovar] |

**En tres línies:** els socis del conjunt «any» ja tenen vida. S'hi donen d'alta setze persones, es paguen les quotes de l'any amb tots els mètodes, hi ha dos socis amb rebuts retornats, tres baixes i quaranta-set peticions de llicència. Les renovacions no s'escriuen: les genera la tasca diària de l'app, com faria de debò.

## Què s'ha fet
- **Altes:** la sol·licitud (web, o presencial amb el pare per als dos menors), l'aprovació, la quota i el compte. També les pendents, l'aprovada sense pagar i la rebutjada que la secretaria troba avui.
- **Quotes:** targeta, Bizum, transferència i efectiu, amb el servei de pagament comú del conjunt. Les domiciliades, amb mandat, remesa, fitxer del banc i liquidació.
- **Retorns:** el 122 paga després amb targeta; el 131 torna a fallar al reintent i el tresorer el marca impagat.
- **Canvis:** el pas a ple dret del 146 amb el suplement, el carnet físic del 135, la correcció de dades del 128, la còpia de dades del 120 i les homologacions del 147, el 148 i el 156.
- **Llicències:** declarades, demanades, pagades, tramitades i actives, i les que queden a mig fer per a l'any vinent.

## Decisions i perquè
- **Una remesa per dia de cobrament, i no una per mes.** Una remesa cobra tots els rebuts el mateix dia. Si s'agrupessin per mesos, canviarien les dates de pagament i, amb elles, les properes renovacions que diu el document.
- **Catorze dies d'avís previ i no cinc**, que és el mínim que accepta l'app. Per això el tresorer canvia l'ajust i les quotes surten trenta dies abans.
- **Les altes s'aproven el dia de l'alta**: l'app hi posa la data de l'aprovació.

## Problemes trobats
- El document compta 35 € de quota d'en Lluc (154), que té 11 anys. L'app no cobra quota fins l'any que se'n fan 15. Mana l'app: el març del 2026 són 755 € i no 790 €.
- La llicència de 365 dies caduca un dia abans que al document: el primer dia compta.

## Com se sap que funciona
- La prova carrega l'any sencer i en compara els números amb les taules del document: 52 actius, 1 impagat i 3 baixes; les quotes i les llicències cobrades de cada mes; els rebuts i els totals de les remeses; i les properes renovacions.
- La càrrega també acaba bé si es fa dos mesos més tard (20/02/2027).
- Triga uns 35 segons.

## Evidències
- Sortida de proves · commit 9d1072dd · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/members/tests/test_demo_year_life.py apps/members/tests/test_demo_year.py
  17 passed
  ```

## Termes nous
- **Remesa:** l'ordre que el club envia al banc perquè cobri diversos rebuts domiciliats alhora.
