# DEMO-ANY-7b · Un any de dades de demostració: banc conciliat, caixa i exercici del 2025 tancat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:48 | 13de6f2b | 3 unitàries noves | [A comprovar] |

**En tres línies:** qui prova amb el compte de tresorer troba un any de banc de debò: extractes conciliats fins al novembre, sis línies del desembre per casar, cinc arqueigs de caixa i el 2025 tancat. El saldo final és el del document, menys una quota que l'app no cobra.

## Què s'ha fet
- **Proveïdor:** abona cada divendres les targetes i els Bizum de la setmana.
- **Banc:** el dia 1 de cada mes el tresorer importa l'extracte del mes anterior i en casa totes les línies.
- **Desembre:** quatre moviments amb parella i dos que no en tenen cap, una comissió de 4,50 € i una transferència de 38,00 €.
- **Caixa:** cinc arqueigs, l'últim amb 5,00 € de menys, i un traspàs de 100,00 € al banc.
- **Períodes:** un per mes; els del 2025 es tanquen el 31/01/2026.

## Decisions i perquè
- **La conciliació llegeix el que hi ha a la base** en lloc de tenir imports escrits: si canvia una quota o una sortida del document, el banc continua quadrant.
- **Es tanquen mesos i no un exercici:** és el que l'app sap fer.

## Problemes trobats
- Si es torna un cobrament que el proveïdor ja havia abonat, al seu compte falten diners. Es descompten del banc amb un traspàs, com faria un proveïdor de debò.

## Com se sap que funciona
- El saldo de l'última línia conciliada és el del banc a 30/11/2026, i no hi queda cap moviment per casar abans del desembre.
- El saldo de tots els comptes és 21.541,00 €: els 21.576,00 € del document menys la quota del 154, exempt per edat (Q-002).

## Evidències
- Sortida de proves · commit 13de6f2b · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/expenses/tests/test_demo_year_09.py
  10 passed in 168.71s
  ```
- La càrrega sencera triga uns 2 minuts i mig (157 s, amb la preparació de la base).
