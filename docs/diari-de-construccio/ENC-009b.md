# ENC-009b · Altres ingressos: patrocini i donatiu

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 14:50 | 3356f9e6 | 10 unitàries noves, 1 e2e nova i 2 adaptades (menú) | [A comprovar] |

**En tres línies:** el servei per registrar un ingrés que no és un cobrament existia, però només un ajut tenia pantalla (des de la seva sol·licitud). Ara hi ha «Despeses i ajuts → Altres ingressos», amb la llista de tots els ingressos i el formulari per registrar un patrocini, un donatiu o un altre ingrés. Cadascun crea el seu moviment a la tresoreria.

## Què s'ha fet
- Pantalla `/gestio/despeses/ingressos/` (MG4, «Registrar ajuts, patrocinis i donatius»): la llista (qui el paga, tipus, data de valor, departament, import i estat) i, amb «veure i editar», el formulari: tipus, qui el paga, import, compte on entra, data de valor, departament i, si en té, centre de cost.
- Desar crida `expenses.record_other_income`, que torna a comprovar el permís i crea el moviment «altres ingressos» a la tresoreria, sense el pagador al concepte.
- Un ingrés anul·lat surt «Anul·lat»; per anul·lar-ne un, l'enllaç «Anul·la…» porta a l'anul·lació del moviment de la tresoreria (T5, amb motiu).
- Detall: [encàrrec ENC-009](../funcionalitats/encarrecs.md#enc-009), punt (b), i [D-21](../funcionalitats/arees/d-despeses-marge-ajuts.md#d-21).

## Decisions i perquè
- **Un ajut no s'hi ofereix:** porta la resolució i va lligat a la seva sol·licitud (D-34). Si el formulari en rep un, es rebutja i no es desa res.
- **Qui el paga:** l'organisme o l'empresa. Un donatiu d'una persona s'escriu «Anònim», que és l'opció per defecte de la S-M09-03 fins que respongui la gestoria (model 182).
- **Corregir-ne un és anul·lar el moviment:** la tresoreria ja ho fa amb motiu i contramoviment (T-M04-15d). No calia cap camp nou ni cap migració.
- **Sense permís, «no trobat»:** el President, la Junta, la Secretaria i el Responsable de cursos no hi entren (ni GET ni POST).

## Problemes trobats
- L'enllaç del formulari a la seva secció (`#nou-ingres`) es quedava a l'adreça després de desar i ressaltava el títol: s'ha tret.

## Com se sap que funciona
- Primer la prova que falla: 6 de les 10 proves de `apps/expenses/tests/test_income_views.py` fallaven (sense la ruta) i ara passen totes.
- Desar un patrocini crea un sol ingrés i un sol moviment amb el mateix import, la data de valor i el registre d'activitat; un ajut, un import zero o una data dins un període tancat no desen res.
- E2e: el tresorer omple el formulari i veu l'ingrés a la llista.

## Evidències
- Captura: `captures/2026-12-21_1444_ENC-009b_altres-ingressos-formulari-1280.png` i `-390.png`
  *21/12/2026 14:44 (Europa/Madrid) · local, dades inventades · commit 3356f9e6*
- Captura: `captures/2026-12-21_1444_ENC-009b_altres-ingressos-1280.png` i `-390.png`
  *21/12/2026 14:44 (Europa/Madrid) · local, dades inventades · commit 3356f9e6*
