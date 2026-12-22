# 128. Respostes del propietari del 22/12/2026: privacitat dels ajuts i de les factures, fotos amb menors, data de naixement i convidats menors de 14 anys

- **Data:** 22/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 22/12/2026). Cap interruptor no s'encén per aquesta decisió: la facturació (VC-34) i les fotos de la web (`website.public_images_enabled`) continuen apagades.
- **Completa:** la [028](028-esborrat-rgpd-i-registre-d-activitat.md) i la [058](058-respostes-fecdas-gestoria-i-cursos.md), punt 7 (esborrat RGPD i bloqueig), la [115](115-respostes-del-propietari-del-14-12-2026.md) (edat dels no socis, P-458) i el [protocol de protecció de menors](../protocols/proteccio-de-menors.md), §5, §6 i §8. Canvia la RN-M02-35 i precisa la RN-M02-23, la RN-M02-53 i la RN-M07-05 (D1): cada regla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md), a les PR del codi.

## Context

En portar els ajuts i la facturació a l'exportació i a l'esborrat RGPD (ENC-021) i en comprovar el protocol de protecció de menors amb proves (ENC-019) van sortir sis preguntes que ni el pla ni el protocol no responien. Es van deixar construïdes amb l'opció més conservadora, o sense construir, i es van fer al tauler (D2). El mateix dia, el propietari també va respondre per escrit la P-1043 (a la #926).

## Decisió

| Pregunta | Resposta | Què vol dir | Codi |
|---|---|---|---|
| P-1043 | **A** | `pip-audit` ignora només la CVE-2026-137940 de Pillow 13.0.0. Es revisa el 05/01/2027 o quan surti la 13.0.1 | Fet a la #926 |
| P-1044 | **A** | L'esborrat no s'aprova fins que la sol·licitud d'ajut oberta té una altra persona responsable. L'interruptor `GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED` es queda apagat | Ja construït (ENC-021) |
| P-1045 | **B** | El PDF d'una factura d'una persona esborrada l'obre només qui té M13, amb motiu, i cada obertura queda al registre d'activitat, com les dades bloquejades | ENC-023 |
| P-1046 | **A** | L'esborrat no s'aprova fins que la factura demanada o fallida és emesa | Ja construït (ENC-021) |
| P-1050 | **B** | En pujar una foto amb persones es marca si hi surten menors d'edat. Una foto amb menors només es publica si diu quines persones hi surten i totes tenen el consentiment d'imatges registrat; si se'n retira un, la foto es retira | ENC-024 |
| P-1051 | **A** | Sense C1, el CSV per a la federació no porta la data de naixement | Ja construït (ENC-019) |
| P-1052 | **B** | Un menor de 14 anys no s'inscriu com a convidat al web: ho fa el taulell, amb el nom, el correu i el telèfon del representant i la seva autorització per a l'activitat. Els correus van al representant | ENC-025 |

**Precisions de la P-1052 (paraules del propietari i regles que ja hi ha):**

1. El web diu que cal posar-se en contacte amb el club, sense dir per què ni cap altra dada.
2. Del representant es guarda el mínim: nom, correu, telèfon i l'autorització (qui l'ha registrada i quan). Cap còpia de documents i cap dada de salut.
3. El destinatari dels correus surt de la regla que ja hi ha (`members.recipients`, RN-M01-78; ENC-019), no d'una de nova.
4. Només parla dels convidats menors de 14 anys. L'autorització per a cada activitat dels altres menors (protocol, §6) no la respon.

## Conseqüències

- [`pendents.md`](pendents.md): les sis preguntes passen a «Resolts» (la P-1043 ja hi era). El [tauler](tauler-preguntes.yml) en perd les opcions.
- La facturació i les fotos de la web es construeixen apagades, com ara. Encendre-les a producció continua esperant el sí escrit del propietari ([100](100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md)).

## Font

Missatge escrit del propietari del 22/12/2026, punt 5:

> «RESPOSTES (a pendents.md i al tauler): P-1044 A, P-1045 B, P-1046 A, P-1050 B, P-1051 A, P-1052 B. La P-1045 B i la P-1050 B es construeixen amb la facturació i les fotos de la web apagades, com ara. La P-1052 B: un menor de 14 anys no s'inscriu com a convidat al web; ho fa el taulell amb les dades i l'autorització del representant, i els correus van al representant.»
