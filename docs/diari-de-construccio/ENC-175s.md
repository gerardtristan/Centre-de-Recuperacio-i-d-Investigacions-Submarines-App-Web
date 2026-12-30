# ENC-175 (servidor) · Quines pantalles es poden posar de costat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 19:50 | 36b807931 | 6 unitàries i 4 de navegador, en local | [A comprovar] |

**En tres línies:** per tenir dues pantalles de l'administració de costat, la segona s'obre dins d'un marc. Fins ara, cap pantalla no s'hi podia obrir. Ara només ho poden fer les del menú de l'administració, i mai les d'entrar, el doble factor, els comptes ni els permisos.

## Què s'ha fet
- La norma continua sent «cap marc». Només les pantalles que pengen del menú accepten un marc de la mateixa administració.
- Cada pestanya diu si la seva pantalla es pot posar al costat.

## Decisions i perquè
- **Una pantalla nova que no és al menú es queda tancada.** No cal recordar-se de protegir-la.
- **Els comptes, els rols i els permisos queden fora encara que siguin al menú**, amb tot el que en penja. També el restabliment del doble factor i la invitació a crear el compte, que pengen de la fitxa del soci ([134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)).

## Problemes trobats
La prova va trobar oberta la pantalla d'invitar un soci a crear el compte. Ja és tancada.

El 31/12/2026, la revisió independent en va trobar una altra: «Qui edita aquesta pàgina», que dona permisos i pel nom no ho semblava. Ara una prova mira quin permís demana de debò cada pantalla, i no només el nom. També es tanquen:
- «Elements sense responsable», que demana gestionar comptes.
- Les sol·licituds i l'exportació de RGPD: aprovar-hi un esborrat desactiva comptes.
- La pantalla d'editar un ajust, perquè també s'hi tria com s'entra.
- L'editor i les versions d'una pàgina web: els seus errors no es veurien dins d'un marc.
- L'avís de sessió caducada, que ara s'obre sencer.

## Com se sap que funciona
Una prova recorre totes les adreces de la plataforma i mira la capçalera de cada una. Una altra obre al navegador entrar, el doble factor, els permisos i la seguretat del compte dins d'un marc, des de la mateixa administració i des d'una web de fora: cap no s'hi obre.

## Què queda
La peça de pantalla: posar una pestanya al costat, moure la ratlla del mig i tornar-la a la barra.
