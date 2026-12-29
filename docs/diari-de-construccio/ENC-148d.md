# ENC-148 (peces) · La llista de material i la tria en inscriure's

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 15:38 | (aquest mateix) | 168 entre unitàries i de navegador (peça, mostres i inscripció presencial) | [A comprovar] |

**En tres línies:** la pantalla d'una llista de material i el bloc «El porto / El necessito» amb «el vull» als opcionals. Les línies que venen d'una altra llista es llegeixen i porten a la seva. Són peces amb dades inventades: `/en-construccio/material-llista/` i `/en-construccio/inscripcio-passos/`.

## Què s'ha fet
- `equipment/_llista_material.html` i els seus estils a `material.css`.
- `core/inscripcio/_material_tria.html`: la tria del material surt del pas de la inscripció presencial perquè la faci servir també la del soci. Un opcional pot demanar talla o litres, i el preu es pot amagar.
- `docs/design-system.md` §6.49.

## Decisions i perquè
- Cap línia heretada no té «Treu»: una llista filla rep totes les línies (decisió 138).
- La frase del dibuix sobre el projecte MINKA s'ha canviat: la llista per defecte la posa el tipus d'activitat o la fitxa del catàleg (decisió 138).
- Les línies heretades porten una pastilla i no el selector: no s'hi pot canviar res.

## Seguretat i privacitat
Les peces només pinten el que reben; sense permís d'edició no surt cap camp ni botó, i el servidor ho ha de tornar a comprovar. Les talles són dades de la persona. Cap canvi a models, serveis, vistes ni permisos.

## Què queda
Connectar-les a les pantalles de debò (PILOT). No s'ha provat amb un lector de pantalla ni amb un telèfon de debò.

## Captures
![La llista, 1280 px](captures/2026-12-29_1538_ENC-148d_llista-1280.png)
![La llista, 390 px](captures/2026-12-29_1538_ENC-148d_llista-390.png)
![La tria en inscriure's, 390 px](captures/2026-12-29_1538_ENC-148d_inscripcio-390.png)

*29/12/2026 15:38 (Europa/Madrid) · local, dades inventades*
