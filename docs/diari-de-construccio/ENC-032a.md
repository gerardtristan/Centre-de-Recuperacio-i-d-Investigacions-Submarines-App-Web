# ENC-032 (a) · Quatre errors petits: llicències, lloguer, altres ingressos i comentaris

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 20:37 | 249aa251 | 10 unitàries noves; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** si el tresorer s'equivoca i anul·la un pagament a mà de seguida, la llicència ja no queda com a pagada. L'avís del lloguer de material d'un nen o una nena va al seu representant. I un doble clic a «Altres ingressos» ja no apunta els diners dues vegades.

## Què s'ha fet
- **Llicències:** `on_charge_paid` comprova que el càrrec continua pagat quan arriba l'esdeveniment, com ja feien les inscripcions i el carnet físic.
- **Lloguer de material:** l'avís fa servir la regla comuna del destinatari (ENC-025). Si no hi ha cap adreça, no surt res i el lloguer es desa igual. El càrrec continua apagat (P-531).
- **«Altres ingressos»:** el formulari porta una clau única (`expenses/0012`), com el de «Factura manual» (ENC-033).
- **Comentaris** dels avisos de marge baix i dels ajuts: ja no diuen que esperen la safata, que existeix des de l'ENC-004.
- **P-333:** hi consta què no canvia quan es corregeix el pagament d'una inscripció o d'una llicència.

## Decisions i perquè
- **La clau es comprova al servei, no a la pantalla:** dues peticions alhora arriben al mateix temps, i només la base de dades les pot ordenar. La segona desfà el seu moviment i torna l'ingrés de la primera.
- **La mateixa clau amb unes altres dades es rebutja:** val més avisar que perdre un canvi sense dir res.

## Problemes trobats
- Un menor de 14 anys amb correu propi i sense representant feia fallar l'assignació sencera amb el càrrec del lloguer encès.
- **No tocat:** el formulari d'ingrés d'un ajut té el mateix problema del doble clic; el servei ja accepta la clau.
- **No tocat:** la facturació (apagada) tampoc no mira si el càrrec continua pagat quan arriba l'esdeveniment.
- **No tocat:** les regles RN-M09-14 i RN-M09A-04 demanen també l'avís a l'app, i encara no hi és.

## Com se sap que funciona
- Les 10 proves noves fallaven amb el codi d'abans. Una fa dues peticions alhora de veritat i en surt un sol ingrés.
- e2e a `test_despeses.py`: un doble clic a «Registra l'ingrés».

## Evidències
- Sense captures noves: la clau no es veu i cap pantalla no canvia. S'han mirat les de «Altres ingressos» a 1280 i 390 px.
- Sortida de proves · commit 249aa251 · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (llicències, lloguer, altres ingressos, ajuts i correcció de pagaments a mà)
  93 passed
  $ pytest -q -m e2e (altres ingressos)
  1 passed
  ```

## Termes nous
- Cap.
