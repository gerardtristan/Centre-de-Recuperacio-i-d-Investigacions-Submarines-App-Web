# ENC-022b · Material típic per fitxa del catàleg o tipus de sortida

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 23:58 | 2868fe2d | 7 unitàries noves, 1 e2e nova | [A comprovar] |

**En tres línies:** les plantilles de material típic (C-80) existien al servei, però cap pantalla les deixava fer; per això el bloc «Material» de la inscripció (C-81) no sortia mai ([MAN-44](../funcionalitats/mancances.md)). Ara, a «Material → Material típic», es posa quantes peces de cada tipus fa servir un participant per fitxa del catàleg o per tipus de sortida, i una activitat nova la copia.

## Què s'ha fet
- Vista `apps/equipment/views_typical.py` i plantilles `templates/equipment/typical.html` i `typical_owner.html`: la llista de fitxes actives del catàleg i de tipus de sortida actius amb el seu material per participant, i la plantilla de cada un amb una quantitat per tipus de material actiu (0 o buit, cap).
- Rutes `material/material-tipic/` i `material/material-tipic/<fitxa|sortida>/<id>/`; entrada de menú «Material típic» al grup Material, després de «Cost d'ús» i de «Centres i tarifes», amb la plantilla com a filla. Text provisional per a DISSENY.
- Detall: [encàrrec ENC-022](../funcionalitats/encarrecs.md#enc-022), punt (b), i [M03](../planning.md#M03) (T-M03-06).

## Decisions i perquè
- **Un sol formulari per plantilla, amb tots els tipus:** és el que demana el servei (`typical.set_template_line`, una línia per tipus); només es criden els tipus que canvien, de manera que el registre no s'omple de canvis que no ho són, i tot va en una sola transacció.
- **Les activitats ja creades no canvien:** la còpia es fa en crear l'activitat (RN-M03-17); ho diu la pantalla.
- **Permisos:** MT5 per veure i per canviar (cap rol no el té de consulta); sense, «no trobat». El servei ho torna a comprovar.

## Problemes trobats
- Cap.

## Com se sap que funciona
- Primer la prova que falla: `test_typical_views.py` fallava (les rutes no existien).
- Proves de desar la plantilla (registre per línia) i que una sortida nova del tipus mostra el bloc «Material» a la inscripció del soci; de treure una línia amb 0 sense registrar les que no canvien; d'una quantitat de més de 100; d'un propietari que no existeix; i de «no trobat» sense MT5 (secretaria, junta i instructor).
- E2e `test_a_template_makes_the_enrolment_ask_for_material` a 1280, 390 i 320 px: el responsable de material posa el material típic d'«Immersió» i la inscripció d'una sortida nova pregunta «Porto el meu» o «Necessito» per a cada tipus.

## Evidències
- Captures: `captures/2026-12-21_2354_ENC-022b_material-tipic-1280.png` i `-390.png`; `..._plantilla-1280.png` i `-390.png`; `..._inscripcio-1280.png` i `-390.png`
  *21/12/2026 23:54 (Europa/Madrid) · local, dades inventades · commit 2868fe2d*
