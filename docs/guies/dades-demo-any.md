# Dades de demostració: dues temporades del C.R.I.S.

**Per a qui és:** per a qui vol veure la plataforma plena, com la d'un club de debò, i per a la càrrega, que en llegeix les taules. **Període:** de l'1/09/2024 al dia de la càrrega (D), i activitats futures fins a uns tres mesos després.

**Si només ho vols mirar, comença per la [«Volta guiada»](dades-demo-any-volta.md#21-volta-guiada):** diu amb quin compte has d'entrar, on has d'anar i què hi has de veure. Dura unes dues hores i es pot fer a trossos.

**Origen de cada dada.** «R» = real i pública (cartells i pàgines de cris1954.cat que ja són al repositori, `docs/web/contingut-cris1954/`). «I» = inventada. **Són sempre inventats**, encara que l'activitat sigui real: tots els noms de persones, els participants, els preus de les sortides i de les llicències, els resultats ambientals, les factures, els proveïdors, els ajuts i els saldos. Cap nom de ponent, autor, instructor ni soci real.

## Índex
La guia és partida en fitxers. Un apartat és a un sol fitxer.

- **Aquest fitxer:** 1 (com es carrega), 2 (contrasenya i accessos), 15 (què té per fer cada rol) i 16 (comprovacions finals).
- **[Volta guiada](dades-demo-any-volta.md):** 21 (la volta, perfil per perfil, i les millores de la decisió 134) i 22 (què no es pot veure i per què).
- **[Persones i quotes](dades-demo-any-persones.md):** 4 (socis), 5 (quotes i remeses), 6 (canvis, altes i baixes) i 7 (no socis).
- **[Activitats](dades-demo-any-activitats.md):** 3.2, 3.3, 3.5, 3.6 i 3.9 (catàlegs, llocs i festius), 8.1 i 8.3 (titulacions), 9 (cursos i especialitats), 10 (sortides, medi ambient, xerrades i trobades fetes) i 11 (activitats futures).
- **[Llicències](dades-demo-any-llicencies.md):** 3.7 (tipus i preus), 8.2 i 8.4 a 8.7 (llicències).
- **[Material](dades-demo-any-material.md):** 3.4 i 3.8 (centres, tarifes i costos) i 12 (inventari, revisions, llistes i lloguers).
- **[Diners](dades-demo-any-diners.md):** 3.1 (departaments) i 13 (despeses, ingressos, ajuts, voluntariat i períodes).
- **[Banc](dades-demo-any-banc.md):** 13.6 (caixa, banc i conciliació).
- **[Web](dades-demo-any-web.md):** 14 (notícies, butlletí, missatges, avisos, fotos i pàgines).
- **[Imatges](dades-demo-any-imatges.md):** 17 (il·lustracions) i 18 (documents de prova).
- **[Administració](dades-demo-any-administracio.md):** 19 (dreceres, pestanyes, ajustos i el que troba cada compte en entrar).
- **[Cobertura](dades-demo-any-cobertura.md):** 20 (cada funció del catàleg, amb les dades que la fan visible).

## 1. Com s'ha de carregar
1. **Ordre:** `python manage.py seed_demo_data --conjunt any` crea **només** aquest conjunt. Sense l'opció, l'ordre continua fent el conjunt d'ara (el que fan servir les proves). El portàtil (`deploy/proves/entrypoint.sh`) i l'entorn de proves passen a carregar `any`.
2. **Límits que no canvien:** només dins de `DEBUG` o de l'entorn de proves, només amb la base buida, mai a producció.
3. **Historial de debò:** les dades es creen **amb els serveis de l'app** (alta, aprovació, càrrec, pagament, inscripció, avaluació, tancament…) i **per ordre cronològic**, amb el rellotge simulat al dia i l'hora de cada fet (totes les apps llegeixen l'hora amb el mòdul `django.utils.timezone`). Així el registre d'activitat, els moviments, els carnets, les renovacions i els avisos queden amb la data que toca. Si un servei no permet un fet del passat, es crea el registre directament amb la data correcta.
4. **Orquestració:** ajunta tots els fets d'aquest document en una sola llista, ordena-la per data i hora i executa-la. Els processos diaris (generar quotes, tancar inscripcions, aplicar baixes) es passen un cop per setmana simulada, no cada dia.
5. **Qui fa cada fet:** altes, titulacions i baixes, `secretaria-demo`; diners, `tresorer-demo` (la devolució d'un càrrec seu, `admin-demo`: [P-1274](../decisions/pendents.md)); activitats i inscripcions presencials, `cursos-demo`; material, `material-demo`; assistència i avaluacions, l'instructor de la sessió; web, `comunicacio-demo`; ajustos i permisos, `admin-demo`.
6. **Correus de l'historial:** no s'envien. Queden com a enviats amb la seva data. Per això a la bústia de proves només hi arriben els d'ara endavant. Els avisos de la campana de més de 30 dies queden llegits.
7. **Hora per defecte** quan no n'hi ha: 18:00.
8. **Quant triga:** només es carrega una vegada. En un portàtil de 4 GB s'accepten fins a 45 minuts; mentre carrega, diu per quin mes va i quants fets porta. Les imatges (156 il·lustracions i les fotos de la web del club) ja són al repositori, reduïdes; els documents (40, d'una pàgina, tots amb «Document de prova») els fa la mateixa càrrega.
9. **Resultat repetible:** sense atzar. Els títols **no** porten «(prova)».
10. Si un camp, rol o tipus d'aquest document no existeix a l'app, tria l'equivalent més proper, i continua. No s'afegeix cap funció nova per encabir una dada.

## 2. Contrasenya i accessos
- **Una sola contrasenya per a tothom** (socis, administració, junta i instructors), curta. Es llegeix de la variable `DEMO_PASSWORD`; si no hi és, es fa servir `contrasenya-de-proves-1954`, com ara.
- El valor curt **no s'escriu al repositori**, que és públic. `arrenca.ps1` el demana el primer cop, el desa a `deploy/proves/local/demo.env` (ja ignorat per git) i l'ensenya al final, amb la llista d'usuaris d'administració.
- La càrrega posa la contrasenya directament; el mínim de 12 caràcters dels formularis no es toca.
- L'administració continua demanant el codi de doble factor, amb un **únic secret de proves per a tots** els comptes, com ara.
- Tots els comptes queden actius i amb el correu verificat. Textos legals acceptats a la data d'alta.

### 2.1 Administració i gestors (entrada `/gestio/entrar/`)
| Usuari | Persona (núm. de soci) | Rol | Per provar |
|---|---|---|---|
| `admin-demo` | Marc Riera Soler (110) | Administrador | Tot: permisos, ajustos, comptes |
| `secretaria-demo` | Montserrat Vila Puig (106) | Secretaria | Altes, socis, titulacions, baixes |
| `tresorer-demo` | Joan Serra Camps (104) | Tresorer | Quotes, remeses, despeses, conciliació, ajuts |
| `president-demo` | Teresa Roca Vidal (101) | President | Quadre de la junta (sense usuaris ni permisos) |
| `junta-demo` | Ramon Pujol Serra (102) | Junta | El que veu un vocal de la junta |
| `cursos-demo` | Anna Costa Mir (109) | Responsable de cursos i sortides | Catàleg, activitats, inscripcions, llista d'espera |
| `material-demo` | Albert Font Casals (108) | Responsable de material | Inventari, revisions, assignacions, lloguers |
| `instructor-demo` | Sergi Mas Oliver (105) | Instructor | Sessions pròpies, assistència, avaluacions |
| `instructor2-demo` | Núria Coll Bru (107) | Instructor | Segon instructor, amb altres sessions |
| `instructor3-demo` | David Rius Pons (112) | Instructor | Tercer instructor, amb altres sessions |
| `historia-demo` | Francesc Bosch Planas (103) | Departament d'Història | Xerrades i contingut d'història |
| `comunicacio-demo` | Laia Prats Sala (111) | Responsable de comunicació | Web, notícies, butlletí, missatges |

Cada una d'aquestes persones té, a més, el compte personal de soci amb el seu correu (taula de socis). El correu de notificacions del compte d'administració és el mateix.

### 2.2 Socis i no socis (entrada `/entrar/`)
Hi entren **tots els socis actius** amb el correu de la taula 4, tret dels marcats «sense compte». Cinc històries per començar, que són les de la «Volta guiada»:

| Correu | Qui és | Què hi veu |
|---|---|---|
| oriol.planas@example.org | Oriol Planas (115), **soci molt actiu** | Dos anys de sortides i cursos, la targeta guardada, les quotes del 2025 i del 2026 pagades i un carnet físic amb un pagament que el tresorer va haver de comprovar |
| abril.codina@example.org | Abril Codina (162), **sòcia nova** | Alta al web el 30/09/2026. S'ha apuntat a la neteja d'hivern i té pagat el curs de suport vital bàsic |
| toni.garriga@example.org | Toni Garriga (131), **soci impagat** | El rebut del 2026 va tornar el 24/03 i, en el reintent, el 13/04. És impagat des del 08/05/2026 |
| guiu.rossello@example.org | Guiu Rosselló (163), **menor de 16 anys** amb compte | El representa el pare, en Jaume Rosselló Pi. Alta del 02/10/2026, pagada per transferència, i l'autorització per a la jornada oberta |
| clara.noguera@example.org | Clara Noguera, **no sòcia** | Un curs de bussejador i un bateig pagats, i les neteges i la xerrada on ja ha anat |

I alguns més, cadascun amb una cosa per veure:

| Correu | Què hi veu |
|---|---|
| helena.ribas@example.org | Va passar de la primera a la segona estrella, i té quatre activitats guardades |
| berta.llorens@example.org | Curs de dues estrelles no superat, pendent de reforç |
| gerard.esteve@example.org | El curs de tres estrelles en marxa, la baixa que n'ha demanat i el carnet físic per pagar |
| natalia.estruch@example.org | Una targeta que el banc no ha confirmat: «no tornis a pagar» |
| biel.argemi@example.org | La quota en tres terminis, amb dos de pagats |
| raquel.moreno@example.org | Una plaça que li han ofert i que ha de respondre |
| marta.casals@example.org | Inscrita a dues activitats futures, una per pagar |
| merce.aymerich@example.org | Simpatitzant, sense immersions: xerrades i dinars |
| lourdes.mestre@example.org | Simpatitzant: va fer el bateig de mar i es prepara per al curs |
| judit.canals@example.org | Ha demanat el canvi a simpatitzant |
| daniel.ortega@example.org | Ha demanat la baixa |

## 15. Casos pendents que ha de trobar qui prova
Feina que es deixa a mitges expressament, perquè cada persona en trobi en entrar. Es pot resoldre de debò: tornar a carregar la demostració la deixa com era.

| Qui | Compte | Què té per fer |
|---|---|---|
| Secretaria | `secretaria-demo` | Aprovar o rebutjar cinc altes, el canvi de tipus de la Judit Canals i la baixa d'en Daniel Ortega. Respondre la baixa que en Gerard Esteve ha demanat del curs de tres estrelles. Seguir les homologacions i confirmar les llicències sense data segura |
| Tresorer | `tresorer-demo` | Revisar els pagaments que no quadren i els cinc socis impagats. Lligar les línies del banc, buscar la factura que falta, enviar la remesa, decidir les devolucions i pagar les factures pendents |
| Administrador | `admin-demo` | Atendre les dues sol·licituds de protecció de dades |
| Junta | `junta-demo` | Acabar de preparar l'ajut «Neteges de platja» |
| President | `president-demo` | Mirar el dashboard: socis, quotes, marge de cada activitat, residus i espècies |
| Cursos i activitats | `cursos-demo` | Publicar els cinc esborranys, mirar la gent en espera i tancar les activitats fetes, amb els resultats de cada alumne i els ambientals |
| Material | `material-demo` | Portar a revisar les peces vençudes, rebre la que és al taller i reclamar les dues que no han tornat |
| Instructor | `instructor-demo` | Passar llista i avaluar les sessions del curs de tres estrelles |
| Departament d'Història | `historia-demo` | Respondre el missatge sobre l'arxiu i repassar la pàgina que porta |
| Comunicació | `comunicacio-demo` | Respondre els missatges de la web i acabar el butlletí i la notícia en esborrany |
| Socis | Els de l'apartat 2.2 | En Gerard Esteve, pagar el carnet físic; la Raquel Moreno, respondre la plaça que li han ofert; la Marta Casals, pagar una activitat |

## 16. Comprovacions finals
Les xifres són les de la càrrega sencera amb data 04/01/2027. Una prova automàtica torna a carregar el conjunt amb aquella data i falla si alguna no quadra. Si el carregues un altre dia, els recomptes poden canviar una mica: surten quotes noves, acaben activitats i vencen terminis. El més complet és carregar-lo al gener de 2027: a partir del febrer, el curs en marxa ja ha acabat i alguna feina pendent de la volta no hi surt.

### 16.1 Recomptes
| Què | Valor |
|---|---|
| Fitxes de soci (sense comptar el pendent Òscar Vilanova) | 113 |
| Socis actius / impagats / baixes | 96/5/12 |
| No socis de la llista G | 25 |
| Comptes d'administració | 17 |
| Dels d'administració, els de la taula 2.1 | 12 |
| Cursos i especialitats de l'apartat 9 | 30 |
| Alumnes d'aquests cursos | 143 |
| Altes pendents | 5 |
| Activitats fetes de l'apartat 10 | 100 |
| Activitats cancel·lades | 2 |
| De les fetes, de medi ambient | 52 |
| Participacions a l'apartat 10, sense les cancel·lades | 958 |
| Residus recollits | 179,08 kg |
| Espècies diferents | 30 |
| Peces de material | 95 |
| Despeses | 126 |
| Hores de voluntariat | 880 |
| Activitats futures | 26 |

### 16.2 Ingressos cobrats per mes
«Cursos» i «Sortides i trobades» són les activitats dels apartats 9 i 10. «La resta» són les inscripcions a les activitats futures (11), els carnets físics (5,00 € cada un) i els suplements de canvi de tipus, menys les devolucions i els rebuts retornats; per això pot ser negativa. El total és el que hi ha a la tresoreria.

| Mes | Quotes | Cursos | Sortides i trobades | Llicències | La resta | Total |
|---|---|---|---|---|---|---|
| 09/2024 | 712,00 € | 1.900,00 € | 1.058,00 € | 0,00 € | 0,00 € | 3.670,00 € |
| 10/2024 | 776,00 € | 560,00 € | 504,00 € | 0,00 € | 0,00 € | 1.840,00 € |
| 11/2024 | 202,00 € | 420,00 € | 442,00 € | 0,00 € | 0,00 € | 1.064,00 € |
| 12/2024 | 96,00 € | 0,00 € | 690,00 € | 3.568,00 € | 0,00 € | 4.354,00 € |
| 01/2025 | 574,00 € | 3.560,00 € | 216,00 € | 272,00 € | -86,00 € | 4.536,00 € |
| 02/2025 | 845,00 € | 1.020,00 € | 228,00 € | 101,00 € | 0,00 € | 2.194,00 € |
| 03/2025 | 665,00 € | 3.470,00 € | 990,00 € | 62,00 € | 0,00 € | 5.187,00 € |
| 04/2025 | 665,00 € | 420,00 € | 760,00 € | 0,00 € | 0,00 € | 1.845,00 € |
| 05/2025 | 630,00 € | 1.020,00 € | 972,00 € | 0,00 € | 0,00 € | 2.622,00 € |
| 06/2025 | 450,00 € | 510,00 € | 1.088,00 € | 19,00 € | 0,00 € | 2.067,00 € |
| 07/2025 | 360,00 € | 360,00 € | 528,00 € | 0,00 € | 0,00 € | 1.248,00 € |
| 08/2025 | 0,00 € | 0,00 € | 760,00 € | 19,00 € | -19,00 € | 760,00 € |
| 09/2025 | 1.330,00 € | 525,00 € | 1.114,00 € | 0,00 € | 0,00 € | 2.969,00 € |
| 10/2025 | 700,00 € | 2.000,00 € | 380,00 € | 0,00 € | 5,00 € | 3.085,00 € |
| 11/2025 | 250,00 € | 75,00 € | 280,00 € | 0,00 € | 0,00 € | 605,00 € |
| 12/2025 | 105,00 € | 925,00 € | 510,00 € | 4.245,00 € | 0,00 € | 5.785,00 € |
| 01/2026 | 732,00 € | 1.900,00 € | 346,00 € | 0,00 € | 0,00 € | 2.978,00 € |
| 02/2026 | 697,00 € | 500,00 € | 0,00 € | 0,00 € | 0,00 € | 1.197,00 € |
| 03/2026 | 1.147,00 € | 0,00 € | 608,00 € | 70,00 € | 43,00 € | 1.868,00 € |
| 04/2026 | 810,00 € | 2.000,00 € | 970,00 € | 90,00 € | -28,00 € | 3.842,00 € |
| 05/2026 | 360,00 € | 650,00 € | 774,00 € | 0,00 € | 70,00 € | 1.854,00 € |
| 06/2026 | 360,00 € | 760,00 € | 692,00 € | 90,00 € | 0,00 € | 1.902,00 € |
| 07/2026 | 305,00 € | 180,00 € | 470,00 € | 0,00 € | 10,00 € | 965,00 € |
| 08/2026 | 0,00 € | 540,00 € | 532,00 € | 0,00 € | 0,00 € | 1.072,00 € |
| 09/2026 | 1.780,00 € | 1.900,00 € | 734,00 € | 135,00 € | 10,00 € | 4.559,00 € |
| 10/2026 | 825,00 € | 1.200,00 € | 532,00 € | 65,00 € | 38,00 € | 2.660,00 € |
| 11/2026 | 514,00 € | 2.620,00 € | 619,00 € | 0,00 € | -38,00 € | 3.715,00 € |
| 12/2026 | 227,00 € | 0,00 € | 385,00 € | 4.220,00 € | 2.720,00 € | 7.552,00 € |
| 01/2027 | 0,00 € | 0,00 € | 0,00 € | 20,00 € | 5,00 € | 25,00 € |
| **Total** | 16.117,00 € | 29.015,00 € | 17.182,00 € | 12.976,00 € | 2.730,00 € | 78.020,00 € |

### 16.3 Resum de diners
| Concepte | Import |
|---|---|
| Cobraments de socis, alumnes i no socis | 79.599,00 € |
| Devolucions | -1.004,00 € |
| Rebuts i targetes retornats | -575,00 € |
| Altres ingressos (13.3), amb els saldos inicials | 8.998,00 € |
| Despeses pagades (13.2) | -28.806,00 € |
| Llicències pagades a la federació | -12.369,00 € |
| Comissions del proveïdor i del banc | -97,65 € |
| Diferències de caixa i contramoviments | -15,00 € |
| **Saldo final de tots els comptes** | **45.730,35 €** |
| D'aquest saldo: Banc principal | 37.960,35 € |
| D'aquest saldo: Caixa | 463,00 € |
| D'aquest saldo: Trànsit: Proveïdor de proves | 7.307,00 € |

El trànsit del proveïdor són pagaments amb targeta o Bizum, gairebé tots del desembre, que el tresorer encara ha de casar amb l'extracte del banc.

### 16.4 Marge de cada activitat
«Material» és el cost d'ús del material del club i els lloguers al centre (12.7). Les de l'ANERIS i la de posidònia surten en negatiu a propòsit: les cobreix l'ajut J1, a nivell de departament. El cost de les llicències incloses als cursos no s'hi resta: es paga a la federació (16.3).

| Codi | Cobrat | Altres ingressos | Despeses imputades | Material | Marge |
|---|---|---|---|---|---|
| C13 | 1.900,00 € | 0,00 € | 825,00 € | 346,50 € | 728,50 € |
| C14 | 560,00 € | 0,00 € | 0,00 € | 0,00 € | 560,00 € |
| C15 | 420,00 € | 0,00 € | 0,00 € | 0,00 € | 420,00 € |
| C16 | 1.520,00 € | 0,00 € | 680,00 € | 127,50 € | 712,50 € |
| C17 | 840,00 € | 0,00 € | 0,00 € | 0,00 € | 840,00 € |
| C22 | 1.200,00 € | 0,00 € | 240,00 € | 0,00 € | 960,00 € |
| C18 | 1.020,00 € | 0,00 € | 350,00 € | 0,00 € | 670,00 € |
| C19 | 1.800,00 € | 0,00 € | 500,00 € | 14,00 € | 1.286,00 € |
| C20 | 1.520,00 € | 0,00 € | 725,00 € | 306,00 € | 489,00 € |
| C21 | 300,00 € | 0,00 € | 125,00 € | 17,00 € | 158,00 € |
| C23 | 450,00 € | 0,00 € | 45,00 € | 49,50 € | 355,50 € |
| C24 | 840,00 € | 0,00 € | 200,00 € | 7,00 € | 633,00 € |
| C25 | 510,00 € | 0,00 € | 175,00 € | 9,50 € | 325,50 € |
| C26 | 360,00 € | 0,00 € | 125,00 € | 41,60 € | 193,40 € |
| C27 | 525,00 € | 0,00 € | 0,00 € | 0,00 € | 525,00 € |
| C01 | 2.000,00 € | 0,00 € | 825,00 € | 374,00 € | 801,00 € |
| C02 | 525,00 € | 0,00 € | 0,00 € | 0,00 € | 525,00 € |
| C03 | 2.375,00 € | 0,00 € | 780,00 € | 136,00 € | 1.459,00 € |
| C28 | 500,00 € | 0,00 € | 45,00 € | 49,50 € | 405,50 € |
| C04 | 2.000,00 € | 0,00 € | 825,00 € | 365,50 € | 809,50 € |
| C05 | 650,00 € | 0,00 € | 0,00 € | 0,00 € | 650,00 € |
| C06 | 400,00 € | 0,00 € | 45,00 € | 39,60 € | 315,40 € |
| C29 | 540,00 € | 0,00 € | 175,00 € | 17,00 € | 348,00 € |
| C07 | 240,00 € | 0,00 € | 100,00 € | 25,50 € | 114,50 € |
| C08 | 300,00 € | 0,00 € | 100,00 € | 31,20 € | 168,80 € |
| C10 | 300,00 € | 0,00 € | 0,00 € | 0,00 € | 300,00 € |
| C09 | 1.600,00 € | 0,00 € | 680,00 € | 204,00 € | 716,00 € |
| C30 | 1.200,00 € | 0,00 € | 250,00 € | 13,00 € | 937,00 € |
| C12 | 1.900,00 € | 0,00 € | 0,00 € | 0,00 € | 1.900,00 € |
| C11 | 720,00 € | 0,00 € | 250,00 € | 9,00 € | 461,00 € |
| S61 | 266,00 € | 0,00 € | 210,00 € | 15,40 € | 40,60 € |
| S30 | 288,00 € | 0,00 € | 254,00 € | 16,90 € | 17,10 € |
| S31 | 0,00 € | 0,00 € | 50,00 € | 0,00 € | -50,00 € |
| S34 | 252,00 € | 0,00 € | 212,00 € | 9,20 € | 30,80 € |
| S32 | 252,00 € | 0,00 € | 196,00 € | 1,50 € | 54,50 € |
| S33 | 0,00 € | 0,00 € | 168,00 € | 0,00 € | -168,00 € |
| S62 | 288,00 € | 0,00 € | 224,00 € | 15,80 € | 48,20 € |
| S63 | 216,00 € | 0,00 € | 168,00 € | 5,90 € | 42,10 € |
| S35 | 0,00 € | 0,00 € | 42,00 € | 5,30 € | -47,30 € |
| X07 | 0,00 € | 0,00 € | 42,00 € | 0,00 € | -42,00 € |
| S36 | 204,00 € | 0,00 € | 180,00 € | 21,00 € | 3,00 € |
| T03 | 748,00 € | 0,00 € | 748,00 € | 0,00 € | 0,00 € |
| S37 | 180,00 € | 0,00 € | 140,00 € | 8,50 € | 31,50 € |
| S38 | 216,00 € | 0,00 € | 168,00 € | 0,00 € | 48,00 € |
| X09 | 0,00 € | 0,00 € | 42,00 € | 0,00 € | -42,00 € |
| S65 | 228,00 € | 0,00 € | 180,00 € | 8,50 € | 39,50 € |
| S39 | 0,00 € | 0,00 € | 48,00 € | 0,00 € | -48,00 € |
| S40 | 0,00 € | 0,00 € | 240,00 € | 0,00 € | -240,00 € |
| S41 | 360,00 € | 0,00 € | 280,00 € | 15,00 € | 65,00 € |
| S66 | 216,00 € | 0,00 € | 168,00 € | 0,00 € | 48,00 € |
| S42 | 0,00 € | 0,00 € | 168,00 € | 0,00 € | -168,00 € |
| S43 | 288,00 € | 0,00 € | 224,00 € | 10,00 € | 54,00 € |
| S67 | 504,00 € | 0,00 € | 360,00 € | 59,00 € | 85,00 € |
| S44 | 238,00 € | 0,00 € | 210,00 € | 0,00 € | 28,00 € |
| S45 | 0,00 € | 0,00 € | 270,00 € | 0,00 € | -270,00 € |
| S46 | 0,00 € | 0,00 € | 46,00 € | 0,00 € | -46,00 € |
| S68 | 288,00 € | 0,00 € | 224,00 € | 8,50 € | 55,50 € |
| S47 | 288,00 € | 0,00 € | 224,00 € | 0,00 € | 64,00 € |
| S48 | 288,00 € | 0,00 € | 224,00 € | 8,50 € | 55,50 € |
| S49 | 0,00 € | 0,00 € | 108,29 € | 0,00 € | -108,29 € |
| S69 | 288,00 € | 0,00 € | 224,00 € | 0,00 € | 64,00 € |
| S50 | 252,00 € | 0,00 € | 217,71 € | 8,50 € | 25,79 € |
| T04 | 560,00 € | 0,00 € | 560,00 € | 0,00 € | 0,00 € |
| S70 | 324,00 € | 0,00 € | 252,00 € | 6,50 € | 65,50 € |
| S51 | 0,00 € | 0,00 € | 210,00 € | 0,00 € | -210,00 € |
| S52 | 216,00 € | 0,00 € | 168,00 € | 0,00 € | 48,00 € |
| S71 | 228,00 € | 0,00 € | 180,00 € | 22,00 € | 26,00 € |
| S53 | 252,00 € | 0,00 € | 196,00 € | 6,50 € | 49,50 € |
| S72 | 204,00 € | 0,00 € | 180,00 € | 21,00 € | 3,00 € |
| S54 | 266,00 € | 0,00 € | 210,00 € | 8,50 € | 47,50 € |
| S01 | 266,00 € | 0,00 € | 210,00 € | 8,50 € | 47,50 € |
| S73 | 304,00 € | 0,00 € | 240,00 € | 17,00 € | 47,00 € |
| S55 | 228,00 € | 0,00 € | 180,00 € | 0,00 € | 48,00 € |
| S74 | 240,00 € | 0,00 € | 192,00 € | 25,00 € | 23,00 € |
| S02 | 304,00 € | 0,00 € | 240,00 € | 15,00 € | 49,00 € |
| X12 | 0,00 € | 0,00 € | 42,00 € | 0,00 € | -42,00 € |
| S03 | 190,00 € | 0,00 € | 150,00 € | 8,50 € | 31,50 € |
| S04 | 0,00 € | 0,00 € | 0,00 € | 2,00 € | -2,00 € |
| S56 | 0,00 € | 0,00 € | 180,00 € | 0,00 € | -180,00 € |
| T01 | 630,00 € | 0,00 € | 630,00 € | 0,00 € | 0,00 € |
| S75 | 240,00 € | 0,00 € | 192,00 € | 0,00 € | 48,00 € |
| X02 | 0,00 € | 0,00 € | 48,00 € | 0,00 € | -48,00 € |
| S05 | 266,00 € | 0,00 € | 210,00 € | 1,50 € | 54,50 € |
| J01 | 0,00 € | 400,00 € | 189,00 € | 0,00 € | 211,00 € |
| S57 | 0,00 € | 0,00 € | 42,00 € | 0,00 € | -42,00 € |
| S07 | 228,00 € | 0,00 € | 180,00 € | 6,50 € | 41,50 € |
| S08 | 266,00 € | 0,00 € | 210,00 € | 0,00 € | 56,00 € |
| S09 | 0,00 € | 0,00 € | 256,00 € | 0,00 € | -256,00 € |
| S10 | 266,00 € | 0,00 € | 210,00 € | 8,50 € | 47,50 € |
| S11 | 304,00 € | 0,00 € | 240,00 € | 17,00 € | 47,00 € |
| S12 | 304,00 € | 0,00 € | 240,00 € | 44,00 € | 20,00 € |
| S13 | 210,00 € | 0,00 € | 192,00 € | 23,00 € | -5,00 € |
| S14 | 228,00 € | 0,00 € | 180,00 € | 0,00 € | 48,00 € |
| S15 | 266,00 € | 0,00 € | 210,00 € | 10,00 € | 46,00 € |
| S16 | 280,00 € | 0,00 € | 224,00 € | 24,00 € | 32,00 € |
| S17 | 0,00 € | 0,00 € | 357,00 € | 8,00 € | -365,00 € |
| S18 | 0,00 € | 0,00 € | 96,00 € | 0,00 € | -96,00 € |
| T05 | 630,00 € | 0,00 € | 630,00 € | 0,00 € | 0,00 € |
| S19 | 0,00 € | 0,00 € | 293,00 € | 0,00 € | -293,00 € |
| S58 | 304,00 € | 0,00 € | 240,00 € | 0,00 € | 64,00 € |
| S20 | 228,00 € | 0,00 € | 180,00 € | 17,00 € | 31,00 € |
| S21 | 342,00 € | 0,00 € | 270,00 € | 44,00 € | 28,00 € |
| S22 | 190,00 € | 0,00 € | 150,00 € | 20,00 € | 20,00 € |
| S23 | 240,00 € | 0,00 € | 192,00 € | 0,00 € | 48,00 € |
| S24 | 266,00 € | 0,00 € | 210,00 € | 17,00 € | 39,00 € |
| S25 | 228,00 € | 0,00 € | 180,00 € | 6,50 € | 41,50 € |
| S59 | 0,00 € | 0,00 € | 44,00 € | 0,00 € | -44,00 € |
| S26 | 0,00 € | 0,00 € | 180,00 € | 0,00 € | -180,00 € |
| S27 | 0,00 € | 0,00 € | 0,00 € | 8,00 € | -8,00 € |
| S28 | 266,00 € | 0,00 € | 210,00 € | 17,00 € | 39,00 € |
| S29 | 266,00 € | 0,00 € | 210,00 € | 5,00 € | 51,00 € |
| S60 | 304,00 € | 0,00 € | 0,00 € | 13,00 € | 291,00 € |
| T02 | 700,00 € | 0,00 € | 700,00 € | 0,00 € | 0,00 € |
