# decisio-120 · Respostes del propietari del 16/12/2026

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 15:46 | d51e2fc5 | cap (document) | [A comprovar] |

**En tres línies:** el propietari ha confirmat l'opció recomanada de 17 preguntes del tauler, ha dit «fusiona» a la PR de regles dels ajustos nous (#808), ha fet de l'identificador de creditor un ajust (121) i ha mantingut la 108.1. Quatre respostes demanen codi (T-DX-264 a 267), darrere d'un interruptor apagat. En escriure les files de la matriu ha sortit una pregunta nova (P-997).

## Què s'ha fet
- La decisió 120 i la seva fila a l'índex de les decisions.
- `pendents.md`:
  - les 17 preguntes i la P-995 («preu abans del compte»: no) passen a «Resolts»;
  - s'obre la P-997.
- Tauler: se'n treuen 17 entrades i s'hi afegeix la P-997.
- Auditoria del disseny: el punt de P2 del preu queda ratllat i el del mandat apunta a la 121.

## Decisions i perquè
- Una resposta és provisional quan el «Respon» de la fila no és el propietari sol: junta, tresorer o secretaria.
- Només demanen codi les respostes que no coincideixen amb l'opció per defecte que ja es va construir (D2): P-994, P-944, P-935 i P-941.

## Problemes trobats
- **P-997:** cap rol no té «Sí» als apartats d'ajustos «activities» ni «website». Per tant, ningú no pot editar els 12 ajustos que la P-992 va deixar sense cel·la, i el pla diu que l'administrador els canvia.

## Com se sap que funciona
- Només document. Cap fila de `pendents.md` no ha quedat fora de la seva taula, i les entrades del tauler que s'han tret són exactament les 17 de la decisió.
