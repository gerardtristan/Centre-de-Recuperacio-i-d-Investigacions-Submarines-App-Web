# 127. Les proves en paral·lel, al CI i en local

- **Data:** 22/12/2026
- **Estat:** Acceptada pel propietari, 22/12/2026. El seu sí val per a aquest canvi i per a la dependència `pytest-xdist`.
- **Toca:** el CI (`.github/workflows/ci.yml`), una dependència de proves i `tools/verifica.py`. Per això va en una PR `risc:alt`.
- **Origen:** instrucció escrita del propietari del 22/12/2026.

## Context

Les proves corrien en un sol procés: uns 40 minuts les unitàries (de 36 a 58, segons la màquina que toca) i uns 22 les del navegador. Una PR acabada i revisada s'esperava tota aquesta estona per poder-se fusionar.

## Decisió

1. **Les proves es reparteixen en parts, i cada part les passa en quatre processos.**
   - `proves-parts` (quatre parts) passa «Proves i cobertura»; `e2e-parts` (tres parts), les del navegador. Cada part és una màquina de GitHub.
   - Dins de cada part, `pytest-xdist` obre quatre processos. Cada procés té la seva base de proves.
   - Quina prova va a cada part surt del seu nom (`in_part`, a `conftest.py`). Cada prova és en una part i només en una, i una de nova hi entra sola. Els fitxers `test_demo_year…` van sencers a una part, perquè cadascun carrega un any de dades un sol cop (23/12/2026).
2. **Les comprovacions obligatòries no canvien de nom:** `proves`, `e2e`, `captures` i `secrets`.
   - `proves` i `e2e` esperen les seves parts i només passen si **totes** han acabat bé. Una part que falla, es cancel·la o se salta les fa fallar.
   - Porten `if: always()` a posta: sense això, GitHub se les saltaria quan falla una part, i una comprovació saltada compta com a passada.
3. **La cobertura es mesura sobre el total.** Cada part en desa les dades; `proves` les ajunta i hi aplica el llindar una sola vegada: 97,6 %, el mateix d'abans.
4. **A una PR, un push nou cancel·la el CI anterior de la mateixa PR.** A master no es cancel·la mai cap execució: cada una té el seu grup, i dues fusions seguides es comproven totes dues senceres.
5. **La base de dades del CI és en memòria** (`--tmpfs`). Ja s'esborrava en acabar; ara tampoc no toca el disc. Sis de les set proves de migracions més lentes passen de 190 a 270 segons a 110 a 145.
6. **En local, `tools/verifica.py` fa el mateix** amb `CRIS_PROVES_PROCESSOS` processos (2 si no es diu res).
   - En acabar esborra les bases de cada procés, també si falla o s'interromp, i cap altra.
   - La base del primer procés de les e2e es queda amb el nom de sempre, `test_<base>_verificacio`: la fan servir el pas «migracions» i el hook de fi de torn, que no canvia.
7. **`pytest-xdist` 3.8.0, versió exacta i només de proves.** La 3.9.0 tenia onze dies.
8. **Cap prova no s'ha deixat en sèrie ni s'ha tret.** Una e2e, la llesca 2 de `test_flux_primer_euro.py`, ha fallat en dues de les vuit primeres execucions completes en paral·lel ([51138276935](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51138276935) i [51145501933](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51145501933), aquesta a master). La causa s'ha trobat: és un error de l'aplicació, no de la prova, i s'arregla en una altra PR ([diari](../diari-de-construccio/error-entrada-service-worker.md)). No s'ha mesurat mai cada quant fallava en un sol procés. (Corregit el 22/12/2026: hi deia «una de les sis» i «ja fallava de tant en tant en un sol procés».)

## Abans i després

Abans, el CI de la #940, amb el mateix codi que `master`. Després, les dues primeres execucions amb la configuració final.

| | Abans ([51118264034](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51118264034)) | Després ([51134579188](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51134579188) i [51138245248](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51138245248)) |
|---|---|---|
| Del principi al final | uns 41 min | 13,1 i 14,1 min |
| `proves` | 40 min 53 s | parts de 7,8 a 12,3 min, i 0,9 min d'ajuntar-les |
| `e2e` | 25 min 23 s | parts de 4,9 a 8,2 min |
| Proves unitàries | 17.000 passades | 17.008 passades (les 8 noves són d'aquest canvi) |
| Proves e2e | 470 passades | 470 passades |
| Cobertura | 97,64 % | 97,63 % |
| Llindar | 97,6 % | 97,6 % |

La diferència de cobertura són dues línies i una branca de `monograma.py`, el dibuix de l'avatar. Només corren amb algunes llavors, i les llavors de les proves són a l'atzar.

## Ampliació del 02/01/2027: parts per temps, i la demostració carregada menys vegades

El 01/01/2027 la demostració va passar a tenir dos anys de dades, i la part que la carrega tardava de 21 a 27 minuts. Instrucció del propietari del 02/01/2027: repartir millor les proves i carregar la demostració el mínim de vegades, sense treure cap comprovació. Canvia el punt 1:

1. **Cinc parts, repartides pel temps mesurat.** `tools/pesos_proves.json` té els segons dels fitxers lents. Cada un va sencer a la part que té menys feina, i la resta omple el que falta, pel nom de la prova. Una prova nova continua entrant sola en una part i només en una. L'any de dades té la primera part per a ell sol.
2. **Les lentes, primer.** Cada procés agafa un fitxer sencer cada vegada (`--dist loadfile --no-loadscope-reorder`), i els lents van al davant. Abans quedaven al final, i la part s'esperava per una sola prova.
3. **Les migracions, un cop per màquina.** Es passen en una base, i cada procés la copia. Abans els quatre les passaven alhora, i la primera prova no començava fins al cap de 3,5 a 5,5 minuts; ara, entre 2 i 3,5, comptant-hi les migracions. També a les e2e.
4. **La base, pel sòcol** i no per la xarxa de Docker, a `proves-parts`. Una consulta passa de 0,41 a 0,26 ms, i l'any de dades en fa unes 620.000.
5. **Les proves que miren el mateix que deixa `seed_demo_data` el carreguen un sol cop** (`loaded_demo`, a `apps/core/tests/conftest.py`): cinc fitxers passen de 26 càrregues a 11.

| | Abans ([53262384518](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/53262384518)) | Després ([53342422342](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/53342422342)) |
|---|---|---|
| Del principi al final | 28,8 min | 14,9 min |
| La part més lenta | 27,1 min | 13,5 min |
| Parts de `proves` | 12,5 · 20,0 · 16,3 · 27,1 | 11,3 · 9,6 · 9,7 · 13,2 · 13,5 |
| Minuts de màquina, parts de `proves` | 75,9 | 57,3 |
| Minuts de màquina, parts d'`e2e` | 25,9 | 24,5 |
| Proves unitàries | 22.381 | 22.386 (les 5 noves són d'aquest canvi) |
| Cobertura | 98,16 % | 98,16 % |

**Les màquines de GitHub no són totes iguals:** la mateixa part, amb el mateix codi, ha tardat 10,8 minuts en una i 16,9 en una altra. Per això el temps balla d'una execució a l'altra.

**Posar els pesos al dia:** quan una part s'allargui, els temps són al final de «Proves i cobertura» (`--durations`). Un fitxer que no hi és compta com la resta; no cal tocar-lo per cada prova nova.

## El que no canvia

- Les proves que es passen, el llindar de cobertura, l'auditoria de dependències i la seva excepció, gitleaks i la protecció de la branca.
- El CI curt de les PR de documentació ([124](124-ci-curt-per-a-les-pr-de-documentacio.md)). El pas «Abast de la PR» passa a un job propi, `abast`, que llegeixen `proves` i les parts; la regla és la mateixa.
- D5: cada PR amb codi i cada push a master mesuren la cobertura i fallen per sota del llindar.

## Conseqüències

- Una PR ocupa fins a deu màquines alhora (nou abans del 02/01/2027). El pla gratuït de GitHub en dona 20 a la vegada: amb més de dues PR de codi alhora, alguna part farà cua.
- El CI falla més tard si l'error és de lint o de migracions: aquests passos són a `proves`, que ara espera les parts. En local, `ruff` ho diu abans.
- Les captures de les e2e que fallen ara sí que es pugen. La carpeta `.e2e-captures/` comença per punt i l'acció de GitHub se la saltava sense avisar (CA-M00-07e).

## Com es desfà

Es reverteix la PR. En local, `CRIS_PROVES_PROCESSOS=1` torna a un sol procés sense tocar res. Com que toca el CI, es fa en una PR `risc:alt`.

## Font

Instrucció escrita del propietari del 22/12/2026: «CI EN PARAL·LEL, en una PR risc:alt pròpia, amb una decisió numerada nova. Tens el meu sí per a aquest canvi i per a la dependència pytest-xdist (versió fixada, només de proves). Avui les proves corren en un sol procés: uns 40 minuts, i uns 22 les del navegador.
- Passa «Proves i cobertura» amb diversos processos i reparteix també les e2e (processos o parts en paral·lel).
- No es perd cap control: les mateixes proves (compara el nombre d'abans i de després), el mateix llindar de cobertura i els mateixos noms de comprovacions obligatòries (proves, e2e, secrets, captures). Si reparteixes un job, el que porta el nom obligatori falla si falla qualsevol part.
- A les PR, un push nou cancel·la el CI anterior de la mateixa branca. A master no es cancel·la mai cap execució.
- Fes servir el mateix a tools/verifica.py, i esborra en acabar les bases de dades de prova de cada procés (al disc D: ja ens va passar).
- Si una prova falla només en paral·lel, arregla-la; no la saltis. Màxim 3 intents; si no surt, deixa en sèrie només aquell grup i apunta-ho.
- Digues-me al resum quant durava i quant dura.»
