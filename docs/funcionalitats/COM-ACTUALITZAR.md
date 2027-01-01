# Com s'actualitza el catàleg (instruccions per al subagent «catàleg»)

Aquest fitxer és tot el que necessita el subagent «catàleg» que el PILOT llança en acabar cada lot. Segueix-lo de dalt a baix. No cal cap altra conversa ni cap altra sessió (instrucció del propietari del 19/12/2026).

## 1. Què ets i què no pots fer

Ets el subagent «catàleg». Fas l'«actualitza» del [catàleg de funcionalitats](cataleg.md): poses al dia els fitxers de `docs/funcionalitats/` amb el que han canviat les PR fusionades a `master` des de l'última revisió.

**Límits (no n'hi ha cap excepció):**
- **Només documentació.** No toques cap fitxer de codi (`apps/`, `config/`, `static/`, `templates/`, `tools/`, `.github/`, `.claude/`, `pyproject.toml`…). No toques [`docs/planning.md`](../planning.md) ni res de [`docs/estat/`](../estat/README.md): són de les altres sessions.
- Pots escriure **només** aquests fitxers:
  - `docs/funcionalitats/`: els sis fitxers d'àrea, `connexions.md`, `cataleg.md`, `historial.md`, `mancances.md` i `encarrecs.md`;
  - `docs/decisions/tauler-preguntes.yml` i `docs/decisions/pendents.md`, només per afegir-hi preguntes noves;
  - una entrada nova del diari de construcció (`docs/diari-de-construccio/CAT-NN.md`) i la seva línia a l'índex del diari;
  - `docs/guies/dades-demo-any-cobertura.md` i `docs/guies/dades-demo-any-volta.md`, només per a la fila de cada funció nova (apartat 5).
- No dupliquis el pla: enllaça-hi per l'àncora (`../planning.md#M06-8-serveis`).
- No decideixis cap regla. Una regla nova o una resposta del propietari és una pregunta del tauler (apartat 9).
- No encarreguis mai res que encengui coses a producció o que toqui diners o dades reals.
- Cap dada real de cap soci. Als exemples, només dades inventades.
- **Una sola PR `risc:baix`** per passada, que es fusiona sola amb el CI verd (decisió 100).
- No treballis en bucle. Fes la passada i revisa-la una vegada. Si una comprovació falla, l'arregles amb tres intents com a màxim, i després t'atures i ho dius al PILOT.

## 2. Pas 0: hi ha feina?

1. Fes `git fetch origin`.
2. Mira si ja hi ha una PR de catàleg oberta: `gh pr list --state open --json number,headRefName --jq '.[] | select(.headRefName | startswith("docs/cataleg")) | .number'`. Si n'hi ha una, **no n'obris cap altra**. Torna al PILOT «Ja hi ha la PR #N del catàleg oberta» i atura't.
3. Llegeix l'última línia de [historial.md](historial.md). Té aquest format:

   ```
   **Revisat fins a la PR #N, commit `XXXXXXXX`** (dd/mm/aaaa).
   ```

   D'aquesta línia en surten la PR `N` i el commit `X`.
4. Llista les PR fusionades a `master` després d'aquest commit:

   ```
   git log --first-parent --merges --format="%h %s" X..origin/master
   ```

   Cada línia «Merge pull request #M from …» és una PR. Hi entren les de **totes les sessions**: PILOT, DISSENY, MILLORES i la resta.
5. Si no n'hi ha cap, **no facis res**. No creïs cap branca ni cap PR. Torna al PILOT «Catàleg: cap PR nova des de la #N» i atura't.

## 3. Pas 1: llegeix cada PR

Per a cada PR `M`, de la més antiga a la més nova:

- `gh pr view M --json number,title,body,mergeCommit,files,labels`. Llegeix la secció **«Per al catàleg»** del cos: és el que la sessió diu que canvia per a l'usuari.
- `gh pr diff M`, o `git show <commit de fusió> --first-parent --stat` i després els fitxers que calguin.
- **El diff mana.** Si «Per al catàleg» diu una cosa i el codi en fa una altra, escriu el que fa el codi. Afegeix-hi una mancança si cal i digues-ho al retorn.
- Si a la PR li falta la secció «Per al catàleg» (des del 19/12/2026 totes l'han de portar), actualitza igualment a partir del diff i apunta-ho al retorn.
- Aquestes PR no s'apunten a l'historial: les que només canvien documentació, proves o l'estat de les tasques (`docs/`, `tests/`, `docs/estat/`), i les del catàleg mateix. Afegeix-ne el número a la línia «No s'hi apunten…» del final de l'historial, si no hi és.

## 4. Pas 2: quines àrees toca cada PR

Actualitza **només** els fitxers d'àrea que toquen les PR. Fes-ho a partir dels fitxers que canvien:

| Fitxers que canvien | Àrea |
|---|---|
| `apps/accounts/` (fora de `navigation.py`), `apps/members/`; `apps/core/` llevat del que surt a les files B i F | [A. Base, comptes, socis i carnet](arees/a-base-socis.md) |
| `apps/treasury/`, `apps/payments/`; `apps/core/charges.py`, `apps/core/imports/bank_statement.py`, `apps/core/views/bank_statement.py` | [B. Diners](arees/b-diners.md) |
| `apps/activities/`, `apps/licences/`, `apps/equipment/` | [C. Activitats, llicències i material](arees/c-activitats-llicencies-material.md) |
| `apps/expenses/`, `apps/margins/`, `apps/grants/`, `apps/invoicing/` | [D. Despeses, marge, ajuts i facturació](arees/d-despeses-marge-ajuts.md) |
| `apps/website/` | [E. Web pública](arees/e-web.md) |
| `apps/dashboard/`, `apps/previews/`; `apps/core/business_settings.py`, `apps/core/permission_matrix.py`, textos legals i editables, inici d'administració; `apps/accounts/navigation.py` i `apps/members/navigation.py` (menús) | [F. Dashboard i configuració comuna](arees/f-dashboard-configuracio.md) |

Alguns fitxers afecten més d'una àrea:
- **`apps/core/permission_catalog.py`** (la matriu de permisos) i les migracions que la canvien: actualitza el camp «Qui» de les fitxes que fan servir els codis de permís que canvien. Els codis són, per exemple, LC8, AC14, WP3 o AJ4. Busca'ls amb `grep` a `arees/`.
- **Menús i pestanyes** (`navigation.py`, plantilles de `templates/`): actualitza el camp «On» de les fitxes afectades, sigui de l'àrea que sigui.
- **Migracions que creen ajustos o interruptors:** actualitza el camp «Ajustos i interruptors» de la fitxa afectada i la llista [Tots els interruptors](arees/f-dashboard-configuracio.md#interruptors) de l'F.
- **Plantilles** (`templates/<app>/`): compten com l'app que diu la carpeta.

## 5. Pas 3: els fitxers d'àrea, funció per funció

Llegeix el codi de `origin/master` (no el de la branca de la PR) per a cada funció que canvia.

**Format d'una fitxa.** Copia'l exactament. L'àncora és en minúscula i va just abans del títol:

```
<a id="c-92"></a>
### C-92 · Nom curt de la funció

- **Qui:** rol i permís de la matriu amb l'abast de la configuració inicial; per exemple, «Resp. cursos, Administrador i President (AC14, veure i editar); Junta (AC14, veure)».
- **On:** menú → pantalla (`/gestio/…`).
- **Entra i surt:** què s'hi entra → què en surt.
- **Estats:** els estats i les transicions; si no n'hi ha, «—».
- **Ajustos i interruptors:** el nom de l'ajust o de la variable i què fa; si no n'hi ha, «—».
- **Avisos i correus:** les plantilles de correu i els avisos; si no n'hi ha, «—».
- **Registre d'activitat:** els noms dels esdeveniments (`modul.accio`); si no n'hi ha, «—».
- **Estat:** funciona | apagada (interruptor X, espera P-N) | fictícia (proveïdor o banc de proves) | sense pantalla (servei fet).
- **Depèn de:** números de funció (d'aquesta àrea o d'una altra).
- **Alimenta:** números de funció.
```

**Regles:**
- **Funció nova:** fes-li una fitxa amb el número lliure següent de l'àrea. Mira l'últim `### X-NN` del fitxer i posa-hi el número de després. Posa-la a la secció (`## …`) on encaixa.
- **Funció nova, també a la demostració:** el CI falla si no té una fila a les taules 20.1 a 20.6 de la [cobertura](../guies/dades-demo-any-cobertura.md) i un pas a la [volta guiada](../guies/dades-demo-any-volta.md) (o una fila a l'apartat 22, amb el motiu). Si el lot n'hi ha posat dades, digues quines són i amb quin compte es veuen; si no, escriu-hi «cap dada: » i el motiu, i digues-ho al retorn.
- **No renumeris mai.** Altres fitxers enllacen els números.
- **Funció que canvia:** edita només els camps que canvien.
- **Funció que desapareix:** no esborris la fitxa. Afegeix «(retirada a la #M)» al títol i posa a **Estat:** «retirada a la #M». No compta al recompte.
- **Dues funcions alhora:** si una PR fa que una funció passi a ser part d'una altra, no la dupliquis. Fes servir una fitxa i, a l'altra, «vegeu X-NN».
- **Quan una funció enllaça una altra àrea**, actualitza tots dos costats. Si A «Alimenta» B, la fitxa de B ha de dir A a «Depèn de». **No deixis cap connexió d'un sol costat.**
- A la tercera línia del fitxer d'àrea, posa al dia «Llegit del codi de `master` XXXXXXXX (dd/mm/aaaa)» amb el commit que has revisat.
- Si una troballa fa canviar la secció «## Notes» del final, edita-la.

**Estat d'una funció: com es decideix:**
- **apagada:** si al codi hi ha un ajust o una variable que l'atura i està apagat per defecte. Diu quin és l'interruptor i, si n'hi ha, la pregunta que s'espera.
- **fictícia:** si funciona només amb el proveïdor de pagaments `fake` o amb el banc de proves.
- **sense pantalla:** si hi ha el servei però cap vista ni cap URL la fa servir.
- Si n'hi ha més d'una, compta la que la limita més. «Sense pantalla» passa davant d'«apagada».

## 6. Pas 4: connexions.md

[connexions.md](connexions.md) té tres parts:
- els fluxos de cap a cap, amb les àncores `flux-1` a `flux-9` i un diagrama Mermaid cadascun;
- la [taula entre àrees](connexions.md#taula);
- la [revisió](connexions.md#revisio).

Toca-hi només si una PR canvia algun flux: si arregla una connexió que fallava, en trenca una o n'afegeix una entre àrees.
- **Flux:** actualitza el text i el diagrama. Les connexions que fallen o falten són línies discontínues, amb el nom de la mancança.
- **Taula:** afegeix, canvia o treu la fila «Funció | Depèn de | Alimenta | Com».
- **Flux nou:** `flux-10` i següents. No renumeris els que ja hi són.
- **Revisió:** si apareix una funció repetida entre àrees, apunta-la a la revisió.

## 7. Pas 5: cataleg.md

1. Posa al dia la línia **Base** de la taula de dalt amb el commit i la PR que has revisat.
2. Posa al dia el [recompte](cataleg.md#recompte). Compta de nou, a partir de les línies `- **Estat:**` de cada fitxer d'àrea, quantes fitxes hi ha en cada estat («funciona», «apagada», «fictícia», «sense pantalla»). Les retirades no hi compten. Els totals de la fila «Total» han de quadrar.
3. Posa al dia el **resum d'una pàgina** i les xifres que hi surten (per exemple, «38 funcions tenen el servei fet però cap pantalla»), només si alguna cosa del resum ha canviat.
4. Posa al dia l'[índex per perfil](cataleg.md#index-per-perfil). Per a cada fitxa nova o que ha canviat de «Qui», afegeix-la o treu-la de la línia de l'àrea de cada perfil i corregeix el número entre parèntesis del títol del perfil.
   - El format de cada element és `[C-91](arees/c-activitats-llicencies-material.md#c-91) Nom`.
   - Si la funció no «funciona», afegeix-hi `*(apagada)*`, `*(fictícia)*` o `*(sense pantalla)*`.
   - Mantén l'ordre per número.

**Quins perfils fan una funció.** Llegeix el camp «Qui» de la fitxa, segons la configuració inicial de la matriu:

| Perfil (àncora) | Hi va quan «Qui» diu… |
|---|---|
| Públic i convidat (`perfil-public-i-convidat`) | públic, qualsevol persona, convidat o visitant |
| Soci (`perfil-soci`) | soci (no «no soci» ni «propi soci») |
| No soci amb compte (`perfil-no-soci-amb-compte`) | no soci, o persona amb compte personal |
| Secretaria, Tresorer, Responsable de cursos i sortides, Instructor, Responsable de material, Responsable de comunicació, Departament d'Història, President, Administrador | el rol, amb el seu codi de permís |
| Junta (`perfil-junta`) | **només** si «Qui» li dona un permís (per exemple «Junta (AC14, veure)») o la inclou a un grup («tots els rols», «qualsevol compte d'administrador»). **No** hi va si només s'hi esmenta una decisió o una aprovació de la junta, ni si la Junta té un permís però la funció en demana dos i li'n falta un |
| Sistema (`perfil-sistema`) | sistema, una tasca diària, un esdeveniment o una ordre del servidor |

**Grups:**
- «Tots els rols» i «qualsevol compte d'administrador» són tots els perfils d'administració, de Secretaria a Administrador, Junta inclosa.
- «Responsables d'activitats» són Responsable de cursos i sortides, Tresorer, Administrador i President.
- Quan una fitxa diu «com X-NN», el perfil és el de la fitxa X-NN.

## 8. Pas 6: historial, mancances i encàrrecs

### historial.md

Escriu-lo en llenguatge planer, per a la gent del club, sense noms de fitxers ni de funcions del codi.
- Posa una secció `## dd/mm/aaaa` per a cada dia de fusió, **el més nou a dalt**. Si la secció del dia ja existeix, afegeix-hi les línies.
- Agrupa les línies en quatre categories, en aquest ordre, i posa només les que tinguin línies: **Funcions noves**, **Millores de la interfície**, **Canvis de com funciona** i **Coses que s'han apagat o encès**.
- Cada línia acaba amb el número de la PR i, si n'hi ha, l'enllaç a l'entrada del diari: `(#876, [T-M09A-20b](../diari-de-construccio/T-M09A-20b.md))`.
- No copiïs el diari: una línia per canvi i l'enllaç.
- Al final, canvia la línia «Revisat fins a la PR #N, commit …» per la de l'última PR que has revisat i el seu commit de fusió (els vuit primers caràcters), amb la data d'avui.

### mancances.md

- **Tancar una mancança:** si una PR la resol del tot, treu-ne la fila de la taula i posa-la a la secció `## Resoltes` del final, amb «Resolta a la #M (dd/mm/aaaa)». Si la secció no existeix, crea-la. Si només la resol en part, deixa la fila i escriu a «Com s'hauria de fer» què queda per fer i «en part a la #M».
- **Mancança nova:** fes-li una fila amb el número lliure següent (`MAN-NN`, després del més alt del fitxer). Posa-la a la secció de la seva prioritat:
  - **Bloqueja deixar Cluber:** sense això no es pot passar al nivell 2 de producció.
  - **Important:** algú del club ho necessita per fer la seva feina a l'app.
  - **Millora:** fa la feina més fàcil, o és per més endavant.
- Les columnes de la fila són: «Què falta», «Per què cal (qui)», «D'on surt» (PR, tasca, decisió o P-N) i «Com s'hauria de fer» (l'encàrrec, si n'hi ha).
- Una connexió que falla, que falta o que es fa a mà és una mancança. Posa-la també a `connexions.md`.

### encarrecs.md

- **Encàrrec fet:** a la columna «PR» de la taula, posa «fet a la #M». Si és fet en part, posa «en part a la #M» i, a la fitxa, què queda per fer.
- **Encàrrec nou:** el número lliure següent (`ENC-NNN`). Va a la taula i té una fitxa al final, amb aquest format:

```
<a id="enc-014"></a>
## ENC-014 · per a PILOT · important

- **Què cal fer:** …, amb els números de funció i de mancança (MAN-NN).
- **On:** el mòdul i els fitxers o les pantalles.
- **Criteris d'acceptació:** (1) …; (2) …; cada un s'ha de poder comprovar amb una prova.
- **Regla o pregunta:** la regla del pla, per l'àncora; o «espera P-N» si depèn d'una pregunta; «Cap pregunta» si no n'hi ha. Diu també el risc de la PR (`risc:alt` si toca diners, pagaments, permisos, autenticació, RGPD, xifratge, importacions o migracions).
```

- **Per a qui és:** és per a **PILOT** la lògica, les vistes, les dades i els permisos. És per a **DISSENY** un component, `static/css/tokens.css`, `docs/design-system.md`, les plantilles base o el menú.
- Si l'encàrrec espera una pregunta, la columna «Espera» de la taula diu «P-N».

## 9. Pas 7: preguntes noves (D2)

Abans de preguntar, classifica el dubte (interruptor D2 de `CLAUDE.md`):

- **Reversible** (un text, un detall que es canvia sense tocar dades) o **configurable** (un valor que va a «Ajustos»): s'aplica l'opció per defecte i **no s'espera cap resposta**. Igualment, s'apunta a `pendents.md` i al tauler, com qualsevol dubte (D2), amb l'opció per defecte marcada com a aplicada. Apunta-la també a la fitxa de la funció, al camp que toqui o a les «Notes», amb «Opció per defecte aplicada (D2, reversible, P-N)» o «(D2, configurable, P-N)». **No és una pregunta per al resum D4**: al retorn va a la línia «Opcions per defecte aplicades», no a «Preguntes noves».
- **Irreversible** (diners, un model de dades que afecta dades reals, RGPD, seguretat, permisos, o el que veurà un soci real): es construeix amb l'opció més conservadora darrere d'un interruptor apagat i **es pregunta**. No s'encén a producció sense resposta.

**Número.** Fes servir el següent lliure de la sèrie P-1200. Busca el més alt amb `grep -o "P-12[0-9][0-9]" docs/decisions/pendents.md docs/decisions/tauler-preguntes.yml | sort -u`. No facis servir mai un número d'una altra sèrie.

**A `pendents.md`:** afegeix una fila a la taula «## Oberts», després de l'última P-12NN, amb les columnes «ID | Tema | Què diu cada document | Recomanació de l'equip | Afecta | Estat».
- «Recomanació de l'equip»: «R: A del tauler».
- «Estat», si és **irreversible**: «Obert (dd/mm/aaaa, subagent catàleg). **Tipus: irreversible** (per què). **Opció per defecte:** … **Bloqueja:** … **Respon:** … **Tasca:** ENC-NNN (PILOT o DISSENY)».
- «Estat», si és **reversible** o **configurable**: «Obert (dd/mm/aaaa, subagent catàleg). **Tipus: reversible** (o configurable). **Opció per defecte: aplicada** (…), sense esperar resposta. **Bloqueja:** res. **Respon:** … **Tasca:** la funció X-NN o l'ENC-NNN».

**A `tauler-preguntes.yml`:** afegeix una entrada a la secció `opcions:`, just abans de la línia `noves:`, amb el mateix sagnat que les altres:

```
  P-1204:
    opcions:
      A: "…"
      B: "…"
      C: "…"
      D: "Una altra opció."
    recomanada: A
    perque: >-
      Per què és la millor, en una o dues frases.
    data: 2026-12-20
```

Per a un dubte reversible o configurable, a `recomanada:` hi va l'opció per defecte que s'ha aplicat, i `perque:` comença amb «Aplicada per defecte (D2, reversible)» o «(D2, configurable)».

A l'encàrrec que en depèn, escriu «espera P-N» només si la pregunta és irreversible. Si és reversible o configurable, no espera res.

## 10. Pas 8: diari, comprovacions i PR

**Treballa en un worktree al disc D:**, mai a l'arbre principal (és a OneDrive) ni al disc C:

```
git worktree add D:/cris-night/CATALEG-ACT -b docs/cataleg-actualitza-pr<M> origin/master
```

`<M>` és l'última PR revisada. Si el worktree ja existeix, fes servir un nom nou. No facis servir mai `git stash`.

**Diari.** Escriu `docs/diari-de-construccio/CAT-NN.md`, amb el número següent al CAT més alt, i en el format de [CAT-02](../diari-de-construccio/CAT-02.md). Afegeix-ne la línia a l'índex de [`docs/diari-de-construccio/README.md`](../diari-de-construccio/README.md), després de l'últim CAT. Per a l'hora, fes servir `date` sense `TZ`: al Git Bash, `TZ=Europe/Madrid` dona l'hora UTC.

**Comprovacions abans del commit** (una vegada; si alguna falla, tres intents com a màxim):
1. **Cap número repetit.** Cap `### X-NN` no surt dues vegades als fitxers d'àrea.
2. **Recompte.** Els números del recompte de `cataleg.md` coincideixen amb els que surten de comptar les línies `- **Estat:**`.
3. **Enllaços.** Cada enllaç relatiu dels fitxers que has tocat porta a un fitxer que existeix i, si porta `#àncora`, el fitxer destí té `<a id="àncora">` o un títol que hi correspon. Pots fer servir aquest script:

   ```
   python - <<'EOF'
   import re, pathlib
   def anchors(t):
       ids = set(re.findall(r'id="([^"]+)"', t))
       for h in re.findall(r"^#+ (.+)$", t, re.M):
           ids.add(re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-"))
       return ids
   base = pathlib.Path("docs/funcionalitats")
   for f in [*base.glob("*.md"), *base.glob("arees/*.md")]:
       for path, anchor in re.findall(r"\]\(([^)#\s]+\.md)?(?:#([^)\s]+))?\)", f.read_text(encoding="utf-8")):
           target = (f.parent / path) if path else f
           if not target.exists():
               print(f, "falta", path)
           elif anchor and anchor not in anchors(target.read_text(encoding="utf-8")):
               print(f, "àncora?", path, anchor)
   EOF
   ```

   No ha d'escriure res. Si diu «àncora?» d'un enllaç a un fitxer de fora de `docs/funcionalitats/`, mira'l a mà.
4. **Connexions d'un sol costat.** Per a cada fitxa nova o canviada, cada número de «Depèn de» té aquesta funció a «Alimenta», i al revés.
5. **Secrets.** Passa gitleaks sobre el rang de la branca: `D:/cris-night/gitleaks-8.24.3/gitleaks.exe git --log-opts="origin/master..HEAD" .`. Ha de dir «no leaks found».

No cal `pytest`: no toques cap codi. No el llancis mai a l'arbre principal.

**Commit i PR:**
- Fes un commit per al catàleg i un altre per al diari. El missatge, en català: «Catàleg: actualitza fins a la PR #M (…)». **Sense cap línia `Co-Authored-By` ni cap esment d'eines d'IA**: els commits són només en nom del propietari.
- Fes `git push -u origin <branca>` i després `gh pr create --label risc:baix`. El títol: «Catàleg: actualitza fins a la PR #M». Al cos, posa:
  - les PR revisades;
  - què ha canviat a cada fitxer;
  - les mancances tancades i les noves;
  - els encàrrecs nous o canviats;
  - les preguntes noves;
  - una secció «## Per al catàleg» que digui «Només documentació: cap canvi a l'app».
- **Fusió.** El repositori no permet la fusió automàtica i `master` exigeix la branca al dia.
  1. Espera el CI: `gh pr checks <PR> --watch`.
  2. Si `master` ha avançat, fes `git merge origin/master`, fes push i espera el CI de nou.
  3. Amb tot verd, fusiona: `gh pr merge <PR> --merge --match-head-commit <sha del cap>`. **Mai `--delete-branch`.**
  4. Si el CI falla per una prova que no té res a veure amb la documentació, torna-la a llançar una vegada (`gh run rerun <id> --failed`). Si torna a fallar, no fusionis i digues-ho al PILOT.
  5. **Proves del navegador (e2e).** La de «fer-se soci» (`apps/core/tests/e2e/test_flux_fer_se_soci.py`) va fallar sense cap canvi de codi a la PR #883 (20/12/2026). Les #1022 i #1049 (23/12/2026, [ENC-060](../diari-de-construccio/ENC-060.md)) van arreglar les proves que tocaven la pàgina abans que arribessin els guions o els estils. Si aquesta o una altra torna a fallar al CI de la PR del catàleg, posa-ho a «Avisos» amb l'enllaç a l'execució. No l'arreglis tu, perquè és codi. **El PILOT** la reprodueix i l'arregla, amb tres intents com a màxim. Si no se'n surt, l'apunta a `pendents.md`.
- Quan la PR és fusionada, esborra el worktree: `git worktree remove <carpeta>`.

## 11. Què tornes al PILOT

Una llista curta, sense cap altre text:

```
Catàleg: revisades les PR #A a #M; PR del catàleg #P (fusionada | esperant el CI | no fusionada: motiu).
Encàrrecs nous o canviats:
- ENC-014 · PILOT · important · nou
- ENC-005 · PILOT · important · fet en part a la #M
Preguntes noves:
- P-1204 · tema en una línia · recomanada A · bloqueja ENC-014
Opcions per defecte aplicades (D2, reversibles o configurables; no són preguntes per al resum D4):
- P-1205 · tema · opció aplicada · funció X-NN
Avisos: PR sense «Per al catàleg», o en què el codi no fa el que diu.
```

Si no hi havia cap PR nova (pas 0), torna només «Catàleg: cap PR nova des de la #N».
