# ENC-166 (b) · Pendents per antiguitat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 17:13 | 8cdd4576e | 1.023 unitàries i 2 de navegador, en local | [A comprovar] |

**En tres línies:** el tresorer veu tot el que es deu al club, del més antic al més nou, amb el total de cada tram: el que encara no ha vençut, fins a 30 dies, fins a 60 i més. Els trams es canvien des dels ajustos.

## Què s'ha fet
- La pantalla amb els trams, la cerca, els filtres i l'ordre per columnes del servei comú de llistats.
- Qui no pot veure els socis hi veu els conceptes i els imports, però cap nom: tampoc a la cerca ni a l'ordre.

## Decisions i perquè
- **Es compta des del dia que s'havia de pagar.** Cada càrrec té el seu, si en té; si no, val el dia que es va crear. No hi ha cap regla escrita: és la pregunta P-1382.
- **El que encara no ha vençut, a part.** Es crea setmanes abans i semblaria endarrerit.

## Problemes trobats
Una prova té la llista tancada de les pantalles de tresoreria, perquè cap petició del navegador no pugui apuntar un ingrés. La pantalla nova s'hi ha afegit: només llegeix.

## Com se sap que funciona
- Hi ha un càrrec a cada costat de cada límit, i la suma dels trams és el total pendent.
- Amb la demo d'un any: 808,00 € sense vèncer, 220,00 € de 0 a 30 dies i 90,00 € de més de 60. Sumen 1.118,00 €, tot el pendent.

## Evidències
- `captures/2026-12-30_1713_ENC-166b_pendents-1280.png`, `…_pendents-390.png` i `…_sense-noms-1280.png`
  *30/12/2026 17:13 · proves de navegador en local, dades inventades · commit 8cdd4576e*

## Què queda
L'entrada del menú i el retoc de la pantalla (disseny), i la resposta del tresorer a la P-1382.
