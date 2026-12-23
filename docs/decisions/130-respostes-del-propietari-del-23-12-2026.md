# 130. Respostes del propietari del 23/12/2026: vint preguntes del tauler

- **Data:** 23/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 23/12/2026). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa o canvia:** la [051](051-abast-de-la-044-i-documents-de-justificacio.md), la [128](128-respostes-del-propietari-del-22-12-2026.md), la matriu de la [059](059-rols-i-permisos-editables.md) i les regles del pla que diu la taula. Cada regla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md), a la PR del codi (D1).

## Context

El catàleg de funcionalitats i les millores del desembre van deixar vint preguntes obertes al tauler, construïdes amb l'opció per defecte o sense construir (D2). El propietari les respon totes de cop.

## Decisió

| Pregunta | Resposta | Què vol dir | Codi |
|---|---|---|---|
| P-333 | **A** | Un pagament registrat a mà per error s'anul·la amb motiu: el càrrec torna a pendent, l'ingrés té el seu contramoviment i el rebut queda anul·lat, tot o res | Ja construït (ENC-017), apagat |
| P-383 | **B** | S'editen també els correus de pagaments, ajuts, despeses, marges i facturació, amb les variables obligatòries protegides. Els de compte i seguretat es queden al codi | ENC-018 (c i e) |
| P-1053 | **B** | Un menor de 14 a 17 anys, o un soci de menys de 14, s'inscriu com ara. A «Participants» surt «Falta l'autorització» fins que el taulell o el responsable registra que la té, sense cap document. Sense ella no es pot marcar com a assistent | ENC-054 |
| P-1070 | **A** | La versió nova d'un text legal s'avisa a la safata de qui té donat aquell consentiment i té compte personal, sense cap correu | Ja construït (ENC-026) |
| P-1071 | **B** | L'avís d'un canvi de valor de diners arriba als comptes d'administració amb rol de tresorer o de junta. Cada persona de la junta en té un, encara que només miri | Ja construït (ENC-026); punt H6 de la [checklist](../checklist-produccio.md) |
| P-1072 | **C** | El cost de material previst no canvia sol: la fitxa de l'activitat avisa que el material ha canviat i porta un botó per tornar-lo a calcular | ENC-056 |
| P-1073 | **A** | Qui escriu el butlletí marca a quines preferències arriba. Qui no n'ha triat cap el rep sempre | ENC-058 |
| P-1074 | **A** | Passat el termini legal, es destrueix el PDF de la factura d'una persona esborrada i es conserva la factura, sense cap dada personal | Ja construït (ENC-041), apagat |
| P-1075 | **A** | Sis anys després de l'última despesa o factura, el nom i el NIF d'un proveïdor o client que sigui una persona passen a ser una referència | ENC-052, apagat |
| P-1076 | **A** | «No vull rebre informació d'activitats» també atura el butlletí, com una baixa | ENC-058 |
| P-1077 | **A** | Sis anys després que un mandat deixi de valer, es destrueixen l'IBAN i el nom del titular. La referència i les dates es queden | ENC-053, apagat |
| P-1080 | **B** | La llista de participants i el CSV demanen AC8: la junta deixa de veure els noms i continua veient l'ocupació i l'horari | ENC-055 |
| P-1081 | **B** | AC17 surt de la matriu. Les propostes de devolució continuen creant-se soles en cancel·lar | ENC-055 |
| P-1082 | **B** | El codi no canvia i es corregeix la RN-M03-21: el material ho sap pel desat de la inscripció o de l'activitat, dins de la mateixa operació | ENC-055 |
| P-1083 | **A** | La junta només obre els documents de les despeses lligades a un ajut | Ja construït (ENC-032) |
| P-1084 | **A** | Una justificació sense cap despesa es pot enviar, però confirmant-ho a posta | Ja construït (ENC-037) |
| P-1085 | **A** | Un tipus de material desactivat no es demana a les inscripcions noves | Ja construït (ENC-039) |
| P-1086 | **A** | El tresorer pot tancar una factura fallida com a «no s'emetrà», amb motiu. Es conserva, no es torna a demanar i l'esborrat pot continuar | ENC-051 |
| P-1130 | **B** | A la demo i a proves, la web surt amb les fotos del club que ja són al repositori ([107](107-fotos-reals-del-club-per-a-plantilles-mostres-i-captures.md)). A producció, l'interruptor continua apagat | ENC-057 |
| P-1131 | **C** | Els codis interns surten ja de la web. La secretaria valida les dades abans de producció | ENC-057 |

## Límits

1. **La P-1074, la P-1075 i la P-1077 destrueixen dades.** Van darrere d'un interruptor apagat, amb proves. Cap no s'encén a producció sense el sí escrit del propietari.
2. El propietari autoritza els canvis de regla del pla i de la matriu que calguin per a aquestes respostes, i cap altre.
3. **El club no té gestoria** ([115](115-respostes-del-propietari-del-14-12-2026.md)): la P-1086 no n'espera cap resposta.
4. El termini de la P-1077 s'ha de confirmar amb el banc abans d'encendre la destrucció [A verificar].

## Conseqüències

- [`pendents.md`](pendents.md): les vint preguntes passen a «Resolts», i el [tauler](tauler-preguntes.yml) en perd les opcions.
- Queda oberta la **P-1087**, que era dins de la P-333: què passa amb la inscripció o la llicència quan se n'anul·la el pagament. Bloqueja encendre aquella correcció a producció.
- Al mateix missatge, el propietari també demana «Marca-ho tot com a llegit» als avisos (ENC-059) i arreglar les proves que fallen a vegades, sense saltar-ne ni desactivar-ne cap (ENC-060). La verificació local és la [129](129-verificacio-completa-nomes-al-ci.md).

## Font

Missatge escrit del propietari del 23/12/2026:

> «P-1086: A. El club no té gestoria: no esperis cap resposta seva. · P-1131: C. Treu ja els codis interns de la web; la secretaria valida les dades abans de producció. · P-1053: B · P-1080: B · P-1081: B · P-1082: B · P-1071: B · P-1070: A · P-1072: C · P-1073: A · P-1074: A · P-1075: A · P-1076: A · P-1077: A · P-1083: A · P-1084: A · P-1085: A · P-1130: B. A la demo i a proves, la web surt amb les fotos del club que ja són al repositori (decisió 107). A producció, l'interruptor continua apagat. · P-333: A · P-383: B. Fes les parts c i e de l'ENC-018, amb les variables obligatòries protegides. Els correus de compte i seguretat es queden al codi.»
>
> «LÍMITS. P-1074, P-1075 i P-1077 destrueixen dades: construeix-ho darrere d'un interruptor apagat, amb proves, i no s'encén a producció sense el meu sí. Autoritzo els canvis de regla del pla i de la matriu que calguin per a aquestes respostes, i cap altre.»
