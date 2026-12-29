# ENC-165 (c) · La vista de mes i canviar una data

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 00:52 | e9581803 | 121 unitàries i de navegador (les dels fitxers tocats) i 39 de navegador | [A comprovar] |

**En tres línies:** hi ha la vista de quatre setmanes i el pas abans de moure una activitat. Es veuen amb dades inventades a `/en-construccio/calendari-mes/` i `/en-construccio/moure-activitat/`. Falta que el servidor hi passi les activitats i desi la data.

## Què s'ha fet
- `templates/core/calendari/_mes.html`: graella a l'escriptori i agenda sense dies buits al mòbil, amb el tipus i l'estat de cada activitat.
- `templates/core/calendari/_moure.html` i `static/js/calendari-moure.js`: arrossegar i «Canvia de data» obren la mateixa finestra. Sistema de disseny §6.45.

## Decisions i perquè
- Sense haver vist què passarà no hi ha botó per desar.
- «Mira què passarà» no envia el formulari: la finestra comuna només deixa passar un enviament, el de confirmar.
- El gest de Cartelera (el dia que rep s'il·lumina) encara l'ha d'acceptar el propietari.

## Seguretat i privacitat
La peça no decideix res: el servidor ha de tornar a comprovar el permís, la versió, l'estat i els xocs. La que no es pot moure no rep cap adreça. La mostra surt desactivada i amb dades inventades.

## Què queda
El servidor (PILOT). Arrossegar no funciona en pantalla tàctil: hi ha el botó. Cap mòbil ni lector de pantalla de debò.

## Captures
![Mes, 1280 px](captures/2026-12-29_0052_ENC-165c_mes-1280.png)
![Mes, 390 px](captures/2026-12-29_0052_ENC-165c_mes-390.png)
![Abans de moure, 1280 px](captures/2026-12-29_0052_ENC-165c_moure-1280.png)
![Abans de moure, 390 px](captures/2026-12-29_0052_ENC-165c_moure-390.png)

*29/12/2026 00:52 (Europa/Madrid) · local, dades inventades · commit e9581803*
