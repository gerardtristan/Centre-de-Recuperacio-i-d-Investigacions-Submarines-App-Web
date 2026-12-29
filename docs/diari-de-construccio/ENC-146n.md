# ENC-146 (nucli) · Els fitxers que es poden adjuntar a un comentari

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 02:40 | 0c99b041 | 100 unitàries noves | [A comprovar] |

**En tres línies:** la plataforma ja sap obrir per dins un document de Word, PowerPoint, Excel o LibreOffice i comprovar que no porta macros ni cap programa amagat. Si en rebutja un, diu per què i què s'hi pot fer. Encara no es nota enlloc: ho farà servir el fil de comentaris de les activitats, que és la peça següent.

## Què s'ha fet
- **Comprovació dels documents** (`apps/core/office_files.py`). El paquet s'obre en memòria, sense desar res al disc, i ha de ser el que diu el nom. Es rebutgen les macros, els programes i objectes incrustats, els documents amb contrasenya o malmesos, un ZIP qualsevol i els que en desfer-se ocupen massa.
- **Tipus de fitxer privat nou** per als fitxers dels comentaris: xifrat, amb carpeta pròpia i sempre a descarregar, també les imatges. Ningú no l'obre fins que hi hagi la pantalla.
- **A les pantalles d'avui no canvia res:** els formats nous només entren on el codi els demana.

Encàrrec: [ENC-146](../plans/millores-2026-12/lot-e.md#enc-146) (decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)).

## Decisions i perquè
- **Els límits són al codi, no a «Ajustos»:** 5.000 parts, 100 MB desfets i 100 vegades la mida del fitxer. Protegeixen el servidor; no són una regla del club.
- **Un gràfic s'admet.** Porta un full de càlcul a dins, que es comprova igual. Un objecte binari, no.
- **L'ajust dels formats actius queda pendent:** no hi ha cap tipus d'ajust per triar més d'una opció d'una llista.

## Problemes trobats
- Un CSV de més de 64 KB es podia rebutjar si el tall queia al mig d'una lletra amb accent. Corregit, amb la prova.
- L'encàrrec admet fotos HEIC i demana treure'n la ubicació, però no hi ha res que ho sàpiga fer: [P-1304](../decisions/pendents.md).

## Com se sap que funciona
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
  $ pytest -m e2e (entrada, despeses, ajuts i fotos)
  12 passed
  ```

## Termes nous
- **Bomba ZIP:** un fitxer comprimit molt petit que en obrir-se ocupa moltíssim, fet per bloquejar un servidor.
