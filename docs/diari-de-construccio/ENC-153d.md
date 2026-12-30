# ENC-153 (peça) · La cerca global: la barra i la finestra

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 09:55 | 4fb13873 | 1 de navegador nova, mostraris, mapa de proves, comptes i web pública en local | [A comprovar] |

**En tres línies:** a dalt de l'administració hi haurà «Cerca-ho tot», que s'obre amb `Ctrl+K`. Aquesta peça és la barra, la finestra, el teclat i els estats. La cerca de veritat, amb els permisos, la fa la segona part.

## Què s'ha fet
- Barra a la capçalera i finestra amb grups, fletxes i Retorn, el text trobat ressaltat i els estats: sense res escrit, cercant, cap resultat, massa cerques, sessió caducada i error. Al mòbil, tota la pantalla.
- Mostrari a `/en-construccio/cerca-global/` i §6.51 del sistema de disseny.
- La política de galetes declara la clau nova, `cris-recents`.

## Decisions i perquè
- La barra no surt fins que hi ha la vista que cerca, i sense JavaScript no surt: l'administració queda com ara.
- El focus és sempre al camp i les fletxes mouen l'opció triada, perquè es pugui continuar escrivint.
- En tancar, no queda cap nom ni cap text a la pàgina.

## Error trobat
En tornar a obrir la cerca de seguida, l'avís de «tancada» del navegador arribava tard i n'esborrava el contingut. La prova de navegador el reprodueix.

## Seguretat i privacitat
El text va per `POST` i no queda ni a l'adreça ni al navegador. A `sessionStorage` només hi ha els camins de les últimes 10 pantalles, sense paràmetres ni noms, i s'esborren en sortir. El permís el posa el servidor, a la segona part.

## Què queda
La vista que cerca (PILOT) i les proves de permisos. No s'ha provat amb un lector de pantalla ni amb un telèfon de debò.

## Captures
![La cerca oberta, 1280 px](captures/2026-12-30_0955_ENC-153_cerca-1280.png)
![La cerca oberta, 390 px](captures/2026-12-30_0955_ENC-153_cerca-390.png)

*30/12/2026 09:55 (Europa/Madrid) · local, dades inventades*
