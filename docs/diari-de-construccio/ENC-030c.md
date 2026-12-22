# ENC-030 (c) · Cap bloc de la web que es pot afegir deixa de sortir

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 20:37 | b9cfb4ac | 12 unitàries noves + 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** a l'editor de la web es podien afegir blocs que després no sortien enlloc, com «Fitxer». Ara «Fitxer» es pinta, com un enllaç per baixar el PDF. Un bloc amb l'interruptor apagat no es pot afegir.

## Què s'ha fet
- `apps/website/render.py`: el bloc «Fitxer» surt a la web, només amb els PDF encesos (`website.pdf_uploads_enabled`).
- L'editor només ofereix els blocs que ara sortirien: el butlletí, el contacte, el vídeo i el fitxer hi són quan el seu interruptor és encès. El servidor ho torna a comprovar.
- El camp «Fitxer (PDF)» és una llista amb els PDF de la biblioteca. Abans calia escriure'n la clau.
- El revisor de qualitat avisa si a la pàgina hi ha un bloc que no surt perquè el seu interruptor és apagat.

## Decisions i perquè
- **Un PDF depèn del seu interruptor, no del de les fotos.** Abans, amb els PDF encesos i les fotos apagades, l'enllaç hauria donat «no trobat». Amb els PDF apagats, cap PDF no se serveix ([P-691](../decisions/pendents.md), encara oberta).
- **Els blocs de fotos sí que es poden afegir amb les fotos apagades.** Les pàgines es preparen abans d'encendre-les. El revisor avisa que no surten.
- **La secció continua com deia la [P-682](../decisions/pendents.md) (A):** no s'afegeix des de l'editor. Ara tampoc si algú envia la petició a mà. Una que ja hi sigui es pinta igual.
- **Un bloc que ja hi era no es perd** si s'apaga l'interruptor: es conserva i torna a sortir en encendre'l.

## Com se sap que funciona
- `test_blocs_pintats_enc030.py`: cada tipus amb l'interruptor apagat i encès; tots els blocs que es poden afegir surten quan s'omplen; un PDF retirat deixa de sortir. Onze de les dotze fallen amb el codi d'abans; l'altra comprova que una foto continua sense servir-se amb les fotos apagades.
- e2e a `test_editor_web.py`: es tria un PDF, es publica i es baixa des de la web.

## Evidències
- L'editor: ![1280](captures/2026-12-22_2037_ENC-030c_editor-fitxer-1280.png) ![390](captures/2026-12-22_2037_ENC-030c_editor-fitxer-390.png)
- La web: ![1280](captures/2026-12-22_2037_ENC-030c_web-fitxer-1280.png) ![390](captures/2026-12-22_2037_ENC-030c_web-fitxer-390.png)
  *22/12/2026 (Europa/Madrid) · local, dades inventades · commit b9cfb4ac*

## Termes nous
- Cap.
