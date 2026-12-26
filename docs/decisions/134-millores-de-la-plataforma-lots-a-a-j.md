# 134. Millores de la plataforma: s'accepten els deu lots de la revisió del propietari

- **Data:** 26/12/2026
- **Estat:** Acceptada (missatges escrits del propietari del 26/12/2026). Cap interruptor no s'encén a producció per aquesta decisió.
- **Substitueix:** la [021](021-persones-no-socies-com-a-convidades.md) i, en el que diu la taula «Què canvia», les respostes P-96, P-112, P-487, P-633, P-644, P-682, P-847, P-1072, P-1108, P-1133 i P-1231.
- **Completa:** la [044](044-domiciliacio-sepa-iban-i-mandat-xifrats.md), la [051](051-abast-de-la-044-i-documents-de-justificacio.md), la [052](052-llicencia-font-unica-al-06.md) i la [106](106-editor-visual-de-la-web-publica.md), que no canvien.
- **Especificacions:** [`docs/plans/millores-2026-12/`](../plans/millores-2026-12/README.md) (ENC-119 a ENC-162).

## Context

El propietari va revisar la plataforma pantalla per pantalla i va demanar 40 millores. Primer se'n va fer una recerca, sense programar res, que les agrupava en deu lots amb 18 preguntes i una recomanació per a cadascuna. El 26/12/2026 en va contestar cinc i, després de llegir la segona versió, ho va acceptar tot.

## Decisió

S'accepten els deu lots, i cada pregunta es tanca amb la resposta següent.

| N. | Pregunta | Resposta | Encàrrec |
|---|---|---|---|
| 1 | Qui veu les xifres exactes del dashboard? | Qui té el permís de veure'l, totes. Qui no el té, no el veu | ENC-128 |
| 2 | Qui veu el telèfon i l'adreça d'un usuari? | Secretaria i administrador; el responsable de cursos, només els de qui s'ha inscrit a les seves activitats | ENC-138 |
| 3 | On va el butlletí? | Una pestanya dins d'«Usuaris», sense convertir els correus en persones | ENC-139 |
| 4 | Què se'n fa, dels enllaços de convidat? | **La norma és que tothom qui interactua amb el C.R.I.S. té compte i les dades documentades.** L'enllaç per pagar es queda com a excepció | ENC-140 i ENC-141 |
| 5 | Qui puja i qui veu els documents d'una llicència? | Els pugen l'administració i el soci; els veuen secretaria, administrador i el soci | ENC-134 |
| 6 | Els passos d'una homologació? | Tres, amb noms clars i una línia de passos | ENC-135 |
| 7 | Els tipus d'activitat? | Una llista ampliable amb característiques; conferències simples ja ara | ENC-142 |
| 8 | Es retira el cost de material previst? | Sí: el marge previst es calcula sol | ENC-149 |
| 9 | El participant paga el material del club? | Es construeix apagat i la junta en decideix els preus | ENC-151 |
| 10 | I si el preu del material puja després d'inscriure's? | Se l'avisa i ho ha d'acceptar; si baixa, no cal | ENC-151 |
| 11 | Qui concilia? | També l'administrador: per defecte, ho pot fer tot | ENC-130 |
| 12 | Les pestanyes poden portar el nom del soci? | Sí: el posa el servidor i no es desa al navegador | ENC-155 |
| 13 | Què hi ha a la pàgina d'inici? | Logotip, cercador, dreceres i, a sota, «Per fer ara» | ENC-154 |
| 14 | Quant del disseny dels recursos de Moxen? | Estructura i gest | ENC-157 |
| 15 | Quins, primer? | Sense resposta: Solapas, Tramite i Teletipo ([P-1271](pendents.md)) | ENC-157 |
| 16 | Quin camí per a l'editor de pàgines? | El motor propi amb una experiència nova, i ProseMirror per al text | ENC-158 a 162 |
| 17 | Columnes i mides a l'editor? | D'una llista tancada | ENC-162 |
| 18 | L'administrador també té els tres permisos protegits, amb dades bancàries? | No: el fitxer de remeses és del tresorer, i els documents de despeses i ajuts, del tresorer i la junta | ENC-130 |

**També diu el propietari:**
- Les fotos de la targeta d'una llicència, i com a molt la del DNI, no són dades de salut.
- A les sortides de medi ambient s'hi han de poder adjuntar tants tipus de fitxer com es pugui, no només PDF.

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

## Límits

1. Cap interruptor no s'encén a producció, ni es toquen diners o dades reals.
2. La foto del DNI es construeix **desactivada**. S'activa només si la federació n'exigeix la còpia ([P-1272](pendents.md)): l'AEPD considera excessiu demanar-ne una si n'hi ha prou de comprovar-lo.
3. Els documents d'una llicència es guarden fins a 12 mesos després que caduqui. És un ajust.
4. Els preus del material del club els aprova la junta ([P-1269](pendents.md)).
5. Un recompte exacte d'una sola persona la pot identificar: el permís del dashboard només es dona a qui li calgui.
6. La frase de `CLAUDE.md` sobre la 021 es canvia en una PR a part, que espera el sí escrit del propietari (ENC-141).
7. Els avisos legals no els ha revisat cap jurista; el club no té gestoria ([115](115-respostes-del-propietari-del-14-12-2026.md)).

## Conseqüències

- [`encarrecs.md`](../funcionalitats/encarrecs.md) porta els 44 encàrrecs, i el [README de les especificacions](../plans/millores-2026-12/README.md), l'ordre.
- Preguntes noves: P-1269 a P-1272, al [tauler](tauler-preguntes.yml). Cap no atura la feina.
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
