# ENC-151 (b, 1) · Canviar costos i preus en bloc: el càlcul i les regles

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 21:50 | 3315fa23 | 313 unitàries (les del material, els marges i els fitxers tocats) | [A comprovar] |

**En tres línies:** ja es pot canviar alhora el cost i el preu de tots els jaquets d'un centre, o un a un, sense que el marge compti res dues vegades. Aquesta part és el servei; la pantalla ve a la següent.

## Què s'ha fet
- **Tots o cap.** Si un import no val, o si mentrestant algú ha canviat res, no se'n desa cap. El registre guarda el valor d'abans de cada línia.
- **El motiu és obligatori** quan un import no és el predeterminat. Tornar al predeterminat no en demana.
- **Si el preu és més baix que el cost, cal confirmar-ho** abans de desar.
- **El cost nou substitueix l'estimat,** al marge previst i al real. Amb la factura del centre, canviar-lo ja no mou el marge.
- **El que ja és pagat no es toca,** ni el que té un pagament en curs: ho porta el tresorer.

Encàrrec: [ENC-151](../plans/millores-2026-12/lot-f.md#enc-151), regla [RN-M03-10](../planning.md#M03-7-regles), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md).

## Decisions i perquè
- **Qui ho pot canviar:** qui veu els costos i els preus de l'activitat i, a més, pot canviar d'on surten: les tarifes dels centres o el cost i el preu d'ús. És l'opció més estricta, i és per confirmar ([P-1392](../decisions/pendents.md)).
- **Un cost escrit a mà es queda** quan canvien les dates, i qui les desa veu que l'ha de revisar.
- **Un 0 escrit a mà no és un cost que falta.** El marge previst no el torna a marcar.
- **Amb els càrrecs apagats, el preu del material del club ni s'ensenya ni es desa.**

## Seguretat i privacitat
Cada permís es comprova al servidor, per activitat i per origen. Amb els càrrecs apagats no es crea ni es canvia cap càrrec i no surt cap correu.

## Com se sap que funciona
`test_costos_preus_enc151.py`: els criteris 4 i 5, el marge al cèntim abans i després, i un error a mitges que no deixa res desat.

## Què queda
La pantalla (b, 2) i l'acceptació d'un preu que puja (b, 3). Mentrestant, amb els càrrecs encesos, un preu no pot pujar.

## Captures
Aquesta part no té pantalla.

*29/12/2026 21:50 (Europa/Madrid) · local, dades inventades · commit 3315fa23*
