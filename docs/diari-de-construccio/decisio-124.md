# Decisió 124 · CI curt per a les PR de documentació

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 16:15 | 99dc7ec4 | 16 noves | [A comprovar] |

**En tres línies:** una PR que només canvia documentació ja no espera uns 40 minuts de proves que no la poden afectar. Passa en uns minuts el que sí la pot afectar: secrets, lint, les proves que llegeixen `docs/` i la línia cronològica. Cada push a master continua passant-ho tot.

## Què s'ha fet
- `tools/ci_docs_only.py` decideix si la PR és «només documentació»: tots els fitxers canviats, `.md` dins de `docs/`. També té la llista de proves que llegeixen `docs/` (`DOCS_TESTS`).
- `.github/workflows/ci.yml`: el primer pas de `proves` i d'`e2e` ho pregunta. Si la resposta és sí, se salten «Proves i cobertura» i «Proves e2e», i passen les proves de la llista i la línia cronològica. Els jobs i els seus noms no canvien.
- Detall i regla: [decisió 124](../decisions/124-ci-curt-per-a-les-pr-de-documentacio.md).

## Decisions i perquè
- **Dins del mateix job, amb `if`, i no un job nou:** les comprovacions obligatòries de la branca protegida són els noms dels jobs. Un job saltat sencer quedaria «esperant» i bloquejaria la fusió.
- **La llista de fitxers surt del commit de la fusió de la PR contra el seu primer pare (la base):** és exactament el que la PR canviaria a master, encara que la branca vagi endarrerida.
- **`--no-renames`:** un fitxer de codi mogut a `docs/` compta com a fitxer de codi esborrat, i fa el CI sencer.
- **Qualsevol dubte, CI sencer:** si la detecció falla, si no hi ha cap fitxer, o si Git ha de citar un nom de fitxer, la resposta és «false».
- **Una prova vigila la llista:** si una prova d'`apps/` llegeix `docs/` i no és a `DOCS_TESTS`, falla. Corre en el CI sencer, que és el de qualsevol PR que afegeix una prova.

## Problemes trobats
- No hi ha cap prova d'enllaços i àncores ni del tauler; el propietari les esmentava. El CI sencer tampoc no en passa cap, així que el CI curt no en perd cap. Queda escrit a la decisió.
- No es pot fer córrer GitHub Actions en local. La detecció i la línia cronològica es van provar en un clon de dos commits amb una fusió feta a mà: amb només documentació surt «true»; amb un fitxer de codi i un `.md` mogut surt «false».

## Com se sap que funciona
- `test_ci_docs_only.py`: 15 casos de la detecció (només `docs/*.md`, el tauler, codi, `CLAUDE.md`, `.github/`, buit, subcarpetes...) i la prova de la llista.
- Les proves de `DOCS_TESTS`, amb les mateixes ordres que el CI curt, en local (PostgreSQL 16) el 20/12/2026 a 99dc7ec4: `52 passed, 2 deselected` i, a la part e2e, `2 passed, 52 deselected`. La més lenta és la de les dades de demostració (uns 13 minuts en local).
- El CI d'aquesta PR és sencer (toca `.github/` i `.py`): [A comprovar].

## Seguretat i privacitat
- Gitleaks continua passant sobre tota la PR en tots els casos (job `secrets`, sense canvis).
- El llindar de cobertura no es toca, i cada push a master el torna a mesurar.

## Evidències
- Sense captures: no hi ha cap pantalla.

## Termes nous
- **Job** (en català: feina): un bloc del CI amb els seus passos; el seu nom és el de la comprovació que exigeix la branca protegida.
