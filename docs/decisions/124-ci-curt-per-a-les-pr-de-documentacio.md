# 124. CI curt per a les PR de documentació

- **Data:** 20/12/2026
- **Estat:** Acceptada pel propietari, 20/12/2026. El seu sí val només per a aquest canvi.
- **Toca:** el CI (`.github/workflows/ci.yml`). Per això va en una PR `risc:alt`.
- **Origen:** instrucció escrita del propietari del 20/12/2026.

## Context

Una PR que només canvia documentació passava el CI sencer: totes les proves amb la cobertura i la suite e2e. Són uns 40 minuts per a un canvi que no toca cap línia de codi. La comprovació és obligatòria per fusionar, així que la PR quedava esperant.

## Decisió

1. **Què és «només documentació».** Una PR on **tots** els fitxers canviats són `.md` dins de `docs/`.
   - No hi compten els `.yml`, els `.py`, les plantilles, el CSS, `.github/` ni `CLAUDE.md`.
   - `docs/decisions/tauler-preguntes.yml` fa el CI sencer.
   - Una PR sense cap fitxer canviat, o amb un nom de fitxer que Git ha de citar, fa el CI sencer.
   - Ho decideix `tools/ci_docs_only.py` sobre la llista de `git diff --name-only --no-renames` entre la base i el commit de la fusió de la PR. Amb `--no-renames`, un fitxer de codi mogut a `docs/` també compta com a fitxer de codi esborrat.
2. **Els jobs i les comprovacions obligatòries no canvien.** Continuen sent `proves`, `e2e`, `captures` i `secrets`, amb els mateixos noms.
   - El primer pas de `proves` i d'`e2e` detecta si la PR és només documentació.
   - Si ho és, dins del mateix job se salten «Proves i cobertura» i «Proves e2e». La comprovació surt verda i no queda esperant.
3. **El que una PR de documentació passa igualment.**
   - Gitleaks (job `secrets`, sense canvis) i el lint (`ruff check` i `ruff format --check`).
   - L'auditoria de dependències, les migracions al dia, la comprovació de desplegament i el límit de mida de les captures, com sempre.
   - Les proves que llegeixen fitxers de `docs/`, de la llista `DOCS_TESTS` de `tools/ci_docs_only.py`:
     - `test_families_dx305.py`: `docs/design-system.md`;
     - `test_seed_demo_data_rich.py`: `docs/guies/dades-demo.md`;
     - `test_mandat_signatura.py` (e2e): `docs/esborranys/mandat-sepa.md`;
     - `test_verificacio_t_m00_07.py`: la verificació no vigila `docs/`;
     - `test_ci_docs_only.py`: aquesta mateixa regla.
   - La línia cronològica: `tools/linia-cronologica/generate.py` es genera sobre el commit de la PR. Llegeix el pla, les decisions, el diari, els estats i els pendents. Falla si no troba el pla o si una d'aquestes fonts en fa petar la lectura.
   - `test_ci_docs_only.py` falla si una prova d'`apps/` llegeix `docs/` i no és a la llista. Així la llista no es queda curta.
4. **Un push a master passa sempre el CI sencer**, sense cap drecera: el pas de detecció respon «false» a tot el que no és una PR. Si master falla després d'una PR de documentació, s'arregla com qualsevol error de master.
5. **Cap altra regla del CI no canvia.** El llindar de cobertura (97,6 %) no baixa ni es mou.

## El que no existeix encara

No hi ha cap prova d'enllaços i àncores de `docs/`, ni cap prova del tauler (`tauler-preguntes.yml`). El CI sencer tampoc no en passa cap. Per tant, una PR de documentació no perd cap prova d'aquestes respecte del CI sencer. Si se n'afegeix alguna, ha d'entrar a `DOCS_TESTS`, i la prova de la llista ho recorda.

## Normes que continuen vigents

`CLAUDE.md` i `docs/planning.md` no canvien:
- **D5 (cobertura).** El CI continua mesurant la cobertura i fallant per sota del llindar a cada push a master i a cada PR que no és només documentació. Una PR només de documentació no canvia cap línia de codi, així que no pot canviar la cobertura.
- **«No es fusiona res si el pipeline falla».** Continua igual: les quatre comprovacions obligatòries han de sortir verdes.

## Conseqüències

- `.github/workflows/ci.yml`:
  - checkout amb dos commits a `proves` i `e2e`;
  - el pas «Abast de la PR (decisió 124)»;
  - un `if` a «Proves i cobertura» i a «Proves e2e»;
  - dos passos nous que només corren en una PR de documentació.
- `tools/ci_docs_only.py` (detecció i llista) i `apps/core/tests/test_ci_docs_only.py`.
- Una PR de documentació passa en uns minuts. La seguretat és el push a master, que ho passa tot.

**Nota (01/01/2027):** les dades de la demostració (`docs/guies/dades-demo-any*.md`) es carreguen com si fossin codi, i una PR que en canviï alguna passa el CI sencer. És més estricte que abans; la resta de la decisió no canvia.

## Com es desfà

Es treuen el pas «Abast de la PR (decisió 124)», els dos `if` i els dos passos nous de `ci.yml`. Després, `tools/ci_docs_only.py` i la seva prova. El CI torna a ser el d'abans. Com que toca el CI, es fa en una PR `risc:alt`.

## Font

Instrucció escrita del propietari del 20/12/2026: «sí al CI curt per a les PR que només toquen documentació. Fes-ho en una PR risc:alt (CI) amb aquest sí, que és el meu i val només per a aquest canvi:
- Una PR és «només documentació» si TOTS els fitxers canviats són .md dins de docs/ (no hi compten .yml, .py, plantilles, CSS, .github/ ni CLAUDE.md; docs/decisions/tauler-preguntes.yml fa CI sencer).
- Els jobs i els noms de les comprovacions obligatòries no canvien: el primer pas detecta si la PR és només documentació i, si ho és, salta els passos llargs dins el mateix job (proves completes, cobertura i e2e), perquè la comprovació obligatòria surti verda i no quedi esperant.
- Una PR només de documentació passa igualment gitleaks, el lint i les proves que llegeixen docs/ (enllaços i àncores, tauler, línia cronològica i les que trobis que en depenen).
- Un push a master passa SEMPRE el CI sencer, sense cap drecera; si falla després d'una PR de documentació, l'arregles com qualsevol error de master.
- El llindar de cobertura no baixa i no es toca cap altra regla del CI. Apunta-ho com a decisió numerada nova, amb el meu sí d'avui.»
