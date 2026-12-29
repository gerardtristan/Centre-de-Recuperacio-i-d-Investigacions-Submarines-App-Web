# ENC-146 (nucli) · Els fitxers que es poden adjuntar a un comentari

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 02:40 | 0c99b041 | 134 unitàries noves | [A comprovar] |

**En tres línies:** la plataforma ja sap obrir per dins un document de Word, PowerPoint, Excel o LibreOffice i comprovar que no porta macros ni cap programa amagat. Si en rebutja un, diu per què i què s'hi pot fer. Encara no es nota enlloc: ho farà servir el fil de comentaris de les activitats, que és la peça següent.

## Què s'ha fet
- **Comprovació dels documents** (`apps/core/office_files.py`). El paquet s'obre en memòria, sense desar res al disc, i ha de ser el que diu el nom. Es rebutgen les macros, les plantilles i els objectes que es carreguen de fora del fitxer, els programes i objectes incrustats, els documents amb contrasenya o malmesos, un ZIP qualsevol i els que en desfer-se ocupen massa.
- **Es desa una còpia, mai l'original.** La plataforma refà el document només amb les parts que ha mirat. Així, cap programa no hi pot trobar una cosa que aquí no s'hagi vist. La cridarà la peça dels comentaris.
- **Tipus de fitxer privat nou** per als fitxers dels comentaris: xifrat, amb carpeta pròpia i sempre a descarregar, també les imatges. Ningú no l'obre fins que hi hagi la pantalla.
- **A les pantalles d'avui no canvia res:** els formats nous només entren on el codi els demana.

Encàrrec: [ENC-146](../plans/millores-2026-12/lot-e.md#enc-146) (decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)).

## Decisions i perquè
- **Els límits són al codi, no a «Ajustos»:** 5.000 parts, 100 MB desfets, 100 vegades la mida del fitxer, 1 MB d'XML per llegir i 4 MB d'enllaços. Es comparteixen amb els documents que porta a dins. Protegeixen el servidor; no són una regla del club.
- **Un gràfic s'admet.** Porta un full de càlcul a dins, que es comprova igual. Un objecte binari, no.
- **L'ajust dels formats actius queda pendent:** no hi ha cap tipus d'ajust per triar més d'una opció d'una llista.

- **El que no mira:** no és un antivirus. Un camp DDEAUTO del Word o una fórmula DDE de l'Excel hi passen (el programa pregunta abans d'executar-los), i també un fragment HTML o RTF inserit (`altChunk`). Tampoc un objecte de LibreOffice enllaçat a fora: el programa pregunta abans d'actualitzar-lo, i mirar-ho en un full de càlcul gran ocuparia el servidor molts segons.
- **La plantilla de qui escriu el document**, en el seu ordinador, s'admet: el Word la hi apunta sempre. Una d'un servidor o d'una web, no.

## Problemes trobats
- **La primera versió es podia enganyar.** La revisió va fer un document amb dos índexs: la biblioteca de Python en llegia un de net i un altre programa hi podia trobar les macros. Ara ha de ser un sol ZIP, sencer i sense res davant ni darrere.
- **Una segona revisió va trobar més maneres de fer que dos programes hi llegissin coses diferents** (un índex amagat, una part amb dos noms). En lloc de perseguir-les d'una en una, es desa la còpia refeta.
- Un full de càlcul de 110 KB amb 5.000 enllaços normals es rebutjava. Ara els enllaços tenen el seu límit.
- Un document d'un OpenOffice antic es rebutja, i el missatge diu que s'ha de tornar a desar.
- Un document d'1 MB amb molts gràfics falsos ocupava el servidor 43 segons. Amb els límits compartits, es rebutja a l'instant.
- Un CSV de més de 64 KB es podia rebutjar si el tall queia al mig d'una lletra amb accent. Corregit, amb la prova.
- L'encàrrec admet fotos HEIC i demana treure'n la ubicació, però no hi ha res que ho sàpiga fer: [P-1304](../decisions/pendents.md).

## Com se sap que funciona
- Cada troballa de la revisió té la seva prova, que fallava abans de l'arreglo (35 de la primera i 61 de la segona).
- Una prova per a cada rebuig: macros (també dins d'un gràfic), un `.exe` amb nom `.docx`, un ZIP qualsevol, una bomba ZIP i una que menteix sobre la mida.
- Un `.docx` es continua rebutjant a tots els llocs que avui admeten fitxers.
- La migració va endavant i enrere.

## Evidències
- Sense captures: cap pantalla no canvia.
- Sortida de proves · commit 0c99b041 · executada el 29/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (fitxers del nucli)
  189 passed
  $ pytest -q (tots els mòduls que admeten fitxers, i la migració)
  335 passed
  $ pytest -q (nucli i mòduls que admeten fitxers, després de la revisió)
  435 passed
  $ pytest -q (els mateixos, després de la segona revisió)
  1387 passed
  $ pytest -m e2e (entrada, despeses, ajuts i fotos)
  12 passed
  ```

## Termes nous
- **Bomba ZIP:** un fitxer comprimit molt petit que en obrir-se ocupa moltíssim, fet per bloquejar un servidor.
