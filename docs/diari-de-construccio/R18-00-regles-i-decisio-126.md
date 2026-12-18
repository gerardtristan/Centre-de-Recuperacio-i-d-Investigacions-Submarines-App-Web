# R18-00 · Decisió 126 i regles del pla per a les respostes del 18/12/2026 (P-1100 a P-1115)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 18/12/2026 20:05 | (vegeu la PR) | Només documentació: cap prova de codi | [A comprovar] |

**En tres línies:** el propietari ha confirmat l'opció A a les 16 preguntes del document «Problemes Plataforma CRIS» (P-1100 a P-1115). Aquesta PR només porta les respostes: la decisió 126, les regles noves del pla i els dos permisos nous, i el pas de les preguntes a «Resolts». El codi va en PR petites a part (R18-01 a R18-15).

## Què s'ha fet
- `docs/decisions/126-…md`: la decisió, amb la font i les respostes provisionals (tresorer, secretaria, medi ambient i junta).
- `docs/planning.md`: RN-M02-61 a 68 (preu en tres nivells, instructor, llocs, nivells i requisits, acceptar requisits, titulacions declarades, baixa d'una activitat, medi ambient), RN-M01-108 (comptes d'administrador des de l'app) i RN-M01-109 (llistat de persones sense fitxa de soci), RN-M07-27 (carrusel i mapa), els permisos P23 i AC30, l'ajust VC-73 amb la cel·la AJ02-28.
- `docs/decisions/pendents.md` i `tauler-preguntes.yml`: les 16 preguntes passen a «Resolts» i el tauler en perd les opcions.

## Decisions i perquè
- **Una sola edició al lloc de cada regla** (D1): les regles són files noves al final de la taula que les governa; no s'ha tocat cap regla existent.
- **VC-73 per defecte a 0** (només sense pagament): és l'opció més conservadora de la P-1106 (diners).
- **Mai cap devolució automàtica**: la baixa amb pagament fet crea una proposta per al tresorer (RN-M02-13).
- **P-1107**: la contrasenya temporal no va mai per correu i qui crea el compte no la tria.

## Com se sap que funciona
- Cap codi canviat. Els enllaços a la decisió 126 i les referències RN-M02-61 a 68, RN-M01-108 i 109 i RN-M07-27 existeixen al pla.
