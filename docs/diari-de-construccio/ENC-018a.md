# ENC-018 (a) · Els textos dels correus d'activitats, editables des de l'app

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 16:38 | 499ebdcd | 28 unitàries noves + 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** l'administrador ja pot canviar el text dels correus que reben els inscrits a una activitat (recordatori, termini de pagament, plaça oferta, canvis, resultat…), igual que es feia amb els dels socis: amb vista prèvia, historial i tornada al text de sempre. Queda preparat perquè els altres mòduls hi afegeixin els seus.

## Què s'ha fet
- `apps/core/texts.py`: `register_emails`. Cada mòdul registra els seus correus des del seu `ready`; el nucli no n'importa cap. La pantalla i el servei d'ajustos no canvien.
- Quatre àrees de textos noves, cadascuna amb el seu permís: activitats, llicències, material i web pública (AJ00-T2 a T5, `core/0117`).
- Activitats: els 10 correus als participants, en 14 textos (`apps/activities/email_texts.py`), amb els ajustos a `activities/0037`. Les plantilles antigues s'han tret.
- Cada text diu quines variables té i quines no es poden treure (per exemple, l'import, el termini i l'enllaç del correu per pagar la inscripció).

## Decisions i perquè
- **D'inici, només l'administrador.** El pla diu que la Secretaria edita l'àrea de socis i l'administrador, totes ([097](../decisions/097-respostes-del-propietari-a-les-preguntes-obertes-del-18-11-2026.md), P-380): copiar la cel·la de socis hauria donat a la Secretaria un permís que el pla no diu.
- **Els avisos interns no s'editen encara.** La [P-383](../decisions/pendents.md) és oberta i la seva opció per defecte (A) els deixa amb el text fix, com els que porten un enllaç d'un sol ús o de convidat. Aquí queda fix el de la sol·licitud de baixa, i els ajuts, les despeses, els marges, la facturació i els pagaments no tenen àrea.
- **Un text per cas** (apte o no apte, cancel·lada pel club o no, amb preu o sense cost), com els recordatoris de quota: així el text no necessita cap codi de plantilla.
- El missatge als inscrits també és editable, però només el que l'envolta: l'assumpte i el missatge els escriu l'organitzador i són variables obligatòries.

## Problemes trobats
- L'assumpte d'aquests correus sortia amb codi HTML quan el nom de l'activitat tenia un apòstrof («Curs d&amp;#x27;iniciació»). Ara és text pla.
- Un valor amb salts de línia (un motiu) posat a l'assumpte hauria empès la resta al cos: ara l'assumpte es parteix abans de posar-hi els valors.
- La vista prèvia desborda a 320 px amb un enllaç llarg (ja passava amb els textos dels socis): és de la pantalla comuna i queda per a DISSENY; aquí l'enllaç d'exemple és curt.

## Com se sap que funciona
- Comparació de tots els casos d'abans (plantilles) i d'ara (textos): els cossos són iguals; als assumptes només canvia l'apòstrof.
- `test_email_texts_enc018.py`: cada cas té un sol text amb els seus valors; el text desat és el que surt i, desat buit, torna el de sempre amb el valor anterior al registre; el correu per pagar no pot perdre cap de les quatre variables; sense el permís, «no trobat», i amb «Cons.», es veu i no es desa.
- `test_texts.py` comprova tots els textos registrats, també els dels mòduls que vindran: ajust, permís, prioritat, variables i vista prèvia.
- e2e a `test_ajustos.py`: l'administrador prova de treure l'enllaç per pagar (error), en fa la vista prèvia i el desa.

## Evidències
- L'apartat: ![1280](captures/2026-12-22_1634_ENC-018a_textos-activitats-1280.png) ![390](captures/2026-12-22_1634_ENC-018a_textos-activitats-390.png)
  *22/12/2026 16:34 (Europa/Madrid) · local, dades inventades · commit 499ebdcd*
- Sense l'enllaç per pagar: ![1280](captures/2026-12-22_1634_ENC-018a_falta-enllac-1280.png) ![390](captures/2026-12-22_1634_ENC-018a_falta-enllac-390.png)
- La vista prèvia: ![1280](captures/2026-12-22_1634_ENC-018a_vista-previa-1280.png) ![390](captures/2026-12-22_1634_ENC-018a_vista-previa-390.png)
