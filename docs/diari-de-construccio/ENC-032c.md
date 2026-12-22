# ENC-032 (c) · El registre dels ajuts, els documents de les despeses lligades i tres arranjaments

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 21:20 | d8c29f83 | 28 casos unitaris nous i 3 e2e noves; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** el tresorer pot consultar qui ha fet què amb els ajuts, sense veure el registre de la resta de la plataforma. La junta obre la factura i el comprovant de les despeses lligades a un ajut des de la mateixa sol·licitud, i cap altre. I una activitat cancel·lada no desapareix de la llista de material fins que torna tot el que s'havia lliurat.

## Què s'ha fet
És la tercera part de la MAN-36 (permisos de la matriu que ningú no comprovava), sense canviar cap cel·la de la matriu.
- **El registre dels ajuts (AJ11):** un botó a «Ajuts» porta al registre d'activitat de sempre, però només amb les accions dels ajuts i sense la columna de l'adreça IP. Les accions hi surten en paraules.
- **Els documents d'una despesa lligada (C5):** la taula «Despeses lligades» té la columna «Documents» per al tresorer i la junta. Cada obertura queda al registre, com fins ara.
- **Un doble clic a l'ingrés d'un ajut** ja no fa dos ingressos: el formulari porta una clau única, com el d'«Altres ingressos».
- **Una factura només es fa si el càrrec continua pagat** quan l'avís del pagament arriba al mòdul de facturació. La facturació continua apagada.
- **Material d'una activitat cancel·lada:** l'activitat continua a «Material dels participants» mentre hi ha material lliurat. «Avisa el centre» només surt si el centre tenia la llista.

## Decisions i perquè
- **La junta només obre els documents de les despeses lligades ara a un ajut.** La norma (051) diu que els documents els obren el tresorer i la junta, però no de quines despeses. S'ha triat l'opció més prudent i la pregunta és al tauler (P-1083).
- **El permís del fitxer ja no és prou.** Per obrir una factura o un comprovant cal C5 i, a més, poder veure la despesa: des de les despeses (MG1 o MG2) o des de l'ajut (AJ7). Ho comprova la vista del fitxer; amagar l'enllaç no és cap control.
- **L'abast del registre s'aplica abans dels filtres.** Per això canviar l'adreça de la pàgina no ensenya cap entrada d'un altre mòdul, ni tan sols als desplegables.

## Problemes trobats
- **La junta podia obrir qualsevol factura si en sabia l'adreça.** Cap pantalla no li donava, i l'adreça és un identificador llarg que no s'endevina, però el servidor no ho impedia.
- **No n'hi havia prou de tornar a posar l'activitat a la llista:** a dins, la taula només tenia els participants confirmats i, en cancel·lar-la, ningú no ho és. Ara també hi surt qui encara té material, amb l'estat de la inscripció. Passa igual si només cancel·la una persona.
- **No tocat:** al registre, els valors d'abans i de després surten amb el codi intern («submitted», «granted»), com a la resta del registre.
- **No tocat:** qui només té AJ11 arriba al registre des d'«Ajuts»; l'entrada del menú «Registre d'activitat» continua per a M6 i P20.

## Com se sap que funciona
- Amb el codi d'abans fallaven 23 casos nous; ara passen tots.
- Una prova recorre 11 maneres de canviar l'adreça del registre (acció, tipus, identificador, compte, dates i pàgina): sempre surt només l'entrada dels ajuts.
- Una prova comprova que la junta rep «no trobat» amb la factura, el comprovant i la còpia emmascarada d'una despesa sense ajut, i que el tresorer els continua obrint.

## Evidències
- Documents d'una despesa lligada: ![1280](captures/2026-12-22_2120_ENC-032c_documents-despesa-1280.png) ![390](captures/2026-12-22_2120_ENC-032c_documents-despesa-390.png)
- «Ajuts» amb el botó del registre: ![1280](captures/2026-12-22_2120_ENC-032c_ajuts-1280.png) ![390](captures/2026-12-22_2120_ENC-032c_ajuts-390.png)
- El registre dels ajuts: ![1280](captures/2026-12-22_2120_ENC-032c_registre-ajuts-1280.png) ![390](captures/2026-12-22_2120_ENC-032c_registre-ajuts-390.png)
- Material per retornar d'una activitat cancel·lada: ![1280](captures/2026-12-22_2120_ENC-032c_material-per-retornar-1280.png) ![390](captures/2026-12-22_2120_ENC-032c_material-per-retornar-390.png)
- Sortida de proves · commit d8c29f83 · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (registre, ajuts, despeses, fitxers, facturació, material i permisos)
  tots passen
  $ pytest -q -m e2e (despeses d'un ajut i material)
  11 passed
  ```

## Termes nous
- **AJ11, C5:** codis de la matriu de permisos. AJ11 és consultar el registre dels ajuts; C5, obrir factures i comprovants.
