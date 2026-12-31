# ENC-175 · Dues pantalles de costat (pantalla)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 23:49 | da9184a01 | pantalles de costat, marcs, pestanyes, comparació, verificació i galetes, en local | [A comprovar] |

**En tres línies:** a partir de 1.280 px es poden tenir dues pantalles de l'administració alhora, amb una ratlla al mig que es mou. La segona es posa amb el botó de la pestanya o arrossegant-la a la dreta. Més estret, torna a ser una pestanya.

## Què s'ha fet
- La peça Genio: el panell surt de la pestanya i s'hi encongeix quan es minimitza. Amb el moviment reduït, apareix i prou.
- Amb teclat: el botó de la pestanya, les fletxes a la ratlla del mig i `F6` per passar d'una pantalla a l'altra.
- El gest, a `/en-construccio/recursos-comparacio/`, perquè el propietari el validi.

## Decisions i perquè
El botó només surt a les pantalles que el servidor diu que es poden emmarcar. Si dins del marc s'arriba a una que no, s'obre sencera. Una prova de l'editor de la web demanava que «Pàgines» no es pogués emmarcar; ara és del menú i sí que pot, i la prova mira els comptes.

## Seguretat i privacitat
Entrar, el doble factor, els comptes, els rols i els permisos no s'obren mai de costat: ho fa el servidor, i les seves 8 proves passen sense canvis. Al navegador es desa quina pestanya és al costat i l'amplada, mai cap nom. Tancar una pantalla amb canvis demana confirmació.

## Captures
Abans: una sola pantalla a la vegada.

Després: [les dues de costat](captures/2026-12-30_2349_ENC-175_costat.png) i [al mòbil, una sola](captures/2026-12-30_2349_ENC-175_costat-390.png).

## Per al catàleg
- A l'ordinador, a l'administració es poden tenir dues pantalles de costat: es tria amb el botó de la pestanya, i la mida de cada meitat es pot canviar.

## Revisió independent (31/12/2026 00:23, commit b2de65b08)
Un revisor hi va trobar set errors; el més greu: el panell es tancava sol en anar a «Edita» o a l'horari d'una activitat. Tots set tenen ara una prova de navegador, que fallava abans del canvi:
- El panell només es tanca si la pantalla no es pot emmarcar.
- Un enllaç de dins del marc i el tancament d'una pestanya pregunten abans de perdre res.
- Si la sessió caduca, la finestra no se'n va mai a un enllaç de fora.
- El marc porta el nom de la pantalla, el focus torna a la pestanya, i sense el fitxer de la vista de costat la pestanya s'obre com les altres.
