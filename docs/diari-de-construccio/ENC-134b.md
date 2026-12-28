# ENC-134 (b) · Les pantalles dels documents d'una llicència

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 17:31 | a5f4fc56 | 768 unitàries i 18 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** el soci ja pot pujar, obrir i retirar els documents de la seva llicència, i la secretaria els té a mà des del llistat i des de la fitxa del soci. Si un tràmit demana la còpia del DNI, la pantalla diu que falta, per a què serveix i quan s'esborra. Ara no la demana cap tipus de llicència.

## Què s'ha fet
- **Una pàgina de documents per a cada llicència** ([especificació](../plans/millores-2026-12/lot-d.md#enc-134), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md), [RN-M06-29](../planning.md#M06-7-regles)), la mateixa per al soci i per a l'administració.
- **La fitxa del soci** té la secció «Documents de les llicències».
- **«Tipus i preus de llicència»** diu quins tipus demanen la còpia del DNI, i s'hi creen, es reanomenen i es desactiven els tipus de document.
- **Homologacions:** el mateix avís, només amb l'ajust encès. Ara és apagat.

## Decisions i perquè
- **Pàgina pròpia, i no una secció:** l'especificació parlava de la fitxa de la llicència, i a l'administració no n'hi ha cap.
- **10 documents per llicència i 2 fotos del DNI** ([P-1284](../decisions/pendents.md)): un topall perquè cap compte no ompli l'emmagatzematge.
- **El tipus «Document d'identitat» no es canvia ni es desactiva:** un tràmit demanaria un document que ningú no pot pujar.

## Problemes trobats
- Una foto molt gran podia ocupar 1 GB de memòria encara que es desés reduïda. Ara la mida es mira abans de llegir-la.
- Una foto apaïsada normal de mòbil es rebutjava per massa gran. Ara es redueix i hi entra. Les dues tenen una prova que abans fallava.
- La pàgina deia que els fitxers s'esborren 12 mesos després de caducar la llicència, i per a la còpia del DNI no és cert: ara diu les dues coses.
- La revisió hi va trobar retocs (commit 93f0ea6e): qui no pot obrir el DNI ja no sap si falta; un cop enviat el tràmit a la federació, l'avís desapareix; i un codi inventat a l'adreça ja no fa caure la pàgina.

## Com se sap que funciona
- Al navegador, el camí sencer: es marca el tipus, el soci puja el DNI, la secretaria l'obre amb la marca d'aigua, la llicència queda vigent i el fitxer ja no hi és.
- Un altre soci rep «no trobat», i qui no té el permís no veu cap document a la fitxa.
- Cap text d'aquestes pantalles no parla de salut.
- Encara no s'ha provat amb un iPhone ni amb l'emmagatzematge de producció.

## Evidències
- El soci: [falta la còpia del DNI](captures/2026-12-28_1730_ENC-134b_falta-dni-390.png) i [una homologació, amb l'ajust encès](captures/2026-12-28_1730_ENC-134b_titulacions-390.png), a 390 px.
- L'administració, a 1280 px: [els documents d'una llicència](captures/2026-12-28_1730_ENC-134b_documents-administracio-1280.png) i [la fitxa del soci](captures/2026-12-28_1730_ENC-134b_fitxa-soci-1280.png).
  *28/12/2026 17:30 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit a5f4fc56*
- [El catàleg](captures/2026-12-28_1750_ENC-134b_cataleg-1280.png), a 1280 px, amb l'avís de les còpies que s'esborraran.
  *28/12/2026 17:50 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 93f0ea6e*
- Sortida de proves · executada el 28/12/2026 en local (PostgreSQL 16), sobre b0b998fa; les de documents, repetides a a5f4fc56:
  ```
  $ pytest -q -n 2 (llicències, homologacions, registre, vistes prèvies i pantalles tocades)
  768 passed
  $ pytest -m e2e (documents, llicències i homologacions)
  18 passed
  ```
  Després dels retocs (commit 93f0ea6e): 1.696 unitàries i 20 de navegador, en verd.
- Fragment de codi: `apps/licences/documents.py · commit a5f4fc56 · 28/12/2026`
  ```python
  if source.width * source.height > MAX_SOURCE_PIXELS:
      raise Image.DecompressionBombError
  ```

## Termes nous
Cap.
