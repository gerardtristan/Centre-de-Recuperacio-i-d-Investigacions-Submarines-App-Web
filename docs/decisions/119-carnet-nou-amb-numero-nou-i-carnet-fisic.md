# 119. Carnet nou amb número nou i carnet físic (P-984)

- **Data:** 15/12/2026
- **Estat:** Acceptada **provisionalment**: és la resposta del propietari del 15/12/2026 a la [P-984](pendents.md) (opció A). La resposta definitiva és de la junta. Tot el que és nou va darrere d'un interruptor **apagat** (D2: irreversible, perquè toca diners i el número del carnet), i no s'encén a producció sense la resposta de la junta.
- **Amplia:** RN-M01-25 i RN-M01-92 del mòdul 01, congelat per la D1 de la [089](089-prova-d-acceleracio-interruptors-d1-a-d6.md). Per això hi ha aquesta decisió numerada i una sola edició al lloc de la regla (`docs/planning.md`, fila RN-M01-25).
- **Origen:** document del propietari «Problemes de l'app fase 1.5», punt 2; auditoria de disseny [`auditoria-disseny-2026-12.md`](../plans/auditoria-disseny-2026-12.md), apartat 3 i P1-12.

## Context

Avui «Demana un carnet nou» (RN-M01-25, petició del soci; `apps/members/cards.py`, `request_new_card`) revoca el carnet i n'emet un de nou al moment. Té tres mancances:
- no avisa que l'antic deixa de valer;
- no demana cap confirmació;
- no ofereix cap carnet físic.

El carnet nou té una versió nova i un QR diferent (079, RN-M01-85), però a la pantalla el número que es veu continua sent el número de soci. Per a qui mira un carnet imprès, l'antic i el nou són iguals.

El propietari demana:
- un carnet físic amb cost;
- que, si es perd, es torni a pagar i el número canviï, de manera que l'antic deixi de valer;
- una doble confirmació;
- primer el carnet digital, i després la tria entre només digital o també físic;
- un termini d'entrega.

## Decisió

1. **Avís i doble confirmació.** Abans de demanar un carnet nou, la pantalla diu que el carnet actual **deixa de valer al moment**, tant el digital com el físic, si en té. El soci ho ha de confirmar dues vegades: una casella «Entenc que el carnet actual deixarà de valer» i el botó «Sí, demana el carnet nou». El servidor rebutja la petició si no porta la confirmació.
2. **Primer el digital.** El carnet nou digital s'emet al moment, amb la regla d'avui (RN-M01-25): revoca l'anterior, versió nova, QR nou. Les condicions per tenir carnet no canvien (RN-M01-18, 069).
3. **Número del carnet.** El carnet mostra un **número de carnet** format pel número de soci i la versió, per exemple «0123-2».
   - El número de soci no canvia mai des de l'app (RN-M01-90).
   - El primer carnet de cada soci és la versió 1.
   - La verificació pública (RN-M01-26) continua mostrant només el que diu aquella regla.
   - El format concret és un format, no un valor de negoci. [A validar: junta]
4. **Tria entre digital o també físic.** Després d'emetre el digital, el soci tria entre «Només digital», que no té cap cost, i «També físic».
   - El físic té un **preu**, que és un ajust de diners: en cèntims, amb data d'entrada en vigor, registre i avís al tresorer (RN-AJ-04).
   - El físic també té un **termini d'entrega** en dies, que és un ajust.
   - En triar el físic, es crea un **càrrec** per al soci, amb el departament configurat a l'ajust (per defecte, el de secretaria o el general [A validar: tresorer]).
   - El càrrec es paga amb els mètodes d'un pagament puntual: targeta, Bizum o transferència. **Mai amb domiciliació**, perquè no és un pagament recurrent (017 i 058).
   - La pantalla diu el preu i el termini **abans** de confirmar.
5. **Si es perd el físic**, el soci demana un carnet nou amb aquest mateix flux, que el torna a fer pagar. Té número nou, i l'antic, físic i digital, deixa de valer.
6. **Comanda del físic.** La secretaria veu les comandes de carnet físic pagades i les marca com a **lliurades**, amb registre d'activitat. Una comanda no s'imprimeix ni es lliura fins que el càrrec està pagat.
   - Qui ho veu i ho marca: el permís P21 («Revocar el carnet d'un soci»), que inicialment té només la secretaria, fins que la junta digui una altra cosa.
   - No es crea cap permís nou sense una decisió.
7. **Interruptor.** Un ajust booleà `members.cards.physical_and_number_enabled` controla els punts 3 a 6. Per defecte és **apagat**.
   - Apagat, el carnet nou funciona com avui, però amb l'avís i la doble confirmació dels punts 1 i 2. Aquests dos punts són reversibles, perquè només són text i una confirmació, i sempre hi són.
   - Encès, el carnet mostra el número de carnet i ofereix el físic.
   - No s'encén a producció sense la resposta de la junta.

## Valors provisionals

Tots són ajustos que es poden editar des de l'app i no estan escrits al codi.

| Ajust | Valor inicial | Qui el confirma |
|---|---|---|
| Preu del carnet físic | 0 cèntims: el físic no es pot triar fins que el tresorer hi posi un preu | junta (tresorer) |
| Termini d'entrega | 30 dies | secretaria |
| Departament del càrrec | el general (el mateix que les quotes) | tresorer |
| Interruptor | apagat | junta |

Amb el preu a 0 i l'interruptor encès, l'opció «També físic» no surt: no es lliuren carnets físics sense un preu fixat.

## Conseqüències

- `docs/planning.md`: una sola edició a la fila RN-M01-25, que remet a aquesta decisió.
- **Codi (tasca T-DX-227, en PR a part i `risc:alt`, perquè hi ha diners):**
  - l'avís i la doble confirmació;
  - el número de carnet a partir de `MemberCard.version`, sense canviar el model;
  - la comanda del físic (model i migració de `members`);
  - els ajustos (migració de `members`);
  - el càrrec, a través del servei de càrrecs de la 00;
  - la llista de comandes per a la secretaria.
  Totes les proves es fan amb l'interruptor apagat i amb l'interruptor encès.
- Les PR de codi no es fusionen abans que aquesta.
- La [P-984](pendents.md) passa a «Resposta provisional» (la fila la porta la decisió 117). Els valors provisionals de la taula són la pregunta [P-999](pendents.md) a la junta.

## Font

Missatge escrit del propietari del 15/12/2026: «P-984: opció A, amb una decisió numerada (D1) en una PR risc:alt i darrere d'un interruptor apagat. El preu i el termini són ajustos.»
