# T-RP-02b · Responsables orfes: la llista «Sense responsable»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 05/12/2026 23:47 | 3e9d2121, 65ec3ea9 | 22 noves i 1 e2e | [A comprovar] |

**En tres línies:** quan un compte perd el rol amb què era responsable d'una activitat, d'una sessió o d'una sol·licitud d'ajut, ningú no hi posa un altre responsable sol. Ara l'administrador té una pantalla, «Sense responsable», que li ensenya aquests objectes amb un enllaç a cadascun. La llista no es desa enlloc: es calcula cada vegada que s'obre.

## Què s'ha fet
- `apps/core/orphans.py`: un registre on cada mòdul hi posa la seva consulta de només lectura, com el de l'RGPD. El nucli no importa cap mòdul.
- `apps/activities/orphans.py`: activitats encara editables la persona responsable de les quals ja no té cap compte amb AC7 (la mateixa llista on es tria), i sessions futures i no cancel·lades sense cap instructor amb el rol.
- `apps/grants/services.py` (`orphan_rows`): sol·licituds d'ajut no tancades el responsable de les quals ja no és tresorer, junta ni administrador (la regla de `_check_responsible`).
- Pantalla `/gestio/sense-responsable/` (`apps/core/views/roles.py`, `templates/core/orphans.html`): taula amb l'objecte, el tipus, l'estat i el responsable; títol amb el comptador; estat buit.

## Decisions i perquè
- **Calculada, no desada:** no cal tocar el servei de retirar rols ni fer cap migració, i la llista no es pot desfasar.
- **Permís M3** (exclusiu de l'administrador), el mateix que la pantalla de rols. Cap permís nou.
- **Enllaços:** l'activitat va a «Edita», on es canvia la persona responsable; la sessió, a la fitxa de l'activitat, on es posen els instructors. Al 09 no hi ha cap pantalla per canviar el responsable d'una sol·licitud: l'enllaç va al calendari d'ajuts ([P-800](../decisions/pendents.md)).
- **Quins objectes compten** ([P-801](../decisions/pendents.md), reversible): els que encara es poden reassignar. Les activitats finalitzades, tancades o cancel·lades, les sessions passades o cancel·lades i les sol·licituds tancades no hi surten.
- La sessió surt amb l'hora local: `str(session)` l'escriu en UTC (és del model del 02 i no s'ha tocat).
- Entrada al menú: T-DX-198, de la sessió de disseny. Mentrestant la ruta és a `STANDALONE` de la prova del menú.

## Com se sap que funciona
- `apps/core/tests/test_orphans_rp12.py`: CA-RP-11 sencer (el compte perd l'únic rol, se'n tanquen les sessions, continua actiu, l'activitat surt a la llista i no es reassigna); RN-RP-12 amb activitat, sessió i sol·licitud d'ajut, també els casos que no hi han de sortir; només l'administrador obre la pantalla (els altres rols, també el President, «no trobat»), només GET, estat buit.
- `apps/core/tests/e2e/test_sense_responsable.py`: estat buit, llista amb tres objectes i l'enllaç a «Edita» (el verb visible i el nom sencer per al lector, el patró de T-DX-103), amb captures a 1280, 390 i 320 px (clar i fosc), mirades.
