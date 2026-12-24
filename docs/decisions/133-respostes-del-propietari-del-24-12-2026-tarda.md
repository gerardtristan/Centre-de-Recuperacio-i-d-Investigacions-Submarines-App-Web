# 133. Respostes del propietari del 24/12/2026, tarda: les nou preguntes noves i les mancances que s'arreglen

- **Data:** 24/12/2026
- **Estat:** Acceptada (missatge escrit del propietari del 24/12/2026, tarda). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa:** la [132](132-respostes-del-propietari-del-24-12-2026.md). Cada regla del pla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md), a la PR del codi (D1).

## Context

En construir les respostes de la 132 van sortir vuit preguntes noves, i en quedava una de la junta. Les revisions dels lots van apuntar també onze mancances.

## Decisió

«Confirma» diu qui més l'ha de respondre: fins que ho faci, és una **resposta provisional del propietari**. Si diu «—», és definitiva.

| Pregunta | Resposta | Què vol dir | Codi | Confirma |
|---|---|---|---|---|
| P-1259 | **A** | La junta busca si el club té la declaració d'utilitat pública. **Continua oberta** fins que trobi el document | No es construeix res | junta |
| P-1260 | **A** | Si es duplica una sortida amb un projecte acabat, la còpia surt sense projecte, amb un avís | Ja construït (ENC-108) | responsable de cursos i sortides |
| P-1261 | **A** | Una peça que mentrestant és d'una altra activitat no es pot lliurar abans d'hora: primer s'ha de recollir | Ja construït (ENC-105) | responsable de material |
| P-1262 | **A** | Si es cancel·la un lloguer pagat amb el material ja lliurat, no surt cap proposta de devolució: el tresorer pot tornar els diners des del pagament, si cal | Ja construït (ENC-106); l'interruptor del lloguer continua apagat | tresorer i junta |
| P-1263 | **A** | El motiu escrit en excloure una línia de l'extracte es buida amb el concepte, amb el mateix termini i el mateix interruptor | ENC-113, apagat | — |
| P-1264 | **A** | El comprovant d'un pagament a mà i el document d'un «Altre ingrés» es destrueixen amb el mateix termini que els altres documents. Queden l'import, la data i el número | ENC-113, apagat | — |
| P-1265 | **A** | El motiu de consultar unes dades bloquejades es queda, com a prova de qui ho va consultar i per què | Ja construït (ENC-101) | — |
| P-1266 | **A** | El tresorer pot registrar un pagament a mà encara que el soci hagi anunciat una transferència, només si l'extracte no en porta cap línia; la transferència anunciada queda abandonada | ENC-118 | tresorer |
| P-1267 | **A** | Quan una revisió diu que no s'ha cobrat, qui paga rep un correu nou, «Ja pots tornar a pagar», amb el text editable des de l'app | ENC-118 | secretaria |

**Mancances que s'arreglen**, en l'ordre del propietari: MAN-66, MAN-65, MAN-67, MAN-68, MAN-64, MAN-69, MAN-71, MAN-72 i MAN-74.

**Un import cobrat diferent del que tocava (MAN-64).** Abans de tancar la revisió com a «Fallit», la pantalla diu al tresorer que apunti o torni aquells diners. Qui paga llegeix: «Hem rebut un import diferent del que tocava. El tresorer ho està revisant. No tornis a pagar: t'avisarem.»

**No es fan ara:** la MAN-70, que cal abans d'encendre el lloguer, i la MAN-73, que cal abans de producció. Totes dues són a la [checklist](../checklist-produccio.md) (H10 i C14).

## Com s'ha entès

1. **Quan surt el missatge de la MAN-64:** mentre el pagament es revisa. En tancar-lo, qui paga rep l'avís promès: «Ja pots tornar a pagar», si el càrrec encara s'ha de pagar.
2. **Un sol correu (P-1267):** una inscripció i una targeta guardada ja tenien el seu, i el conserven. El correu nou és per a la resta: quotes, llicències i reforços.
3. **El material per sessions (MAN-67)** no es construeix: abans s'ha de saber si el club ho fa. És la P-1268, per al responsable de material. El botó per treure una assignació sí que es fa.
4. **Un import diferent que arriba tard (MAN-64):** si la targeta havia sortit denegada i després el proveïdor diu que ha cobrat un altre import, el pagament també passa «a revisar». Abans, qui paga podia tornar a pagar. Ho va trobar la revisió independent del lot, i és un error greu de diners (RN-M05b-03).
5. **«L'extracte no en porta cap línia» (P-1266):** tampoc no es dona per abandonada si hi ha una línia dubtosa sense decidir (la referència amb un altre import, o el mateix import sense cap proposta). Una que el tresorer ja ha exclòs o conciliat amb una altra cosa ja és decidida i no compta.

## Límits

1. Cap interruptor no s'encén a producció: ni els de les destruccions de dades (P-1263 i P-1264), ni el del lloguer (P-1262).
2. Si cal canviar una regla del pla, la PR només pot portar aquestes respostes.
3. És un sol lot. Les mancances noves s'apunten a [`mancances.md`](../funcionalitats/mancances.md); només s'arregla un error greu de diners, permisos o dades.

## Qui ha de confirmar les provisionals

| Qui | Preguntes |
|---|---|
| Responsable de cursos i sortides | P-1260 |
| Responsable de material | P-1261 |
| Tresorer | P-1262, P-1266 |
| Junta | P-1262 |
| Secretaria | P-1267 |

## Conseqüències

- [`pendents.md`](pendents.md): les respostes passen a «Resolts», menys la P-1259. El [tauler](tauler-preguntes.yml) només conserva les obertes, amb la P-1268.
- Els encàrrecs [ENC-113 a ENC-118](../funcionalitats/encarrecs.md#enc-113) porten el codi.

## Font

Missatge escrit del propietari del 24/12/2026, tarda:

> Sóc el propietari. Respostes al teu resum D4 del 24/12 (tarda). Fes un sol lot petit i atura't.
>
> 1) Preguntes del tauler: P-1259 A, P-1260 A, P-1261 A, P-1262 A, P-1263 A, P-1264 A, P-1265 A, P-1266 A i P-1267 A.
> - Registra-les en una decisió nova. Les que també són del tresorer, la secretaria o els responsables són provisionals fins que ells ho confirmin.
> - P-1259: no es construeix res; la pregunta continua oberta per a la junta.
> - P-1262: no es construeix res nou; l'interruptor del lloguer continua apagat.
> - P-1263 i P-1264: construeix-les amb l'interruptor de destruccions apagat.
> - P-1266: la transferència anunciada es dona per abandonada només si l'extracte no en porta cap línia.
> - P-1267: el text del correu és editable des de l'app.
>
> 2) Mancances que s'arreglen ara, en aquest ordre: MAN-66, MAN-65, MAN-67, MAN-68, MAN-64, MAN-69, MAN-71, MAN-72 i MAN-74.
> - MAN-64: abans de tancar com a «Fallit» un pagament cobrat amb un import diferent, la pantalla diu al tresorer que apunti o torni aquells diners. Missatge per a qui paga: «Hem rebut un import diferent del que tocava. El tresorer ho està revisant. No tornis a pagar: t'avisarem.»
> - Comprova la MAN-65, la MAN-66 i la MAN-67 al navegador, no només al codi.
>
> 3) No facis ara la MAN-70 (cal abans d'encendre el lloguer) ni la MAN-73 (cal abans de producció). Comprova que totes dues surtin a la checklist de producció.
>
> 4) Si cal canviar una regla del pla per aplicar-ho, autoritzo fusionar aquella PR si només conté aquestes respostes i té el CI verd. No encenguis cap interruptor a producció.
>
> 5) No obris cap altre lot. Les mancances noves, a mancances.md; només arregla un error greu de diners, permisos o dades. Al final, passa el subagent del catàleg.
>
> Treballa en bucle només mentre hi hagi feina real sense persones de fora; quan no n'hi hagi, fes una passada de revisió, arregla errors amb un màxim de 3 intents i atura't amb el resum D4.
