# ENC-180 (c) · Material amb totes les unitats i un sol correu al convidat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 09:58 | dfb644e1 | 3.983 unitàries (el nucli i el material tocat) i 18 de navegador | [A comprovar] |

**En tres línies:** una activitat no es pot tancar si a algú li falta alguna unitat del material que necessita, tret que qui porta el material marqui «No li cal res més». I un convidat sense compte rep un sol correu amb un enllaç de pagament per a cada càrrec. Els càrrecs continuen apagats.

## Què s'ha fet
- **La graella i el tancament fan el mateix càlcul** (`grid.missing`). Abans, amb una unitat de dues ja es podia tancar.
- **«No li cal res més»** és a la casella de qui li falten unitats, i es pot desfer. Si la persona demana una altra cosa, la marca desapareix.
- **Un sol correu al convidat** amb el total i l'enllaç de cada càrrec. Amb un de sol, el correu de sempre.

Encàrrec: ENC-180 (c), decisió [140](../decisions/140-respostes-del-propietari-del-30-12-2026.md) (P-1357 i P-1358), regles [RN-M03-11 i RN-M03-13](../planning.md#M03-7-regles).

## Decisions i perquè
- **La marca es desa a la necessitat** i no a l'assignació: també ha de servir per a qui no té res.
- **En un curs, el material de cada classe no se suma:** compta la classe on en té més, perquè cada dia torna. Pregunta P-1352.
- **Els enllaços es creen tots o cap:** si un falla, no surt el correu.

## Seguretat i privacitat
Només ho marca qui pot assignar material (MT6); la resta rep «no trobat». Els càrrecs d'un correu han de ser tots de la mateixa persona. Cada enllaç val només per al seu càrrec, i no surt al registre ni a cap resposta.

## Com se sap que funciona
`test_unitats_enc180.py`, `test_correu_convidat_enc180.py`, `test_guest_links.py` i `e2e/test_material.py`.

## Què queda
La segona part: el material dels cursos, el que no s'ha fet servir i el d'una inscripció cancel·lada.

## Captures
![La casella amb una de dues, 1280 px](captures/2026-12-30_0949_ENC-180c_material-unitats-casella-1280.png)
![La casella amb una de dues, 390 px](captures/2026-12-30_0949_ENC-180c_material-unitats-casella-390.png)
![La graella després, 1280 px](captures/2026-12-30_0949_ENC-180c_material-unitats-graella-1280.png)
![La graella després, 390 px](captures/2026-12-30_0949_ENC-180c_material-unitats-graella-390.png)

*30/12/2026 09:58 (Europa/Madrid) · local, dades inventades · commit dfb644e1*
