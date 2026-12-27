# CLAUDE.md — Plataforma C.R.I.S.

## Projecte
Plataforma app-web pròpia per al C.R.I.S. (club de busseig de Barcelona): socis, cursos, sortides, material, tresoreria, llicències, web pública i dashboard. Primer web (PWA responsive); app nativa més endavant, no ara. Projecte de l'assignatura Emprenedoria Digital (UAB); el client és real.

## Idioma
Català per a documents, interfície i comentaris de cara a l'usuari. Noms de codi coherents (decidir-ho una vegada i no barrejar).
La plataforma està preparada per traduir-se, amb el català com a única llengua activa i la de reserva (decisió 061): tota cadena que veu l'usuari es marca com a traduïble (regla a `docs/planning.md#idiomes`). De moment, tota la plataforma és només en català (P-49, decisió 131).

## On és cada cosa
- `README.md`: estat del projecte i mapa de carpetes.
- `docs/context-projecte.md`: context del club, processos i decisions (v4, 27/10/2026; el v3 original és a `docs/arxiu/context-projecte-v3-2026-10-20.pdf`).
- `docs/funcionalitats-processos/funcionalitats-processos.pdf` (i `.docx` editable): funcionalitats i processos per mòdul.
- `docs/checklist-produccio.md`: portes de qualitat 0 a 3. Consulta-la abans de donar un mòdul per acabat.
- `docs/metodologia-sdd.md`: com es treballa amb especificacions.
- `docs/arquitectura-integracions.md`: components, proveïdors externs, fluxos de pagament, variables d'entorn i riscos.
- `docs/decisions/`: una decisió per fitxer (NNN-nom.md). `docs/decisions/pendents.md`: contradiccions i decisions que ha de validar la junta.
- `docs/context/`: fonts originals (instruccions). `entrevistes.docx` no és al repositori (dades personals) [A validar fins que s'anonimitzi].
- `docs/decisions/tauler-preguntes.yml`: opcions A a D i recomanació de Claude per a les preguntes del tauler de la línia cronològica (decisió 086). Quan facis una pregunta amb opcions al responsable, afegeix-la-hi.
- `docs/diari-de-construccio/`: diari de construcció, una entrada per tasca acabada, amb l'índex, les regles de contingut i la convenció de captures al seu `README.md`.
- `docs/entregues/`: lliuraments de l'assignatura. `docs/arxiu/`: versions antigues (mai s'esborren).
- `design/`: mapa de la plataforma i arbre de processos (HTML). `assets/marca/`: logotips.
- `docs/plans/pla-acceleracio.md`: pla d'acceleració (decisió 089). `docs/estat/`: estat de les tasques per mòdul quan D1 és actiu.
- `docs/planning.md`: **font única** de l'especificació i el pla de cada mòdul, amb 14 seccions i àncores estables (decisió 047). `specs/00-base-comuna/spec.md` és vigent fins que el mòdul 00 tingui secció aprovada. La spec 04 v2 és a l'arxiu (`docs/arxiu/spec-04-tresoreria-v2-2026-10-27.md`) des que es va aprovar la secció M04.
No carreguis tot al començar. Llegeix només el que cal per a la tasca.

## Com es treballa (Spec-Driven Development)
1. No s'escriu codi d'un mòdul sense la seva secció de `docs/planning.md` aprovada (decisió 047).
2. Si una spec té una pregunta oberta ([A validar]) que afecta una regla de negoci, no implementis aquesta part: pregunta. (→ D2)
3. Flux: spec, aclarir, pla, tasques, implementar. Una tasca = un canvi petit amb proves.
4. Si canvia una regla, actualitza primer `docs/planning.md` i després el codi. No dupliquis el contingut del pla en cap altre fitxer: enllaça-hi per l'àncora. (→ D1)
5. Formalitat segons risc: spec completa per a finances, pagaments, autenticació, permisos, RGPD i importacions; spec d'una pàgina per a contingut web, dashboard i conferències; només ticket per a errors petits.

## Prova d'acceleració: interruptors D1 a D6 (decisió 089)
Prova des del 13/11/2026 fins que comenci la producció (primer, fins al 27/11/2026; allargada pel propietari el 27/11/2026 fins al final de la fase 2 i el 07/12/2026 fins que comenci la producció); quan es prepari el primer pas a producció (nivell 1), el propietari ho torna a decidir. Pla: `docs/plans/pla-acceleracio.md`. Detall i registre: `docs/decisions/089-prova-d-acceleracio-interruptors-d1-a-d6.md`.
- **Actiu:** val la regla nova, encara que la regla anterior continuï escrita en un altre apartat d'aquest fitxer (hi és marcada amb «→ D1» … «→ D6»).
- **Inactiu:** val la regla anterior.
- **Si el propietari escriu «revoca la decisió N»:** en un sol commit titulat «DN (089): revocada», posa DN a **inactiu**, restaura la regla anterior d'aquell punt (el que la 089 llista a «En revocar») i afegeix una fila al registre d'estat de la 089. No toquis cap altre interruptor.

### D1 — Especificació de la fase 1 congelada: **actiu**
- **Actiu:** les seccions i les addendes dels mòduls 01, 04, 05a i 05b queden com són a l'etiqueta `spec-fase1-v1`; no s'hi afegeix cap addenda. Un canvi o un dubte nou va a `docs/decisions/pendents.md` i no atura la feina. Una regla congelada només es canvia amb una decisió numerada i una sola edició al lloc de la regla, en una PR `risc:alt`. L'estat de les tasques s'apunta a `docs/estat/<mòdul>.md` (una línia per tasca) i la fila del pla no s'edita.
- **Inactiu (regla anterior):** un canvi de regla s'escriu primer a `docs/planning.md`, amb una addenda datada; la fila de la tasca acabada es marca al pla amb l'estat, la data i el CI.

### D2 — Tres tipus de dubte: **actiu**
- **Actiu:** un dubte **reversible** (un text, un detall que es canvia sense tocar dades) o **configurable** (un valor, que va a «Ajustos») es construeix amb una opció per defecte i la tasca es tanca. Un d'**irreversible** (diners, model de dades que afecta dades reals, RGPD, seguretat, permisos, el que veurà un soci real) es construeix amb l'opció més conservadora darrere d'un interruptor de configuració apagat i **no s'activa a producció sense resposta**. Cada dubte nou va a `pendents.md` (tipus, opció per defecte, què bloqueja, qui respon, tasca) i al tauler de preguntes (`docs/decisions/tauler-preguntes.yml`) amb opcions A a D i la recomanació.
- **Inactiu (regla anterior):** si una spec té una pregunta oberta ([A validar]) que afecta una regla de negoci, aquella part no s'implementa: es pregunta.

### D3 — Llesques verticals: **actiu**
- **Actiu:** la fase 1 es construeix per llesques que travessen el 04, el 05a i el 05b (apartat 3 del pla d'acceleració), respectant les dependències entre tasques. La primera és el primer cobrament amb un proveïdor fals. Cada llesca acaba amb una prova de flux sencer.
- **Inactiu (regla anterior):** mòdul sencer darrere mòdul sencer: 04 → 05a → 05b.

### D4 — Classes de PR per risc: **actiu**
- **Actiu:** cada PR porta l'etiqueta `risc:baix`, `risc:mitja` o `risc:alt`. Les de risc baix i mitjà es fusionen amb el CI verd i una revisió automàtica, sense esperar el propietari. Són `risc:alt` les de diners, pagaments, permisos, autenticació, RGPD, xifratge, importacions, migracions, dependències noves, el CI, aquest fitxer i les regles del pla. **Fins que comenci la producció (pròrroga del 07/12/2026; abans del nivell 1, el propietari ho torna a decidir), una `risc:alt` es fusiona sola; les que encenen res a producció o diners o dades reals, toquen aquest fitxer, D1 a D6 o aquesta regla, rebaixen el CI o toquen secrets, claus o xifratge esperen el sí escrit del propietari amb el número** ([100](docs/decisions/100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md); després, [098](docs/decisions/098-risc-alt-nomes-amb-el-si-escrit-del-propietari.md)), quan té el CI verd i la branca al dia, la revisió automàtica sense res pendent i compleix totes les normes del projecte: dades només a la UE, RGPD, tot valor configurable, i les decisions i el tauler al dia. **Només es pregunta abans al propietari** per tocar diners reals o producció, esborrar dades o canviar una norma del pla, i una PR que en faci alguna no es fusiona sense el seu sí escrit. Fins a tres carrils alhora, per ordre del camí crític, sense compartir fitxers de codi ni migracions; la tasca següent es comença sense demanar confirmació. Mida: menys de 800 línies per PR i, com a màxim, 400 de codi d'aplicació. Al final de cada sessió, deixa un resum de 5 línies per al propietari: què s'ha fusionat sense ell, què espera la seva aprovació i quines preguntes noves hi ha al tauler. Al resum diari, cada `risc:alt` fusionada té una línia: quina és i per què es podia fusionar.
- **Inactiu (regla anterior):** res no es fusiona sense la validació d'una persona, i cap tasca nova no es comença sense confirmació.

### D5 — Baranes: cobertura i entorn de proves: **actiu**
- **Actiu:** el CI mesura la cobertura (`pytest-cov`) i falla si baixa del llindar de `.github/workflows/ci.yml`; el llindar només puja. L'entorn de proves temporal està aprovat, però **no es crea fins que el propietari digui que sí al cost**.
- **Inactiu (regla anterior):** la cobertura no es mesura al CI; l'aplicació només corre en local.

### D6 — Branca del mòdul 02 aparcada: **actiu**
- **Actiu:** `feature/t-m02-activitats` queda aparcada (etiqueta i nota a `docs/estat/M02.md`). No s'hi treballa ni es fusiona fins que existeixi la llesca del primer cobrament. No s'esborra.
- **Inactiu (regla anterior):** s'hi pot continuar treballant.

## Mòduls (ordre de construcció, decisions 024 i 060; → D3)
Numeració fixa (`docs/planning.md#estat`): 00 Base comuna, 01 Socis i carnet digital, 02 Activitats (cursos i sortides), 03 Material, 04 Tresoreria (part mínima), 05a Alta del mètode de pagament i mandats, 05b Cobraments, 06 Llicències, 07 Web pública, 08 Dashboard, 09 Marge, despeses, ajuts i facturació (abans «resta de la 04»), 10 Missatges i xat per activitat, 11 Departament d'Història i conferències, 12 Idees noves (avatars de fauna marina i bitàcola), 13 Botiga en línia (fora d'abast ara). Cap mòdul no canvia de número; un de nou s'afegeix al final. El número no és l'ordre de construcció.

**Ordre de construcció:**
- **Primer mòdul que es pot començar:** el 01 (Socis i carnet), amb les peces de la 00 que necessita (`docs/planning.md#primer-modul`). Aprovats al pla: 01, 04, 05a, 05b, 02, 03, 06 i 09.
- **Fase 1, abast mínim per deixar Cluber:** 00 Base comuna → 01 Socis i carnet (amb registre mínim de llicència: tipus, data d'alta i de caducitat) → 04 Tresoreria, part mínima → 05a Alta del mètode de pagament i signatura de mandats en mode real → 05b Cobraments, remeses, retornats, devolucions i conciliació.
- **Fase 2** (ordre de la decisió 060): 06 Llicències → 02 Activitats → 03 Material → 09 Marge, despeses, ajuts i facturació → 07 Web pública → 08 Dashboard.
- **Després:** 10, 11 i 12.

Detall de l'abast mínim: `docs/arquitectura-integracions.md` §9.
Estructura de diners (decisió 027): la 00 té l'estructura bàsica de càrrec i pagament (cèntims, estats, mètodes, departament, cap IBAN); la tresoreria (04) hi construeix al damunt (moviments, ingressos, comissions, comptes i conciliació) i va abans de pagaments (05); la integració amb el proveïdor de pagaments, darrere d'un adaptador (decisió 043), és a 05.
Duplicar activitats és un servei comú previst a la 00 que es construeix al mòdul 02 (decisió 026).
Nota: el document de funcionalitats (0–11) i el mapa de la plataforma v8 (M00–M12) fan servir altres numeracions; la correspondència és a `docs/planning.md#numeracio`.

## Domini (resum; les regles són al pla, enllaçades)
- **Persona** (`core.Person`): una per ésser humà, activa o anonimitzada. **Compte** (`accounts.Account`): personal o d'administrador; pendent, actiu o desactivat. Rols i permisos són dades ([matriu](docs/planning.md#rols-i-permisos-059-matriu)).
- **Soci** (`members.Member`, un per persona; [entitats](docs/planning.md#M01-6-entitats), [regles](docs/planning.md#M01-7-regles)): pendent → actiu; actiu ↔ impagat (només a mà, P9, amb motiu); pendent, actiu o impagat → baixa; baixa → pendent només per readmissió. Cada canvi deixa una fila a l'historial, que no es modifica.
- **Sol·licitud** (`MemberRequest`): alta, canvi de tipus o baixa; pendent → aprovada o rebutjada. No caduca: si no es tira endavant, la secretaria la rebutja amb un motiu (P-72, decisió 079).
- **Quota** (`AnnualFee`) sobre un **càrrec** (`core.Charge`, en cèntims: pendent, pagat, retornat o anul·lat) amb **pagaments** (`Payment`). Renovació 12 mesos després del pagament confirmat (070). El «vàlid fins al» surt d'un càlcul únic per al llistat, la fitxa i el carnet (P-71, decisió 079).
- **Carnet** (`MemberCard`): vàlid si no està revocat, el soci és actiu i el «vàlid fins al» (`cards.valid_until`) no ha passat.
- Registre d'activitat, textos legals, consentiments i historial: només s'hi afegeixen files.
- Flux principal ([processos](docs/planning.md#M01-5-processos)): «Fer-se soci» (web o presencial) → l'administració aprova i assigna el número → quota → pagament confirmat → actiu i carnet.

## Regles que sempre s'han de complir
- Diners en cèntims (enter), moviments immutables; les correccions són anul·lacions amb motiu. Marge d'una activitat = ingressos - despeses - cost de material.
- Tot ingrés i tota despesa té departament (centre de cost); les comissions de quotes van a «General / Quotes de socis».
- Persona separada de soci. Un usuari que no és soci (alumne, assistent, llicència d'un dia) també és una persona, amb les seves dades i un compte: en crear-lo rep la invitació per activar-lo. L'enllaç segur per pagar sense entrar es manté com a excepció, per a qui només ha de pagar. Un menor de 14 anys no té compte propi (decisió 134, que substitueix la 021).
- Cap dada de salut a la plataforma.
- Mai dades reals de socis fora de producció: només dades inventades.
- Cada endpoint exigeix autenticació i permís per defecte; els públics s'han de declarar de manera explícita.
- Permisos en dos nivells: rol i objecte (el soci només veu el seu; l'instructor només les seves sessions). Els permisos de cada rol són dades: només l'administrador assigna i retira rols i edita els permisos des de l'app, amb TOTP, nota, resum dels afectats i registre, i mai pot quedar cap administrador operatiu. El President no gestiona usuaris, rols ni permisos. Les regles de seguretat i d'integritat són codi i no s'editen (decisió 059; configuració inicial a `docs/planning.md#rols-i-permisos-059-matriu`). Veure el dashboard no dona accés a cap dada personal.
- Cada persona té un únic perfil. Un administrador té dos comptes lligats al perfil: personal (abans «compte de soci», decisió 029; entra amb correu únic, recupera i verifica per correu) i administrador (entra amb nom d'usuari únic per l'entrada separada; pot tenir diversos rols; correu no únic i només per a notificacions; **mai** recupera la contrasenya per correu: la restableix un altre administrador o s'hi entra amb codis de recuperació fora de línia). El registre d'activitat guarda quin compte ha fet cada acció (decisions 015 i 018).
- Doble factor (TOTP) obligatori per a qualsevol compte que entri per l'administració (inclosos instructor i Departament d'Història) i per als comptes d'emergència; opcional per als comptes personals.
- Esborrar les dades d'una persona (RGPD) vol dir desactivar-ne els comptes i anonimitzar-ne les dades personals; els registres econòmics (factures, cobraments, despeses, moviments) no s'eliminen mai: les dades personals que hi surten es bloquegen i, passat el termini legal (6 anys, un ajust que no pot baixar d'aquí: decisions 085, G-1, i 115), s'anonimitzen (decisió 058, punt 7); al registre d'activitat, el que identifica la persona se substitueix per una referència, «A-NNNN» (decisió 028; «referència», no «anònima», decisió 082).
- Domini de la plataforma: cris1954.cat. Els correus surten de cris@cris1954.cat, que també rep les respostes (decisió 116, que substitueix el remitent de la 085, que ja havia substituït el de la 019); cal el domini cris1954.cat autenticat al proveïdor de correu (SPF i DKIM) abans de producció.
- Registre d'activitat (qui, quan, què, valor anterior) en dades de socis i diners.
- Secrets fora del repositori. Cap clau ni contrasenya al codi, als registres ni als exemples.
- Proves: cap secret real mai. Les credencials de proves fan servir sempre el valor únic `contrasenya-de-proves-1954` (excepció de valor de gitleaks, a `.gitleaks.toml`). Les úniques altres excepcions són les empremtes exactes de tres falsos positius de l'historial a `.gitleaksignore`, tots de la regla `generic-api-key`: decisió 076 (10/11/2026; `apps/members/demo_data.py`, commit `6d871bd`), decisió 077 (10/11/2026; la cita d'aquell fals positiu a la primera versió de la 076, commit `a31d6b4`) i decisió 083 (11/11/2026; un valor inventat d'una prova a `apps/members/tests/test_totp_reset_081.py`, commit `6c73807`, línies 165 i 166). Corregir el valor al HEAD no treu la troballa de l'historial: abans d'un push es passa gitleaks en local sobre el mateix rang que el CI. No s'hi afegeix cap patró genèric ni cap altra empremta sense una decisió nova, i un document que descriu un fals positiu no en cita el text. Si cal un altre valor que sembli un secret, la línia porta `gitleaks:allow` i un comentari que digui per què.
- Notificacions de pagament: verificar la firma i ser idempotents; mai donar un pagament per fet només pel navegador.
- Mètodes (decisions 017 i 058): quotes amb targeta guardada (el mètode recomanat si el proveïdor permet guardar-la; si no, la domiciliació SEPA), domiciliació SEPA, targeta, Bizum o transferència (permesa, sense obligar-hi); inscripcions i llicències amb targeta, Bizum o transferència. La domiciliació només s'aplica a pagaments recurrents. Registre manual amb motiu obligatori i comprovant opcional (P-12, decisió 072).
- Domiciliacions: avís previ, reintent controlat, alternativa de pagament si falla i estat «retornat» amb conseqüències definides a la spec 05b.
- Proveïdor de pagaments (decisió 043; candidat PaynoPain [A verificar: P-44, P-45]) en mode de proves excepte en els dos nivells de producció, cadascun amb autorització expressa de la junta (decisions 025 i 042):
  - **Nivell 1, producció de mandats** (05a acabat i provat): dades reals **només per recollir el mètode de pagament i els mandats**; **cap cobrament real**. Cal haver passat les portes 0-2 (HTTPS, secrets, còpies i restauració, RGPD i consentiments, registre d'activitat) i, de la porta 3, els punts del flux de mandats marcats «N1» a la checklist (A6, E3, E4, B5, B8, G3).
  - **Nivell 2, producció completa** (05b acabat i provat): cobraments reals. És el criteri per deixar Cluber, que es migra una sola vegada i sense restricció de data (decisions 014 i 020).
- IBAN: la plataforma només el guarda **xifrat al mandat i només per a la domiciliació de quotes** (decisió 044, camí per defecte, revisable si el banc o el proveïdor ofereixen custòdia de mandats); mai en cap altre camp, pantalla, registre ni exportació. Abast (decisió 051): la 044 cobreix els IBAN i mandats dels socis; els documents de justificació d'ajuts (factures, comprovants del banc) es guarden xifrats, només els obren el tresorer i la junta, cap eina d'IA els rep i se'n fa una còpia amb l'IBAN emmascarat. El proveïdor de pagaments ha de complir el requisit de dades dins la UE (decisions 035 i 042). Mandats actuals: escenari base B, campanya de mandats nous al 05a (decisions 022, 024 i 025; arquitectura §4.9).
- Una app no escriu als models d'una altra; ho fa a través de serveis.
- Arquitectura: monòlit modular, una sola base de dades.
- **Valors i llistes de negoci: dades, no codi** (decisions 055 i 059; regla i llista a `docs/planning.md#valors-configurables`, permisos a `docs/planning.md#rols-i-permisos-059-matriu`). Cap valor de negoci (preus, tarifes, imports, terminis i horaris, dies d'avís, llindars, textos d'ajuda) ni cap element de llista (departaments, tipus, subtipus, catàlegs, llocs de sortida, centres de busseig) va escrit al codi: és una dada que s'edita i s'amplia des de l'app en qualsevol moment, sense tocar codi ni desplegar. Cada apartat d'ajustos té, per rol, dos permisos: «veure» i «veure i editar», que només assigna l'administrador. Els valors de diners porten data d'entrada en vigor, registre (qui, quan, valor anterior, nota) i avís al tresorer (RN-AJ-04). Es queden al codi només la seguretat, les regles d'integritat (estats, transicions i llista de rols), els formats (numeracions, referències) i els secrets (variables d'entorn).

## Qualitat
- Cada criteri d'acceptació té una prova. Càlculs econòmics amb cobertura completa.
- **Disseny amb seguretat i privacitat.** Tota tasca de disseny (wireframes, plantilles, pantalles) indica, per a cada flux, els requisits de seguretat i privacitat aplicables i els aplica: separació de comptes, permisos per rol i objecte, minimització i emmascarament, missatges que no revelen dades ni l'existència de comptes, confirmacions, motius i verificacions, i estats d'error, accés denegat i sessió caducada. Amagar un element a la interfície no és un control: els wireframes distingeixen la simulació visual dels controls que s'apliquen al servidor.
- **Interfície.** Només classes de `static/css/tokens.css` i components de `docs/design-system.md`; cap `style=` ni cap color, mida o espai sense token. Una peça nova va primer al sistema de disseny (document i CSS) i després a la plantilla.
- No es fusiona res si el pipeline falla. (Qui valida una fusió: → D4.)
- Definició de fet: proves passades, pipeline verd, **comprovat al navegador** (`pytest -m e2e` en verd i les captures a 1280 i 390 px de les pantalles tocades, mirades; skill `webapp-testing`), porta de la checklist revisada, cap valor de negoci ni element de llista nou escrit al codi (regla «Valors i llistes de negoci»), documentació actualitzada i entrada al diari de construcció (`docs/diari-de-construccio/`), en un commit propi després del de la tasca.
- **Error → primer la prova que el reprodueix** (ha de fallar) i després l'arreglo. Si l'arreglo depèn d'una decisió pendent, la prova va amb `xfail` i la referència, i no s'arregla.
- **Propera tasca.** Abans de l'informe final, la fila de la tasca acabada es marca al pla amb el seu estat («**Feta**» o «Feta en part»), la data i l'estat del CI. Quan toca, l'apartat «Propera tasca» el calcula la skill `propera-tasca` (`.claude/skills/propera-tasca/`), que llegeix el pla per àncores. No es comença cap altra tasca sense confirmació. (On s'apunta l'estat: → D1. Començar la tasca següent: → D4.)

## Pila (acordada; detall a `docs/arquitectura-integracions.md`)
Django + HTMX servit des del VPS (plantilles de Django, HTMX sense CDN; decisió 046), PostgreSQL, cua de tasques sobre PostgreSQL (sense Redis), Coolify en un VPS de Hetzner (UE), amb la web pública i la web instal·lable servides des del mateix VPS (decisions 041 i 046), fitxers a Scaleway Object Storage (París), correu amb Brevo, pagaments amb un proveïdor dins la UE darrere d'un adaptador (decisió 043; candidat PaynoPain [A verificar]).
Comandes: instal·lar `pip install -e ".[dev]"`; executar `python manage.py runserver`; proves `pytest`; proves al navegador `pytest -m e2e apps/core/tests/e2e --reuse-db` (la primera vegada, `PLAYWRIGHT_BROWSERS_PATH=0 python -m playwright install chromium-headless-shell`; captures a `.e2e-captures/`; el hook de fi de torn en passa una selecció en 90 s com a màxim); verificació completa: només al CI de GitHub, abans de cada fusió; abans de cada pujada, en local, ruff, les proves dels fitxers tocats, les e2e que tria el hook i gitleaks (decisió 129; `python tools/verifica.py` queda com a opció); lint `ruff check . && ruff format --check .`; migracions `python manage.py makemigrations` / `migrate`; dades inventades per a captures `python manage.py seed_demo_data` (només en local, amb una base de dades buida). Model d'usuari: `accounts.Account` (compte personal o d'administrador), lligat a `core.Person`. Detall al README.

## Comportament
- Abans de fer canvis grans, proposa el pla i espera confirmació. (Una tasca del pla per ordre del camí crític: → D4.)
- Si falta informació del club, no t'ho inventis: pregunta o marca-ho com a [A validar].
- Si veus un error o una suposició feble en una spec o en una decisió anterior, digues-ho.
- Respon de manera directa i pas a pas.
