# 126. Respostes del propietari del 18/12/2026 a les preguntes P-1100 a P-1115 (millores del document «Problemes Plataforma CRIS»)

- **Data:** 18/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 18/12/2026). Les respostes que ha de confirmar el tresorer, la secretaria, el responsable de medi ambient o la junta són **provisionals** i ho diuen.
- **Completa:** la [120](120-respostes-del-propietari-del-16-12-2026.md) (respostes del 16/12) i la [117](117-respostes-del-propietari-del-15-12-2026.md). No canvia cap decisió anterior: afegeix regles noves al pla (RN-M02-61 a 68, RN-M01-108 i 109, RN-M07-27) i dos permisos (AC30 i P24).

## Context

La sessió MILLORES va treballar el document del propietari «Problemes Plataforma CRIS» (16 pàgines, captures de la demo) i va deixar les peticions grans, o que contradiuen una regla, com a preguntes A a D al tauler (P-1100 a P-1115). El propietari ha respost el 18/12/2026.

## Decisió

1. **Tauler.** Es confirma l'opció A a totes les preguntes de la P-1100 a la P-1115, tal com són al tauler, amb dues precisions: la **P-1110** només s'aplica a la demo i al staging, **mai a producció**; la **P-1115** no porta cap fitxer adjunt.
2. **Provisionals.** Les que toquen diners o dades que ha de confirmar algú altre: P-1100, P-1106 i P-1112 (tresorer), P-1105 (secretaria), P-1111 (responsable de medi ambient) i les fotos de la P-1110 (junta). Es construeixen igualment (els valors són ajustos i el que és irreversible va darrere d'un interruptor apagat o d'un permís que només té qui el confirma).
3. **Regles del pla** (una sola PR `risc:alt`, que és aquesta). Les regles noves són a [`docs/planning.md`](../planning.md):
   - **P-1100 (RN-M02-61):** el preu d'una sortida surt de tres nivells: l'activitat, el lloc (opcional) i el preu base per sortida del centre. Cap migració dels preus de lloc.
   - **P-1101 (RN-M02-62):** un curs no es publica sense instructor; es pot desar com a esborrany. «Afegeix un instructor» porta a assignar un soci amb llicència tècnica; no es crea cap persona a mig formulari.
   - **P-1102 (RN-M02-63):** el lloc té latitud i longitud opcionals i un enllaç «Obre al mapa» (sense mapa incrustat); el formulari del lloc deixa crear un centre al moment. El lloc continua obligatori a les sortides.
   - **P-1103 (RN-M02-64):** els nivells són una llista editable i els requisits de la fitxa es trien d'una llista acumulable (edat mínima, titulació prèvia, llicència vigent). «Més de N immersions» no surt fins que hi hagi bitàcola (M12).
   - **P-1104 (RN-M02-65, permís AC30):** «Accepta els requisits» a la fila del participant, amb motiu obligatori (mai dades de salut) i fila al registre d'activitat.
   - **P-1105 (RN-M02-66):** el soci declara una titulació (agència, nivell, any, sense foto); queda «pendent de verificar»; en mode `block` no compta fins que la secretaria la verifica. La secretaria pot crear una homologació a mà per a una persona.
   - **P-1106 (RN-M02-67, VC-73):** el soci cancel·la si la inscripció no té cap pagament fet o fins a un termini que és un ajust; si no, demana la baixa a la secretaria. Cap devolució automàtica.
   - **P-1107 (RN-M01-108):** l'administrador crea comptes d'administrador des de l'app, amb TOTP, nota i registre; la contrasenya temporal la genera el sistema, es mostra una sola vegada i s'ha de canviar al primer accés; el doble factor és obligatori. Mai no va per correu.
   - **P-1108 (RN-M01-109, permís P24):** pantalla de només lectura de les persones sense fitxa de soci, sota un permís nou editable (per defecte, administrador i tresorer); no és un tipus de soci; s'anonimitza segons la P-941.
   - **P-1109 (RN-M07-27):** dos blocs nous sense tercers, «Carrusel d'imatges» i «Mapa» (imatge estàtica amb enllaç), i un commutador de mida a la vista prèvia. Les variants continuen tancades (106).
   - **P-1111 (RN-M02-68):** tres blocs clars al formulari de medi ambient i adjunts privats; la pàgina agregada és una taula amb filtre per projecte i any.
   - **P-1112, P-1113, P-1114, P-1115 i P-1110:** no canvien cap regla del pla (un enllaç, un text, un diàleg amb el permís que ja hi havia, cap fitxer, i dades de la demo).
4. **Construcció.** Cada resposta es construeix en una PR petita, amb proves i captures a 1280 i 390 px, per la [100](100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md). El que canvia permisos o dades porta la migració i la fila de la matriu. No s'encén res a producció.
5. **Preguntes noves.** Comencen a la **P-1116** (el PILOT reserva les decisions 122 a 125 i les P-1007 a P-1099).

## Conseqüències

- `pendents.md`: les 16 preguntes (P-1100 a P-1115) passen a «Resolts». El tauler en perd les opcions.
- Tasques noves (R18-nn) al registre `docs/estat/MILLORES.md`, una PR cadascuna.
- La sessió REVISIÓ les construeix (la sessió MILLORES, que les tenia, està aturada); el calendari d'ajuts és del PILOT i els fitxers de DISSENY no es toquen.

## Font

Missatge escrit del propietari del 18/12/2026 (resum fidel):

> «Respostes del propietari (18/12/2026). Són sí escrits meus. […] Tauler: confirmo la A a totes les P-1100 a P-1115, tal com són al tauler (P-1110 només a la demo i al staging, mai a producció; P-1115 sense cap fitxer adjunt). Construeix-les […] en PR petites, amb proves i captures, per la decisió 100. Les que canvien una regla del pla (P-1100, P-1101, P-1103, P-1106, P-1107…) van totes en UNA PR risc:alt de regles que té aquí el meu "fusiona" si només porta aquestes respostes. La P-1107 toca autenticació: TOTP, contrasenya temporal generada i doble factor obligatori, amb proves de seguretat. No toquis el calendari d'ajuts […] ni els fitxers de DISSENY. Registra les respostes en una decisió numerada nova i a pendents.md i el tauler. Les preguntes noves comencen a la P-1116.»
