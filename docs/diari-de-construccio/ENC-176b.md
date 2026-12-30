# ENC-176 (b) · Connectar des del mapa de la web

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 19:07 | 4c294ac47 | 19 de noves, les de la web i una de navegador, en local | [A comprovar] |

**En tres línies:** des del mapa es pot afegir una pàgina al menú i canviar on porta un botó, sense arrossegar res. El canvi d'un botó queda a l'esborrany i el text no canvia. Cada compte recorda on ha posat les targetes.

## Decisions i perquè
- **El menú canvia de seguida:** no té esborrany, i fer-n'hi un de nou no era a l'encàrrec. La pantalla ho diu.
- **Un botó d'un bloc compartit no es canvia des d'aquí**, perquè canviaria totes les pàgines on surt.
- **Una taula nova per a les posicions:** no hi ha cap lloc comú de preferències per compte; cada mòdul té la seva, com el dashboard.

## Problemes trobats
- La migració `website/0044` va després de la 0043 (ENC-178): totes dues es van fer alhora i es van encadenar en fusionar-les.

Encàrrec: [ENC-176](../plans/millores-2026-12/lot-j.md#enc-176). Regla: RN-M07-30 del [pla](../planning.md#M07-addenda-106).
