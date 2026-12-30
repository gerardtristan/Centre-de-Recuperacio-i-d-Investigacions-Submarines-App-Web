# ENC-161 (b) · Fotos sense sortir de la pàgina, al servidor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 17:16 | 6d39efe88 | 36 unitàries noves i les de la web, i 60 de navegador, en local | [A comprovar] |

**En tres línies:** qui edita una pàgina de la web hi podrà pujar una foto, retallar-la i triar què en queda al centre sense anar enlloc més. El servidor ja ho fa; falta la pantalla. La foto original no es toca mai.

## Decisions i perquè
- **El retall és del bloc, no de la foto.** Així la mateixa foto pot sortir sencera en una altra pàgina.
- **Es demana tot en pujar-la** ([P-1375](../decisions/pendents.md)): qui edita la pàgina no la podria completar després.
- **Una foto d'una activitat no es retalla** (P-1379): un retall és una còpia, i es veuria encara que se'n retirés el consentiment.

Encàrrec: [ENC-161](../plans/millores-2026-12/lot-j.md#enc-161). Regla: RN-M07-28 del [pla](../planning.md#M07-addenda-106).
