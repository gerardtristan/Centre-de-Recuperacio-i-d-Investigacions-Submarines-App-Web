# ENC-150 (segona part) · Assignar el material que falta, en bloc

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 16:10 | 8dc78e72 | 703 unitàries i 59 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** dos botons a la graella assignen d'un cop el que falta: llogant-ho al centre de l'activitat o amb peces del club de la mida que va demanar cadascú. Abans de desar, la pantalla diu què farà i a quants. Si una línia falla, no se'n desa cap.

## Què s'ha fet
- **«Els que falten, del centre de l'activitat».** Lloga el que falta al centre habitual del lloc, a la tarifa vigent.
- **«Assigna peces del club per talla».** Reparteix les peces lliures de la mida demanada.
- **La confirmació** ensenya la llista sencera, i a part el que es queda per assignar i per què.
- **Es desa exactament el que s'ha ensenyat.** Si mentrestant ha canviat alguna cosa, no es desa res i es torna a ensenyar.

Encàrrec: [ENC-150](../plans/millores-2026-12/lot-f.md#enc-150) (decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)). Regles: RN-M03-02, 11 i 24.

## Decisions i perquè
- **Si no hi ha peces per a tothom, primer qui es va inscriure abans** ([P-1356](../decisions/pendents.md)).
- **Qui no ha respost no hi entra:** només s'assigna a qui va dir que ho necessita.
- **Els càrrecs continuen apagats.** Quan s'encenguin, cada lloguer farà el seu càrrec, i qui té compte rebrà un sol avís amb el total ([P-1357](../decisions/pendents.md)). La confirmació dirà quants càrrecs es crearan.
- **Les peces es bloquegen sempre en el mateix ordre.** Si dues persones assignen la mateixa peça alhora, la segona llegeix quina peça i de qui, i no se li desa res.

## Problemes trobats
- Una prova d'una altra pantalla (les peces que no es poden lliurar) encara buscava els botons a la graella. Corregida a la primera part.

## Després de la revisió (18:17, 13770c90; 897 unitàries i 19 de navegador)
- **El bloc assigna totes les unitats que falten**, no una per persona. Amb les peces del club, el que no hi cap es queda per assignar.
- **Una activitat cancel·lada o tancada econòmicament no té bloc.** Es torna a mirar en desar, amb l'activitat bloquejada. Una de finalitzada, sí.
- **«Ja no el vol», en treure un material.** És una casella nova: qui la té marcada queda fora del bloc fins que algú n'hi assigna una altra a mà.
- **El text dels càrrecs és exacte.** Amb preu zero no parla de càrrecs, i diu qui no rebrà l'avís perquè no té correu.
- **Si falla l'avís d'una sola persona**, no queda cap assignació, càrrec, enllaç ni correu.
- Trobat: el tancament d'una activitat dona per bona una sola unitat encara que en calguin dues ([P-1358](../decisions/pendents.md)).

## Seguretat i privacitat
Cap permís nou: cal poder assignar material a aquella activitat, i el servidor ho torna a comprovar en desar. Els preus només els veu qui ja els veia; el cost del centre no surt enlloc. Si es desfà la transacció, tampoc surt cap correu.

## Què queda
- Que el participant canviï el que va demanar, i el seu termini (criteri 3).
- Les respostes a la P-1356 i la P-1357; la segona, abans d'encendre els càrrecs.

## Captures
![Peces del club, 1280 px](captures/2026-12-29_1610_ENC-150b_bloc-club-1280.png)
![Peces del club, 390 px](captures/2026-12-29_1610_ENC-150b_bloc-club-390.png)
![Lloguer al centre, 1280 px](captures/2026-12-29_1610_ENC-150b_bloc-centre-1280.png)
![Lloguer al centre, 390 px](captures/2026-12-29_1610_ENC-150b_bloc-centre-390.png)
![La graella, un cop fet, 1280 px](captures/2026-12-29_1817_ENC-150b_bloc-fet-1280.png)
![La graella, un cop fet, 390 px](captures/2026-12-29_1817_ENC-150b_bloc-fet-390.png)
![Treure un material, 1280 px](captures/2026-12-29_1817_ENC-150b_ja-no-el-vol-1280.png)
![Treure un material, 390 px](captures/2026-12-29_1817_ENC-150b_ja-no-el-vol-390.png)

*29/12/2026 16:10 (Europa/Madrid) · local, dades inventades · commit 8dc78e72*
