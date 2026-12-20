# Estat de la sessió MILLORES (16/12/2026)

Sessió que agafa el document del propietari «Problemes Plataforma CRIS» (16 pàgines, captures de la demo) i en fa les millores que són petites i segures, amb PR petites i el CI com a porta. Les peticions grans o que contradiuen una decisió no es construeixen: són preguntes A a D al tauler (P-1100 a P-1114). Les noves que he afegit jo van marcades amb **NOVA**.

Format de les files: tasca, estat (per fer, en curs, feta, bloquejada), data, PR i nota. Les PR de la sessió porten el títol «MILLORES · …».

**Una advertència sobre la demo que va provar el propietari.** Diverses coses que el document diu que «no hi són» ja són a `master` (per exemple, la safata «Per revisar» amb la revisió d'un pagament, i «Documents de recerca» al menú d'Activitats, T-DX-306). La demo que es va provar sembla anterior a `master`. **NOVA:** convé que la demo digui de quin commit és (vegeu «Per a DISSENY o el PILOT»).

## Tasques de la sessió

| Tasca | Estat | Data | PR | Nota |
|---|---|---|---|---|
| A1 (document p. 1) Inici de sessió: cap menú ni barra lateral a les pantalles d'entrada; qui ja ha entrat va al seu inici | feta | 16/12/2026 | #821 | `risc:alt` (autenticació), fusionada amb el CI verd. La resta de pantalles d'entrada, a la E1 (#837). |
| A2 (p. 14) «Què has de fer ara»: tota la fila és l'enllaç, amb «Paga ara →» o «Ves-hi →» a la dreta | feta | 16/12/2026 | #830 (#824) | `risc:baix`. Peça nova `franja-fila` (`oleaje.css`, `design-system.md` §6.5): per a DISSENY. Text de la dreta: P-1113 |
| B1 (p. 1) La safata «Per revisar» no mostra els comptadors a 0; si tot és a 0, diu «Res per revisar ara.» | feta | 16/12/2026 | #830 (#828) | `risc:baix`. **NOVA** (l'estat «tot al dia») |
| B2 (p. 2) Les files «A revisar» del llistat complet d'intents porten el botó «Revisa» | feta | 16/12/2026 | #830 (#828) | `risc:baix` |
| B3 (p. 3) Botó per registrar un pagament a mà | bloquejada | — | — | Són diners: P-1112 |
| C1 (p. 6) «El de l'ajust general»: es diu quin és el valor i hi ha un enllaç a l'ajust | feta | 16/12/2026 | #830 (#820) | `risc:baix`. El ressaltat de l'ajust és per a DISSENY |
| C2 (p. 5) Participants: el nom enllaça a la fitxa del soci, només amb el permís que ja la protegeix | feta | 16/12/2026 | #830 (#822) | El pop-up és un pas posterior: P-1114 |
| C3 (p. 6) Títol automàtic amb el nivell i el lloc si el nom és buit | feta | 16/12/2026 | #830 (#823) | Només a l'activitat; a la fitxa del catàleg el nom és la identitat i no s'ha tocat |
| C4a (p. 15) Dades de demostració riques (1/2): 19 socis i 4 no socis inventats, titulacions, catàleg i la guia `docs/guies/dades-demo.md` | feta | 16/12/2026 | #830 (#826) | Tot inventat (`@example.org`); el seed no omple ajustos ni encén interruptors |
| C4b (p. 15) Dades de demostració riques (2/2): 17 activitats de tots els estats i els seus inscrits | feta | 16/12/2026 | #837 | Una web «ja viva» a la demo: P-1110 |
| E1 (p. 1, continuació) L'entrada per correu, «He oblidat la contrasenya», la invitació, confirmar i reenviar el correu i crear el compte tampoc no pinten menú | feta | 17/12/2026 | #837 | `risc:alt` (autenticació). `ENTRY_CHROME` passa a `sessions.py`. «Com instal·lar a l'iPhone» no s'ha tocat |
| D1 (p. 9) «Quotes i impagats»: el nom del soci enllaça la fitxa, només amb el permís de la llista de socis | feta | 17/12/2026 | #837 | `risc:baix` |
| D2 (p. 9) «Comptes i saldos»: «Moviments» a cada compte, ja filtrat | feta | 17/12/2026 | #837 | El filtre per compte ja existia |
| D3 (p. 10) «Conciliació»: «Importa un extracte» a la capçalera, només amb el permís de la importació | feta | 17/12/2026 | #837 | `risc:baix` |

## Ja fet a `master` (no s'ha de fer res)

| Petició | On és |
|---|---|
| Revisar un pagament amb context (esperat i notificat, nota, «Marca com a pagat» amb M14) | P0-6b, `templates/payments/review_close.html` |
| Afegir un document de recerca i entrada al menú | T-DX-306 (#782) |
| Una fitxa d'activitat única amb sessions i programa editables | T-M02-06a i c1 a c4 |
| Les pàgines i les fotos de cris1954.cat | decisions 106 i 107, `apps/website/initial_pages.json` (carregades com a esborrany; la portada és darrere d'un interruptor apagat) |

## Preguntes al propietari (tauler, A a D amb recomanació)

| ID | Pregunta | Recomanació |
|---|---|---|
| P-1100 | Preu per sortida: al lloc o al centre | A: tres nivells (activitat, lloc, centre) |
| P-1101 | Instructor obligatori a cada curs | A: per publicar |
| P-1102 | Llocs: ubicació, centre nou al moment, camps no obligatoris | A |
| P-1103 | Nivells en llista i requisits acumulables | A |
| P-1104 | Acceptar els requisits que falten a un participant | A |
| P-1105 | Titulacions que declara el soci i homologació manual | A |
| P-1106 | El soci es dona de baixa d'una activitat | A |
| P-1107 | Crear comptes d'administrador des de l'app | A (contrasenya temporal generada) |
| P-1108 | Llistat de persones sense fitxa de soci | A |
| P-1109 | L'editor de pàgines: nivell «WordPress» | A (carrusel i mapa sense tercers) |
| P-1110 | Una web ja viva a la demo i d'on surten les fotos | A (només demo i staging) |
| P-1111 | Què es registra d'una sortida de medi ambient | A |
| P-1112 | Un botó per registrar un pagament a mà | A (enllaç a cada càrrec pendent, amb M14) |
| P-1113 | Text de la dreta de les files de «Què has de fer ara» | A (ja construïda) |
| P-1114 | Pop-up del perfil als participants | A (diàleg amb permís, `risc:mitja`) |

## Per a DISSENY o el PILOT (no ho he tocat: són fitxers d'altres sessions)

- La matriu de permisos: que una cel·la amb «Sí» tingui un color o una caixa diferent (i una icona, perquè el color sol no és accessible). Document p. 12. Fitxers de la #800.
- L'inici d'administració: els enllaços en llista com a botons i la targeta «Aparença» fora del final de la pàgina (la T-DX-05b la va posar a l'inici). Document p. 4. Decisió del propietari del 16/11.
- Ressaltar l'element al qual duu un avís o un enllaç («highlight»), amb una peça nova al sistema de disseny. Document p. 1 i p. 6.
- El menú del carnet a l'àrea de soci amb un sol element («Demana un carnet nou»): que surti directament. Document p. 15. Fitxer `_ramillete.html`.
- **NOVA:** una marca de versió a la demo («commit i data de la desplegada») perquè qui prova sàpiga si veu l'última versió.

## Volta 3 (17/12/2026)

- **Fet:** la fitxa d'una alta pendent (`socis/altes/<id>/`, enllaç «Veure tota la sol·licitud» a cada targeta): dades de la persona, sol·licitud, representant, textos legals acceptats (versió, qui i quan), altres sol·licituds i un avís que l'alta no porta fitxers. Mateixos permisos que la llista (C1 data de naixement, C2 document i adreça). `risc:alt` (toca la taula de permisos de rutes; només lectura).
- **Pregunta nova:** P-1115 (fitxers adjunts a l'alta; A: cap, com ara).

## Queda per a la següent volta (sense preguntes; reversible)

- **Revisió del lot b (19/12/2026):** el desplegable de llocs del formulari d'activitat fa unes tres consultes per lloc per calcular el preu estàndard (30 llocs, unes 90 consultes); cal precarregar-ho en una passada. La llista i la fitxa del lloc continuen dient «Sense preu» si el lloc només el té al centre: mostrar el preu efectiu amb la nota «del centre X». Un límit de 300 caràcters i el rebuig d'`usuari@` a la URL del bloc «Mapa» (`blocks.py`).

- Calendari d'ajuts: les pantalles que falten del 09 (alta de convocatòria, fitxa amb documents, accions i estat; p. 10). El model i els serveis ja existeixen; és una tasca gran i els fitxers són privats i xifrats (`risc:alt`).
- **NOVA:** que l'«Inici» de l'administració i el de l'àrea de socis usin el mateix patró «fila sencera + Ves-hi» que A2.

## Com ha anat (per a la propera volta)

- Dues voltes, 14 tasques o parts, fusionades en tres tongades (#821 i els lots #830 i #837); cap ha trencat res a `master`. El lot 3 (#831) va entrar dins el #837.
- Un fallo d'e2e va ser meu (D1: el nom del soci ara surt dues vegades com a enllaç; ho va dir el CI i vaig arreglar la prova) i un altre era inestable (`test_periodes`, va passar en repetir-lo).
- El CI sencer triga uns 40 minuts i cada fusió d'una altra sessió deixa la PR «darrere» i el reinicia. Va servir agrupar les PR en lots apilats i demanar a les altres sessions que no fusionessin mentre passava el CI.
- No s'han fet captures a 1280 i 390 px de cap pantalla nova (la màquina va justa), llevat de «Què has de fer ara»: els diaris ho diuen.

## Respostes del propietari del 18/12/2026 (decisió 126)

El propietari ha confirmat l'opció A a la P-1100 a la P-1115 i ha aclarit que les construeix la sessió REVISIÓ (la sessió MILLORES queda aturada). Regles del pla i decisió: [126](../decisions/126-respostes-del-propietari-del-18-12-2026-p-1100-a-p-1115.md). Una PR per tasca; l'estat es manté aquí (una línia per tasca).

| Tasca | Estat | Data | PR | Nota |
|---|---|---|---|---|
| R18-00 Regles del pla, decisió 126, pendents i tauler | feta | 18/12/2026 | #845 | `risc:alt`; només documentació. Fusionada amb el CI verd i el «fusiona» del propietari (master `ea6678fb`) |
| R18-01a Entrada per correu: un soci amb sessió va al seu inici | feta | 19/12/2026 | #852 (lot #857) | `risc:alt` (autenticació) |
| R18-01b Arranjaments trobats a les captures (participants a 390 px, text d'«Altes», botó d'importar extracte, buits de quotes, etiqueta del catàleg, pestanya amb el nom) | feta | 19/12/2026 | #853 (lot #857) | `risc:baix`. Defectes de fitxers de DISSENY (pestanyes a 390 px, píndola d'estat, capçalera i peu a l'entrada, mides de 24 px) passats a DISSENY (T-DX-317 a 321) |
| R18-02 P-1112: «Registra un pagament a mà» a cada càrrec pendent (M14) | feta | 19/12/2026 | #851 (lot #857) | `risc:alt` (diners). Sense M14 la ruta dona 404 (regla del projecte), no 403 |
| R18-03 P-1114: diàleg amb la fitxa resumida del participant | feta | 19/12/2026 | #864 (lot #866) | `risc:mitja`. Només amb `members.list` i AC20 (avui, tresorer i administrador); el responsable de cursos i l'instructor veuen el nom com a text |
| R18-04 P-1101: un curs no es publica sense instructor | feta | 19/12/2026 | #849 (lot #857) | `risc:mitja`. Un curs sense cap sessió es publica: P-1116 |
| R18-05 P-1102: lloc amb coordenades opcionals i centre nou al moment | feta | 19/12/2026 | #850 (lot #857) | `risc:alt` (migració `activities/0032`, només columnes opcionals). L'enllaç «Obre al mapa» és només a l'administració: P-1119 |
| R18-06 P-1100: preu base per sortida del centre (tres nivells) | feta | 19/12/2026 | #862 (lot #865) | `risc:alt` (diners, migració `equipment/0013`, taula nova). Base: lot #857; arrossega els commits del lot. Provisional [A validar: tresorer] |
| R18-07 P-1103: nivells en llista i requisits acumulables | feta | 19/12/2026 | #854 (lot #857) | `risc:mitja`. Migració `activities/0033` (renumerada al lot; el text antic es conserva) |
| R18-08 P-1104: acceptar els requisits (AC30) | feta | 19/12/2026 | #861 (lot #865) | `risc:alt` (permís). Permís `activities.requirements.accept` (`core/0111`); `activities/0034`. El botó surt per a tot el que ja és a «Requisits per revisar»; en mode `block` no hi ha inscripcions incompletes |
| R18-09 P-1105: titulacions declarades pel soci | feta | 19/12/2026 | #855 (lot #857) | `risc:alt`. Homologació a mà amb AC29 (no AC25 com deia la regla: el pla es corregeix). Esborrar una declaració equivocada i un interruptor: P-1117 |
| R18-10 P-1106: el soci cancel·la una inscripció (VC-73) | feta | 19/12/2026 | #863 (lot #866) | `risc:alt` (diners). Migracions `activities/0036` i `core/0112`. Amb pagament només es crea la proposta de devolució. La sol·licitud de baixa va per correu a qui té AC5 (la secretaria no): cal decidir-ho (P-1136) |
| R18-11 P-1107: crear comptes d'administrador des de l'app | feta | 19/12/2026 | #856 (lot #865) | `risc:alt` (autenticació). Revisió de seguretat independent abans de fusionar |
| R18-12 P-1108: llistat de persones sense fitxa de soci (P24) | feta | 19/12/2026 | #848 (lot #857) | `risc:alt` (permís i dades personals). El permís és P24: P23 ja és el dels terminis de quota. Les persones d'administració hi surten: P-1118 |
| R18-13 P-1109: blocs «Carrusel d'imatges» i «Mapa» | feta | 19/12/2026 | #858 (lot #865) | `risc:mitja`. Carrusel i mapa sense tercers. |
| R18-14 P-1110: web viva a la demo i al staging (mai a producció) | feta | 19/12/2026 | #859 (lot #865) | `risc:baix`; CI per comprovar |
| R18-15 P-1111: medi ambient en tres blocs, adjunts i taula | feta | 19/12/2026 | #860 (lot #865) | `risc:alt` (migració `activities/0035`, camp opcional). Adjunts, imatges i esborrar: P-1133. |
| R18-16 «Motiu» i «nota» a les pantalles de diners (petició del propietari, 20/12/2026) | feta | 20/12/2026 | #900 | `risc:mitja`. Cost d'ús del material i preu base del centre: «Motiu del canvi»; guia de devolucions. El missatge i el resum d'errors de la decisió de devolució són de la lane ENC-002b del PILOT |

## Tancament de la volta del 18–19/12/2026

- **Fet:** R18-00 a R18-15 són a `master` (regles #845, lots #857, #865 i #866, tots amb el CI verd). Cada lot té una revisió de codi independent (els lots b i c) i la R18-11, una revisió de seguretat pròpia.
- **Preguntes noves al tauler:** P-1116 a P-1119 i P-1130 a P-1138 (curs sense sessions, titulacions declarades, persones d'administració al llistat, mapa, fotos i textos de la web de la demo, adjunts de medi ambient, centre de l'activitat i centre desactivat, qui rep la sol·licitud de baixa, qui veu el diàleg del participant i el motiu lliure als registres).
- **Per al propietari, sense decisió seva ara:** res no s'ha encès a producció; el termini de cancel·lació (VC-73) és 0 per defecte, i la web viva i les pàgines legals a la demo només corren a desenvolupament i a l'entorn de proves.
- **Deute tècnic anotat:** preus estàndard del desplegable de llocs (consultes per lloc), «Sense preu» a la llista de llocs quan el preu és del centre, límit i `usuari@` a la URL del bloc «Mapa», i `showModal` a Safari anteriors al 15.4 al diàleg del participant.
- **Lliçons:** agrupar les PR en lots va estalviar tres reinicis de 40 minuts cada fusió; una execució de proves per base de dades (dues alhora donen errors de preparació); cada fitxer e2e nou entra al mapa de `.claude/hooks/e2e_map.py`; les migracions es renumeren en agrupar.
