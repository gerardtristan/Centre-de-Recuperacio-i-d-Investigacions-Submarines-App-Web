# ENC-182 (a) · Quants instructors calen, amb quina titulació i a qui s'avisa

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 31/12/2026 08:48 | 7ef8c926a | 1.703 unitàries i 74 de navegador, en local | [A comprovar] |

**En tres línies:** cada sessió diu quants instructors necessita, i el quadrant de la setmana busca només els que falten. Un curs del catàleg pot demanar una titulació d'instructor. En confirmar el quadrant s'avisa cada instructor, i les persones inscrites no reben cap correu.

## Què s'ha fet
- **Quants en calen:** les sessions que ja hi havia en demanen 1. El nombre es canvia amb la sessió i es copia en duplicar l'activitat i en fer sessions que es repeteixen. La fitxa de l'activitat i el quadrant diuen el mateix nombre.
- **El quadrant** no repeteix ningú a la mateixa sessió ni treu qui ja hi és. Si només en pot cobrir una part, diu quants en falten i per què. Si algú ha canviat la sessió mentrestant, no desa res.
- **La titulació d'instructor** neix buida a totes les fitxes i, buida, no es comprova. La posarà el responsable de cursos. Compleix qui té aquell nivell o un de més alt.
- **Els avisos** del quadrant van només als instructors. «Canvia qui la dona» continua avisant les persones inscrites.

Encàrrec: [ENC-182](../funcionalitats/encarrecs.md#enc-182), regla RN-M02-74 del [pla](../planning.md), [decisió 142](../decisions/142-respostes-del-propietari-del-31-12-2026.md).

## Decisions i perquè
- **Publicar un curs** continua demanant un sol instructor per sessió: la resposta parla del quadrant.
- **La comparació de nivells** és la mateixa que ja es feia servir per als inscrits. La titulació ha de ser verificada o d'un curs del club, com en el mode de bloqueig (P-1422).
- **Primer, que cap sessió no es quedi sense ningú;** després, el segon i el tercer instructor de cada una.

## Com se sap que funciona
`test_instructors_que_calen_enc182.py` i, al navegador, `test_quadrant_enc171.py`.

## Captures
![El quadrant diu quants instructors falten, 1280 px](captures/2026-12-31_0848_ENC-182a_quadrant-1280.png)
![El quadrant diu quants instructors falten, 390 px](captures/2026-12-31_0848_ENC-182a_quadrant-390.png)
![La sessió, amb quants instructors calen, 1280 px](captures/2026-12-31_0848_ENC-182a_sessio-1280.png)
![La sessió, amb quants instructors calen, 390 px](captures/2026-12-31_0848_ENC-182a_sessio-390.png)
![La fitxa del curs, amb la titulació d'instructor, 1280 px](captures/2026-12-31_0848_ENC-182a_fitxa-1280.png)
![La fitxa del curs, amb la titulació d'instructor, 390 px](captures/2026-12-31_0848_ENC-182a_fitxa-390.png)

*31/12/2026 08:48 (Europa/Madrid) · local, dades inventades · commit 7ef8c926a*
