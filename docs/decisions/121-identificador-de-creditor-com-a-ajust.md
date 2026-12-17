# 121. Identificador de creditor com a ajust

- **Data:** 16/12/2026
- **Estat:** Acceptada pel propietari, 16/12/2026.
- **Amplia:** RN-M05a-04 del mòdul 05a, congelat per la D1 de la [089](089-prova-d-acceleracio-interruptors-d1-a-d6.md). Per això hi ha aquesta decisió numerada i una sola edició al lloc de la regla (`docs/planning.md`, fila RN-M05a-04).
- **Origen:** ordre escrita del propietari del 16/12/2026, punt 3.

## Context

Fins ara l'identificador de creditor SEPA del club només es podia posar amb la variable d'entorn `SEPA_CREDITOR_IDENTIFIER`. Canviar-lo volia dir tocar la configuració del servidor i tornar a desplegar.

Es fa servir a tres llocs:
- la signatura del mandat, que el desa al mandat (`SepaMandate.creditor_identifier`);
- la campanya de mandats, que no s'obre sense identificador;
- el fitxer de la remesa (pain.008), que no es genera sense identificador.

## Decisió

1. **Ajust.** L'identificador és l'ajust de text `payments.sepa_creditor_identifier`, a l'apartat «Ajustos de pagaments».
   - Cada canvi queda a l'historial de l'ajust i al registre d'activitat (qui, quan, valor anterior), com qualsevol ajust (RN-AJ-02).
   - No és un import: no té data d'entrada en vigor i no envia l'avís de canvis de diners (RN-AJ-03 i 04).
2. **Valor per defecte.** De bon principi l'ajust és buit. Buit, val la variable d'entorn, que es queda com a valor per defecte. Buidar l'ajust hi torna.
3. **Comprovació.** El servidor només desa un valor buit o un identificador amb un format vàlid: el país, els dos dígits de control, el sufix de tres caràcters i l'identificador nacional, de 35 caràcters com a màxim. També comprova els dígits de control (ISO 7064, mòdul 97-10, com l'IBAN; el sufix no hi compta). Els espais es treuen i les lletres passen a majúscules.
4. **Permís.** Entrada AJ5b-15 del catàleg (`settings.edit.payments.sepa_creditor_identifier`).
   - Cel·les inicials: el Tresorer i l'Administrador, com els països de l'IBAN (AJ5b-10). [A validar: tresorer]
   - Toca diners: ampliar-ne l'accés avisa a l'editor de la matriu (RN-RP-07).
5. **Els mandats signats no canvien.** Cada mandat conserva l'identificador que tenia en signar-se. Només els mandats nous i els fitxers de remesa nous fan servir el valor vigent.
6. **Sense interruptor.** No en cal cap:
   - el canvi no cobra res;
   - la campanya i la remesa ja es neguen a funcionar sense identificador, com abans;
   - amb l'ajust buit, tot funciona exactament com abans.

## Risc conegut

El fitxer de la remesa no porta la informació de modificació del mandat (`AmdmntInd`, amb l'identificador original). Si l'identificador canvia quan ja hi ha mandats signats, el banc podria rebutjar els cobraments d'aquests mandats. Aquest risc ja existia amb la variable d'entorn.

Fins que es resolgui, l'identificador no es canvia si hi ha mandats actius sense parlar-ne abans amb el banc. Com s'ha de resoldre (rebutjar el fitxer, o afegir-hi la informació de modificació) és la [P-1000](pendents.md). Mentrestant, la T-DX-268 aplica l'opció conservadora: el fitxer no surt si algun mandat es va signar amb un altre identificador. [A validar: tresorer i banc]

## Conseqüències

- `docs/planning.md`: una sola edició a la fila RN-M05a-04, que remet a aquesta decisió.
- La fila VC i la de la matriu, a la PR de regles següent.
- **Codi (T-DX-263, PR `risc:alt`):**
  - `payments.mandates.creditor_identifier()` llegeix l'ajust o la variable d'entorn;
  - la signatura del mandat, la campanya i el fitxer de la remesa fan servir aquesta funció;
  - l'ajust el crea `payments/0031`, i les cel·les, `core/0105`.

## Font

Ordre escrita del propietari del 16/12/2026, punt 3: «Identificador de creditor del 05a: sí, passa a ser un ajust editable des d'"Ajustos" (valor i permís editables, amb registre; l'actual variable d'entorn queda de valor per defecte). Una sola edició al lloc de la regla del 05a, decisió numerada, PR risc:alt amb interruptor si cal: té aquí el meu "fusiona" sempre que només porti això i no cobri res.»
