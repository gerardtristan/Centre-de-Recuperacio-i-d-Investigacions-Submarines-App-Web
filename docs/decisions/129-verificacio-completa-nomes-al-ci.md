# 129. La verificació completa es fa només al CI de GitHub

- **Data:** 23/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 23/12/2026).
- **Modifica:** la [081](081-respostes-del-responsable-als-25-punts-de-t-m00-i-t-m01.md), punt 1, només en l'obligació de passar `python tools/verifica.py` en local abans del commit. La resta de la 081 i la [127](127-proves-en-paral-lel.md) no canvien.
- **Toca:** una línia de `CLAUDE.md`. Per això va en una PR `risc:alt`.

## Context

La verificació completa en local dura entre 67 i 95 minuts al portàtil. El CI passa les mateixes proves en uns 17 minuts, amb les parts en paral·lel (127), i sense el seu verd no es pot fusionar res. Fer-la dues vegades no afegeix cap control i atura la feina.

## Decisió

1. **La verificació completa la fa el CI de GitHub**, abans de cada fusió. Cap PR no es fusiona sense el CI verd i la branca al dia, com ara.
2. **Abans de cada pujada, en local, només:**
   - `ruff check` i `ruff format --check`;
   - les proves dels fitxers tocats;
   - les e2e que tria el hook (`.claude/hooks/e2e_map.py`);
   - gitleaks sobre el rang de la pujada.
3. **`python tools/verifica.py` no s'esborra.** Es pot passar quan calgui, però ja no és obligatori.

## El que no canvia

- El CI: les proves, les parts, el llindar de cobertura i les comprovacions obligatòries són els mateixos. Una PR que només toca documentació continua passant el CI curt de la [124](124-ci-curt-per-a-les-pr-de-documentacio.md), i tot push a master el passa sencer.
- La definició de fet: comprovat al navegador, amb les captures de les pantalles tocades mirades.
- Una PR que rebaixi el CI continua esperant el sí escrit del propietari ([100](100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md)). Ara pesa més: el CI és l'única verificació completa.

## Conseqüències

- Un error que abans sortia en local pot sortir al CI. Costa una pujada més i no arriba a master.
- El missatge del hook que demana la verificació completa abans del commit es posa al dia en una altra PR.

## Font

Missatge escrit del propietari del 23/12/2026:

> «VERIFICACIÓ LOCAL. Sí: la verificació completa la fa només el CI de GitHub. Abans de cada pujada, en local només: ruff, les proves dels fitxers tocats, les e2e que tria el hook i gitleaks. Escriu la decisió 129 (o el número lliure següent) i canvia la línia del CLAUDE.md. Autoritzo fusionar aquesta PR si només canvia això i el CI continua passant totes les proves abans de cada fusió.»
