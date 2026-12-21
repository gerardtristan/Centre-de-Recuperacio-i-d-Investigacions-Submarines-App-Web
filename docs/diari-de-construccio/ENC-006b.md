# ENC-006b · Material dels participants d'una activitat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 23:56 | 99634068 | 7 unitàries noves, 1 e2e nova | [A comprovar] |

**En tres línies:** assignar, lliurar i retornar material (T-M03-08, 09 i 12) només es podia fer pels serveis. Ara «Material → Material dels participants» llista les activitats amb material per gestionar i, a cada una, el material de cada participant confirmat al costat del que va dir que necessitava, amb «Assigna», «Lliura», «Retorna» i «No s'ha fet servir».

## Què s'ha fet
- Vistes `apps/equipment/views_assignments.py`: la llista d'activitats (les que no han acabat i les que encara tenen material previst o lliurat) i la pantalla d'una activitat, amb el formulari d'assignar i els botons de cada assignació. Tot passa pels serveis `assignments` i `handover`.
- Plantilles `templates/equipment/assignments.html`, `activity_assignments.html` i `_assignment_status.html`: només components que ja existien.
- Menú: entrada «Material dels participants» al grup «Material», amb MT7 (text i lloc provisionals per a DISSENY).
- Detall: [encàrrec ENC-006](../funcionalitats/encarrecs.md#enc-006), punt (b), i [M03](../planning.md#M03).

## Decisions i perquè
- **Permisos per objecte:** veure la pantalla és MT7 per a l'activitat; assignar, lliurar i retornar, MT6; «No s'ha fet servir», MT10. L'instructor, amb l'abast «les seves sessions», només veu i toca les activitats on fa classe. Els serveis ho tornen a comprovar.
- **La peça ocupada:** el selector només ofereix les peces lliures aquells dies, però la validació n'accepta qualsevol que no sigui de baixa, perquè si dues persones assignen alhora (o la pàgina és vella), el servei rebutgi la segona i la pantalla digui «Aquesta peça ja és assignada aquells dies.» (RN-M03-02, garantida per la base de dades).
- **Cap import:** el cost i el marge són de MT12 (informes). El càrrec del lloguer al participant continua darrere del seu interruptor, apagat (P-531).
- **Fora d'aquesta PR:** assignar per a una sola sessió de reforç i cancel·lar una assignació (amb motiu). Els serveis ja ho fan; no eren a l'encàrrec.

## Problemes trobats
- El formulari enviava a «#assigna»: després de desar, el navegador tornava a aquell punt i la capçalera fixa de la taula tapava la fila a la captura (com a l'ENC-009a). Sense l'àncora, la pàgina torna a dalt.

## Com se sap que funciona
- Primer la prova que falla: `test_assignment_views.py` fallava (la ruta no existia).
- Proves de l'assignació del club, el lliurament i el retorn a revisió (amb el registre de l'estat anterior), de la peça ocupada els mateixos dies, del llogat sense centre i amb centre (sense càrrec), del propi, de «no fet servir», d'una assignació d'una altra activitat («no trobat»), de l'instructor (només la seva activitat) i de «no trobat» sense MT7 (secretaria i junta).
- E2e `test_the_keeper_assigns_delivers_and_returns` a 1280, 390 i 320 px.

## Evidències
- Captura: `captures/2026-12-20_2356_ENC-006b_material-participants-1280.png` i `-390.png`
  *20/12/2026 23:56 (Europa/Madrid) · local, dades inventades · commit 99634068*
