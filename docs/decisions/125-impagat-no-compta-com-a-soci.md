# 125. Un soci impagat no compta com a soci per al preu ni per als correus de soci (MAN-31, ENC-016)

- **Data:** 20/12/2026
- **Estat:** Acceptada pel propietari, 20/12/2026 (encàrrec ENC-016).
- **Modifica:** el contracte de `members.is_member` a [M01-8](../planning.md#M01-8-serveis) («actiu o impagat a la data»), al mòdul 01, congelat per la D1 de la [089](089-prova-d-acceleracio-interruptors-d1-a-d6.md). Per això hi ha aquesta decisió numerada i una sola edició al lloc de la regla.
- **Origen:** instrucció del propietari del 20/12/2026 que converteix les mancances importants en encàrrecs: «un soci impagat no ha de comptar com a soci per al preu i els correus» ([MAN-31](../funcionalitats/mancances.md), [A-70](../funcionalitats/arees/a-base-socis.md#a-70)). La [P-71](pendents.md) ja és resolta ([085](085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md)): l'impagat el marca a mà el tresorer.

## Context

`members.is_member(person, on)` deia «sí» al soci actiu i a l'impagat. El fan servir el preu de soci de les activitats (RN-M02-04) i de les llicències (RN-M06-04), la condició «soci actiu» dels instructors (RN-M02-26) i els correus de fer-se soci de la web (T-M07-35). Un soci que el tresorer ha marcat impagat continuava pagant el preu de soci.

## Decisió

1. **`members.is_member(person, on)` només diu «sí» al soci actiu a la data.** Un impagat paga el preu de no soci (o no s'hi pot inscriure, si l'activitat és només per a socis) i no pot fer d'instructor (RN-M02-26 ja deia «soci actiu»). El preu ja copiat a una inscripció o a una llicència no canvia (RN-M02-04 i RN-M06-04).
2. **Un servei nou, `members.has_membership(person, on)`, diu si la persona té fitxa de soci viva (activa o impagada) a la data.** El fan servir els correus de fer-se soci (benvinguda i seguiment): un impagat ja és soci i no se li proposa fer-se'n.
3. **L'impagat continua sent soci per a la seva àrea:** entra, veu el que deu, el carnet (que no es verifica com a vàlid, A-70) i paga les quotes. Cap d'aquestes pantalles no fa servir `is_member`, i no canvien.

## Conseqüències

- `docs/planning.md`: una sola edició a la fila de `members.is_member` de M01-8, que remet a aquesta decisió, i la fila nova de `members.has_membership` al mateix lloc.
- **Codi (ENC-016, la mateixa PR `risc:alt`):** `apps/members/services.py` i `apps/website/join_emails.py`, amb proves. Sense migració ni interruptor: és una correcció que ha demanat el propietari. Es fusiona sota la [100](100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md), perquè és un canvi que ell mateix ha demanat per escrit.
- Les fitxes de les àrees (A-70) i la MAN-31 del catàleg les posa al dia la sessió CATÀLEG.

## Font

Instrucció del propietari del 20/12/2026, transmesa a PILOT: «ENC-016 = MAN-31: un soci impagat no ha de comptar com a soci per als preus ni per als correus (activitats, llicències, web). És un error: primer la prova que el reprodueix (ha de fallar) i després l'arreglo.»
