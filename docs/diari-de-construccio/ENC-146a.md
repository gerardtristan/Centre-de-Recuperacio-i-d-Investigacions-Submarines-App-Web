# ENC-146 (ajust) · Els formats dels comentaris es trien a «Ajustos»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 03:30 | 2f7f7d3b, bbd6f21c | 5 unitàries i 1 e2e noves | [A comprovar] |

**En tres línies:** l'administrador ja pot marcar quins formats de fitxer s'admetran als comentaris d'una activitat, amb caselles i noms com «Word (.docx)». Neixen tots marcats. Encara no es nota enlloc més: el fil de comentaris és la peça següent.

## Què s'ha fet
- **Ajust nou**, «Formats dels fitxers que es poden adjuntar als comentaris d'una activitat», a «Ajustos d'activitats». Cal deixar-ne almenys un, i el canvi queda a l'historial.
- **Tipus d'ajust «una o més opcions»**, que pot servir per a altres llistes.
- **Qui gestiona l'activitat (AC7)** també podrà obrir els fitxers del fil, com qui porta el medi ambient (AC14). Quines activitats, ho dirà la pantalla dels comentaris; fins llavors, ningú no n'obre cap.
- **Una foto HEIC** es rebutja i es demana en JPG.

Regla: [VC-87](../planning.md#valors-configurables) i AJ02-33. Encàrrec: [ENC-146](../plans/millores-2026-12/lot-e.md#enc-146).

## Decisions i perquè
- **Es desa l'extensió («docx»)**, no el nom tècnic del format: així el registre d'activitat també s'entén.
- **HEIC no és a la llista** perquè no hi ha res que en tregui la ubicació ([P-1304](../decisions/pendents.md)).

## Problemes trobats
- La fitxa repetia tres vegades la llista sencera. Al rang hi diu ara «una opció o més de la llista».

## Com se sap que funciona
- Amb només PDF i Word marcats, un Excel es rebutja. Cap opció, o una que no hi és, no es desa.
- Només l'administrador l'edita d'inici. La migració va endavant i enrere.

## Evidències
- [Fitxa de l'ajust, 1280 px](captures/2026-12-29_0325_ENC-146a_formats-1280.png) i [390 px](captures/2026-12-29_0325_ENC-146a_formats-390.png), mirades. Dades inventades.
- Sortida de proves · executada el 29/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (ajustos, permisos i fitxers)
  4545 passed
  $ pytest -q (els mateixos fitxers, amb la #1230 revisada)
  371 passed
  $ pytest -m e2e (ajustos, entrada i fotos)
  26 passed
  ```
