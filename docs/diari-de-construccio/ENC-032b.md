# ENC-032 (b) · La llicència dels participants, el lloguer puntual i «avisa el centre»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 21:00 | 26177ec6 | 8 unitàries noves i 2 d'adaptades; 2 e2e noves i una d'ampliada; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** a la llista de participants, el responsable de l'activitat ja veu si una llicència està en tràmit, i qui no té el permís no en veu res. Un instructor pot apuntar un lloguer fet al moment, amb el que ha cobrat el centre. I si es cancel·la una activitat i el centre ja tenia la llista de material, la plataforma diu que cal avisar-lo.

## Què s'ha fet
És la primera part de la MAN-36 (permisos de la matriu que ningú no comprovava), sense canviar cap cel·la de la matriu.
- **Llicència dels participants (LC10; RN-M06-22):** «Participants», el seu CSV i «Passar llista» la demanen al mòdul de llicències, que decideix què veu cadascú. L'instructor: sí o no. El responsable de l'activitat, el President i l'Administrador: «Vigent», «En tràmit», «Pendent de confirmar» o «No». Sense LC10, cap columna.
- **Lloguer puntual (MT6b; CA-M03-20):** el formulari «Assigna material» té «Cost del centre» per a qui té MT6b. El preu per al participant surt de la tarifa i es veu amb C4. El registre guarda el cost escrit i el de la tarifa.
- **Avisa el centre (RN-M03-22; CA-M03-22):** l'avís surt a la llista de lloguer. L'activitat cancel·lada continua a «Material dels participants» fins que passa la data.
- **Preguntes al tauler:** P-1080 (qui obre la llista de participants), P-1081 (AC17 no fa res) i P-1082 (RN-M03-21 i el codi no diuen el mateix).

## Decisions i perquè
- **Un cost de zero és un cost.** Deixar el camp en blanc vol dir «el de la tarifa»; escriure 0 vol dir que el centre no ha cobrat res.
- **MT6 i MT6b es comproven per separat.** Amb un de sol, el formulari només ofereix el que aquell permís deixa fer.
- **El cost no es torna a ensenyar a la pantalla:** el cost i el marge són de MT12, que l'instructor no té.
- **DB2 («accions des del dashboard») es deixa com és:** RN-M08-06, aprovada, diu que el dashboard no té accions, i el pla diu que DB2 es reserva a la matriu per si se n'afegeix alguna.
- **El senyal `activity_done` es deixa com és:** cap regla numerada demana un pas automàtic quan s'acaba una activitat. Les quantitats reals s'apunten a mà (MT10) i el material pendent ja impedeix tancar-la.

## Problemes trobats
- **Un responsable de cursos que no és el responsable d'aquella activitat ja no veu la llicència a «Passar llista».** Abans sí. És el que diu la cel·la de LC10 («les seves activitats»), però es nota.
- Una persona que és instructora i responsable de cursos alhora té l'abast «les seves activitats»: si fa classe en una activitat d'un altre responsable, tampoc no hi veu la llicència.
- La columna nova partia el preu en dues línies a 1280 px; ara l'import no es parteix.
- **No tocat:** una activitat cancel·lada amb material lliurat i cap llista enviada no surt a «Material dels participants», encara que s'hagi de retornar.
- **No tocat:** el lloguer puntual sense tarifa es rebutja. El pla vol que quedi «sense preu per a l'alumne» [A validar: responsable de material].
- **No tocat:** no hi ha cap botó per dir que el centre ja està avisat; la regla no el demana.

## Com se sap que funciona
- Amb el codi d'abans fallaven les 8 proves noves i les 2 adaptades; ara passen.
- Una prova treu LC10 a l'instructor, com ho faria l'administrador des de l'app, i la columna desapareix.

## Evidències
- «Participants»: ![1280](captures/2026-12-22_2100_ENC-032b_participants-llicencia-1280.png) ![390](captures/2026-12-22_2100_ENC-032b_participants-llicencia-390.png)
- «Passar llista»: ![1280](captures/2026-12-22_2100_ENC-032b_passar-llista-1280.png) ![390](captures/2026-12-22_2100_ENC-032b_passar-llista-390.png)
- Lloguer puntual: ![1280](captures/2026-12-22_2100_ENC-032b_lloguer-puntual-1280.png) ![390](captures/2026-12-22_2100_ENC-032b_lloguer-puntual-390.png)
- «Material dels participants» amb una activitat cancel·lada: ![1280](captures/2026-12-22_2100_ENC-032b_material-llistat-1280.png) ![390](captures/2026-12-22_2100_ENC-032b_material-llistat-390.png)
- «Avisa el centre»: ![1280](captures/2026-12-22_2100_ENC-032b_avisa-centre-1280.png) ![390](captures/2026-12-22_2100_ENC-032b_avisa-centre-390.png)
- Sortida de proves · commit 26177ec6 · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (participants, passar llista, llicències, assignacions, lloguer i tancament)
  113 passed
  $ pytest -q -m e2e (material, centres, passar llista, requisits, fitxa del participant i llista d'espera)
  tots passen; un va esgotar el temps a l'entrada amb el disc ocupat i, repetit sol, passa
  ```

## Termes nous
- **Lloguer puntual:** material que es lloga a un centre al moment, fora de la llista que s'hi envia abans.
