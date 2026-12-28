# 137. Respostes del propietari del 28/12/2026: les preguntes de l'onada 3, les mancances del 24/12 i l'onada 4

- **Data:** 28/12/2026
- **Estat:** Acceptada (missatge escrit del propietari del 28/12/2026). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa:** la [133](133-respostes-del-propietari-del-24-12-2026-tarda.md), la [134](134-millores-de-la-plataforma-lots-a-a-j.md) i la [135](135-respostes-del-propietari-del-27-12-2026.md). Cada regla del pla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md), a la PR del codi (D1).

## Context

En construir les onades 2 i 3 de la 134 van sortir preguntes noves, i en quedaven dues del 24/12/2026. La revisió del lot d'aquell dia també havia apuntat mancances que esperaven un sí.

## Decisió

«Confirma» diu qui més l'ha de respondre: fins que ho faci, és una **resposta provisional del propietari**. Si diu «—», és definitiva.

| Pregunta | Resposta | Què vol dir | Codi | Confirma |
|---|---|---|---|---|
| P-1268 | **A** | El material s'assigna a tota l'activitat, no a una sessió | Ja construït | responsable de material |
| P-1276 | **B** | A la fitxa surten també les inscripcions cancel·lades i caducades, amb l'estat i sense el motiu | ENC-179 (a) | — |
| P-1277 | **A** | El termini d'inscripció és una data; a sota surt quants dies són abans de l'inici | Ja construït (ENC-170) | — |
| P-1278 | **A** | Una sessió fora de les dates de l'activitat surt amb un avís i es pot desar | Ja construït (ENC-170) | responsable de cursos |
| P-1279 | **A** | Si un no soci rep el butlletí, només ho veu qui té WP7 | Ja construït (ENC-138) | secretaria |
| P-1284 | **A** | Fins a 10 documents per llicència i, a part, 2 fotos del DNI | Ja construït (ENC-134) | secretaria |
| P-1285 | **B** | La caducitat de «Ja en tinc una» no pot passar de 10 anys, un valor que s'edita a «Ajustos» | ENC-179 (a) | secretaria |
| P-1287 | **C** | Els correus pendents de confirmar surten a la pantalla, amb el seu filtre i WP7; al fitxer CSV, mai | Ja construït (ENC-139) | — |
| P-1288 | **B** | Si la invitació ha caducat i la persona encara no té compte, una inscripció nova n'envia una altra. Vegeu el punt 1 | ENC-179 (a) | — |
| P-1294 | **B** | «Veure el rebut» a la fitxa del pagament, per a qui té B6, només de lectura | ENC-179 (b) | tresorer |
| P-1295 | **B** | Sense P4, el concepte d'un carnet físic no porta el número de soci | ENC-179 (b) | — |
| P-1303 | **A** | A «Llicències», les vigents que caduquen abans surten primer; les caducades, al final | Ja construït (ENC-121) | secretaria |

**Continuen obertes:**

- **P-1272 (A):** el club demana per escrit a la FECDAS en quins tràmits cal una còpia del DNI. Fins que contesti, cap tipus de llicència no es marca.
- **P-1269:** els preus del material del club, per a la junta.

**Gestos de Recoveco i Hojaldre** (ENC-157): acceptats.

**Regla RN-M05b-03:** el propietari confirma el canvi que ja es va fer a la #1128. Un cobrament amb un import que no és el del càrrec passa «a revisar», també si arriba tard.

**Mancances que s'arreglen:** MAN-75, MAN-76, MAN-77, MAN-80, MAN-82, MAN-85 i MAN-86. La MAN-88 queda resolta amb la P-1285. **MAN-83 i MAN-84:** el motiu de desfer una exclusió i la resolució d'un ajut denegat, o concedit sense cap ingrés, també es destrueixen, amb el mateix termini i el mateix interruptor que la resta, que continua apagat. La MAN-78, la MAN-79 i la MAN-81 es queden apuntades.

**Onada 4 de la 134:** endavant amb els encàrrecs 142, 143, 144, 146, 147, 164, 165 i 172.

## Com s'ha entès

1. **La invitació nova (P-1288)** segueix les mateixes regles que la primera: no l'envia a menors de 14 anys, ni a un correu compartit amb una altra persona, ni a qui ja té compte. Una petició de llicència fa el mateix camí que una inscripció. Si l'anterior encara val, no se n'envia cap altra.
2. **L'ENC-142 (a) va sola a l'app d'activitats.** Abans de fusionar-la es comprova, amb les dades de demostració d'un any, que els marges, les inscripcions, els informes i la web donen el mateix abans i després de la migració, i que la migració es pot desfer.

## Límits

1. El propietari autoritza a fusionar les PR amb les regles del pla que ja descriu la 134 (M02-6, RN-M02-68, RN-M02-70 i RN-M02-71) i les que demanin aquestes respostes, si només contenen això i tenen el CI verd.
2. Cap interruptor no s'encén a producció, ni el de les destruccions.
3. L'onada 5 no comença fins que el propietari ho digui.

## Qui ha de confirmar les provisionals

| Qui | Preguntes |
|---|---|
| Secretaria | P-1279, P-1284, P-1285 i P-1303 |
| Tresorer | P-1294 |
| Responsable de cursos | P-1278 |
| Responsable de material | P-1268 |

## Conseqüències

- [`pendents.md`](pendents.md): les dotze respostes passen a «Resolts». El [tauler](tauler-preguntes.yml) només conserva les obertes.
- L'encàrrec [ENC-179](../funcionalitats/encarrecs.md#enc-179) porta el codi, en tres PR, abans de l'onada 4.

## Font

Missatge escrit del propietari del 28/12/2026:

> Sóc el propietari. Respostes al teu resum del 28/12 i inici de l'onada 4.
>
> 1) Preguntes del tauler. Registra-les en una decisió nova i tanca-les. Les que també són de la secretaria, el tresorer o els responsables són provisionals fins que ells ho confirmin:
> - A: P-1277, P-1278, P-1279, P-1284, P-1303 i P-1268.
> - B: P-1276, P-1285 (10 anys, com a valor editable a «Ajustos»), P-1294 i P-1295.
> - C: P-1287.
> - P-1288 B, no la recomanada: si la invitació anterior ja ha caducat i la persona encara no té compte, una inscripció nova n'envia una altra. Mai dues de vigents alhora, i amb les mateixes exclusions que ara (menors de 14 anys i correu compartit).
> - P-1272 A: ho demanem per escrit a la FECDAS. Fins que contesti, cap tipus de llicència marcat i la pregunta oberta.
> - P-1269 continua oberta per a la junta.
>
> 2) Gestos Recoveco i Hojaldre: els dono per validats
>
> 3) Abans de l'onada 4, un lot petit amb el que va quedar pendent del 24/12:
> - Confirmo el canvi de la RN-M05b-03 que vas fer a la #1128.
> - MAN-83 i MAN-84: sí, també es destrueixen, amb el mateix termini i el mateix interruptor, que continua apagat.
> - Arregla MAN-75, MAN-76, MAN-77, MAN-82, MAN-80, MAN-85 i MAN-86. La MAN-88 queda resolta amb la P-1285.
> - MAN-78, MAN-79 i MAN-81 es queden apuntades.
>
> 4) Endavant amb l'onada 4 de la decisió 134: ENC-142, 143, 144, 146, 147, 164, 165 i 172, per ordre de dependències i amb un màxim de tres carrils amb subagents.
> - Comença per l'ENC-142 (a), sola a l'app d'activitats. Abans de fusionar-la, comprova amb les dades de demostració d'un any que els marges, les inscripcions, els informes i la web donen el mateix abans i després de la migració, i que la migració es pot desfer.
> - Autoritzo fusionar les PR amb les regles del pla que ja descriu la decisió 134 (M02-6, RN-M02-68, RN-M02-70 i RN-M02-71) i les que demanin aquestes respostes, si només contenen això i tenen el CI verd.
> - Comprova cada pantalla nova al navegador, a 1280 i 390 px, contra el seu dibuix.
> - No encenguis cap interruptor a producció.
