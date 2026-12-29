# ENC-179 (a) · Cinc respostes del propietari: inscripcions acabades, caducitats, invitacions, activitats i lloguers

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 00:12 | b005cb75 | 7.942 unitàries i 72 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** la fitxa d'una persona diu també què ha passat amb les inscripcions cancel·lades i caducades. Un any mal escrit ja no fa que una llicència no caduqui mai. I si la invitació per crear el compte ha caducat sense fer-se servir, una inscripció nova amb la mateixa fitxa n'envia una altra.

## Què s'ha fet
- **Inscripcions acabades a la fitxa** (P-1276 B): surten amb l'estat i sense el motiu, a la fitxa del soci i a la de qui no ho és. La llista de participants no canvia.
- **Màxim per a la caducitat d'una llicència** (P-1285 B): 10 anys des d'avui, un valor que l'administrador canvia a «Ajustos». Més enllà, el formulari demana que es repassi la data.
- **Invitació del compte** (P-1288 B): si l'anterior ha caducat i la persona encara no té compte, una inscripció nova n'envia una altra. Mai dues de vigents alhora.
- **Editar una activitat** amb el departament o el centre de cost desactivat conserva els que ja tenia (MAN-85).
- **Treure un lloguer que el centre ja té a la llista** (MAN-86): «Avisa el centre» surt al llistat i a la llista de lloguer fins que se n'envia una de nova.

Regles: [RN-M06-14](../planning.md#M06-7-regles) i [RN-M03-22](../planning.md#M03-7-regles), decisió [137](../decisions/137-respostes-del-propietari-del-28-12-2026.md).

## Decisions i perquè
- **El màxim val a tot arreu on una persona escriu la caducitat:** en declarar-la, en confirmar-la la secretaria i en corregir-la a la fitxa. L'error de teclat és el mateix a tots els llocs.
- **La línia plegada de la fitxa diu la inscripció més recent que encara val.** Si digués la cancel·lada, amagaria la que està pendent de pagar.
- **«Avisa el centre» marxa quan s'envia la llista nova,** encara que hagi quedat buida: és el que ja es feia servir per dir que el centre ho sap. No cal cap camp nou: quan es va treure el lloguer ho diu el registre d'activitat.
- **L'avís també surt si el lloguer es treu perquè s'ha cancel·lat la inscripció:** per al centre és el mateix.

## Problemes trobats
- **Tres proves d'abans feien servir l'any 2099** com a caducitat, i ara el màxim la rebutja, com ha de ser. Les dates són dins dels 10 anys.
- **A la captura de la fitxa a 1280 px, la capçalera de la taula surt sobre l'última fila.** No és cap error: la capçalera és fixa (`position: sticky`) i la captura de pàgina sencera es fa amb la pàgina desplaçada. Per això l'evidència de la fitxa és la de 390 px.

## Com se sap que funciona
- `test_fitxa_activitats_pagaments_enc123.py`: l'estat sense el motiu, l'abast de l'instructor i la llista de participants igual.
- `test_declare.py`: el dia just dels 10 anys, l'endemà, el 2999, l'ajust canviat i els altres llocs on s'escriu la data.
- `test_invitacio_compte_enc140.py`: quatre feines alhora amb la invitació caducada n'envien una de sola; els menors de 14 anys i els correus compartits, cap.
- `test_tipus_desactivat_enc114.py` i `test_treure_material_enc116.py`: les dues mancances.

## Evidències
- La fitxa, amb una inscripció caducada i una de cancel·lada: ![390](captures/2026-12-29_0043_ENC-179a_fitxa-390.png)
- Una caducitat massa llunyana: ![1280](captures/2026-12-29_0043_ENC-179a_caducitat-1280.png) ![390](captures/2026-12-29_0043_ENC-179a_caducitat-390.png)
- L'avís de tornar a avisar el centre: ![1280](captures/2026-12-29_0043_ENC-179a_avisa-centre-1280.png) ![390](captures/2026-12-29_0043_ENC-179a_avisa-centre-390.png)
  *29/12/2026 00:43 (commit b005cb75) · Europa/Madrid · local, dades inventades de les proves al navegador*
- Sortida de proves · executada el 28 i el 29/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest (els fitxers tocats i els que depenen del que canvia)
  3 failed, 7939 passed   (les tres dates de 2099)
  $ pytest (els tres fitxers de la caducitat, després de corregir les dates)
  60 passed
  $ pytest -m e2e (els fitxers de les pantalles tocades)
  72 passed
  ```

## Termes nous
- Cap.
