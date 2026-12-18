# 122. Retirada del butlletí posterior a la sol·licitud d'alta

- **Data:** 18/12/2026
- **Estat:** Acceptada pel propietari, 18/12/2026 (P-1003 A, P-1004 A i P-1005 A).
- **Amplia:** la Q-044 de la [072](072-respostes-del-responsable-a-la-ronda-1-de-pendents.md) (pla, addenda de la 072 del M01, «Menors i alta (T-M01-14)»), al mòdul 01, congelat per la D1 de la [089](089-prova-d-acceleracio-interruptors-d1-a-d6.md). Per això hi ha aquesta decisió numerada i una sola edició al lloc de la regla (`docs/planning.md`, punt «només les acceptacions del sol·licitant passen a `core.Consent`»).
- **Origen:** ordre escrita del propietari del 18/12/2026, punt 1. Preguntes [P-1003, P-1004 i P-1005](pendents.md), trobades a la T-DX-264b.

## Context

La Q-044 diu que, en aprovar una alta, les acceptacions del sol·licitant passen a `core.Consent`, amb la versió acceptada i la referència a la sol·licitud. El butlletí n'és una.

Entre la sol·licitud i l'aprovació poden passar dies. Si mentrestant la persona es dona de baixa del butlletí o diu que no vol rebre informació, l'aprovació li tornava a donar el consentiment del butlletí (`members.admissions._grant_applicant_acceptances`).

La T-DX-264b ja evita, en aquest cas, la subscripció pendent i el correu de confirmació (`website.clients.objected_since`), però no el consentiment.

## Decisió

1. **La voluntat posterior guanya (P-1003 A).** Si la persona ha dit «no» després de sol·licitar l'alta, l'aprovació no li dona el consentiment del butlletí. La resta d'acceptacions de la sol·licitud (privacitat i les altres) passen a `core.Consent` com fins ara.
2. **Quin «no» compta (P-1004 A).** Qualsevol «no» d'algun correu de la persona posterior a l'acceptació del butlletí a la sol·licitud:
   - una baixa del butlletí: l'enllaç del correu, la baixa d'un clic o la retirada des del perfil;
   - la casella «No vull rebre informació d'activitats» dels formularis del 02 i del 06.

   És el mateix criteri que ja fa servir la T-DX-264b (`website.ClientObjection`, a través de `website.clients.objected_since`). Un «no» anterior a la sol·licitud no compta: la sol·licitud és la voluntat més recent.
3. **Una nova subscripció entre la baixa i l'aprovació (P-1005 A).** L'aprovació no hi fa res: tampoc no dona el consentiment del butlletí. La subscripció que la persona mateixa ha demanat a la web segueix el seu curs (doble confirmació).

## Conseqüències

- És una segona excepció a la Q-044, com la del consentiment d'imatges d'un menor de 14 anys (072, tercera instrucció, opció A). Aquella deixa de ser l'única.
- `docs/planning.md`: una sola edició al punt de la Q-044 de l'addenda de la 072 del M01, que remet a aquesta decisió.
- **Codi (T-DX-264c, PR `risc:alt` a part, que depèn d'aquesta):** `_grant_applicant_acceptances` no passa a `core.Consent` l'acceptació del butlletí si `website.clients.objected_since` diu que hi ha un «no» posterior. Sense migració ni interruptor: no encén res, no toca diners i, amb dades reals, només dona menys consentiments.
- P-1003, P-1004 i P-1005 passen a resoltes.

## Font

Ordre escrita del propietari del 18/12/2026, punt 1: «Respostes del propietari (18/12/2026). Són sí escrits meus. 1. P-1003 A, P-1004 A, P-1005 A i P-1006 B, tal com són al tauler. Si cal una edició del pla (P-1003), una sola PR risc:alt que té aquí el meu «fusiona» si només porta això.»

Opcions del tauler a què remet:
- P-1003 A: «Una retirada o un «no» posteriors a la sol·licitud guanyen: l'aprovació no dona el consentiment del butlletí (excepció a la Q-044, amb decisió nova i edició del pla).»
- P-1004 A: «Qualsevol «no» posterior a la sol·licitud: una baixa del butlletí o la casella de no rebre informació del 02 i del 06 (com ara, T-DX-264b).»
- P-1005 A: «L'aprovació no hi fa res: la subscripció que la persona ha demanat a la web segueix el seu curs (com ara, T-DX-264b).»
