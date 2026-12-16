# 120. Respostes del propietari del 16/12/2026: tauler, regles del pla, creditor, 108.1 i interruptors

- **Data:** 16/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 16/12/2026). Les respostes que ha de confirmar algú altre (junta, tresorer o secretaria) són **provisionals** i ho diuen.
- **Completa:** la [117](117-respostes-del-propietari-del-15-12-2026.md) (auditoria del disseny), la [108](108-respostes-del-propietari-del-27-11-2026-web-butlleti-i-compte-rapid.md) (punt 1) i la [116](116-domini-del-correu-cris1954-cat.md) (domini del correu). La [121](121-identificador-de-creditor-com-a-ajust.md) (identificador de creditor) desenvolupa el punt 3.

## Context

Després de l'auditoria del disseny (T-DX-220) i de les PR del 15 i el 16/12/2026, el tauler tenia 17 preguntes amb una opció recomanada, i quedaven per decidir quatre coses: la PR de regles del pla dels ajustos nous, l'identificador de creditor del 05a, el punt de P2 «preu abans del compte» (en contradicció amb la 108.1) i qui configura el correu de cris1954.cat a Brevo.

## Decisió

1. **Tauler.** Es confirma l'opció recomanada, tal com és al tauler:
   - **A:** P-920, P-921, P-922, P-923, P-935, P-936, P-940, P-941, P-942, P-945, P-950, P-955, P-956, P-994 i P-996.
   - **B:** P-943 i P-944.
   - **Provisionals:** les que ha de confirmar la junta, el tresorer o la secretaria (P-935, P-940, P-943, P-945, P-956, P-994 i P-996).
   - **P-996:** l'avís legal i la política de galetes continuen en esborrany fins que la junta doni el NIF, el codi postal, la inscripció registral i el representant.
   - **No s'encén res a producció.**
2. **Regles del pla.** La PR que només porta les files VC-70 a VC-72 i les de la matriu (AJ02-26 i 27, AJ07-15 a 24, AJ5b-13 i 14) té el «fusiona» del propietari: la [#808](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/pull/808).
3. **Identificador de creditor del 05a.** Passa a ser un ajust editable des d'«Ajustos»: el valor i el permís són editables, amb registre, i la variable d'entorn actual en queda com a valor per defecte. Es fa en una sola edició al lloc de la regla del 05a, amb una decisió numerada (la [121](121-identificador-de-creditor-com-a-ajust.md)), en una PR `risc:alt` que té el «fusiona» del propietari si només porta això i no cobra res.
4. **«Preu abans del compte»: no.** Es manté la 108, punt 1: el preu de la quota només es veu amb compte. Es treu de la llista de P2 de l'auditoria (P-995, a «Resolts»).
5. **Interruptors.** No se n'encén cap fins al nivell 1: el pagament amb targeta no confirmat, els terminis, el carnet físic i el número nou, i `publica_textos_junta`.
6. **SPF i DKIM de cris1954.cat a Brevo:** ho fa el propietari quan es prepari el nivell 1. Els passos concrets són a la [checklist de producció, G1](../checklist-produccio.md#g1-passos) (PR `risc:baix`).
7. **#806** (lot b2 del PILOT): es fusiona per la [100](100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md) si el CI és verd. Es va fusionar el 16/12/2026. La #802 és de la sessió DISSENY.
8. **Format de «Titulacio;»:** el contingut real de la cel·la no és al repositori. Es construeix amb el format deduït (P-945 A, dades inventades) i no es torna a demanar. Ja és així a `apps/activities/certification_import.py` (T-M02-31).

## Conseqüències

- `pendents.md`:
  - les 17 preguntes del punt 1 i la P-995 passen a «Resolts»;
  - s'obre la **P-997**: ningú no pot editar 12 ajustos sense cel·la a la matriu (trobat en escriure les files de la #808).
- El tauler perd les opcions de les 17 preguntes i guanya les de la P-997.
- **Tasques noves** (sessió REVISIÓ DE DISSENY, una PR cadascuna, darrere d'un interruptor apagat on la resposta és provisional o toca dades reals):
  - **T-DX-264 (P-994 A):** en aprovar una alta amb el butlletí acceptat, es crea una subscripció pendent i s'envia el correu de doble confirmació.
  - **T-DX-265 (P-944 B):** el primer correu que rep una persona inscrita o donada d'alta per una altra porta un paràgraf amb el responsable i l'enllaç a la política.
  - **T-DX-266 (P-935 A):** «Lliga-la a un càrrec» (només amb M14 i les guardes del pagament a mà) i «Descarta-la» amb motiu. Diners: apagat fins que respongui el tresorer.
  - **T-DX-267 (P-941 A):** les dades del perfil queden bloquejades 3 anys després de la baixa i després s'anonimitzen, amb el termini com a ajust. RGPD: apagat.
- La resta de respostes coincideixen amb l'opció per defecte que ja es va construir (D2) i no demanen cap canvi.
- `docs/plans/auditoria-disseny-2026-12.md`: el punt de P2 «preu de la quota abans del compte» queda ratllat, amb aquesta decisió.

## Font

Missatge escrit del propietari del 16/12/2026, punts 1 a 8 (resum fidel):

> «1. Tauler: confirmo l'opció recomanada a P-920, P-921, P-922, P-923, P-935, P-936, P-940, P-941, P-942, P-945, P-950, P-955, P-956, P-994 i P-996 (A), i la B a P-943 i P-944. […] A la P-996 les pàgines legals continuen en esborrany fins que la junta doni el NIF, el codi postal, la inscripció registral i el representant. Provisionals les que ho són (junta o tresorer per confirmar); no s'encén res a producció. 2. Pla: la PR de regles del pla que només porti les files VC-70 a VC-72 i les de la matriu […] té aquí el meu "fusiona" […]. 3. Identificador de creditor del 05a: sí, passa a ser un ajust editable des d'"Ajustos" […]. 4. "Preu abans del compte": NO. Es manté la 108.1 […]. 5. Interruptors: no se n'encén cap. […] 6. SPF i DKIM de cris1954.cat a Brevo: ho faig jo quan es prepari el nivell 1. […] 7. #806 (lot b2): si el CI surt verd, fusiona'l per la decisió 100. […] 8. Ho de "Titulacio;" […] construeix amb el format que ja has deduït (P-945 A, dades inventades) i no ho tornis a demanar.»
