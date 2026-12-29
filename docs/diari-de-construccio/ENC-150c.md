# ENC-150 (tercera part) · Canviar el material que es va demanar

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 20:14 | 11214390, f4a44524 | 2.540 unitàries i 19 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** qui s'ha inscrit pot canviar el material que va demanar des de «Les meves activitats», fins a dos dies abans. Després, només ho canvia qui porta el material, des de la graella. Si ja hi ha material assignat, la pantalla avisa: cap peça ni cap càrrec no canvia sol.

## Què s'ha fet
- **«Les meves activitats» diu què va demanar la persona** i fins quan ho pot canviar. Passat el termini, li diu que escrigui al club.
- **La pàgina per canviar-ho** és la mateixa tria que en inscriure's: el que porta, el que necessita, la talla o els litres, i els opcionals.
- **A la casella de la graella**, qui porta el material també ho pot canviar, a qualsevol hora mentre l'activitat no sigui tancada ni cancel·lada.
- **El termini és un ajust** (`equipment.needs_edit_until_days`): 2 dies, de 0 a 30. El canvia el responsable de material.

Encàrrec: [ENC-150](../plans/millores-2026-12/lot-f.md#enc-150), criteri 3 (decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)). El text per al pla és una proposta ([P-1361](../decisions/pendents.md)).

## Decisions i perquè
- **El participant no pot canviar el que ja té assignat** ([P-1359](../decisions/pendents.md)). Si el centre ja té la llista amb la talla M, algú l'ha d'avisar. La pantalla li diu que escrigui al club.
- **Un convidat, o el representant d'un menor, ho demana al club** ([P-1360](../decisions/pendents.md)). Avui no tenen cap pantalla de la inscripció. Un menor amb compte propi ho canvia ell mateix, com s'inscriu.
- **Dues persones alhora:** si algú ho ha canviat mentre l'altre mirava la pàgina, no es desa res i es torna a ensenyar.
- **«Ja no el vol» deixa de valer si la persona ho torna a demanar.** Llavors les accions en bloc la tornen a comptar.
- **Canviar el que es demana mou el cost previst de l'activitat, i mai el real** ([ENC-149](ENC-149.md)). Una peça ja assignada costa el mateix, digui el que digui la persona.
- **Una acció en bloc oberta caduca** si mentrestant algú canvia el que demana.

## Després de la revisió
- **Un motiu cert a cada cas.** En una activitat feta, tancada o cancel·lada, la persona veu el que va demanar i prou: ja no se la convida a escriure al club. El termini només surt quan és el termini.
- **Si no es pot desar, es diu per què.** Abans, si mentrestant algú tancava l'activitat o en treia el material, la casella es tornava a ensenyar sense dir res.
- **Si no hi ha cap canvi, també es diu.** I qui havia dit «Ja no el vol» i torna a desar que el necessita, amb la mateixa talla, el torna a demanar.
- **Qui va cancel·lar i es va tornar a inscriure** veu el material un sol cop, a la inscripció viva.

## Seguretat i privacitat
Cada persona només pot canviar la seva inscripció; la d'una altra dona «no trobat». Qui porta el material necessita el permís d'assignar en aquella activitat, com fins ara. El servidor torna a comprovar el termini, l'estat i les respostes. Cada canvi queda al registre d'activitat, amb qui l'ha fet i el valor anterior.

## Què queda
- Les respostes a les preguntes P-1359 a P-1362.
- Qui és a la llista d'espera, té una plaça oferta o encara no ha pagat no surt a la graella: passat el termini, ningú no li pot canviar des de cap pantalla (P-1362).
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
