# ENC-154 (peça) · La pàgina d'inici de l'administració

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 10:42 | 72626297 i 4b9c7a09 | 2 de navegador noves i les de tot el que carrega l'inici, en local | [A comprovar] |

**En tres línies:** l'inici de l'administració queda com al dibuix: logotip, un cercador gran, «Les teves dreceres» i «Per fer ara». Les targetes que repetien el menú han marxat. Desar les dreceres i la cerca de debò són a la segona part.

## Què s'ha fet
- Cercador gran: en escriure-hi s'obre la finestra de la cerca amb el text ja posat.
- Dreceres: afegir (adreça, nom i icona), ordenar arrossegant o amb «Amunt» i «Avall», i treure. Fins al màxim.
- «Fes-ne una drecera» al peu de la barra lateral: proposa el nom del menú, i a una fitxa el deixa buit.
- Carpeta i descàrrega amb moviment, adaptades d'Archivo, amb dibuix i gest propis.
- Mostrari a `/en-construccio/inici-admin/`, §6.52 del sistema de disseny i Archivo a la comparació de recursos.

## Decisions i perquè
- Les dreceres i el cercador no surten fins que el servidor té on desar i on cercar: mentrestant no hi ha res mort a la pantalla.
- El cursor és al cercador només amb ratolí; al mòbil obriria el teclat.
- Les «Accions habituals» només surten mentre el compte no té cap drecera pròpia (P-1381, al tauler).
- El formulari diu «No hi posis dades de ningú» sota el nom.

## Error trobat
Cap a la peça. A la prova de la comparació, el focus tornava tard a qui havia obert la finestra i el prenia al botó següent; la prova ara ho espera.

## Seguretat i privacitat
El que s'escriu al cercador no va en cap formulari ni queda al camp. Amagar un botó no és cap control: l'adreça, el nom, el màxim i els permisos els valida el servidor a la segona part.

## Què queda
El model, les vistes i els permisos de les dreceres. Archivo està **per validar** pel propietari. No s'ha provat amb un lector de pantalla ni amb un telèfon de debò.

## Captures
Abans: [l'inici de la secretaria](captures/2026-12-19_2212_T-DX-334_despres-1280.png).

![L'inici amb dreceres inventades, 1280 px](captures/2026-12-30_1042_ENC-154_mostrari-1280.png)
![L'inici al mòbil, 390 px](captures/2026-12-30_1042_ENC-154_mostrari-390.png)
![Afegir una drecera](captures/2026-12-30_1042_ENC-154_afegeix-1280.png)
![Fes-ne una drecera](captures/2026-12-30_1042_ENC-154_fes-drecera-1280.png)
![L'inici de la secretaria, sense les peces de la segona part, 1280 px](captures/2026-12-30_1042_ENC-154_secretaria-1280.png)

*30/12/2026 10:42 (Europa/Madrid) · local, dades inventades*
