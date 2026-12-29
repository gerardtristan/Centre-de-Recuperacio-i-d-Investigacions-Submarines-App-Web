# ENC-146 (b) · Comentaris amb fitxers a «Impacte ambiental»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 10:31 | 9fa2da7f, 315803b0; després de la revisió, 58e215cb i 3d9d6fee | 4.468 unitàries i 20 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** a la pestanya «Impacte ambiental» d'una sortida ara s'hi pot escriure un comentari i adjuntar-hi fitxers: fotos, PDF, Word, PowerPoint, Excel i més. Serveix abans de la sortida, per repartir un plànol, i després, per desar-ne el material. Tot és intern i no surt a la web.

## Què s'ha fet
- **Un fil de comentaris** al costat dels resultats, amb qui ho ha escrit, el dia i els fitxers. Fins a 10 fitxers per comentari.
- **Si un fitxer no val, es diu quin i per què.** No es desa res a mitges i el text escrit no es perd.
- **Retirar un comentari** demana un motiu. Deixa de veure's i ningú no en pot tornar a obrir els fitxers, però no s'esborra res.
- **Els PDF que ja hi havia** surten al mateix fil. Ja no hi ha un formulari a part per pujar-ne.
- **Fora el botó «Resultats ambientals»** de la fitxa: la pestanya ja hi porta.

Encàrrec: [ENC-146](../plans/millores-2026-12/lot-e.md#enc-146) (decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)).

## Decisions i perquè
- **Qui gestiona l'activitat però no té accés als resultats** hi entra i només veu els comentaris: ni els resultats, ni les fotos, ni els documents d'abans.
- **La junta els llegeix i n'obre els fitxers,** però no hi escriu, com amb la resta de la pestanya.
- **El nom del fitxer només es veu al fil.** Pot portar el nom d'una persona, i per això no va al registre d'activitat ni al nom del fitxer que es baixa.
- **El límit de 10 fitxers va al codi,** com el dels documents d'una llicència: protegeix el servidor, no és una decisió del club.
- **Quan una persona demana les seves dades,** se li diu quins comentaris ha fet, però no el text, que pot parlar d'altres. És la pregunta [P-1335](../decisions/pendents.md).

## Problemes trobats
- **Alguns mòbils enganxen una segona foto o un vídeo al final d'un JPG,** i allà hi pot haver el lloc on s'ha fet. La neteja que ja teníem no hi arribava. Ara talla el fitxer on s'acaba la imatge, i també val per als carnets i les fotos de les sortides.
- **Quan un fitxer es rebutjava, el menú deixava de marcar «Activitats».** Vist a les captures i corregit.

## Després de la revisió de seguretat
- **Els fitxers es miren tots abans de desar-ne cap** i surten tots els errors alhora. Es pugen sense bloquejar l'activitat: abans, una inscripció s'hauria pogut esperar mentre pujaven fins a 100 MB. Si al final no es pot desar, els fitxers pujats s'esborren.
- **Cap text escrit no es perd:** ni un comentari ni un motiu de retirada que el servidor rebutja.
- **Tornar enrere i enviar uns altres fitxers** en fa un altre comentari. Abans deia «Comentari publicat.» i no els desava.
- **D'un document de Word, PowerPoint, Excel o LibreOffice se'n treu l'autor** de les propietats. El nom del fitxer i el que hi hagi escrit a dins es queden (P-1335).
- **Dos textos deien que un fitxer de la sortida surt a la llista del projecte,** i ja no és així. Corregits. Un document d'abans ara diu «Retira el document».

## Com se sap que funciona
- Cada criteri de l'encàrrec té la seva prova: macros, un programa disfressat de Word, un ZIP, el motiu en retirar, el registre de cada descàrrega, la consulta de la junta i l'esborrat de les dades de qui ha escrit.
- Una prova al navegador fa el camí sencer amb tres comptes: qui gestiona les sortides, la junta i la tresoreria.

## Evidències
- ![Abans de la sortida, sense comentaris, a 1280 px](captures/2026-12-29_0857_ENC-146c_abans-buida-1280.png)
- ![Abans de la sortida, sense comentaris, a 390 px](captures/2026-12-29_0857_ENC-146c_abans-buida-390.png)
- ![Amb comentaris i fitxers, a 1280 px](captures/2026-12-29_0857_ENC-146c_amb-comentaris-1280.png)
- ![Amb comentaris i fitxers, a 390 px](captures/2026-12-29_0857_ENC-146c_amb-comentaris-390.png)
- ![Un fitxer rebutjat, a 1280 px](captures/2026-12-29_0857_ENC-146c_fitxer-rebutjat-1280.png)
- ![Un fitxer rebutjat, a 390 px](captures/2026-12-29_0857_ENC-146c_fitxer-rebutjat-390.png)
- ![Retirar un comentari, a 1280 px](captures/2026-12-29_1029_ENC-146c_retira-1280.png)
- ![Retirar un comentari, a 390 px](captures/2026-12-29_1029_ENC-146c_retira-390.png)
- ![Un motiu massa llarg, a 1280 px](captures/2026-12-29_1029_ENC-146c_motiu-massa-llarg-1280.png)
- ![Un motiu massa llarg, a 390 px](captures/2026-12-29_1029_ENC-146c_motiu-massa-llarg-390.png)
- ![Només lectura, amb un compte de la junta, a 1280 px](captures/2026-12-29_0857_ENC-146c_nomes-lectura-1280.png)
- ![Només lectura, amb un compte de la junta, a 390 px](captures/2026-12-29_0857_ENC-146c_nomes-lectura-390.png)
- ![Només el fil, amb un compte de tresoreria, a 1280 px](captures/2026-12-29_0857_ENC-146c_nomes-fil-1280.png)
- ![Només el fil, amb un compte de tresoreria, a 390 px](captures/2026-12-29_0857_ENC-146c_nomes-fil-390.png)
  *29/12/2026 08:57 (Europa/Madrid) · entorn de proves, dades inventades · commit 315803b0 (les de retirar, 29/12/2026 10:29 · bc83a462)*
- Sortida de proves · commit 22fce064 (amb la correcció dels PDF a sobre) · executada el 29/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (activitats, llicències, web, plantilles, RGPD i fitxers)
  4468 passed
  $ pytest -m e2e (medi ambient, fotos, fil, carnets i inscripció)
  20 passed
  ```

## Termes nous
Cap.
