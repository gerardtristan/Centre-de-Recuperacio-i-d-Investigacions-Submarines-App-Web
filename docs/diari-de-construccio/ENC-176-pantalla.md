# ENC-176 · El mapa de la web (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 21:22 | 7364c0c1d | mapa, comparació, vistes prèvies, menú i verificació (186), en local | [A comprovar] |

**En tres línies:** el mapa de pàgines ja es veu dibuixat: una targeta per pàgina i un cable per enllaç. S'hi pot triar una pàgina per veure només els seus cables, i estirar el cable d'un botó o del menú fins a una altra. Tot el que es fa arrossegant també es fa a la taula.

## Què s'ha fet
- Dibuix damunt les dues taules de PILOT: miniatures, menú i peu foscos, trencats en vermell, pàgines on no arriba ningú amb vora discontínua.
- Arrossegar un cable envia el formulari de la fila: cap acció nova al servidor.
- Moure targetes (ratolí o fletxes), desat per compte; apropar, allunyar i ajustar.
- El gest d'Alambique, a la comparació, perquè el propietari el validi.

## Decisions i perquè
En pantalla estreta, només la taula (contracte de l'ENC-176). No s'ha afegit cap entrada al menú: s'hi entra des de «Pàgines».

## Seguretat i privacitat
El dibuix només surt del que el servidor ja ha filtrat per a aquell compte; un punt només es pot estirar si la fila té formulari, i el servidor torna a comprovar el permís i la destinació. No es desa cap dada personal al navegador (només les claus de targetes i la vista triada).

## Captures
Abans: les dues taules soles ([al mòbil](captures/2026-12-30_2122_ENC-176_taules-390.png), que hi continuen igual).

Després: [el dibuix](captures/2026-12-30_2122_ENC-176_mapa.png) i [la mostra a la comparació](captures/2026-12-30_2122_ENC-176_mostra.png).

## Per al catàleg
- A «Web pública › Pàgines › Mapa de pàgines» es veu què porta a què i es pot connectar un botó o el menú arrossegant un cable o des de la taula.
