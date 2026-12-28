# ENC-132 (c) · «Mode consulta»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 09:59 | 285e35c8 | 1.384 unitàries i 31 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** quan un compte pot mirar una pantalla però no hi pot canviar res, ara ho diu a dalt i diu quins rols sí que poden. Abans, la persona veia una pantalla sense botons i no sabia si era un error. És la part (c) de l'[ENC-132](../plans/millores-2026-12/lot-g.md#enc-132).

## Què s'ha fet
- **Una sola etiqueta**, `{% mode_consulta %}`, a 36 pantalles, amb la peça «Mode consulta» de l'ENC-119. Una sola taula diu quin permís obre cada pantalla i quins hi fan canvis.
- **Els rols surten de la matriu de permisos vigent**, també si l'administrador l'ha canviada. Mai no hi surt cap nom de persona.
- **Han marxat dues frases** que deien el mateix només a mitges («Pots veure aquest valor, però no canviar-lo.» i la dels tipus de soci). La de la conciliació queda per a qui pot excloure línies però no conciliar.

## Decisions i perquè
- **Surt només si el compte no pot fer cap de les accions de la pantalla.** Amb una de sola ja no és «consulta».
- **Un rol que podria canviar coses però no pot obrir la pantalla no s'anomena:** no serviria de res demanar-l'hi. Tampoc els rols del mateix compte.
- **Una activitat o un ajut d'una altra persona compten a part:** el responsable de cursos veu l'etiqueta al marge d'una activitat que no porta, i no a les seves.
- **«Importa un extracte» també és un canvi:** qui el té a la conciliació no hi veu l'etiqueta.
- **Hi ha accions que demanen dos permisos alhora:** generar el paquet d'un ajut, o revocar un mandat. Amb un de sol, l'etiqueta surt.
- **L'etiqueta no és el control.** El servidor continua comprovant cada permís.

## Problemes trobats
- **La peça viu al mòdul de socis**, al costat de les etiquetes de la fitxa, tot i que serveix per a tots. El lloc natural seria el nucli.
- **On ningú no pot canviar res no surt:** als informes o al registre, «no pots canviar-hi res» faria pensar que algú sí que pot.
- **La revisió hi va trobar tres contradiccions.** El tresorer veia «Mode consulta» en sis ajustos de quotes que sí que pot canviar, perquè el permís és el de tota la família. A la conciliació sortia al costat d'«Importa un extracte». I a la justificació d'un ajut deia que l'administrador hi podia fer canvis, i no pot. Arreglat, cada cas amb la prova que fallava.

## Com se sap que funciona
- `apps/members/tests/test_mode_consulta_enc132.py` obre de debò les 36 pantalles amb el permís de mirar (surt, i diu qui) i, un per un, amb cada permís que hi fa canvis (no surt). També: dos rols, la matriu canviada, l'abast i que cap permís nou de consulta no quedi sense pantalla. I cada ajust, amb cada rol, contra el servei que decideix si es pot canviar.
- `apps/core/tests/test_demo_year.py`: amb les dades de demostració carregades, obre cada pantalla amb cada rol i amb tots els permisos menys els de la taula. Falla si l'etiqueta surt al costat d'un enllaç o d'un formulari que canvia res. Comprovat: si es treu un permís de la taula, falla i diu quin botó hi sobra.
- Al navegador, `test_mode_consulta_enc132.py`: la conciliació i els preus de les llicències.
- Després de la segona revisió: l'etiqueta surt també a la fitxa del soci amb un permís que allà no ensenya cap botó, i la guàrdia mira cada pantalla també amb la vista sencera. 75 proves en verd, amb les de les dades de demostració.

## Evidències
- Conciliació, [1280 px](captures/2026-12-28_0846_ENC-132c_conciliacio-consulta-1280.png) i [390 px](captures/2026-12-28_0846_ENC-132c_conciliacio-consulta-390.png); preus de llicència, [1280 px](captures/2026-12-28_0846_ENC-132c_preus-consulta-1280.png) i [390 px](captures/2026-12-28_0846_ENC-132c_preus-consulta-390.png).
  *28/12/2026 09:59 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 285e35c8*
- Sortida de proves · commit 285e35c8 · executada el 28/12/2026 en local (PostgreSQL 16):
  ```
  1384 passed in 381.91s (0:06:21)               (pantalles tocades i veïnes)
  1 passed, 19 deselected in 344.78s (0:05:44)   (dades de demostració, amb totes les pantalles)
  31 passed, 1 warning in 511.36s (0:08:31)      (navegador)
  ```
