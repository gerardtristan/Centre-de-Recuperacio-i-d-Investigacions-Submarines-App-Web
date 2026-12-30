# ENC-177 (servidor) · L'aspecte de tota la pàgina i l'exemple de cada plantilla

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 17:53 | e99800aba | 1.805 unitàries i 52 de navegador, en local | [A comprovar] |

**En tres línies:** qui edita la web podrà canviar el color, les lletres i les cantonades de tota una pàgina alhora, sense tocar-ne cap text. El públic no ho veu fins que es publica, i «Desfés» també ho desfà. Falta el panell per triar-ho, que és la peça de disseny.

## Què s'ha fet
- L'aspecte es desa a l'esborrany i a cada versió publicada, amb els blocs. La pàgina guarda el que veu el públic.
- Una acció nova de l'editor, «aspecte», amb la mateixa revisió, el mateix avís si algú altre ha desat i el mateix permís que els blocs.
- L'exemple de cada plantilla es pot obrir pintat de debò, sense crear cap pàgina, per fer-ne la miniatura.

## Decisions i perquè
- **Tot es tria d'una llista tancada.** Un valor de fora es rebutja i no es desa res ([134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)).
- **Una versió d'abans no porta aspecte, i les versions no es poden canviar.** Tornar-hi conserva el que té la pàgina.
- **L'accent només es canvia a l'editor.** El servei que desa el títol i l'adreça ja no l'accepta.

## Problemes trobats
Desar el títol amb una pàgina oberta d'abans hauria tornat a posar l'aspecte vell damunt del que algú acabava de publicar. Ara es conserva el publicat, com ja es feia amb l'estat.

## Com se sap que funciona
Proves de l'esborrany, de publicar (a mà i programat), de desfer i refer, de tornar a una versió amb aspecte i sense, i dels permisos. Al navegador, l'exemple de «Portada» s'obre dins d'un marc de la pantalla «Pàgines».

## Què queda
El panell, les lletres, les amplades i la tria de plantilla amb miniatures.
