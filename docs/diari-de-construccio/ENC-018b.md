# ENC-018 (b) · Els textos dels correus de llicències i material, editables des de l'app

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 16:53 | 51e04b13 | 2 unitàries noves + 2 e2e noves; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** l'administrador ja pot canviar el text de l'avís que la llicència caduca i el del càrrec del material llogat, amb la mateixa pantalla que els d'activitats ([ENC-018 (a)](ENC-018a.md)): vista prèvia, historial i tornada al text de sempre.

## Què s'ha fet
- `apps/licences/email_texts.py` (`licences/0011`): l'avís de venciment al titular. No pot perdre la data ni l'enllaç per renovar-la.
- `apps/equipment/email_texts.py` (`equipment/0014`): el càrrec del lloguer al participant. No pot perdre cap de les quatre variables (activitat, material, import i enllaç).
- Els textos per defecte són els que ja hi havia; les plantilles antigues s'han tret. Les àrees i els permisos ja els va crear la part (a).

## Decisions i perquè
- **Els avisos interns queden fixos** ([P-383](../decisions/pendents.md), opció A mentre és oberta): llicència pagada, devolució, llicència no tramitada, resum de venciments i revisions del material.
- **Qui no té compte rep l'enllaç de convidat del nucli**, no l'avís del lloguer: aquell correu tampoc no és editable (porta un enllaç de convidat).

## Problemes trobats
- Les proves e2e noves fallaven a Windows abans de començar: el nom de la carpeta de captures sortia del text dels paràmetres, amb accents, i era massa llarg. Ara cada cas té un nom curt.

## Com se sap que funciona
- Comparació de 8 casos d'abans (plantilles) i d'ara (textos): cap diferència.
- `test_reminders_send.py` i `test_rental_charges.py`: surt el text desat, i sense una variable obligatòria no es desa.
- e2e a `test_ajustos.py`: l'administrador obre cada apartat i en fa la vista prèvia amb dades inventades.

## Evidències
- Llicències: ![1280](captures/2026-12-22_1652_ENC-018b_llicencies-previa-1280.png) ![390](captures/2026-12-22_1652_ENC-018b_llicencies-previa-390.png)
  *22/12/2026 16:52 (Europa/Madrid) · local, dades inventades · commit 51e04b13*
- Material: ![1280](captures/2026-12-22_1652_ENC-018b_material-previa-1280.png) ![390](captures/2026-12-22_1652_ENC-018b_material-previa-390.png)
