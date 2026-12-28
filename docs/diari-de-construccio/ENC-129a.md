# ENC-129 (a) · Cada xifra porta al seu llistat: socis, quotes, llicències, material i missatges

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 08:34 | 133aee76 | 431 unitàries i 52 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** al dashboard, «3 socis impagats» és ara un enllaç que diu «Veure els 3 impagats» i obre exactament aquests tres. Abans obria el llistat sencer i calia tornar a filtrar. Si el llistat ha de donar un altre nombre, no hi ha enllaç.

## Què s'ha fet
- **Sis indicadors amb el seu filtre:** socis actius (també per tipus), altes del període, impagats, llicències per renovar, material per revisar i missatges pendents. La taula és a l'[ENC-129](../plans/millores-2026-12/lot-b.md#enc-129).
- **La xifra i el llistat surten de la mateixa consulta.** El filtre va a l'adreça, i només porta estats i dates.
- **«Xifra del dd/mm/aaaa»** en lloc de l'enllaç quan la xifra és d'un altre dia: passa amb una xifra desada a la memòria cau abans de mitjanit.
- La segona part (b) hi afegeix les places, els ajuts, els departaments i les despeses sense factura.

## Decisions i perquè
- **L'enllaç es calcula per compte, no per bloc.** La memòria cau de les xifres és comuna, però dos comptes amb el mateix permís poden veure llistats diferents: qui no rep els missatges d'un motiu en trobaria menys. En aquest cas la xifra surt sense enllaç.
- **Una persona anonimitzada compta com a alta i no surt a cap llistat.** Si n'hi ha una al període, l'enllaç de les altes no surt.
- **Se substitueix la P-661**, que deia que l'enllaç no portava el període.

## Problemes trobats
- **«Material per revisar» obria l'informe de material, no les revisions.** Ara obre la pantalla de revisions.
- **Les llicències per renovar comptaven també les que encara no han començat**, que al llistat surten com a «Vigent més endavant». Ara la xifra i el llistat fan servir la mateixa funció (`to_renew`).

## Com se sap que funciona
- `apps/dashboard/tests/test_xifres_al_llistat_enc129.py`: una prova per indicador obre l'enllaç de debò i compara el nombre; sense permís no hi ha cap adreça a l'HTML; el dia passat; i cap dada personal a l'enllaç. El rellotge és a les 0.30 h de Barcelona, quan en UTC encara és el dia abans.
- Al navegador, `test_xifres_al_llistat_enc129.py` va del dashboard a dos llistats i hi troba el mateix nombre.

## Evidències
- El panell general, [1280 px](captures/2026-12-28_0845_ENC-129a_dashboard-1280.png) i [390 px](captures/2026-12-28_0845_ENC-129a_dashboard-390.png); les altes del període, [1280 px](captures/2026-12-28_0845_ENC-129a_altes-1280.png) i [390 px](captures/2026-12-28_0845_ENC-129a_altes-390.png).
  *28/12/2026 08:45 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 133aee76*
- Sortida de proves · commit 133aee76 · executada el 28/12/2026 en local (PostgreSQL 16):
  ```
  431 passed in 425.13s (0:07:05)                (dashboard, llistats tocats, previsualitzacions)
  14 passed, 1 warning in 141.35s (0:02:21)      (navegador: dashboard)
  12 passed, 1 warning in 178.12s (0:02:58)      (navegador: missatges de contacte i web)
  26 passed, 1 warning in 294.65s (0:04:54)      (navegador: socis, quotes i llicències)
  ```
