# ENC-167 · Guardar una activitat (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 23:02 | 0c6cd9627 | previs, socis, comptes, activitats i core (15.168; 2 fallades arreglades i tornades a passar) i 98 al navegador, en local | [A comprovar] |

**En tres línies:** es pot guardar una activitat des de la fitxa i des del catàleg, i la cinta del punt de llibre cau i es queda. Sense compte també: el navegador recorda els números i, en entrar, passen al compte. «Activitats guardades» és al menú de l'àrea personal.

## Què s'ha fet
- La peça Marcador a la pantalla de debò; es retira la pantalla en construcció.
- Sense recarregar i amb teclat; sense JavaScript, amb compte funciona com un formulari normal.
- El gest, a `/en-construccio/recursos-comparacio/`, perquè el propietari el validi.

## Decisions i perquè
La cinta torna (decisió 134) però no marca «Guardada» dues vegades: el botó diu l'acció i la cinta, l'estat. Al catàleg amb activitats, sense compte només s'ofereix crear-ne un: la regla L-M02-09 no hi vol l'enllaç al butlletí; a la fitxa s'ofereixen les dues coses.

## Seguretat i privacitat
El servidor només respon 204 i no diu quines s'han guardat. Sense compte, al navegador només hi ha els números de les activitats (clau `cris-guardades`, declarada a la política de galetes), que s'esborren quan el compte les ha rebut.

## Captures
Abans: la pantalla en construcció amb targetes d'exemple, sense desar res.

Després: [la fitxa](captures/2026-12-30_2302_ENC-167_fitxa-390.png) i [el catàleg sense compte](captures/2026-12-30_2302_ENC-167_sense-compte-390.png), al mòbil.

## Per al catàleg
- Es poden guardar activitats des del catàleg i la fitxa, amb compte o sense, i trobar-les a «Activitats guardades».
