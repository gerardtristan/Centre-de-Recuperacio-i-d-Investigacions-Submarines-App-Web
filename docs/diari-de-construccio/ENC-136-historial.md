# ENC-136 (complement) · L'historial d'altes, amb el nom

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 18:22 | cfbeb581 | 8 unitàries i 1 de navegador noves, més les dels fitxers tocats | [A comprovar] |

**En tres línies:** una alta ja resolta no deia de qui era. Ara ensenya el nom, i «Altes pendents» té una segona pestanya, «Historial», amb totes les aprovades i rebutjades, la més recent primer. S'hi pot buscar un nom, filtrar per dates i ordenar per columnes.

## Què s'ha fet
- **La fitxa d'una alta resolta** porta el nom al títol i a l'encapçalament, a més de l'estat, qui l'ha resolta i quan, el motiu, el tipus demanat i, amb el permís de veure els socis (P4), el número de soci ([especificació](../plans/millores-2026-12/lot-c.md#enc-136)).
- **Dues pestanyes a «Altes pendents»:** «Per respondre», amb el nombre, i «Historial». La segona fa servir el servei comú de llistats de l'[ENC-120](ENC-120.md).
- **De cada fila es va a dos llocs:** el nom porta a la fitxa del soci, si n'és i el compte la pot obrir; «Veure l'alta», a la de l'alta.

## Decisions i perquè
- **El nom hi surt perquè ho ha demanat el propietari** ([decisió 135](../decisions/135-respostes-del-propietari-del-27-12-2026.md), P-1290), que corregeix l'opció construïda abans. El naixement, el document, l'adreça, el contacte i els textos acceptats continuen sense sortir-hi.
- **El permís no canvia.** Veu l'historial qui ja podia veure les altes (P3a). Sense P4, ni hi ha la columna del número ni es pot endevinar cercant-lo.
- **Una persona anonimitzada** hi surt amb la referència «A-NNNN», sense el número de soci, i cap cerca no la troba.
- **La pestanya que es desa al navegador** continua dient «Alta» i el número, mai el nom (P-96), i el text buscat no surt a cap adreça.
- **Les cancel·lades no hi surten:** la decisió parla d'aprovades i rebutjades. La seva fitxa es pot obrir igualment.

## Problemes trobats
- **La fila sencera no podia portar a l'alta.** La capa que fa clicable tota la fila tapa l'enllaç del nom. Hi ha un botó, «Veure l'alta».
- **Amb dues files de pestanyes, a 1280 px ja no hi cabien vuit altes** ([ENC-124](../plans/millores-2026-12/lot-a.md#enc-124)): ho va dir la seva prova al navegador. Les dues tires van de costat i, al mòbil, una sota l'altra.
- **Les dues pestanyes comparteixen el nom de la ruta**, perquè el menú marqui la mateixa entrada i la taula de permisos en declari un de sol. L'ordre de les dues rutes importa, i una prova el comprova.

## Revisió independent (27/12/2026)
Cap error que n'aturi la fusió. S'hi han afegit:
- **Un avís a la fitxa resolta** si el document ja era d'una altra persona: el nom és el d'aquella persona, no el que va escriure qui va enviar l'alta. La fitxa pendent ja ho deia.
- **Proves de tres coses que ja funcionaven i cap prova no vigilava:** les baixes i els canvis de tipus no surten a l'historial, una readmissió rebutjada no porta el número de soci i el navegador no desa la pàgina.

## Com se sap que funciona
- `test_altes_historial_p1290.py`: les pestanyes i el nombre, l'ordre, la cerca (nom i número), les dates, l'estat, el President sense P4, qui no té P3a, una persona anonimitzada, les pàgines i les consultes.
- `test_alta_fitxa_enc136.py`: la fitxa resolta amb el nom i sense cap altra dada.
- Al navegador: de «Per respondre» a l'historial, una cerca, la fitxa del soci, la de l'alta i tornar.

## Evidències
- «Per respondre», [1280 px](captures/2026-12-27_1816_ENC-136_per-respondre-1280.png); «Historial», [1280 px](captures/2026-12-27_1816_ENC-136_historial-1280.png) i [390 px](captures/2026-12-27_1816_ENC-136_historial-390.png); la fitxa d'una alta aprovada, [1280 px](captures/2026-12-27_1816_ENC-136_fitxa-aprovada-1280.png) i [390 px](captures/2026-12-27_1816_ENC-136_fitxa-aprovada-390.png).
  *27/12/2026 18:25 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit cfbeb581*
- Sortida de proves · commit 0656e556 · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/members/tests/test_deposito.py …/test_altes_historial_p1290.py …/test_alta_fitxa_enc136.py
  31 passed
  $ pytest -m e2e (11 fitxers: altes, fitxa, accessibilitat, edició, terminis, importació…)
  30 passed
  ```

## Termes nous
Cap.
