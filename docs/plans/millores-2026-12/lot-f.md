# Lot F. Material i tarifes

**Què s'hi guanya:** ningú no escriu una previsió de cost a mà. Cada activitat diu quin material fa servir, cada participant què porta i què necessita, i el que s'ha fet servir dona el cost i el preu.
**Peticions:** F1 a F6 · **Respostes:** 8 = A, 9 = A i 10 = A · **Depèn de:** l'ENC-126 («Afegeix-ne un de nou») i l'ENC-142 (tipus d'activitat).

<a id="enc-148"></a>
## ENC-148 · Llistes de material, amb obligatori i opcional · PILOT i DISSENY · L, en dues PR · `risc:alt` (migració)

![Proposta: una llista de material](../../../design/wireframes/millores-2026-12/f3.png)

- **Què cal fer:** «Llistes de material», amb nom i línies (tipus de material, obligatori o opcional, quantitat). Una llista pot partir d'una altra: «MINKA» parteix de «Busseig» i hi afegeix «Càmera», obligatòria.
- **Dades (03):** `EquipmentList` (nom únic, `based_on` nul·lable, activa) i `EquipmentListLine` (llista, tipus, `is_required`, quantitat), que substitueixen `TypicalEquipmentTemplate`. `ActivityTypicalEquipment` guanya `is_required`. Cada tipus d'activitat i cada fitxa del catàleg tenen una llista per defecte; a una activitat se'n poden afegir més.
- **Migració:** cada plantilla d'ara passa a ser una llista amb totes les línies obligatòries, lligada a la mateixa fitxa o al mateix tipus.
- **Llistes inicials (dades):** «Busseig», amb el material del club: la llanterna i el ganivet, **opcionals**, i la resta, obligatòria. Tot es canvia des de l'app, element a element.
- **Qui s'inscriu:** a cada obligatori, «el porto» o «el necessito» (amb talla o litres). Als opcionals, una casella «el vull».
- **Regla del pla (RN-M03-17), text nou:** «**Llistes de material.** Cada tipus d'activitat i cada fitxa del catàleg té una llista per defecte, amb línies obligatòries i opcionals; una llista pot partir d'una altra i en rep els canvis. En crear una activitat se'n copien les línies, i un canvi posterior a la llista no toca les activitats creades. En duplicar, es copia el de l'original (decisió 134).»
- **PR:** (a) models, migració, serveis i pantalla de llistes; (b) la inscripció i la fitxa de l'activitat.
- **Criteris d'acceptació:** (1) una llista no pot partir d'ella mateixa, ni en cercle; (2) un canvi a «Busseig» arriba a «MINKA», i no a les activitats creades; (3) si dues llistes porten el mateix element, surt un cop, obligatori si ho és en alguna; (4) no es pot acabar la inscripció sense respondre els obligatoris, i els opcionals no bloquegen; (5) amb la migració, cap activitat no perd cap línia; (6) una llista en ús s'arxiva, no s'esborra.

<a id="enc-149"></a>
## ENC-149 · Retirar el cost de material previst · PILOT · M · `risc:alt` (diners i migració) · després de l'ENC-148

- **Què cal fer:** treure el camp, el bloc i el botó de recalcular de la fitxa. El marge previst es calcula sol.
- **On:** `apps/activities/material_cost.py`, `apps/margins/planned.py` i `calc.py`, la fitxa de l'activitat i el permís AC23, que es retira del catàleg i de la matriu. Substitueix la P-1072 C i la P-1231 B.
- **Càlcul:** sense inscrits, la llista de l'activitat per les places previstes (RN-M03-25); amb inscrits, el que cadascú ha dit que necessita; amb assignacions, el seu cost. Mai dues d'aquestes coses per a la mateixa línia.
- **Regla del pla:** RN-M02-43, «Retirada per la decisió 134»; RN-M09-06 passa a dir d'on surt el cost de material previst, amb aquest càlcul.
- **Dades:** la migració esborra les cinc columnes del cost previst: `material_cost_cents`, `standard_material_cost_cents`, `material_cost_note` i les dues que només servien per a l'avís de recalcular, `material_cost_outdated` i `material_cost_moved` (decisió [139](../../decisions/139-respostes-del-propietari-del-29-12-2026-vespre.md); aquí en deia tres). Abans, el valor escrit a mà passa al registre de l'activitat; el dels dos avisos, no. A producció no hi ha dades.
- **Criteris d'acceptació:** (1) cobertura completa del càlcul, amb exemples numèrics al pla; (2) passar de «necessita» a «assignat» no compta dues vegades; (3) un opcional només compta si algú el vol; (4) el marge real i els períodes tancats no canvien cap cèntim; (5) una tarifa que falta es diu («Falta el cost de…»), no compta com a zero en silenci.

<a id="enc-150"></a>
## ENC-150 · Pestanya «Material» de l'activitat · PILOT i DISSENY · L, en dues PR · `risc:mitja` · després de l'ENC-148

![Proposta: la graella de material de l'activitat](../../../design/wireframes/millores-2026-12/f4.png)

- **Què cal fer:** una graella de participants per tipus de material. Cada cel·la diu què va demanar i d'on surt: propi, del club (amb el codi de la peça) o del centre. Accions en bloc: «Els que falten, del centre de l'activitat» i «Assigna peces del club per talla». La llista de lloguer per al centre surt de la graella.
- **Canviar el que es va demanar:** el participant, des de la seva inscripció, fins al dia que diu l'ajust; després, només qui porta el material. Avui no pot ningú (`apps/equipment/needs.py`).
- **Configurable:** `equipment.needs_edit_until_days` (2 dies abans; de 0 a 30).
- **On:** `needs.py`, `assignments.py`, `rentals.py` i les seves vistes. Permisos: els MT d'ara.
- **PR:** (a) graella i canvi de necessitats; (b) accions en bloc.
- **Criteris d'acceptació:** (1) dues persones que assignen la mateixa peça alhora: la segona rep un missatge clar (RN-M03-02); (2) una acció en bloc diu abans què farà i a quants, i si una línia falla no se'n desa cap; (3) canviar una necessitat ja assignada avisa i no treu la peça sola; (4) a 390 px, la graella és una targeta per participant; (5) l'instructor hi veu les seves sessions i prou.

<a id="enc-151"></a>
## ENC-151 · Costos i preus en bloc, i preu del material del club · PILOT i DISSENY · L, en dues PR · `risc:alt` (diners), **apagat**

- **Què cal fer:** (a) a cada tipus de material, a més del cost d'ús, un **preu d'ús per al participant**, de soci i general, amb versions, data d'entrada en vigor i avís al tresorer (RN-AJ-04). (b) A la pestanya «Material», una fila per tipus i origen («Jaquet · Centre X · 6 participants · cost · preu») on es canvien tots alhora, i cada participant un a un. Tot canvi respecte del predeterminat demana motiu. Al costat del preu es veu què hi guanya el club, i si el preu és més baix que el cost, s'avisa abans de desar.
- **Interruptor:** els càrrecs al participant continuen darrere de `equipment.rental_charges_enabled`, apagat. No s'encén sense els preus aprovats per la junta ([P-1269](../../decisions/pendents.md)).
- **Si el preu puja després d'inscriure's:** s'avisa el participant, veu el preu d'abans i el nou, i ho accepta o tria no llogar-lo. Fins que no accepta, val el d'abans. Si baixa, s'aplica sol.
- **Marge (RN-M03-10):** el cost canviat en bloc substitueix l'estimat, no s'hi suma. Amb la factura del centre registrada, l'estimat deixa de comptar.
- **Regla del pla (RN-M03-11):** la frase «El material del club no es cobra al participant mentre la junta no en fixi un preu» passa a: «El material del club es cobra al preu d'ús vigent del seu tipus, quan la junta l'ha aprovat i l'interruptor és encès; sense preu, no es cobra. Un preu que puja després de la inscripció demana l'acceptació del participant (decisió 134).»
- **PR:** (a) preus amb versions; (b) canvi en bloc i acceptació.
- **Criteris d'acceptació:** (1) apagat, cap càrrec ni cap preu del material del club no surt a cap participant; (2) sense preu fixat, el càrrec no existeix, ni de zero; (3) el preu és el de la versió vigent el primer dia de l'activitat; (4) un canvi en bloc desa el valor anterior de cada línia i surt sencer o gens; (5) una assignació amb el càrrec pagat no es canvia en bloc: va pel tresorer; (6) sense acceptació, el càrrec no puja; (7) cobertura completa dels càlculs.

<a id="enc-152"></a>
## ENC-152 · Les pantalles del grup Material · DISSENY i PILOT · M · `risc:mitja` · després de l'ENC-148

![Proposta: el catàleg i els centres](../../../design/wireframes/millores-2026-12/f6.png)

- **Què cal fer:** «Tarifes i plantilles» desapareix. El grup queda: **Inventari** (les peces), **Catàleg de material** (els tipus en una taula: talla, revisió, cost i preu d'ús), **Llistes de material**, **Centres de busseig** (fitxa amb contacte, preu base i tarifes; una fila nova s'afegeix a sota de l'última, sense sortir), **Revisions** i **Informes**.
- **On:** `apps/equipment/views_*.py`, les plantilles i `navigation.py`. Les adreces antigues porten a les noves.
- **Criteris d'acceptació:** (1) cap permís no canvia; (2) una tarifa nova crea una versió, no canvia l'anterior; (3) el tipus que falta s'afegeix des del desplegable (ENC-126); (4) amb un error a la fila nova, el que s'ha escrit s'hi queda.
