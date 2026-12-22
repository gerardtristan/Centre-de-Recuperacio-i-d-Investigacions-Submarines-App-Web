# DEMO-ANY-7 · Un any de dades de demostració: despeses, altres ingressos, ajuts i voluntariat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:43 | 9b8a9761 | 7 unitàries noves | [A comprovar] |

**En tres línies:** el conjunt «any» ja porta els diners que surten del club: 50 despeses amb factura, el que es paga a la federació per les llicències, sis ingressos que no venen dels socis, quatre ajuts i 160 hores de voluntariat. Cada cosa hi és amb la data del dia que va passar, i el marge de cada activitat surt sol.

## Què s'ha fet
- **Despeses:** es registren el dia de la factura i es paguen cinc dies després; una queda anul·lada. Les d'una activitat s'hi imputen del tot.
- **Federació:** una factura per mes amb el cost de les llicències tramitades, llegit de la base.
- **Ajuts:** un de concedit i a mig justificar, un en preparació, un de denegat i un de detectat.
- **Voluntariat i altres ingressos:** els dels apartats 13.3 i 13.5.

## Decisions i perquè
- **El banc, la caixa i el tancament del 2025 van a part** (DEMO-ANY-7b): tot junt passava de les 400 línies de codi per PR.
- **La federació té proveïdor i categoria propis:** el document en dona l'import total, però cap despesa.
- **Totes les factures són el mateix PDF** d'una pàgina, «Document de prova»: sense factura, l'app no deixa tancar una activitat.

## Problemes trobats
- El document compta 35,00 € de quota del soci 154, que és exempt per edat (Q-002). L'app no els cobra i mana l'app: 28.494,00 € cobrats i no 28.529,00 €.
- L'app no deixa presentar un ajut amb un document per fer: el certificat bancari de J1 queda com a requeriment obert.

## Com se sap que funciona
- Una sola càrrega de tots els plans comprova el cobrat per mes i per columna, les 50 despeses, els ingressos i el marge real de cada activitat de la taula 16.4.
- **No es comprova encara el cost del material** de cada activitat: l'apartat 12 no està carregat.

## Evidències
- Sortida de proves · commit 9b8a9761 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/expenses/tests/test_demo_year_09.py
  7 passed in 151.79s
  ```
- La part d'aquesta entrada triga uns 8 segons dels 2 minuts i mig de la càrrega.
