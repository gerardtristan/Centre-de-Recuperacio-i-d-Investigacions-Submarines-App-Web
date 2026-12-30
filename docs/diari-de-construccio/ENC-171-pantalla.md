# ENC-171 · Disponibilitat i quadrant d'instructors (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 23:13 | a2e64aa20 | quadrant, comparació, guardades, menú, vistes prèvies, verificació i disponibilitat (257), en local | [A comprovar] |

**En tres línies:** el quadrant de la setmana es veu com el dibuix: una fila per instructor i «Falta algú» a dalt. «Proposa» l'omple sol, d'una sessió en una, i després diu què no hi cap. «Disponibilitat» i «Quadrant» són al menú d'«Activitats».

## Què s'ha fet
- La peça Retén damunt de les dades del servidor: ratllat qui no pot o no ho ha dit, les proposades amb vora discontínua i la paraula «Proposada».
- «Confirma i avisa» a dalt i al panell de repartir: el mateix formulari, i res no es desa abans.
- El gest, a `/en-construccio/recursos-comparacio/`, perquè el propietari el validi.

## Decisions i perquè
No hi surten «Falta 1 instructor», el nivell (cap regla no ho diu: P-1383 i P-1384) ni «Demana-li a l'Oriol» (no hi ha cap acció). El zip de Retén no és a la carpeta del propietari: el gest surt del dibuix. La prova del menú segueix la redirecció de l'instructor a la seva disponibilitat.

## Seguretat i privacitat
El quadrant només l'obre qui gestiona activitats, i cada instructor només veu la seva disponibilitat (el servidor ho comprova). Cap camp ni text per dir per què algú no pot. No es desa res al navegador.

## Captures
Abans: la llista de sessions sense instructor i una taula plana de dies.

Després: [el quadrant amb la proposta](captures/2026-12-30_2313_ENC-171_quadrant.png) i [al mòbil](captures/2026-12-30_2313_ENC-171_quadrant-390.png).

## Per al catàleg
- A «Activitats › Quadrant» es proposa qui dona les sessions sense instructor i es confirma tot alhora; a «Disponibilitat», cada instructor diu quan pot.
