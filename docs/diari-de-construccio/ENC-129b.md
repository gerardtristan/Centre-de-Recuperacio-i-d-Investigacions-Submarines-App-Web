# ENC-129 (b) · Cada xifra porta al seu llistat: places, ajuts, departaments i despeses sense factura

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 08:57 | cfc9521f | 927 unitàries i 42 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** la resta de xifres del dashboard ([part (a)](ENC-129a.md)) també obren el seu llistat ja filtrat. «12 places lliures» obre les activitats que en tenen, i el resum del llistat torna a dir 12. Cada departament obre el seu informe, amb les dates del període.

## Què s'ha fet
- **Activitats:** un filtre nou, «Places a les properes» (amb places lliures o amb poca ocupació).
- **Calendari d'ajuts:** des del dashboard, només les dates dins dels dies d'avís, amb un enllaç per tornar a veure-les totes.
- **Despeses sense factura:** es poden filtrar per la data de la factura, a més del departament.
- **Ingressos i despeses per departament:** un enllaç a l'informe per a cada departament.

## Decisions i perquè
- **Les places són una suma, no files.** Per això l'enllaç diu «Veure les activitats amb places», sense nombre, i és el resum del llistat el que diu quantes activitats i quantes places són.
- **Els dos blocs d'activitats demanen ara el permís del llistat** (gestionar activitats) i no el de l'informe, perquè és on porten. Qui només té el de l'informe hi veu la xifra sense enllaç.
- **Els ingressos d'un departament** són a l'informe en dues línies, «Ajuts» i «Altres ingressos»: la xifra del dashboard és la suma.

## Problemes trobats
- **«Properes amb places lliures» no hi cabia** al desplegable a 1280 px. El camp es diu «Places a les properes» i les opcions són curtes.

## Com se sap que funciona
- `apps/dashboard/tests/test_xifres_al_llistat_enc129.py`: les proves que falten, una per indicador, comparen la xifra amb la que diu el llistat.
- Al navegador, `test_xifres_al_llistat_enc129.py` segueix també els enllaços de les places, els ajuts i les despeses.

## Evidències
- Les activitats amb places, [1280 px](captures/2026-12-28_0912_ENC-129b_activitats-1280.png) i [390 px](captures/2026-12-28_0912_ENC-129b_activitats-390.png); el panell econòmic, [1280 px](captures/2026-12-28_0912_ENC-129b_economic-1280.png) i [390 px](captures/2026-12-28_0912_ENC-129b_economic-390.png).
  *28/12/2026 09:12 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit cfc9521f*
- Sortida de proves · commit cfc9521f · executada el 28/12/2026 en local (PostgreSQL 16):
  ```
  927 passed in 683.85s (0:11:23)                (dashboard, activitats, despeses, ajuts, previsualitzacions)
  9 passed, 1 warning in 219.36s (0:03:39)       (navegador: dashboard i calendari d'ajuts)
  13 passed, 1 warning in 134.71s (0:02:14)      (navegador: activitats)
  20 passed, 1 warning in 200.48s (0:03:20)      (navegador: despeses i ajuts)
  ```
