# ENC-178 (a) · La biblioteca de fotos del club, al servidor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 18:52 | 179c78be6 | 33 unitàries noves i les de la web, i 1 de navegador, en local | [A comprovar] |

**En tres línies:** les fotos del club ja tenen un sol lloc, amb carpetes, etiquetes i cercador. Cada una diu si es pot publicar, si hi surten persones i on es fa servir. Falta la pantalla definitiva i l'entrada al menú.

## Decisions i perquè
- **Ser a la biblioteca no vol dir que es pugui publicar.** El servidor ho torna a comprovar cada vegada; en programar una publicació encara no es feia, i ara sí.
- **Qui només tria fotos veu només les publicables.** Així no veu cap persona que no hagi donat el consentiment.
- **Les fotos d'una activitat no es copien:** hi surten per mirar-les, i les internes, només a qui ja les pot veure.

Encàrrec: [ENC-178](../plans/millores-2026-12/lot-j.md#enc-178). Regla: RN-M07-29 del [pla](../planning.md#M07-addenda-106).
