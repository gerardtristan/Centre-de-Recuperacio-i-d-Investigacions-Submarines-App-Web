# ENC-009a · Proveïdors i categories de despesa

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 05:21 | 16d716fe | 8 unitàries noves, 1 e2e nova | [A comprovar] |

**En tres línies:** en una instal·lació nova no es podia desar cap despesa: el formulari demana un proveïdor actiu i no hi havia cap manera de crear-ne. Ara el tresorer i l'administrador tenen la pantalla «Proveïdors i categories», a «Despeses i ajuts», per crear-los, corregir-los i desactivar-los. Cada canvi queda al registre d'activitat amb el valor anterior.

## Què s'ha fet
- Servei `apps/expenses/catalogues.py`: crear, corregir i activar o desactivar un proveïdor o una categoria, amb el permís MG14 comprovat al servidor i una fila al registre per canvi.
- Pantalla `templates/expenses/catalogues.html`: dues taules (proveïdors i categories) i, sota cadascuna, el formulari per crear-ne un o corregir el que s'ha triat. Només components que ja existien (taula, formulari, estat, botons).
- Menú: una entrada nova, «Proveïdors i categories», a «Despeses i ajuts», amb el permís MG14 de consulta.
- Detall: [encàrrec ENC-009](../funcionalitats/encarrecs.md#enc-009), punt (a), i [D-09](../funcionalitats/arees/d-despeses-marge-ajuts.md#d-09).

## Decisions i perquè
- **No s'esborra res:** les despeses protegeixen el proveïdor i la categoria. Desactivar-ne un només el treu de les despeses noves (VC-33).
- **«És lloguer de material» només en crear la categoria:** canviar-lo després canviaria el marge de despeses ja registrades (RN-M09-04).
- **Veure i editar, separats:** amb MG14 de consulta es veu la llista sense formularis; qualsevol POST sense «veure i editar» respon «no trobat».
- **Sense migració:** els models ja tenien el camp «actiu».

## Problemes trobats
- A la prova al navegador, després de crear una categoria la pàgina queda a «#categories» i la capçalera fixa de la taula de proveïdors en tapava la fila a la captura. La prova torna a carregar la pàgina des de dalt abans de la captura.
- El nom accessible dels botons amb text amagat («Desactiva» + nom) el calcula Chrome amb un espai; la prova el busca amb una expressió regular.

## Com se sap que funciona
- Primer la prova que falla: `test_a_fresh_install_can_save_an_expense` (sense cap proveïdor, crear-ne un des de la pantalla i desar una despesa) fallava abans del canvi i ara passa.
- Proves de crear, corregir i desactivar, del registre amb el valor anterior, del nom de categoria repetit i de «no trobat» sense MG14 (secretaria, president i junta).

## Evidències
- Captura: `captures/2026-12-20_0520_ENC-009a_proveidors-i-categories-1280.png` i `-390.png`
  *20/12/2026 05:20 (Europa/Madrid) · local, dades inventades · commit 16d716fe*
- Captura: `captures/2026-12-20_0520_ENC-009a_proveidor-corregeix-1280.png` i `-390.png`
  *20/12/2026 05:20 (Europa/Madrid) · local, dades inventades · commit 16d716fe*
