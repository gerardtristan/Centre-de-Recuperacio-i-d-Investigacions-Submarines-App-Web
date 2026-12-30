# 141. Respostes del propietari del 30/12/2026, a la tarda: set preguntes, l'onada 7 i el final de l'editor

- **Data:** 30/12/2026
- **Estat:** Acceptada (missatge escrit del propietari del 30/12/2026, a la tarda). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa:** la [134](134-millores-de-la-plataforma-lots-a-a-j.md) i la [140](140-respostes-del-propietari-del-30-12-2026.md). Cada regla del pla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md) (D1).

## Context

En construir el lot previ i l'onada 6 de la 134 van sortir set preguntes noves. Cada una es va construir amb una opció per defecte i una recomanació al tauler.

## Decisió

El propietari accepta la recomanada de totes set. «Confirma» diu qui més l'ha de respondre: fins que ho faci, és una **resposta provisional del propietari**. Si diu «—», és definitiva.

| Pregunta | Resposta | Tema | Què vol dir | Codi | Confirma |
|---|---|---|---|---|---|
| P-1352 | **A** | En un curs, qui té el material només en alguna de les classes ja el té tot? | Sí: compta la classe on en té més. Una classe sense material no impedeix tancar el curs. | Ja construït (ENC-180 (c)) | junta i responsable de material |
| P-1372 | **B** | Surt el text d'un comentari retirat quan la persona que el va escriure demana les seves dades? | Sí, si qui atén la sol·licitud l'ha revisat, com la resta dels seus comentaris. | ENC-181; `GDPR_ADMIN_NOTES_EXPORT_ENABLED` continua apagat | junta i qui assessora en protecció de dades |
| P-1373 | **B** | Es pot posar o canviar el projecte d'un document de recerca que ja hi és? | Sí: qui en pot pujar també en pot canviar el projecte, i el canvi queda al registre. | ENC-181 | responsable de medi ambient |
| P-1376 | **B** | Un compte que veu els pagaments però no els socis, els troba a la cerca global? | Sí: els pagaments els troba qui els veu al llistat (B6), i el nom de qui paga, només amb P4. | ENC-181 | tresorer |
| P-1377 | **B** | Un compte que veu les llicències però no els socis, les troba pel nom a la cerca global? | Sí: pel número i pel nom, qui veu les llicències, com al llistat. | ENC-181 | secretaria |
| P-1381 | **A** | Quan un compte ja té dreceres pròpies a l'inici, hi continuen les «Accions habituals»? | Només mentre el compte no té cap drecera pròpia. | Ja construït (ENC-154) | — |
| P-1397 | **B** | Una activitat que surt a compte si s'omple i no s'omple: quan s'avisa del marge baix? | En desar un cost, com ara, i també quan es tanquen les inscripcions, amb la gent que s'hi ha apuntat; un sol avís. | ENC-181 | tresorer |

**El que queda de la 134, engegat:** l'onada 7 (encàrrecs 166, 167, 168, 171, 173 i, l'últim, 175) i, en un carril a part, el que falta de l'editor de la web (160, 161, 162, 176, 177 i 178). Amb això s'acaba la 134.

**Fotos HEIC (ENC-161).** Per convertir-les es pot afegir una dependència si la seva llicència és compatible amb el projecte, passa l'auditoria i no envia res fora. Si s'afegeix, val també per als comentaris de les activitats i per als documents de llicència, i **substitueix la P-1304 A**. Si no n'hi ha cap de bona, es queda la P-1304 A: es rebutja i es demana en JPG.

## Límits

1. **Abans de l'onada 7, un lot petit** amb les respostes que canvien el codi: l'encàrrec [ENC-181](../funcionalitats/encarrecs.md#enc-181).
2. **ENC-166:** els totals quadren al cèntim amb l'informe per departament, amb les dades de demostració d'un any.
3. **ENC-171:** cap camp per escriure per què un instructor no pot, i cada instructor només veu la seva disponibilitat.
4. **ENC-175:** abans de fusionar, una prova recorre les pantalles d'entrada, el doble factor, els permisos i la seguretat del compte, i confirma que no es poden obrir mai dins d'un marc.
5. **ENC-178:** que una foto sigui a la biblioteca no vol dir que es pugui publicar. El consentiment es torna a comprovar cada vegada.
6. **Editor:** una prova de navegador per a cada fila de la taula [«Com sabrem que és com WordPress»](../plans/millores-2026-12/lot-j.md).
7. **Regles del pla:** el propietari autoritza a fusionar les PR amb els canvis que ja descriuen els lots B, H, I i J de la 134 (també la retirada de la P-633 i de la P-682), el text de la P-1376 per a la lletra c de la RN-M01-110 i els canvis que demanin aquestes respostes, si només contenen això i tenen el CI verd.
8. **Continuen apagats** `GDPR_ADMIN_NOTES_EXPORT_ENABLED`, `equipment.rental_charges_enabled` i l'interruptor de les destruccions.
9. En acabar, una revisió final de tota la 134: què és fet, què és apagat i què falta. No s'obre cap lot nou.

## Conseqüències

- [`pendents.md`](pendents.md): les set respostes passen a «Resolts». El [tauler](tauler-preguntes.yml) només conserva les obertes.
- Abans d'encendre `GDPR_ADMIN_NOTES_EXPORT_ENABLED` falten les confirmacions de la P-1335 i la P-1372.

## Font

Missatge escrit del propietari del 30/12/2026, a la tarda:

> S'obre l'onada 7 i, en paral·lel, el que falta de l'editor de la web. Amb això s'acaba la decisió 134.
>
> 1) Preguntes del tauler, totes les recomanades: P-1352 A, P-1372 B, P-1373 B, P-1376 B, P-1377 B, P-1381 A i P-1397 B. Registra-les en una decisió nova i tanca-les. Les que també són de la junta, el tresorer, la secretaria o els responsables són provisionals fins que ells ho confirmin.
