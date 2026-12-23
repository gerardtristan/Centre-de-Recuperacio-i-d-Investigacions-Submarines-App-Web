# Error · La còpia d'una activitat sortia sense cost de material previst

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 09:29 | a9f302ca | 2 noves i 1 adaptada; 262 dels fitxers afectats i 8 e2e, en verd | [A comprovar] |

**En tres línies:** en duplicar una activitat, el «Cost de material previst» de la còpia quedava buit. La RN-M02-44 diu que s'ha de tornar a calcular. Ara la còpia surt amb el cost del seu material.

## Què passava
- El cost es calculava en crear una activitat, però no en duplicar-la. La duplicació la desa per un altre camí.
- El marge previst de la còpia no comptava el material i sortia més alt del que tocava, fins que algú hi posava el cost a mà.

## Què s'ha fet
- `apps/activities/duplicate.py` calcula el cost al final, quan el material de l'original ja és a la còpia. És el mateix càlcul que en crear una activitat.

## Decisions i perquè
- **No es copia res del cost de l'original:** ni una correcció feta a mà, ni el seu motiu, ni l'avís que el material ha canviat. La còpia comença neta, amb el seu cost estàndard.
- **Si l'original segueix la plantilla, la còpia també,** i el cost surt de la plantilla.
- **Les còpies que ja existien no canvien.** Encara no hi ha dades reals, i el cost s'hi pot posar a mà. La demostració no duplica cap activitat.

## Com se sap que funciona
- Dues proves fallaven abans de l'arreglo, amb el cost buit: la còpia amb material propi i la còpia que segueix la plantilla.
- La primera parteix d'un original amb una correcció a mà i amb l'avís encès. També comprova que l'original no canvia.
- La prova que donava per bo el cost buit ara espera un zero, el cost d'una activitat sense material.

## Evidències
- Cap pantalla no canvia de forma: per això no hi ha captures.
- Sortida de proves · commit a9f302ca · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (les dues proves noves, abans de l'arreglo)
  2 failed
  $ pytest -q (duplicar, cost, material típic, activitats i marges)
  262 passed
  $ pytest -q -m e2e (duplicar, cost de material i mínimes)
  8 passed
  ```
