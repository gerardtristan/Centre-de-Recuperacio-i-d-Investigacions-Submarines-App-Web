# T-RP-02c · Assignar un rol tanca les sessions d'administració del compte (torn del nucli)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 06/12/2026 11:55 | dae36366, 0ebe8e3b | 3 noves, 3 canviades, 1 e2e ampliada | [A comprovar] |

**En tres línies:** quan l'administrador dona un rol nou a un compte d'administració, les sessions obertes d'aquell compte es tanquen i ha de tornar a entrar amb el codi del doble factor. Així ningú no guanya accés nou en una sessió que es va obrir abans. El resum abans de desar ho avisa.

**Estat:** feta el 06/12/2026 (branca `nucli/lot-06-12-respostes`; la fila de `docs/estat/M00.md` la posa la PR de documents de la 109).

## Què s'ha fet
- `roles.assign_role` crida `Account.end_all_sessions()` després de crear l'assignació; si el compte ja tenia el rol, no fa res.
- Registre d'activitat: l'entrada `role_assigned` porta `sessions_ended: true` i la nota.
- Avís nou al resum (`SESSIONS_END`), dins la llista d'avisos que la plantilla ja pinta: cap plantilla tocada (la #655 de DISSENY era a `account_roles.html`).
- Regla: [RN-RP-11](../planning.md#ajustos-060-rols) i resposta del propietari a la [P-330](../decisions/pendents.md): «P-330 C».

## Decisions i perquè
- **Sempre, sense classificar els permisos (opció C).** Diferència entre la lletra i el text: la C del tauler és «es tanquen sempre que s'assigna qualsevol rol», mentre que la frase de l'encàrrec («un rol que amplia l'accés a dades personals o a diners») és la B. La frase no diu «només», i la C la compleix: és la més conservadora (D2, seguretat) i no depèn de marcar bé cada permís. El PILOT ho comenta al propietari.
- **També si qui assigna és el mateix compte:** «sempre» i un sol camí. La vista ho veu i fa com en desactivar el propi compte: surt de l'administració i l'entrada mostra «Canvi desat. Torna a entrar amb el codi.» (revisió del lot: abans, «Canvi desat» es perdia amb la sessió).

## Com se sap que funciona
- `apps/core/tests/test_roles.py`: la sessió d'administració del compte deixa de valer (401, «La sessió ha caducat») i el registre en guarda la marca i la nota; un rol que ja tenia no tanca res. La prova nova fallava abans del canvi.
- `apps/core/tests/test_roles_screen.py`: qui s'assigna un rol a si mateix va a l'entrada de l'administració amb «Canvi desat. Torna a entrar amb el codi.» i sense sessió.
- e2e `test_rols.py`: el resum mostra l'avís de les sessions.
- Sortida de proves · commit dae36366 · executada el 06/12/2026 en local (PostgreSQL 16): `283 passed` (10 fitxers) i `8 passed` (e2e).

## Evidències
- Captura (sense barra d'adreces): `captures/2026-12-06_1151_T-RP-02c_rols-resum-1280.png` i `…-390.png`
  *06/12/2026 11:51 (Europa/Madrid) · local, dades inventades (proves e2e) · commit dae36366*
