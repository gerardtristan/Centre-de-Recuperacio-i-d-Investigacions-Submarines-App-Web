# ENC-148 · «Busseig» per defecte i l'avís en canviar el tipus

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 21:43 | 31194af1, aa1fb5ef, 41cb133a, a011d294 | unitàries: unes 2.900 abans de portar master i 1.008 després; de navegador, 88 després (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** la llista «Busseig» es posa sola a les activitats de busseig noves que no tenien cap llista. I qui canvia el tipus d'una activitat veu si el material ha canviat o s'ha quedat igual, i per què.

## Què s'ha fet
- **«Busseig» és la llista per defecte** dels quatre tipus de busseig inicials: «Sortida de busseig», «Sortida de medi ambient», «Sèniors» i «Jornada oberta». Una activitat nova d'aquests tipus demana 12 materials obligatoris i n'ofereix 2 d'opcionals.
- **L'avís del canvi de tipus** diu una d'aquestes coses: el material s'ha canviat, i per quina llista; s'ha conservat, perquè ja hi ha algú inscrit o perquè algú l'havia canviat a mà; o el tipus nou no en porta. L'enllaç al material només surt a qui el pot obrir.

Encàrrec: [ENC-148](../plans/millores-2026-12/lot-f.md#enc-148). Respostes del propietari: decisió [139](../decisions/139-respostes-del-propietari-del-29-12-2026-vespre.md) (P-1348 B i P-1350 B). Regla: RN-M03-17.

## Decisions i perquè
- **Un tipus és de busseig si té marcada la característica «Busseig»**, no pel nom: el nom es pot canviar i no diu res del cert.
- **El que algú ha triat no es toca**, també si va triar «cap llista». La migració ho mira al registre d'activitat, i en desfer-la tampoc no ho treu.
- **Cap activitat ja creada no canvia.** Les fitxes del catàleg tampoc.

## Problemes trobats
- Moltes proves creaven activitats de busseig sense material, i ara en demanen. Les que no parlen de material en treuen les línies.
- Les proves de navegador no tornen a posar bé les dades de les migracions. Per això fan servir un tipus d'activitat propi, i la neteja torna a deixar «Busseig» on era: les dades de demostració hi posen una altra llista, i sense això fallaven totes les proves del darrere.

## Com se sap que funciona
- `test_busseig_per_defecte_p1348.py`: una instal·lació nova, cap llista triada ni cap activitat no canvia, «Busseig» arxivada o que no hi és, i endavant i enrere.
- `test_avis_tipus_p1350.py`: cada text de l'avís, i sense enllaç per a qui no pot obrir el material.

## Què queda
- El cost de material previst surt de les línies (ENC-149): una activitat de busseig nova ja compta el material de «Busseig» per totes les places.
- La P-1348 i la P-1349 són provisionals fins que les confirmi el responsable de material.

## Captures
![L'avís en canviar el tipus d'una activitat, 1280 px](captures/2026-12-29_2134_ENC-148c_avis-tipus-1280.png)
![L'avís en canviar el tipus d'una activitat, 390 px](captures/2026-12-29_2134_ENC-148c_avis-tipus-390.png)

*29/12/2026 21:34 (Europa/Madrid) · local, dades inventades · commit a011d294*
