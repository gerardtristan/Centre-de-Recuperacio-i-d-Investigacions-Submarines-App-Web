# ENC-150 (tercera part) · Canviar el material que es va demanar

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 20:14 | 11214390, f4a44524 | 2.540 unitàries i 19 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** qui s'ha inscrit pot canviar el material que va demanar des de «Les meves activitats», fins a dos dies abans. Després, només ho canvia qui porta el material, des de la graella. Si ja hi ha material assignat, la pantalla avisa: cap peça ni cap càrrec no canvia sol.

## Què s'ha fet
- **«Les meves activitats» diu què va demanar la persona** i fins quan ho pot canviar. Passat el termini, li diu a qui ho ha de demanar.
- **La pàgina per canviar-ho** és la mateixa tria que en inscriure's: el que porta, el que necessita, la talla o els litres, i els opcionals.
- **A la casella de la graella**, qui porta el material també ho pot canviar, a qualsevol hora mentre l'activitat no sigui tancada ni cancel·lada.
- **El termini és un ajust** (`equipment.needs_edit_until_days`): 2 dies, de 0 a 30. El canvia el responsable de material.

Encàrrec: [ENC-150](../plans/millores-2026-12/lot-f.md#enc-150), criteri 3 (decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)). Regla: RN-M03-27.

## Decisions i perquè
- **El participant no pot canviar el que ja té assignat** ([P-1359](../decisions/pendents.md)). Si el centre ja té la llista amb la talla M, algú l'ha d'avisar. La pantalla li diu a qui escriure.
- **Un convidat sense compte, o el representant d'un menor, ho demanen al club** ([P-1360](../decisions/pendents.md)). Avui no tenen cap pantalla de la inscripció.
- **Dues persones alhora:** si algú ho ha canviat mentre l'altre mirava la pàgina, no es desa res i es torna a ensenyar.
- **«Ja no el vol» deixa de valer si la persona ho torna a demanar.** Llavors les accions en bloc la tornen a comptar.
- **Canviar el que es demana mou el cost previst de l'activitat, i mai el real** ([ENC-149](ENC-149.md)). Una peça ja assignada costa el mateix, digui el que digui la persona.
- **Una acció en bloc oberta caduca** si mentrestant algú canvia el que demana.

## Seguretat i privacitat
Cada persona només pot canviar la seva inscripció; la d'una altra dona «no trobat». Qui porta el material necessita el permís d'assignar en aquella activitat, com fins ara. El servidor torna a comprovar el termini, l'estat i les respostes. Cada canvi queda al registre d'activitat, amb qui l'ha fet i el valor anterior.

## Què queda
- Les respostes a la P-1359 i la P-1360.
- Qui és a la llista d'espera, o encara no ha pagat, no surt a la graella: passat el termini, ningú no li pot canviar.
- No s'ha provat amb un lector de pantalla ni amb un telèfon de debò.

## Captures
![Les meves activitats, 1280 px](captures/2026-12-29_2003_ENC-150c_les-meves-1280.png)
![Les meves activitats, 390 px](captures/2026-12-29_2003_ENC-150c_les-meves-390.png)
![Canviar-ho, quan falta la talla, 1280 px](captures/2026-12-29_2003_ENC-150c_canvi-1280.png)
![Amb material assignat, 390 px](captures/2026-12-29_2003_ENC-150c_assignat-390.png)
![Des de la graella, 1280 px](captures/2026-12-29_2003_ENC-150c_casella-1280.png)
![Des de la graella, 390 px](captures/2026-12-29_2003_ENC-150c_casella-390.png)
![L'avís, 390 px](captures/2026-12-29_2003_ENC-150c_graella-390.png)

*29/12/2026 20:14 (Europa/Madrid) · local, dades inventades · commit 11214390, f4a44524*
