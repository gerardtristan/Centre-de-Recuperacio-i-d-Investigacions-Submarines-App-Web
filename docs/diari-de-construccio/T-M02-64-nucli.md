# T-M02-64 (nucli) · Documents de recerca i l'Administrador per defecte a la P-386 i la P-504 (decisió 115; carril H)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 15:50 | 802ab97e, 7d800063 | 15 noves, 3 adaptades, 1 e2e nova | [A comprovar] |

**En tres línies:** la junta ja veu, a «Resultats ambientals», els documents de recerca que puja el responsable: un PDF amb títol i departament, desat xifrat, que s'obre amb registre i sense dir qui l'ha pujat. I l'Administrador ja pot editar, a més del Tresorer, els països de l'IBAN del mandat, el llindar de marge baix i els dies dels avisos dels ajuts, com diu la regla general «qui pot…».

## Què s'ha fet
- **Matriu** (`core/0099`): l'Administrador rep «Sí» a AJ5b-10 (VC-54, P-386) i als permisos d'editar VC-31, VC-36 i VC-37 (P-504). Només s'afegeix la seva cel·la: el Tresorer es queda i una cel·la que algú ja ha canviat a l'editor no es toca. Una versió nova de la matriu; el catàleg (`permission_catalog.py`) diu el mateix.
- **Tipus de fitxer** `research_document` (`core/0100`): xifrat, carpeta `recerca/`, només l'obre AC14 (també «Cons.») i el compte personal de qui l'ha pujat no.
- **Documents de recerca** (`ResearchDocument`, `activities/0029`; servei `research_documents.py`): pujar un PDF amb títol i departament actiu, amb registre; la consulta n'omple `documents` (títol, enllaç a la vista de fitxers privats, data i departament).
- **Pantalla** «Puja un document de recerca», AC14 amb edició; en desar, torna a la mateixa pantalla amb «Document desat.».

## Decisions i perquè
- **Qui els puja:** AC14 amb edició, el mateix permís que registra els resultats ambientals (P-922, configurable): la matriu no té cap rol per departament, i la regla general diu que és un permís editable amb l'Administrador per defecte.
- **Només PDF:** un document; una imatge porta metadades (lloc, càmera) que caldria netejar.
- **Xifrat i sense adreça signada**, com les fotos de les sortides: cada obertura queda al registre.

## Problemes trobats
- La pantalla nova no té entrada al menú: el menú és de DISSENY. Mentrestant és a `STANDALONE` a la prova del menú.
- «Resultats ambientals» no mostra missatges: en desar, la pantalla de pujar torna a si mateixa amb «Document desat.» i un enllaç a la consulta.
- La prova de les carpetes de la P-900 comparava `KIND_PREFIXES` amb les carpetes que movia la migració `core/0097`: el tipus nou neix amb la seva carpeta i no té res a moure.

## Com se sap que funciona
- `test_research_documents_545.py`: AC14 puja el PDF (xifrat, carpeta pròpia, registre); la junta el veu a la consulta sense cap persona i l'obre amb registre, però no en pot pujar; sense AC14, 404; una imatge, un títol buit o un departament inactiu es rebutgen; si la llista falla, la pàgina avisa.
- `test_administrator_default_115.py` i `test_permissions_09.py`: l'Administrador i el Tresorer editen els quatre ajustos; la migració no toca una cel·la canviada i en desfer-se només treu les que ha creat.
- e2e `test_activitats_medi_ambient.py`: la responsable puja el document i el veu a la consulta.

## Evidències
Sortida de proves · commit 7d800063 · executada el 15/12/2026 en local (PostgreSQL 16): `6 passed` (documents de recerca), `29 passed` (matriu i carpetes) i, al navegador, `3 passed`.

![Pujar un document de recerca, 1280 px](captures/2026-12-15_1550_T-M02-64-nucli_document-de-recerca-1280.png)
*15/12/2026 15:50 (Europa/Madrid) · local, dades inventades · commit 7d800063*

![Pujar un document de recerca, 390 px](captures/2026-12-15_1550_T-M02-64-nucli_document-de-recerca-390.png)
*15/12/2026 15:50 (Europa/Madrid) · local, dades inventades · commit 7d800063*

![Resultats ambientals amb un document, 1280 px](captures/2026-12-15_1550_T-M02-64-nucli_resultats-amb-document-1280.png)
*15/12/2026 15:50 (Europa/Madrid) · local, dades inventades · commit 7d800063*

![Resultats ambientals amb un document, 390 px](captures/2026-12-15_1550_T-M02-64-nucli_resultats-amb-document-390.png)
*15/12/2026 15:50 (Europa/Madrid) · local, dades inventades · commit 7d800063*
