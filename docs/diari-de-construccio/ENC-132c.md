# ENC-132 (c) · «Mode consulta»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 08:46 | 5bd4f2db | 2.550 unitàries i 36 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** quan un compte pot mirar una pantalla però no hi pot canviar res, ara ho diu a dalt i diu quins rols sí que poden. Abans, la persona veia una pantalla sense botons i no sabia si era un error. És la part (c) de l'[ENC-132](../plans/millores-2026-12/lot-g.md#enc-132).

## Què s'ha fet
- **Una sola etiqueta**, `{% mode_consulta %}`, a 36 pantalles, amb la peça «Mode consulta» de l'ENC-119. Una sola taula diu quin permís obre cada pantalla i quins hi fan canvis.
- **Els rols surten de la matriu de permisos vigent**, també si l'administrador l'ha canviada. Mai no hi surt cap nom de persona.
- **Han marxat dues frases** que deien el mateix només a mitges («Pots veure aquest valor, però no canviar-lo.» i la dels tipus de soci). La de la conciliació queda per a qui pot excloure línies però no conciliar.

## Decisions i perquè
- **Surt només si el compte no pot fer cap de les accions de la pantalla.** Amb una de sola ja no és «consulta».
- **Un rol que podria canviar coses però no pot obrir la pantalla no s'anomena:** no serviria de res demanar-l'hi. Tampoc els rols del mateix compte.
- **Una activitat o un ajut d'una altra persona compten a part:** el responsable de cursos veu l'etiqueta al marge d'una activitat que no porta, i no a les seves.
- **L'etiqueta no és el control.** El servidor continua comprovant cada permís.

## Problemes trobats
- **La peça viu al mòdul de socis**, al costat de les etiquetes de la fitxa, tot i que serveix per a tots. El lloc natural seria el nucli.
- **On ningú no pot canviar res no surt:** als informes o al registre, «no pots canviar-hi res» faria pensar que algú sí que pot.
- **Tres proves de «Devolucions» (ENC-106) no passen**, i tampoc a la branca de base (#1190): esperen el text d'abans del recompte. No són d'aquest canvi i no s'han tocat.

## Com se sap que funciona
- `apps/members/tests/test_mode_consulta_enc132.py` obre de debò les 36 pantalles amb el permís de mirar (surt, i diu qui) i, un per un, amb cada permís que hi fa canvis (no surt). També: dos rols, la matriu canviada, l'abast i que cap permís nou de consulta no quedi sense pantalla.
- Al navegador, `test_mode_consulta_enc132.py`: la conciliació i els preus de les llicències.

## Evidències
- Conciliació, [1280 px](captures/2026-12-28_0846_ENC-132c_conciliacio-consulta-1280.png) i [390 px](captures/2026-12-28_0846_ENC-132c_conciliacio-consulta-390.png); preus de llicència, [1280 px](captures/2026-12-28_0846_ENC-132c_preus-consulta-1280.png) i [390 px](captures/2026-12-28_0846_ENC-132c_preus-consulta-390.png).
  *28/12/2026 08:46 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 5bd4f2db*
- Sortida de proves · commit 5bd4f2db · executada el 28/12/2026 en local (PostgreSQL 16):
  ```
  3 failed, 2550 passed in 963.19s (0:16:03)     (pantalles tocades i veïnes; les 3, de la base)
  36 passed, 1 warning in 510.57s (0:08:30)      (navegador)
  ```
