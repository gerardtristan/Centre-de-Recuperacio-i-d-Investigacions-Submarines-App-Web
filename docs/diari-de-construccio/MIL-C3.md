# MIL-C3 · Activitat: el títol, si queda buit, es fa amb el nivell i el lloc

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 22:40 | a05603f2 | 3 noves | [A comprovar] |

**En tres línies:** Quan es crea una activitat i no s'hi escriu el títol, la plataforma el fa sola amb el nivell i el lloc, per exemple «Una estrella · Illes Medes». Si no hi ha ni nivell ni lloc, demana el títol com abans.

## Què s'ha fet
- `forms.automatic_title(level, place)`: l'únic lloc on es decideix el format (nivell i lloc units per « · »; màxim 140 caràcters).
- `ActivityForm`: el títol deixa de ser obligatori, l'ajuda diu «Si ho deixes buit, es farà amb el nivell i el lloc.» i, en netejar, es fa el títol; sense nivell ni lloc, error al camp.
- Proves: la funció pura, una sortida amb nivell i lloc, només lloc, títol escrit que es manté, i un curs amb el nivell de la fitxa i sense res.

## Decisions i perquè
- El nivell d'un curs és el nivell oficial de la fitxa del catàleg i, si no en té, el «Nivell mínim» del formulari; en una sortida, el «Nivell mínim».
- La fitxa del catàleg no canvia: el seu nom és la seva identitat i no té lloc.
- El separador i el format són de presentació, no valors de negoci.

## Problemes trobats
Cap.

## Com se sap que funciona
`apps/activities/tests/test_admin_activity_form.py` (3 proves noves) i les existents del formulari i de la pantalla d'activitats.

## Evidències
- Sense captures: la sessió MILLORES no ha pogut fer les captures a 1280 i 390 px (màquina justa de memòria); les fa el CI o la revisió.
- Sortida de proves · commit a05603f2 · executada el 16/12/2026 en local (PostgreSQL): `test_admin_activity_form.py` i `test_admin_activities.py` 14 i 22 passed

## Termes nous
Cap.
