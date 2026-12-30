# ENC-178 (b) · Moure fotos i fer-les servir, al servidor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 18:52 | 25467d75e | 22 unitàries noves i les de la web, i 4 de navegador, en local | [A comprovar] |

**En tres línies:** es poden moure cinquanta fotos d'un cop i desfer-ho. Una foto de la biblioteca es posa en una pàgina, una notícia, una sortida o un curs sense tornar-la a pujar. Arrossegar-les arribarà amb la pantalla definitiva.

## Decisions i perquè
- **Desfer no toca la feina d'altri:** una foto que algú altre ha mogut després es queda on és, i es diu.
- **Cada destinació demana el seu permís:** pujar fotos no dona dret a posar-les a la web.
- **La foto d'una activitat és una referència del web:** el mòdul d'activitats no canvia, i si la foto deixa de poder-se publicar desapareix de seguida.

Encàrrec: [ENC-178](../plans/millores-2026-12/lot-j.md#enc-178). Regla: RN-M07-29 del [pla](../planning.md#M07-addenda-106).
