# 134. Millores de la plataforma: s'accepten els deu lots de la revisió del propietari

- **Data:** 26/12/2026
- **Estat:** Acceptada (missatges escrits del propietari del 26/12/2026; el de les 21.37 completa els punts 14 i 15 i n'afegeix quatre, i el document de les 22.39 canvia el punt 3 i hi suma dotze recursos de disseny). Cap interruptor no s'encén a producció per aquesta decisió.
- **Substitueix:** la [021](021-persones-no-socies-com-a-convidades.md) i, en el que diu la taula «Què canvia», les respostes P-96, P-112, P-487, P-633, P-644, P-682, P-847, P-1072, P-1108, P-1133 i P-1231.
- **Completa:** la [044](044-domiciliacio-sepa-iban-i-mandat-xifrats.md), la [051](051-abast-de-la-044-i-documents-de-justificacio.md), la [052](052-llicencia-font-unica-al-06.md) i la [106](106-editor-visual-de-la-web-publica.md), que no canvien.
- **Especificacions:** [`docs/plans/millores-2026-12/`](../plans/millores-2026-12/README.md) (ENC-119 a ENC-178).

## Context

El propietari va revisar la plataforma pantalla per pantalla i va demanar 40 millores. Primer se'n va fer una recerca, sense programar res, que les agrupava en deu lots amb 18 preguntes i una recomanació per a cadascuna. El 26/12/2026 en va contestar cinc i, després de llegir la segona versió, ho va acceptar tot.

## Decisió

S'accepten els deu lots, i cada pregunta es tanca amb la resposta següent.

| N. | Pregunta | Resposta | Encàrrec |
|---|---|---|---|
| 1 | Qui veu les xifres exactes del dashboard? | Qui té el permís de veure'l, totes. Qui no el té, no el veu. El permís l'edita l'administrador | ENC-128 |
| 2 | Qui veu el telèfon i l'adreça d'un usuari? | Secretaria i administrador; el responsable de cursos, només els de qui s'ha inscrit a les seves activitats | ENC-138 |
| 3 | On va el butlletí? | Es queda en una pantalla a part, com ara. Canvia la recomanació, que era una pestanya d'«Usuaris» | ENC-139 |
| 4 | Què se'n fa, dels enllaços de convidat? | **La norma és que tothom qui interactua amb el C.R.I.S. té compte i les dades documentades.** L'enllaç per pagar es queda com a excepció | ENC-140 i ENC-141 |
| 5 | Qui puja i qui veu els documents d'una llicència? | Els pugen l'administració i el soci; els veuen secretaria, administrador i el soci | ENC-134 |
| 6 | Els passos d'una homologació? | Tres, amb noms clars i una línia de passos | ENC-135 |
| 7 | Els tipus d'activitat? | Una llista ampliable amb característiques; conferències simples ja ara | ENC-142 |
| 8 | Es retira el cost de material previst? | Sí: el marge previst es calcula sol | ENC-149 |
| 9 | El participant paga el material del club? | Sí, perquè el club hi pugui guanyar, i tot configurable. Es construeix apagat fins que la junta n'aprovi els preus | ENC-151 |
| 10 | I si el preu del material puja després d'inscriure's? | Se l'avisa i ho ha d'acceptar; si baixa, no cal | ENC-151 |
| 11 | Qui concilia? | També l'administrador: per defecte, ho pot fer tot | ENC-130 |
| 12 | Les pestanyes poden portar el nom del soci? | Sí: el posa el servidor i no es desa al navegador | ENC-155 |
| 13 | Què hi ha a la pàgina d'inici? | Logotip, cercador, dreceres i, a sota, «Per fer ara» | ENC-154 |
| 14 | Quant del disseny dels recursos de Moxen? | Estructura i gest | ENC-157 |
| 15 | Quins, primer? | Els que triem: Solapas, Tramite i Teletipo. I cada recurs, on diu la seva llista, també els dotze nous | ENC-157 i ENC-165 a 178 |
| 16 | Quin camí per a l'editor de pàgines? | El que faci una edició com la de WordPress: fàcil, intuïtiva, professional i sense errors. És el motor propi amb una experiència nova, i ProseMirror per al text | ENC-158 a 162 i 176 a 178 |
| 17 | Columnes i mides a l'editor? | D'una llista tancada | ENC-162 |
| 18 | L'administrador també té els tres permisos protegits, amb dades bancàries? | No: el fitxer de remeses és del tresorer, i els documents de despeses i ajuts, del tresorer i la junta | ENC-130 |

**També diu el propietari:**
- Les fotos de la targeta d'una llicència, i com a molt la del DNI, no són dades de salut.
- A les sortides de medi ambient s'hi han de poder adjuntar tants tipus de fitxer com es pugui, no només PDF.
- **Els imports s'han de veure i escriure com a euros**, amb el símbol i els decimals posats sols (ENC-163).
- **Ha de poder afegir més dades** als resultats ambientals, de tot tipus i configurables des de l'app (ENC-164).
- **La còpia del DNI caldrà en bastants casos**, sobretot a les llicències (ENC-134). Quins, els marca el club al catàleg (P-1272).
- Al material de busseig, la llanterna i el ganivet són opcionals; tot, configurable (ENC-148). Els tipus d'activitat inicials són bons, perquè se'n poden afegir.

## Què canvia del que hi havia

Cada regla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md), a la PR del codi, amb el text que dona l'encàrrec.

| Abans | Ara | Encàrrec |
|---|---|---|
| 021: qui no és soci no té compte per defecte, i és opcional | Té compte: rep la invitació en crear-lo. En queden fora els menors de 14 anys i qui no té correu | ENC-140; CLAUDE.md, ENC-141 |
| P-644, P-487 i P-847: xifres arrodonides o ocultes (RN-M08-02) | Exactes | ENC-128 |
| P-112: només el tresorer concilia | També l'administrador, amb la resta de permisos editables (RN-RP-23) | ENC-130 |
| P-1108: llistat de només lectura de qui no és soci (RN-M01-109) | Fitxa editable; la secretaria també hi entra | ENC-138 |
| P-1072 i P-1231: cost de material previst escrit a mà (RN-M02-43 i RN-M09-06) | Retirat | ENC-149 |
| RN-M03-17: plantilles de material típic | Llistes amb nom, obligatori i opcional | ENC-148 |
| RN-M03-11: el material del club no es cobra | Es pot cobrar quan la junta n'aprovi els preus. Apagat | ENC-151 |
| P-1133: a les sortides, només PDF (RN-M02-68) | Imatges, Word, PowerPoint, Excel, LibreOffice, text i CSV, sense macros | ENC-146 |
| P-96: la pestanya només diu el número | També el nom, sense desar-lo | ENC-155 |
| P-633: només JPEG i PNG a l'editor | També WebP i HEIC, convertides | ENC-161 |
| P-682: no es poden afegir columnes | D'1 a 3 | ENC-162 |
| D20 del sistema de disseny: res no es mou | S'admet un gest curt, una vegada | ENC-157 |
| Cap pantalla de l'administració es pot posar dins d'un marc (`X_FRAME_OPTIONS`) | Només dins de la mateixa administració, i mai les d'entrar ni les de permisos | ENC-175 |

## Límits

1. Cap interruptor no s'encén a producció, ni es toquen diners o dades reals.
2. La còpia del DNI va sempre lligada a un tràmit que la demana, i s'esborra quan s'acaba. Cap tipus de llicència no neix marcat ([P-1272](pendents.md)): l'AEPD considera excessiu demanar-ne una si n'hi ha prou de comprovar-lo. A l'alta de soci es continua comprovant a la vista.
3. Els documents d'una llicència es guarden fins a 12 mesos després que caduqui. És un ajust.
4. Els preus del material del club els aprova la junta ([P-1269](pendents.md)).
5. Un recompte exacte d'una sola persona la pot identificar: el permís del dashboard només es dona a qui li calgui.
6. La frase de `CLAUDE.md` sobre la 021 es canvia en una PR a part, que espera el sí escrit del propietari (ENC-141).
7. Dels recursos de Moxen se'n fa sempre una adaptació, mai una còpia idèntica. Els 38 zips que ja són al repositori s'hi queden ([P-1273](pendents.md)).
8. La disponibilitat d'un instructor no demana mai el motiu, perquè podria ser una dada de salut (ENC-171).
9. Els avisos legals no els ha revisat cap jurista; el club no té gestoria ([115](115-respostes-del-propietari-del-14-12-2026.md)).

## Conseqüències

- [`encarrecs.md`](../funcionalitats/encarrecs.md) porta els 60 encàrrecs, i el [README de les especificacions](../plans/millores-2026-12/README.md), l'ordre.
- Preguntes noves: la P-1269 i la P-1272, obertes, i la P-1270, la P-1271 i la P-1273, ja contestades. Són al [tauler](tauler-preguntes.yml) les obertes. Cap no atura la feina.
- Una correcció a la recerca: deia que l'historial de baixes no ensenyava les tancades, i sí que ho fa (ENC-145).

## Font

Missatges escrits del propietari del 26/12/2026.

Sobre els punts 4, 5, 1 i 11, i els fitxers de medi ambient:

> aixo no estic d'acord, tota gent que interatua amb el C.R.I.S. ha d'haver iniciat sessió. si que es veritat que aquesta funcionalitat pot ser bona per si es algú que no sap ben be com va i nomes hauria de pagar, pero ja et dic jo que lo preferible es que la gent tingui compte i info documentada del usuari, pero bueno la funionalitat pot estar activa per si s'escau

> les llicencies no son dades de salut en cap cas, son fotos de la tarjeta de la llicencia i potser fins i tot (com a molt) del dni

> exacte si, no nomes pdf, també mes tipus d'arxius diferents com poden ser imatges, words, ppt, etc... obviament com mes millor.

> aixo per començar dona igual ja que aixo despres es configurable, a tot aixó, el administrador per defecte, te permisos per a poder fer tot.

> bueno es que jo crec que els que no tenen permis per a veure el dashboard directament no el poden veure i punt (com tot lo altre).

Després de llegir la segona versió:

> AFIRMO TOT LO QUE HI HA EN ELS DOCMENTS. GENERA LOTS I ESPESIFICACIONS PER A DUU A TEMRE LES MILLORES.

A les preguntes que quedaven (26/12/2026, 21.37; passades a minúscules, i s'hi ometen la llista de recursos, que és al [lot I](../plans/millores-2026-12/lot-i.md), i les de principis de disseny, que ja són al sistema de disseny):

> [Material opcional] bueno aixo ha de ser configurable, pero si, per exemple la llanterna o ganivet. en el cas de busseig

> [Tipus d'activitat] com que es poden afegir sempre, si falten ja s'afegiràn.

> [Recursos de Moxen] els que tu consideris

> [Mesures ambientals] no se, tot i així hauria de poder afegir-se mes atributs o informació, posible, que sigui configurable de tot tipus

> [Còpia del DNI] si, pt caldre en bastants casos, sobre tot en llicencies.

> per cert, lo de la divisa, es a dir, quan poses preus i tal, queda fatal ja que son numeros o texts i noes posa automaticament el euro o els decimals. s'ha de millorar la sensacio de moneda. (en aquest cas euro)

Al document de decisions que va omplir el mateix dia (22.39). Les altres respostes són la lletra recomanada:

> [1, xifres del dashboard] tothom qui tingui el permis, configurable i editable per administrador

> [3, butlletí] B = pantalla a part, com ara

> [9, material del club] Si, per tal de que el cris tingui beneficis si, pot ser que tinguin guanys (tot i així es configurable)

> [16, editor] Tot lo que impliqui una edició bona idèntica a wordpress i empreses/plataformes similars, que sigui, fàcil, intuïtiu, editable i professional, sense errors.

Sobre els zips de Moxen al repositori (22.52):

> està parlat i no hi ha risc deincomplir la llicencia ja que està adaptat a lo que es fa a la plataforma sense cap problema, en cap cas mai esuna copia identica, sempre es una adaptacio del recurs.

Els usos que demana per a cada recurs nou són al [lot I](../plans/millores-2026-12/lot-i.md).
