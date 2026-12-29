# ENC-143 · «Calendari» al menú i retocs del calendari (segona part)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 07:48 | 3a5f0426, b938feaf, 95e56661 | 1.499 unitàries i de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** «Calendari» és la segona entrada d'«Activitats». La setmana i les quatre setmanes diuen quin festiu és i quin dia el club tanca. El que no es pot fer ja no s'ofereix.

## Què s'ha fet
- Menú: «Calendari», amb les quatre pantalles que en pengen (quatre setmanes, dia, canviar de data i canviar d'instructor).
- El dia marcat porta el nom («Festiu: …» o «El club tanca: …») i parteix línia.
- La frase d'arrossegar només surt si alguna activitat es pot moure; «Confirma els canvis», només si alguna sessió té algú lliure.
- `accounts/_camp.html`: els grups de botons o caselles ja no tenen una etiqueta buida; el nom i l'ajuda són del grup.
- `docs/design-system.md`: §6.43 a §6.45, sense les mostres retirades.
- La barra dels llistats: una opció llarga ja no eixampla el desplegable per damunt del camp del costat.

## Decisions i perquè
- El nom del festiu abans no hi sortia perquè se sortia de la columna: ara la marca parteix línia, amb cantonades petites en lloc de pastilla.

## Seguretat i privacitat
El menú surt amb AC7 o AC9, com la vista, que continua comprovant el permís i filtrant les sessions de l'instructor. Amagar el botó o la frase no és cap control.

## Què queda
L'entrada de la inscripció presencial (ENC-144), quan la seva PR sigui a master.

## Captures
![La setmana, amb el festiu i el menú, 1280 px](captures/2026-12-29_0748_ENC-143b_setmana-1280.png)
![La setmana, 390 px](captures/2026-12-29_0748_ENC-143b_setmana-390.png)
![Les quatre setmanes, 1280 px](captures/2026-12-29_0748_ENC-143b_mes-1280.png)

*29/12/2026 07:48 (Europa/Madrid) · local, dades inventades · commit b938feaf*
