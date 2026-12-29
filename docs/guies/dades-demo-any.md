# Dades de demostració: un any de vida del C.R.I.S.

**Per a qui és:** el PILOT, que ho ha de carregar a la plataforma. **Data:** 22/12/2026. **Període:** de l'1/09/2025 al dia de la càrrega (D), i activitats futures fins a D+60.
Tot el que cal és aquí: no s'ha de buscar res més al repositori ni a la web.

**Origen de cada dada.** «R» = real i pública (cartells i pàgines de cris1954.cat que ja són al repositori, `docs/web/contingut-cris1954/`). «I» = inventada. **Són sempre inventats**, encara que l'activitat sigui real: tots els noms de persones, els participants, els preus de les sortides i de les llicències, els resultats ambientals, les factures, els proveïdors, l'ajut i els saldos. Cap nom de ponent, autor, instructor ni soci real.

## Índex
1. Com s'ha de carregar
2. Contrasenya i accessos
3. Catàlegs i llistes
4. Socis
5. Quotes i remeses
6. Canvis, altes i baixes de l'any
7. No socis
8. Titulacions i llicències
9. Cursos i especialitats
10. Sortides, medi ambient, xerrades i trobades fetes
11. Activitats futures
12. Material
13. Despeses, ingressos, ajut i voluntariat
14. Web, notícies, butlletí, missatges i avisos
15. Casos pendents que ha de trobar qui prova
16. Comprovacions finals

## 1. Com s'ha de carregar
1. **Ordre:** `python manage.py seed_demo_data --conjunt any` crea **només** aquest conjunt. Sense l'opció, l'ordre continua fent el conjunt d'ara (el que fan servir les proves). El portàtil (`deploy/proves/entrypoint.sh`) i l'entorn de proves passen a carregar `any`.
2. **Límits que no canvien:** només dins de `DEBUG` o de l'entorn de proves, només amb la base buida, mai a producció.
3. **Historial de debò:** les dades es creen **amb els serveis de l'app** (alta, aprovació, càrrec, pagament, inscripció, avaluació, tancament…) i **per ordre cronològic**, amb el rellotge simulat al dia i l'hora de cada fet (totes les apps llegeixen l'hora amb el mòdul `django.utils.timezone`). Així el registre d'activitat, els moviments, els carnets, les renovacions i els avisos queden amb la data que toca. Si un servei no permet un fet del passat, crea el registre directament amb la data correcta i anota-ho al resum.
4. **Orquestració:** ajunta tots els fets d'aquest document en una sola llista, ordena-la per data i hora i executa-la. Els processos diaris (generar quotes, tancar inscripcions, aplicar baixes) es passen un cop per setmana simulada, no cada dia.
5. **Qui fa cada fet:** altes, titulacions i baixes, `secretaria-demo`; diners, `tresorer-demo` (la devolució d'un càrrec seu, `admin-demo`: [P-1274](../decisions/pendents.md)); activitats i inscripcions presencials, `cursos-demo`; material, `material-demo`; assistència i avaluacions, l'instructor de la sessió; web, `comunicacio-demo`; ajustos i permisos, `admin-demo`.
6. **Correus de l'historial:** no s'envien. Queden com a enviats amb la seva data. Els avisos de la campana de més de 30 dies queden llegits.
7. **Hora per defecte** quan no n'hi ha: 18:00.
8. **Rendiment:** el portàtil té 4 GB. La càrrega ha de trigar menys de 5 minuts; imatges ja reduïdes del repositori i, com a molt, 8 PDF d'una pàgina generats («Document de prova»).
9. **Resultat repetible:** sense atzar. Els títols **no** porten «(prova)».
10. Si un camp, rol o tipus d'aquest document no existeix a l'app, tria l'equivalent més proper, continua i apunta-ho en una línia al resum. No s'afegeix cap funció nova per encabir una dada.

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

### 2.2 Socis (entrada `/entrar/`)
Hi entren **tots els socis actius** amb el correu de la taula 4, tret dels marcats «sense compte». Per començar a provar:

| Correu | Què hi veu |
|---|---|
| oriol.planas@example.org | Soci molt actiu: quasi totes les sortides, tres especialitats i el curs B3E en marxa |
| helena.ribas@example.org | Va passar de B1E a B2E aquest any, amb molta història |
| berta.llorens@example.org | Curs B2E no superat, pendent de reforç |
| mar.vendrell@example.org | Sòcia nova del 2026: curs, titulació i primeres sortides |
| toni.garriga@example.org | Soci impagat: quota retornada |
| marta.casals@example.org | Inscrita a una activitat futura i llicència del 2027 per pagar |
| merce.aymerich@example.org | Simpatitzant, sense immersions: xerrades i dinars |
| lourdes.mestre@example.org | Simpatitzant nova: va fer el bateig de mar |
| judit.canals@example.org | Ha demanat el canvi a simpatitzant |
| ariadna.sole@example.org | Alta demanada i encara no aprovada |

## 3. Catàlegs i llistes
### 3.1 Departaments i centres de cost
«General» ja existeix, amb «Quotes de socis», «Llicències» i «Ajustos de caixa». S'hi afegeix:

| Departament | Centres de cost |
|---|---|
| Escola | Cursos; Especialitats; Batejos |
| Sortides | Immersions; Trobades |
| Biologia i Medi Ambient | Censos de biodiversitat; Neteges; Restauració |
| Història | Conferències |
| Material | Compres; Revisions |
| Comunicació | Web i xarxes; Fires |

Els cursos van a «Escola», les immersions, sèniors i trobades a «Sortides», el medi ambient a «Biologia i Medi Ambient», les xerrades a «Història» i la fira a «Comunicació».

### 3.2 Tipus de sortida, subtipus i projectes
| Llista | Valors |
|---|---|
| Tipus que ja hi són | Immersió, Medi ambient, Sèniors, Jornada oberta |
| Tipus nous | Xerrada (Història); Trobada (Sortides) |
| Subtipus de medi ambient | Neteja (ja hi és); Cens de biodiversitat; Seguiment científic; Restauració |

| Projecte | Objectiu | Origen |
|---|---|---|
| MINKA | Censar la biodiversitat marina amb fotografies que es pugen al portal de ciència ciutadana MINKA | R |
| ANERIS | Projecte europeu de cens de biodiversitat marina, amb la FECDAS i centres de busseig del litoral | R |
| SEBIOSUB | Seguiment de la biodiversitat dels Ullastres i les Illes Formigues, amb FEDAS Patrimoni Natural | R |
| Acció Posidònia | Seguiment i recuperació de prades de posidònia | R (nom); activitat I |
| Litoral net | Neteges de platja i de fons a prop de la seu | I |

### 3.3 Llocs
| Lloc | Zona | Nivell habitual | Nota pública |
|---|---|---|---|
| Ullastres | Palafrugell-Palamós | B1E | Muntanyes submarines amb gorgònies |
| Llosa de Palamós | Palamós | B1E | Escull amb molta vida, ideal per a fotografia |
| Boreas | Palamós | B2E | Derelicte, entre 22 i 32 m |
| Illes Formigues | Palamós-Calella | B1E | Parets i canals |
| Cova del Dofí | Sant Feliu de Guíxols | B1E | Cova oberta |
| Platja d'Aro | Baix Empordà | B1E | Zona de censos ANERIS |
| Cadaqués | Alt Empordà | B1E | Costa rocosa |
| Blanes | La Selva | B1E | Roca i posidònia |
| L'Escala (lloc de prova) | Alt Empordà | B1E | Sortida amb el centre Blaumar |
| Palamós | Baix Empordà | — | Pràctiques de mar dels cursos |
| Platja del Fòrum | Sant Adrià de Besòs | — | A prop de la seu |
| Platja de Sant Adrià | Sant Adrià de Besòs | — | Neteges |
| Seu del club | Moll de la Vela 1, Sant Adrià de Besòs | — | Xerrades |
| Casa del Mar | Carrer Albareda, Barcelona | — | Conferències |
| Aula FECDAS | Barcelona | — | Teoria dels cursos |
| Piscina de Sant Adrià | Sant Adrià de Besòs | — | Pràctiques i batejos |

### 3.4 Centres de busseig i tarifes (preus inventats; els noms són genèrics perquè cap preu no s'atribueixi a una empresa real)
| Centre | Concepte | Cost | Preu soci | Preu no soci | Vigent des de |
|---|---|---|---|---|---|
| Centre de busseig de Palamós (prova) | Immersió amb vaixell i ampolla | 28,00 € | 36,00 € | 42,00 € | 01/01/2025 |
| Centre de busseig de Palamós (prova) | Immersió amb vaixell i ampolla | 30,00 € | 38,00 € | 45,00 € | 01/09/2025 (substitueix l'anterior) |
| Centre de busseig de Palamós (prova) | Equip complet | 22,00 € | 25,00 € | 30,00 € | 01/09/2025 |
| Centre de busseig de Palamós (prova) | Regulador | 8,00 € | 9,00 € | 11,00 € | 01/09/2025 |
| Centre de busseig de Palamós (prova) | Neoprè | 7,00 € | 8,00 € | 10,00 € | 01/09/2025 |
| Centre de busseig de la Costa Brava (prova) | Immersió amb vaixell i ampolla | 32,00 € | 40,00 € | 47,00 € | 01/09/2025 |
| Centre de busseig de la Costa Brava (prova) | Equip complet | 24,00 € | 27,00 € | 32,00 € | 01/09/2025 |

### 3.5 Nivells
Agència FECDAS: B1E (rang 1), B2E (2), B3E (3), IN1E (4), IN2E (5), IN3E (6). Agència PADI: Open Water Diver (1), Advanced Open Water Diver (2), Rescue Diver (3).

### 3.6 Catàleg de cursos i especialitats (preus reals del dossier del club, tret dels marcats)
| Codi d'aquest document | Nom | Classe | Preu | Altres preus | Edat mín. | Nivell previ | Descripció | Imatge (`static/img/web/cris1954/`) |
|---|---|---|---|---|---|---|---|---|
| B1E | Bussejador 1 estrella (B1E) | Curs | 400 € | — | 14 | — | Llicència del 1r any inclosa; manual, equip i diploma. 10 teòriques, 5 de piscina, 4 de mar | `cursos-02-bussejador-1-estrella.jpg` |
| B2E | Bussejador 2 estrelles (B2E) | Curs | 400 € | 475 € amb SVB | 16 | B1E | Fins a 40 m; mínim 20 immersions (requisit informatiu) | `cursos-05-bussejador-2-estrelles.jpg` |
| B3E | Bussejador 3 estrelles (B3E) | Curs | 400 € | 475 € amb oxigen | 16 | B2E | Mínim 50 immersions (requisit informatiu) | `cursos-08-bussejador-3-estrelles.jpg` |
| SVB | Suport vital bàsic | Especialitat | 75 € | — | 14 | — | 4 hores a l'aula | `cursos-04-suport-vital-basic.jpg` |
| O2 | Administració d'oxigen | Especialitat | 75 € | — | 16 | — | 4 hores a l'aula | `cursos-07-administracio-oxigen.jpg` |
| NITROX | Busseig amb nitrox | Especialitat | 130 € | — | 16 | B1E | Només teòric | `cursos-15-nitrox.jpg` |
| SEC | Vestit sec | Especialitat | 180 € | 190 € simpatitzant, 210 € no soci | 16 | B1E | 2 dies, cala i vaixell | `curs-vestit-sec.jpeg` |
| NOCT | Busseig nocturn | Especialitat | 90 € | PREU DE PROVA | 16 | B1E | 4 hores: teoria i immersió | — |
| INTROTEC | Introtec | Especialitat | 300 € | 340 € no soci | 18 | B1E | Llançà; 1 teòrica, 5 pràctiques fora de l'aigua, 2 de mar | — |
| RECICL | Reciclatge | Especialitat | 80 € | — | 14 | B1E | Repàs i 1 pràctica de mar | `cursos-16-reciclatges.jpg` |
| BATEIG | Bateig de busseig | Especialitat | 100 € | — | 14 al mar, 10 a la piscina | — | Xerrada, equip, assegurança i diploma | `cursos-01-batejos.png` |
| IN1E | Instructor 1 estrella | Curs | — | Sense preu publicat: crea'l inactiu | 18 | B3E | — | `cursos-10-instructor-1-estrella.jpg` |

### 3.7 Tipus de llicència i preus (inventats: el cost real de la federació encara no se sap)
| Tipus | Cost federació | Preu soci | Recàrrec no soci |
|---|---|---|---|
| Aficionat (any natural) | 65,00 € | 65,00 € | 20,00 € |
| Aficionat (365 dies) | 70,00 € | 70,00 € | 20,00 € |
| Tècnic (any natural) | 90,00 € | 90,00 € | 20,00 € |
| Aficionat (un dia) | 12,00 € | 12,00 € | 20,00 € (tipus inactiu, com ara) |

### 3.8 Cost i preu d'ús del material del club (inventats: la junta no n'ha aprovat cap)
Per dia, vigents des del 01/09/2025. «—» és sense preu; 0,00 € és gratuït. Els càrrecs al participant són apagats: cap preu no es cobra ni surt a cap participant.

| Tipus | Cost | Preu soci | Preu general |
|---|---|---|---|
| Aletes | 0,50 € | 1,00 € | 1,50 € |
| Ampolla | 2,00 € | 4,00 € | 6,00 € |
| Boia | 0,50 € | — | — |
| Brúixola | 0,50 € | — | — |
| Escarpins | 0,50 € | 1,00 € | 1,50 € |
| Ganivet de seguretat | 0,30 € | — | — |
| Jaquet | 2,00 € | 5,00 € | 7,00 € |
| Llanterna | 1,00 € | 2,00 € | 3,00 € |
| Màscara | 0,50 € | 1,00 € | 1,50 € |
| Neoprè | 2,00 € | 4,00 € | 6,00 € |
| Ordinador | 3,00 € | 6,00 € | 8,00 € |
| Ploms | 0,20 € | 0,00 € | 0,00 € |
| Regulador | 2,50 € | 5,00 € | 7,00 € |
| Tub | 0,20 € | 0,00 € | 0,00 € |

Comptes de tresoreria: «Banc principal» i «Caixa» (ja existeixen).

## 4. Socis
56 fitxes: 52 actius, 1 impagat i 3 de baixa. Telèfon: `+34 600 000` i el número de soci. Document: passaport `PROVA0` i el número de soci (per exemple, 101 = `PROVA0101`). Origen: importat de l'antic programa fins al 140; web del 141 endavant. Tots tenen el consentiment d'imatge a «Sí», tret del 104, 118, 126, 139 i 149.

| Núm. | Nom i cognoms | Correu | Naixement | Adreça | CP i població | Tipus | Alta | Estat a D | Nivell a D | Nota |
|---|---|---|---|---|---|---|---|---|---|---|
| 101 | Teresa Roca Vidal | teresa.roca@example.org | 14/03/1961 | Passeig del Port, 4 | 08030 Barcelona | Ple dret | 12/05/1994 (aprox.) | Actiu | B3E |  |
| 102 | Ramon Pujol Serra | ramon.pujol@example.org | 02/11/1955 | Passeig del Port, 66 | 08930 Sant Adrià de Besòs | Ple dret | 03/02/1996 (aprox.) | Actiu | B3E |  |
| 103 | Francesc Bosch Planas | francesc.bosch@example.org | 21/06/1958 | Carrer de la Pau, 17 | 08020 Barcelona | Ple dret | 18/09/1998 (aprox.) | Actiu | B2E |  |
| 104 | Joan Serra Camps | joan.serra@example.org | 09/01/1964 | Passeig del Port, 3 | 08911 Badalona | Ple dret | 07/03/2001 | Actiu | B2E |  |
| 105 | Sergi Mas Oliver | sergi.mas@example.org | 27/08/1973 | Avinguda de Catalunya, 15 | 08930 Sant Adrià de Besòs | Ple dret | 15/01/2004 | Actiu | IN3E |  |
| 106 | Montserrat Vila Puig | montserrat.vila@example.org | 30/04/1966 | Avinguda de Catalunya, 60 | 08930 Sant Adrià de Besòs | Ple dret | 22/10/2006 | Actiu | B1E |  |
| 107 | Núria Coll Bru | nuria.coll@example.org | 11/12/1979 | Passeig del Port, 17 | 08014 Barcelona | Ple dret | 04/06/2009 | Actiu | IN1E |  |
| 108 | Albert Font Casals | albert.font@example.org | 05/07/1971 | Passeig del Port, 81 | 08390 Montgat | Ple dret | 19/11/2010 | Actiu | B3E |  |
| 109 | Anna Costa Mir | anna.costa@example.org | 16/02/1982 | Carrer del Pi, 33 | 08027 Barcelona | Ple dret | 08/04/2013 | Actiu | IN1E |  |
| 110 | Marc Riera Soler | marc.riera@example.org | 23/09/1986 | Carrer Major, 27 | 08911 Badalona | Ple dret | 26/09/2014 | Actiu | B2E |  |
| 111 | Laia Prats Sala | laia.prats@example.org | 08/05/1990 | Carrer de la Pau, 13 | 08020 Barcelona | Ple dret | 11/03/2016 | Actiu | B2E |  |
| 112 | David Rius Pons | david.rius@example.org | 19/10/1977 | Carrer de la Pau, 59 | 17230 Palamós | Ple dret | 02/06/2016 | Actiu | IN2E |  |
| 113 | Josep Maria Vidal Torrent | josepmaria.vidal@example.org | 25/01/1952 | Carrer de Mar, 47 | 08030 Barcelona | Simpatitzant | 14/12/2016 | Actiu | — | Sense compte |
| 114 | Carme Soler Batlle | carme.soler@example.org | 12/08/1954 | Carrer de Mar, 42 | 08930 Sant Adrià de Besòs | Simpatitzant | 14/12/2016 | Actiu | — |  |
| 115 | Oriol Planas Rovira | oriol.planas@example.org | 03/03/1984 | Carrer Nou, 61 | 08020 Barcelona | Ple dret | 20/02/2017 | Actiu | B2E |  |
| 116 | Marta Casals Gil | marta.casals@example.org | 17/06/1988 | Carrer de Ponent, 40 | 08901 L'Hospitalet de Llobregat | Ple dret | 09/05/2017 | Actiu | B2E |  |
| 117 | Xavier Torres Marín | xavier.torres@example.org | 28/11/1969 | Carrer del Pi, 26 | 08921 Santa Coloma de Gramenet | Ple dret | 23/10/2017 | Actiu | B3E |  |
| 118 | Elena Navarro Ruiz | elena.navarro@example.org | 06/04/1975 | Carrer de Ponent, 74 | 08911 Badalona | Ple dret | 16/01/2018 | Actiu | B2E |  |
| 119 | Jordi Bonet Clos | jordi.bonet@example.org | 14/09/1980 | Carrer de Mar, 26 | 08301 Mataró | Ple dret | 12/04/2018 | Actiu | B2E |  |
| 120 | Sílvia Marquès Pla | silvia.marques@example.org | 22/02/1985 | Avinguda de Catalunya, 74 | 08290 Cerdanyola del Vallès | Ple dret | 05/07/2018 | Actiu | B2E |  |
| 121 | Pere Grau Farré | pere.grau@example.org | 31/10/1948 | Carrer del Pi, 2 | 08026 Barcelona | Simpatitzant | 11/10/2018 | Baixa 31/03/2026 | — |  |
| 122 | Cristina Domènech Haro | cristina.domenech@example.org | 07/07/1978 | Carrer Nou, 50 | 08013 Barcelona | Ple dret | 14/02/2019 | Actiu | B2E |  |
| 123 | Miquel Sabaté Llop | miquel.sabate@example.org | 18/12/1967 | Avinguda de Catalunya, 71 | 08930 Sant Adrià de Besòs | Ple dret | 28/05/2019 | Actiu | B3E |  |
| 124 | Raquel Moreno Cano | raquel.moreno@example.org | 26/03/1991 | Carrer Nou, 26 | 08921 Santa Coloma de Gramenet | Ple dret | 17/09/2019 | Actiu | B2E |  |
| 125 | Gerard Esteve Comas | gerard.esteve@example.org | 09/08/1994 | Carrer de Ponent, 85 | 08019 Barcelona | Ple dret | 06/02/2020 | Actiu | B2E |  |
| 126 | Irene López Aguilar | irene.lopez@example.org | 13/05/1987 | Carrer de Mar, 34 | 08911 Badalona | Ple dret | 21/07/2020 | Actiu | B1E |  |
| 127 | Àlex Molins Tey | alex.molins@example.org | 24/01/1996 | Carrer Nou, 69 | 08013 Barcelona | Ple dret | 11/11/2020 | Actiu | B1E |  |
| 128 | Rosa Carreras Font | rosa.carreras@example.org | 04/10/1959 | Carrer de Mar, 37 | 08005 Barcelona | Simpatitzant | 18/03/2021 | Actiu | — |  |
| 129 | Víctor Sánchez Prat | victor.sanchez@example.org | 20/06/1983 | Carrer de Mar, 38 | 08901 L'Hospitalet de Llobregat | Ple dret | 10/06/2021 | Actiu | B2E |  |
| 130 | Helena Ribas Mora | helena.ribas@example.org | 15/11/1992 | Carrer Major, 42 | 08010 Barcelona | Ple dret | 07/10/2021 | Actiu | B2E |  |
| 131 | Toni Garriga Lluch | toni.garriga@example.org | 01/09/1974 | Carrer Nou, 9 | 08390 Montgat | Ple dret | 24/03/2022 | Impagat | B2E |  |
| 132 | Júlia Pascual Roig | julia.pascual@example.org | 27/04/1998 | Carrer de la Pau, 58 | 08027 Barcelona | Ple dret | 15/06/2022 | Actiu | B2E |  |
| 133 | Ricard Fuentes Vera | ricard.fuentes@example.org | 10/12/1970 | Carrer de Mar, 14 | 08921 Santa Coloma de Gramenet | Ple dret | 13/10/2022 | Baixa 30/09/2026 | B1E |  |
| 134 | Neus Barberà Coma | neus.barbera@example.org | 08/02/1981 | Avinguda de Catalunya, 85 | 17001 Girona | Ple dret | 16/02/2023 | Actiu | B2E |  |
| 135 | Pau Guasch Ribera | pau.guasch@example.org | 19/07/1999 | Avinguda de Catalunya, 65 | 08013 Barcelona | Ple dret | 04/05/2023 | Actiu | B2E |  |
| 136 | Mercè Aymerich Sala | merce.aymerich@example.org | 29/09/1963 | Carrer de Ponent, 35 | 08930 Sant Adrià de Besòs | Simpatitzant | 21/09/2023 | Actiu | — |  |
| 137 | Daniel Ortega Pons | daniel.ortega@example.org | 12/01/1989 | Carrer del Pi, 29 | 08911 Badalona | Ple dret | 08/02/2024 | Actiu | B1E |  |
| 138 | Clàudia Vives Marí | claudia.vives@example.org | 05/06/2001 | Carrer Major, 65 | 08290 Cerdanyola del Vallès | Ple dret | 20/06/2024 | Actiu | B2E |  |
| 139 | Enric Solà Matas | enric.sola@example.org | 16/08/1957 | Carrer de Ponent, 51 | 08019 Barcelona | Simpatitzant | 10/10/2024 | Actiu | — | Sense compte |
| 140 | Aina Comas Reig | aina.comas@example.org | 23/11/1995 | Carrer del Pi, 48 | 08026 Barcelona | Ple dret | 13/03/2025 | Actiu | B2E |  |
| 141 | Roger Tomàs Vall | roger.tomas@example.org | 30/01/1997 | Carrer de Ponent, 20 | 08930 Sant Adrià de Besòs | Ple dret | 22/09/2025 | Actiu | B2E |  |
| 142 | Berta Llorens Pi | berta.llorens@example.org | 11/04/2000 | Passeig del Port, 86 | 08014 Barcelona | Ple dret | 24/09/2025 | Actiu | B1E |  |
| 143 | Ivan Romero Salas | ivan.romero@example.org | 07/12/1990 | Carrer del Pi, 7 | 08921 Santa Coloma de Gramenet | Ple dret | 26/09/2025 | Baixa 31/08/2026 | — |  |
| 144 | Gemma Casas Brull | gemma.casas@example.org | 19/05/1986 | Avinguda de Catalunya, 86 | 08911 Badalona | Ple dret | 29/09/2025 | Actiu | B1E |  |
| 145 | Martí Dalmau Oller | marti.dalmau@example.org | 02/02/2003 | Carrer de la Pau, 41 | 08020 Barcelona | Ple dret | 01/10/2025 | Actiu | B1E |  |
| 146 | Laura Benet Rosell | laura.benet@example.org | 25/08/1993 | Carrer de la Pau, 47 | 08301 Mataró | Ple dret | 18/11/2025 | Actiu | — |  |
| 147 | Eduard Pons Abella | eduard.pons@example.org | 14/06/1972 | Carrer Major, 54 | 08013 Barcelona | Ple dret | 15/01/2026 | Actiu | B2E |  |
| 148 | Sara Jiménez Costa | sara.jimenez@example.org | 03/10/1999 | Carrer Nou, 87 | 08901 L'Hospitalet de Llobregat | Ple dret | 10/03/2026 | Actiu | B1E |  |
| 149 | Nil Rovira Tort | nil.rovira@example.org | 28/03/2011 | Carrer de Ponent, 68 | 08930 Sant Adrià de Besòs | Ple dret | 26/03/2026 | Actiu | B1E | Menor: compte sí |
| 150 | Mar Vendrell Sust | mar.vendrell@example.org | 09/09/2002 | Carrer Major, 37 | 08020 Barcelona | Ple dret | 27/03/2026 | Actiu | B1E |  |
| 151 | Adrià Nadal Ros | adria.nadal@example.org | 21/01/1998 | Carrer Nou, 74 | 08911 Badalona | Ple dret | 30/03/2026 | Actiu | — |  |
| 152 | Paula Izquierdo Mas | paula.izquierdo@example.org | 17/07/1984 | Carrer de la Pau, 36 | 08014 Barcelona | Ple dret | 31/03/2026 | Actiu | B1E |  |
| 153 | Judit Canals Fàbregas | judit.canals@example.org | 06/11/1991 | Passeig del Port, 7 | 08290 Cerdanyola del Vallès | Ple dret | 01/04/2026 | Actiu | B1E |  |
| 154 | Lluc Rovira Tort | (del tutor) | 15/10/2014 | Carrer de Ponent, 68 | 08930 Sant Adrià de Besòs | Simpatitzant | 26/03/2026 | Actiu | — | Menor: sense compte |
| 155 | Lourdes Mestre Gual | lourdes.mestre@example.org | 18/02/1969 | Avinguda de Catalunya, 50 | 08027 Barcelona | Simpatitzant | 14/07/2026 | Actiu | — |  |
| 156 | Bernat Farran Quer | bernat.farran@example.org | 24/12/1982 | Passeig del Port, 72 | 08005 Barcelona | Ple dret | 08/09/2026 | Actiu | B1E |  |

Tutor dels menors 149 (Nil) i 154 (Lluc), que són germans: Carles Rovira Sants, pare, `carles.rovira@example.org`, +34 600 000 249, passaport `PROVA0249`; les altes són presencials, amb l'autorització comprovada.

## 5. Quotes i remeses
Quota de ple dret, 90 €; de simpatitzant, 35 €. La renovació és 12 mesos després del pagament confirmat. Les domiciliacions que cauen en cap de setmana es cobren el dilluns. Les quotes que vencen dins dels 30 dies següents a D les genera l'app sola i queden pendents.

Mandat: tots els socis amb domiciliació tenen un mandat signat el 05/09/2025 (o el dia de l'alta) amb un IBAN inventat de la funció que ja hi ha a `apps/treasury/demo_data.py`. El 134 té, a més, un mandat revocat anterior. El dels socis de baixa queda revocat el dia de la baixa.

| Núm. | Soci | Data | Concepte | Import | Mètode | Estat | Nota |
|---|---|---|---|---|---|---|---|
| 124 | Raquel Moreno Cano | 12/09/2024 | Renovació | 90,00 € | Bizum | Pagada | Anterior a l'any de demostració |
| 103 | Francesc Bosch Planas | 18/09/2024 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 110 | Marc Riera Soler | 21/09/2024 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 136 | Mercè Aymerich Sala | 23/09/2024 | Renovació | 35,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 130 | Helena Ribas Mora | 02/10/2024 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 139 | Enric Solà Matas | 06/10/2024 | Renovació | 35,00 € | Transferència | Pagada | Anterior a l'any de demostració |
| 121 | Pere Grau Farré | 10/10/2024 | Renovació | 35,00 € | Transferència | Pagada | Anterior a l'any de demostració |
| 133 | Ricard Fuentes Vera | 14/10/2024 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 106 | Montserrat Vila Puig | 22/10/2024 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 117 | Xavier Torres Marín | 23/10/2024 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 127 | Àlex Molins Tey | 12/11/2024 | Renovació | 90,00 € | Bizum | Pagada | Anterior a l'any de demostració |
| 108 | Albert Font Casals | 19/11/2024 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 113 | Josep Maria Vidal Torrent | 08/12/2024 | Renovació | 35,00 € | Transferència | Pagada | Anterior a l'any de demostració |
| 114 | Carme Soler Batlle | 10/12/2024 | Renovació | 35,00 € | Transferència | Pagada | Anterior a l'any de demostració |
| 105 | Sergi Mas Oliver | 15/01/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 118 | Elena Navarro Ruiz | 16/01/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 102 | Ramon Pujol Serra | 03/02/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 125 | Gerard Esteve Comas | 05/02/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 137 | Daniel Ortega Pons | 05/02/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 122 | Cristina Domènech Haro | 14/02/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 134 | Neus Barberà Coma | 17/02/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 115 | Oriol Planas Rovira | 18/02/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 104 | Joan Serra Camps | 07/03/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 111 | Laia Prats Sala | 08/03/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 140 | Aina Comas Reig | 15/03/2025 | Renovació | 90,00 € | Bizum | Pagada | Anterior a l'any de demostració |
| 128 | Rosa Carreras Font | 18/03/2025 | Renovació | 35,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 131 | Toni Garriga Lluch | 24/03/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 109 | Anna Costa Mir | 08/04/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 119 | Jordi Bonet Clos | 13/04/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 135 | Pau Guasch Ribera | 02/05/2025 | Renovació | 90,00 € | Bizum | Pagada | Anterior a l'any de demostració |
| 116 | Marta Casals Gil | 03/05/2025 | Renovació | 90,00 € | Bizum | Pagada | Anterior a l'any de demostració |
| 101 | Teresa Roca Vidal | 12/05/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 123 | Miquel Sabaté Llop | 28/05/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 107 | Núria Coll Bru | 30/05/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 112 | David Rius Pons | 02/06/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 129 | Víctor Sánchez Prat | 10/06/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 132 | Júlia Pascual Roig | 13/06/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 138 | Clàudia Vives Marí | 17/06/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 120 | Sílvia Marquès Pla | 07/07/2025 | Renovació | 90,00 € | Domiciliació | Pagada | Anterior a l'any de demostració |
| 126 | Irene López Aguilar | 16/07/2025 | Renovació | 90,00 € | Targeta | Pagada | Anterior a l'any de demostració |
| 124 | Raquel Moreno Cano | 12/09/2025 | Renovació | 90,00 € | Bizum | Pagada | — |
| 103 | Francesc Bosch Planas | 18/09/2025 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 110 | Marc Riera Soler | 19/09/2025 | Renovació | 90,00 € | Targeta | Pagada | — |
| 141 | Roger Tomàs Vall | 22/09/2025 | Alta | 90,00 € | Targeta | Pagada | — |
| 136 | Mercè Aymerich Sala | 23/09/2025 | Renovació | 35,00 € | Domiciliació | Pagada | — |
| 142 | Berta Llorens Pi | 24/09/2025 | Alta | 90,00 € | Targeta | Pagada | — |
| 130 | Helena Ribas Mora | 25/09/2025 | Renovació | 90,00 € | Targeta | Pagada | — |
| 143 | Ivan Romero Salas | 26/09/2025 | Alta | 90,00 € | Bizum | Pagada | — |
| 139 | Enric Solà Matas | 27/09/2025 | Renovació | 35,00 € | Transferència | Pagada | — |
| 144 | Gemma Casas Brull | 29/09/2025 | Alta | 90,00 € | Targeta | Pagada | — |
| 145 | Martí Dalmau Oller | 01/10/2025 | Alta | 90,00 € | Targeta | Pagada | — |
| 121 | Pere Grau Farré | 07/10/2025 | Renovació | 35,00 € | Transferència | Pagada | — |
| 133 | Ricard Fuentes Vera | 14/10/2025 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 106 | Montserrat Vila Puig | 22/10/2025 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 117 | Xavier Torres Marín | 23/10/2025 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 127 | Àlex Molins Tey | 10/11/2025 | Renovació | 90,00 € | Bizum | Pagada | — |
| 146 | Laura Benet Rosell | 18/11/2025 | Alta | 35,00 € | Targeta | Pagada | — |
| 108 | Albert Font Casals | 19/11/2025 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 113 | Josep Maria Vidal Torrent | 06/12/2025 | Renovació | 35,00 € | Transferència | Pagada | — |
| 114 | Carme Soler Batlle | 09/12/2025 | Renovació | 35,00 € | Transferència | Pagada | — |
| 105 | Sergi Mas Oliver | 15/01/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 147 | Eduard Pons Abella | 15/01/2026 | Alta | 90,00 € | Targeta | Pagada | — |
| 118 | Elena Navarro Ruiz | 16/01/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 137 | Daniel Ortega Pons | 27/01/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 125 | Gerard Esteve Comas | 02/02/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 102 | Ramon Pujol Serra | 03/02/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 115 | Oriol Planas Rovira | 14/02/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 122 | Cristina Domènech Haro | 16/02/2026 | Renovació | 90,00 € | Domiciliació | Retornada | Codi AM04 (sense fons); es paga després amb targeta |
| 134 | Neus Barberà Coma | 17/02/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 122 | Cristina Domènech Haro | 28/02/2026 | Renovació | 90,00 € | Targeta | Pagada | Mateixa quota, pagada amb l'enllaç de l'avís |
| 111 | Laia Prats Sala | 05/03/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 140 | Aina Comas Reig | 06/03/2026 | Renovació | 90,00 € | Bizum | Pagada | — |
| 104 | Joan Serra Camps | 09/03/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 148 | Sara Jiménez Costa | 10/03/2026 | Alta | 90,00 € | Targeta | Pagada | — |
| 128 | Rosa Carreras Font | 18/03/2026 | Renovació | 35,00 € | Domiciliació | Pagada | — |
| 131 | Toni Garriga Lluch | 24/03/2026 | Renovació | 90,00 € | Domiciliació | Retornada | Codi AM04; reintent també retornat el 13/04/2026; el tresorer el marca impagat el 08/05/2026 |
| 149 | Nil Rovira Tort | 26/03/2026 | Alta | 90,00 € | Transferència | Pagada | — |
| 154 | Lluc Rovira Tort | 26/03/2026 | Alta | 35,00 € | Transferència | Pagada | — |
| 150 | Mar Vendrell Sust | 27/03/2026 | Alta | 90,00 € | Targeta | Pagada | — |
| 151 | Adrià Nadal Ros | 30/03/2026 | Alta | 90,00 € | Bizum | Pagada | — |
| 152 | Paula Izquierdo Mas | 31/03/2026 | Alta | 90,00 € | Targeta | Pagada | — |
| 153 | Judit Canals Fàbregas | 01/04/2026 | Alta | 90,00 € | Targeta | Pagada | — |
| 109 | Anna Costa Mir | 08/04/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 119 | Jordi Bonet Clos | 13/04/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 135 | Pau Guasch Ribera | 25/04/2026 | Renovació | 90,00 € | Bizum | Pagada | — |
| 116 | Marta Casals Gil | 01/05/2026 | Renovació | 90,00 € | Bizum | Pagada | — |
| 101 | Teresa Roca Vidal | 12/05/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 146 | Laura Benet Rosell | 18/05/2026 | Suplement de canvi de tipus | el calcula l'app | Targeta | Pagada | Import: el que calculi l'app (part de la diferència de quota) |
| 107 | Núria Coll Bru | 25/05/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 123 | Miquel Sabaté Llop | 28/05/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 112 | David Rius Pons | 02/06/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 132 | Júlia Pascual Roig | 07/06/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 129 | Víctor Sánchez Prat | 10/06/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 138 | Clàudia Vives Marí | 12/06/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 120 | Sílvia Marquès Pla | 07/07/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 126 | Irene López Aguilar | 13/07/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 155 | Lourdes Mestre Gual | 14/07/2026 | Alta | 35,00 € | Targeta | Pagada | — |
| 124 | Raquel Moreno Cano | 05/09/2026 | Renovació | 90,00 € | Bizum | Pagada | — |
| 156 | Bernat Farran Quer | 08/09/2026 | Alta | 90,00 € | Targeta | Pagada | — |
| 141 | Roger Tomàs Vall | 14/09/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 110 | Marc Riera Soler | 15/09/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 130 | Helena Ribas Mora | 16/09/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 103 | Francesc Bosch Planas | 18/09/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 136 | Mercè Aymerich Sala | 23/09/2026 | Renovació | 35,00 € | Domiciliació | Pagada | — |
| 142 | Berta Llorens Pi | 24/09/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 139 | Enric Solà Matas | 25/09/2026 | Renovació | 35,00 € | Transferència | Pagada | — |
| 144 | Gemma Casas Brull | 27/09/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 145 | Martí Dalmau Oller | 28/09/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 106 | Montserrat Vila Puig | 22/10/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 117 | Xavier Torres Marín | 23/10/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 127 | Àlex Molins Tey | 03/11/2026 | Renovació | 90,00 € | Bizum | Pagada | — |
| 146 | Laura Benet Rosell | 10/11/2026 | Renovació | 90,00 € | Targeta | Pagada | — |
| 108 | Albert Font Casals | 19/11/2026 | Renovació | 90,00 € | Domiciliació | Pagada | — |
| 113 | Josep Maria Vidal Torrent | 03/12/2026 | Renovació | 35,00 € | Manual (efectiu) | Pagada | En efectiu a la seu; compte «Caixa» |
| 114 | Carme Soler Batlle | 07/12/2026 | Renovació | 35,00 € | Transferència | Pagada | — |

### 5.1 Properes renovacions (12 mesos després de l'últim pagament)
| Venciment | Socis |
|---|---|
| 15/01/2027 | 105, 147 |
| 16/01/2027 | 118 |
| 27/01/2027 | 137 |
| 02/02/2027 | 125 |
| 03/02/2027 | 102 |
| 14/02/2027 | 115 |
| 17/02/2027 | 134 |
| 28/02/2027 | 122 |
| 05/03/2027 | 111 |
| 06/03/2027 | 140 |

### 5.2 Remeses de domiciliació
Una remesa per mes amb les domiciliacions d'aquell mes, generada 5 dies abans de la primera data de cobrament. Totes conciliades.

| Mes | Socis | Rebuts | Total | Retornats |
|---|---|---|---|---|
| 09/2025 | 103, 136 | 2 | 125,00 € | — |
| 10/2025 | 106, 117, 133 | 3 | 270,00 € | — |
| 11/2025 | 108 | 1 | 90,00 € | — |
| 01/2026 | 105, 118 | 2 | 180,00 € | — |
| 02/2026 | 102, 122, 134 | 3 | 270,00 € | 122 |
| 03/2026 | 104, 128, 131 | 3 | 215,00 € | 131 |
| 04/2026 | 109 | 1 | 90,00 € | — |
| 05/2026 | 101, 123 | 2 | 180,00 € | — |
| 06/2026 | 112, 129 | 2 | 180,00 € | — |
| 07/2026 | 120 | 1 | 90,00 € | — |
| 09/2026 | 103, 136 | 2 | 125,00 € | — |
| 10/2026 | 106, 117 | 2 | 180,00 € | — |
| 11/2026 | 108 | 1 | 90,00 € | — |

## 6. Canvis, altes i baixes de l'any
### 6.1 Altes aprovades durant l'any
Sol·licitud per la web 5 dies abans de la data d'alta (o el 01/09/2025 com a mínim), aprovada per la secretaria l'endemà i activa quan es confirma la primera quota: 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156. Presencials: 149 i 154.

### 6.2 Canvis i baixes ja resolts
| Data | Soci | Què passa |
|---|---|---|
| 18/05/2026 | 146 Laura Benet Rosell | Demana el pas de simpatitzant a ple dret (10/05), aprovat i suplement pagat |
| 31/03/2026 | 121 Pere Grau Farré | Baixa demanada 15 dies abans. Motiu: «Ja no viatjo per bussejar» |
| 31/08/2026 | 143 Ivan Romero Salas | Baixa demanada 15 dies abans. Motiu: «No continuo amb el busseig» |
| 30/09/2026 | 133 Ricard Fuentes Vera | Baixa demanada 15 dies abans. Motiu: «Canvi de residència» |
| 02/02/2026 | 128 Rosa Carreras Font | Corregeix l'adreça i el telèfon des del compte (queda al registre d'activitat) |
| 30/04/2026 | 120 Sílvia Marquès Pla | Demana una còpia de les seves dades (RGPD), lliurada |
| 12/05/2026 | 135 Pau Guasch Ribera | Demana un carnet nou i el carnet físic, lliurat el 28/05/2026 |

### 6.3 Pendents de resoldre a D (perquè la secretaria tingui feina)
| Data | Qui | Què demana | Dades |
|---|---|---|---|
| D−2 | Ariadna Solé Miró | Alta de ple dret, web | `ariadna.sole@example.org`, 07/02/1997, Barcelona 08025, +34 600 000 301, `PROVA0301` |
| D−4 | Gerard Bosch Teixidor | Alta de simpatitzant, web | `gerard.bosch@example.org`, 19/09/1981, Badalona 08912, +34 600 000 302, `PROVA0302` |
| D−1 | Jana Miralles Cot, 13 anys | Alta de simpatitzant, presencial, amb tutora: Olga Cot Rius, mare, `olga.cot@example.org`, +34 600 000 304 | 05/06/2013, Sant Adrià de Besòs 08930, `PROVA0303` |
| D−6 | Òscar Vilanova Reñé | Alta aprovada, quota sense pagar (soci pendent, número 157) | `oscar.vilanova@example.org`, 23/03/1990, Mataró 08301, +34 600 000 305, `PROVA0305` |
| D−3 | 153 Judit Canals Fàbregas | Canvi de ple dret a simpatitzant a la renovació | — |
| D−5 | 137 Daniel Ortega Pons | Baixa al final del període pagat. Motiu: «Marxo a viure fora» | — |
| D−20 | Marc Oller Pi | Alta **rebutjada**. Motiu: «Sol·licitud duplicada» | `marc.oller@example.org`, 01/01/1988, `PROVA0306` |

## 7. No socis
Persones sense fitxa de soci ni compte, tret de les G01, G08 i G09, que tenen compte de no soci. Telèfon `+34 600 000 2xx` i passaport `PROVA02xx`, amb xx = número de la referència. Correu `nom.cognom@example.org`.

| Ref. | Nom i cognoms | Correu | Naixement |
|---|---|---|---|
| G01 | Mònica Ferreres Blai | monica.ferreres@example.org | 12/04/1994 |
| G02 | Quim Armengol Sunyer | quim.armengol@example.org | 30/09/1989 |
| G03 | Alícia Montes Rubio | alicia.montes@example.org | 08/01/1997 |
| G04 | Joel Batalla Vives | joel.batalla@example.org | 21/05/2001 |
| G05 | Noemí Cortès Llull | noemi.cortes@example.org | 17/11/1985 |
| G06 | Ferran Ylla Bastida | ferran.ylla@example.org | 03/03/1960 |
| G07 | Pilar Escudé Moll | pilar.escude@example.org | 26/07/1956 |
| G08 | Hèctor Lozano Peña | hector.lozano@example.org | 14/02/1979 |
| G09 | Clara Noguera Isern | clara.noguera@example.org | 09/10/1992 |
| G10 | Biel Castells Omedes | biel.castells@example.org | 22/06/2004 |
| G11 | Dolors Arnau Peris | dolors.arnau@example.org | 05/12/1951 |
| G12 | Emma Batalla Vives | emma.batalla@example.org | 19/08/2010 |

G12 és menor: la inscriu la seva mare, Sònia Vives Lara (`sonia.vives@example.org`, +34 600 000 260), presencialment.

## 8. Titulacions i llicències
### 8.1 Titulacions
Totes de la FECDAS i verificades per la secretaria, excepte on es diu. Els nivells guanyats als cursos els crea l'app en tancar el curs.

| Núm. | Soci | Nivell | Any | Nota |
|---|---|---|---|---|
| 101 | Teresa Roca Vidal | B3E | 1994 | — |
| 102 | Ramon Pujol Serra | B3E | 1996 | — |
| 103 | Francesc Bosch Planas | B2E | 1998 | — |
| 104 | Joan Serra Camps | B2E | 2001 | — |
| 105 | Sergi Mas Oliver | IN3E | 2004 | — |
| 106 | Montserrat Vila Puig | B1E | 2006 | — |
| 107 | Núria Coll Bru | IN1E | 2009 | — |
| 108 | Albert Font Casals | B3E | 2010 | — |
| 109 | Anna Costa Mir | IN1E | 2013 | — |
| 110 | Marc Riera Soler | B2E | 2014 | — |
| 111 | Laia Prats Sala | B2E | 2016 | — |
| 112 | David Rius Pons | IN2E | 2016 | — |
| 115 | Oriol Planas Rovira | B2E | 2017 | — |
| 116 | Marta Casals Gil | B2E | 2017 | — |
| 117 | Xavier Torres Marín | B3E | 2017 | — |
| 118 | Elena Navarro Ruiz | B2E | 2018 | — |
| 119 | Jordi Bonet Clos | B2E | 2018 | — |
| 120 | Sílvia Marquès Pla | B1E | 2018 | — |
| 122 | Cristina Domènech Haro | B2E | 2019 | — |
| 123 | Miquel Sabaté Llop | B3E | 2019 | — |
| 124 | Raquel Moreno Cano | B1E | 2019 | — |
| 125 | Gerard Esteve Comas | B2E | 2020 | — |
| 126 | Irene López Aguilar | B1E | 2020 | — |
| 127 | Àlex Molins Tey | B1E | 2020 | — |
| 129 | Víctor Sánchez Prat | B2E | 2021 | — |
| 130 | Helena Ribas Mora | B1E | 2021 | — |
| 131 | Toni Garriga Lluch | B2E | 2022 | — |
| 132 | Júlia Pascual Roig | B1E | 2022 | — |
| 133 | Ricard Fuentes Vera | B1E | 2022 | — |
| 134 | Neus Barberà Coma | B2E | 2023 | — |
| 135 | Pau Guasch Ribera | B1E | 2023 | — |
| 137 | Daniel Ortega Pons | B1E | 2022 | — |
| 138 | Clàudia Vives Marí | B1E | 2022 | — |
| 140 | Aina Comas Reig | B1E | 2023 | PADI Open Water Diver, homologada a B1E el 20/05/2025 |
| 147 | Eduard Pons Abella | B2E | 2024 | PADI Advanced Open Water; homologació a B2E feta el 02/02/2026 |
| 148 | Sara Jiménez Costa | B1E | 2024 | PADI Open Water Diver; homologació a B1E feta el 24/03/2026 |
| 156 | Bernat Farran Quer | B1E | 2024 | PADI Open Water Diver; homologació a B1E **en tràmit** (demanada el 14/12/2026) |

Per a les inscripcions, el nivell equivalent del 147, el 148 i el 156 compta des de l'alta.

### 8.2 Llicències
Les del 2025 dels socis d'abans de l'1/09/2025 amb nivell es registren com a **declarades** fins al 31/12/2025. La resta són aquestes. El número federatiu és `PROVA-FED-` i el número de soci; el pagament és el mateix dia de la petició, amb targeta.

| Núm. | Soci | Tipus | Demanada | Fins al | Preu | Estat o nota |
|---|---|---|---|---|---|---|
| 141 | Roger Tomàs Vall | Aficionat (any natural) | 10/10/2025 | 31/12/2025 | — | Inclosa al curs C01 |
| 142 | Berta Llorens Pi | Aficionat (any natural) | 10/10/2025 | 31/12/2025 | — | Inclosa al curs C01 |
| 143 | Ivan Romero Salas | Aficionat (any natural) | 10/10/2025 | 31/12/2025 | — | Inclosa al curs C01 |
| 144 | Gemma Casas Brull | Aficionat (any natural) | 10/10/2025 | 31/12/2025 | — | Inclosa al curs C01 |
| 145 | Martí Dalmau Oller | Aficionat (any natural) | 10/10/2025 | 31/12/2025 | — | Inclosa al curs C01 |
| 101 | Teresa Roca Vidal | Aficionat (any natural) | 09/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 102 | Ramon Pujol Serra | Aficionat (any natural) | 10/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 103 | Francesc Bosch Planas | Aficionat (any natural) | 11/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 104 | Joan Serra Camps | Aficionat (any natural) | 12/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 105 | Sergi Mas Oliver | Tècnic (any natural) | 13/12/2025 | 31/12/2026 | 90,00 € | Activa des de l'1/01/2026 |
| 106 | Montserrat Vila Puig | Aficionat (any natural) | 14/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 107 | Núria Coll Bru | Tècnic (any natural) | 15/12/2025 | 31/12/2026 | 90,00 € | Activa des de l'1/01/2026 |
| 108 | Albert Font Casals | Aficionat (any natural) | 16/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 109 | Anna Costa Mir | Tècnic (any natural) | 17/12/2025 | 31/12/2026 | 90,00 € | Activa des de l'1/01/2026 |
| 110 | Marc Riera Soler | Aficionat (any natural) | 18/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 111 | Laia Prats Sala | Aficionat (any natural) | 19/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 112 | David Rius Pons | Tècnic (any natural) | 20/12/2025 | 31/12/2026 | 90,00 € | Activa des de l'1/01/2026 |
| 115 | Oriol Planas Rovira | Aficionat (any natural) | 21/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 116 | Marta Casals Gil | Aficionat (any natural) | 22/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 117 | Xavier Torres Marín | Aficionat (any natural) | 09/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 118 | Elena Navarro Ruiz | Aficionat (any natural) | 10/12/2025 | 31/12/2026 | — | DECLARADA: tramitada per un altre club |
| 119 | Jordi Bonet Clos | Aficionat (any natural) | 11/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 120 | Sílvia Marquès Pla | Aficionat (any natural) | 12/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 122 | Cristina Domènech Haro | Aficionat (any natural) | 13/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 123 | Miquel Sabaté Llop | Aficionat (any natural) | 14/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 124 | Raquel Moreno Cano | Aficionat (any natural) | 15/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 125 | Gerard Esteve Comas | Aficionat (any natural) | 16/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 126 | Irene López Aguilar | Aficionat (any natural) | 17/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 127 | Àlex Molins Tey | Aficionat (any natural) | 18/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 129 | Víctor Sánchez Prat | Aficionat (any natural) | 19/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 130 | Helena Ribas Mora | Aficionat (any natural) | 20/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 131 | Toni Garriga Lluch | Aficionat (any natural) | 21/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 132 | Júlia Pascual Roig | Aficionat (any natural) | 22/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 133 | Ricard Fuentes Vera | Aficionat (any natural) | 09/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 134 | Neus Barberà Coma | Aficionat (any natural) | 10/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 135 | Pau Guasch Ribera | Aficionat (any natural) | 11/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 137 | Daniel Ortega Pons | Aficionat (any natural) | 12/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 138 | Clàudia Vives Marí | Aficionat (any natural) | 13/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 140 | Aina Comas Reig | Aficionat (any natural) | 14/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 141 | Roger Tomàs Vall | Aficionat (any natural) | 15/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 142 | Berta Llorens Pi | Aficionat (any natural) | 16/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 144 | Gemma Casas Brull | Aficionat (any natural) | 17/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 145 | Martí Dalmau Oller | Aficionat (any natural) | 18/12/2025 | 31/12/2026 | 65,00 € | Activa des de l'1/01/2026 |
| 147 | Eduard Pons Abella | Aficionat (any natural) | 16/01/2026 | 31/12/2026 | — | DECLARADA: tramitada per un altre club |
| 148 | Sara Jiménez Costa | Aficionat (365 dies) | 11/03/2026 | 11/03/2027 | 70,00 € | Activa |
| 149 | Nil Rovira Tort | Aficionat (any natural) | 08/04/2026 | 31/12/2026 | — | Inclosa al curs C04 |
| 150 | Mar Vendrell Sust | Aficionat (any natural) | 08/04/2026 | 31/12/2026 | — | Inclosa al curs C04 |
| 151 | Adrià Nadal Ros | Aficionat (any natural) | 08/04/2026 | 31/12/2026 | — | Inclosa al curs C04 |
| 152 | Paula Izquierdo Mas | Aficionat (any natural) | 08/04/2026 | 31/12/2026 | — | Inclosa al curs C04 |
| 153 | Judit Canals Fàbregas | Aficionat (any natural) | 08/04/2026 | 31/12/2026 | — | Inclosa al curs C04 |
| 156 | Bernat Farran Quer | Aficionat (365 dies) | 09/09/2026 | 09/09/2027 | 70,00 € | Activa |
| 105 | Sergi Mas Oliver | Tècnic (any natural) | 10/12/2026 | 31/12/2027 | 90,00 € | Activa des de l'1/01/2027 (tramitada) |
| 107 | Núria Coll Bru | Tècnic (any natural) | 11/12/2026 | 31/12/2027 | 90,00 € | Pagada, per tramitar |
| 108 | Albert Font Casals | Aficionat (any natural) | 12/12/2026 | 31/12/2027 | 65,00 € | Pagada, per tramitar |
| 111 | Laia Prats Sala | Aficionat (any natural) | 13/12/2026 | 31/12/2027 | 65,00 € | Tramitada, esperant el número |
| 115 | Oriol Planas Rovira | Aficionat (any natural) | 14/12/2026 | 31/12/2027 | 65,00 € | Pagada, per tramitar |
| 116 | Marta Casals Gil | Aficionat (any natural) | 15/12/2026 | 31/12/2027 | — | Demanada, pendent de pagar |
| 125 | Gerard Esteve Comas | Aficionat (any natural) | 16/12/2026 | 31/12/2027 | — | Demanada, pendent de pagar |
| 120 | Sílvia Marquès Pla | Aficionat (any natural) | 17/12/2026 | 31/12/2027 | — | Demanada i anul·lada: «M'he equivocat d'any» |

## 9. Cursos i especialitats
Inscripció: el primer alumne de la llista s'inscriu 13 dies abans de la primera sessió, i cada un dels següents, un dia més tard. Paguen el mateix dia. La fitxa de cada curs es publica 30 dies abans. El dossier del club diu que el B1E inclou un any de soci: aquí la quota es cobra a part, com fa l'app.

| Codi | Catàleg | Títol | Dates | Places | Alumnes | Preu | Instructor | Estat a D | Origen | Cartell |
|---|---|---|---|---|---|---|---|---|---|---|
| C01 | B1E | Curs de bussejador 1 estrella · tardor 2025 | 14/10/2025 - 30/11/2025 | 8 | 5 | 400,00 € | Sergi Mas Oliver | Tancada | I | — |
| C02 | SVB | Suport vital bàsic · desembre 2025 | 13/12/2025 - 13/12/2025 | 12 | 7 | 75,00 € | Núria Coll Bru | Tancada | I | — |
| C03 | B2E | Curs de bussejador 2 estrelles · hivern 2026 | 13/01/2026 - 01/03/2026 | 8 | 5 | 475,00 € | David Rius Pons | Tancada | I | — |
| C04 | B1E | Curs de bussejador 1 estrella · primavera 2026 | 14/04/2026 - 21/06/2026 | 8 | 5 | 400,00 € | Sergi Mas Oliver | Tancada | I | — |
| C05 | NITROX | Busseig amb nitrox · maig 2026 | 20/05/2026 - 27/05/2026 | 10 | 5 | 130,00 € | David Rius Pons | Tancada | I | — |
| C06 | BATEIG | Batejos a la piscina · juny 2026 | 28/06/2026 - 28/06/2026 | 6 | 4 | 100,00 € | Núria Coll Bru | Tancada | I | — |
| C07 | RECICL | Reciclatge · 23 d'agost | 23/08/2026 - 23/08/2026 | 6 | 3 | 80,00 € | Sergi Mas Oliver | Tancada | R | `activitat-2026-08-23-reciclatges-i-batejos.jpeg` |
| C08 | BATEIG | Batejos de mar · 23 d'agost | 23/08/2026 - 23/08/2026 | 6 | 3 | 100,00 € | Núria Coll Bru | Tancada | R | `activitat-2026-08-23-reciclatges-i-batejos-quadrat.png` |
| C09 | B2E | Curs de bussejador 2 estrelles · tardor 2026 | 06/10/2026 - 22/11/2026 | 8 | 4 | 400,00 € | David Rius Pons | Feta | I | `curs-b2e-cartell.png` |
| C10 | O2 | Administració d'oxigen · octubre 2026 | 03/10/2026 - 03/10/2026 | 12 | 4 | 75,00 € | Núria Coll Bru | Tancada | I | — |
| C11 | SEC | Vestit sec · novembre 2026 | 28/11/2026 - 29/11/2026 | 6 | 4 | 180,00 € | Sergi Mas Oliver | Tancada | I | `curs-vestit-sec.jpeg` |
| C12 | B3E | Curs de bussejador 3 estrelles + oxigen · 2026-2027 | 17/11/2026 - 31/01/2027 | 6 | 4 | 475,00 € | Sergi Mas Oliver | En curs | I | `curs-b3e-administracio-oxigen-cartell.png` |

### C01 · Curs de bussejador 1 estrella · tardor 2025
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 14/10/2025, dj 16/10/2025, dt 21/10/2025, dj 23/10/2025, dt 28/10/2025, dj 30/10/2025, dt 04/11/2025, dj 06/11/2025, dt 11/11/2025, dj 13/11/2025.
- **Piscina**, Piscina de Sant Adrià, 10:00-12:00: ds 18/10/2025, ds 25/10/2025, ds 08/11/2025, dg 09/11/2025, ds 15/11/2025.
- **Mar**, Palamós, 09:00-13:00: ds 22/11/2025, dg 23/11/2025, ds 29/11/2025, dg 30/11/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 141 Roger Tomàs Vall | 01/10/2025, targeta | 400,00 € | Apte |
| 142 Berta Llorens Pi | 02/10/2025, targeta | 400,00 € | Apte |
| 143 Ivan Romero Salas | 03/10/2025, bizum | 400,00 € | No apte |
| 144 Gemma Casas Brull | 04/10/2025, targeta | 400,00 € | Apte |
| 145 Martí Dalmau Oller | 05/10/2025, targeta | 400,00 € | Apte |

### C02 · Suport vital bàsic · desembre 2025
- **Teoria**, Aula FECDAS, 10:00-14:00: ds 13/12/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 115 Oriol Planas Rovira | 30/11/2025, targeta | 75,00 € | Apte |
| 116 Marta Casals Gil | 01/12/2025, bizum | 75,00 € | Apte |
| 120 Sílvia Marquès Pla | 02/12/2025, targeta | 75,00 € | Apte |
| 124 Raquel Moreno Cano | 03/12/2025, bizum | 75,00 € | Apte |
| 130 Helena Ribas Mora | 04/12/2025, targeta | 75,00 € | Apte |
| 132 Júlia Pascual Roig | 05/12/2025, targeta | 75,00 € | Apte |
| 141 Roger Tomàs Vall | 06/12/2025, targeta | 75,00 € | Apte |

### C03 · Curs de bussejador 2 estrelles · hivern 2026
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 13/01/2026, dj 15/01/2026, dt 20/01/2026, dj 22/01/2026, dt 27/01/2026, dj 29/01/2026, dt 03/02/2026, dj 05/02/2026, dt 10/02/2026.
- **Teoria (SVB)**, Aula FECDAS, 19:00-21:00: dj 12/02/2026, dt 17/02/2026.
- **Piscina**, Piscina de Sant Adrià, 10:00-12:00: ds 17/01/2026, ds 24/01/2026, ds 31/01/2026, ds 07/02/2026.
- **Mar**, Palamós, 09:00-13:00: ds 21/02/2026, dg 22/02/2026, ds 28/02/2026, dg 01/03/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 120 Sílvia Marquès Pla | 31/12/2025, targeta | 475,00 € | Apte |
| 124 Raquel Moreno Cano | 01/01/2026, bizum | 475,00 € | Apte |
| 130 Helena Ribas Mora | 02/01/2026, targeta | 475,00 € | Apte |
| 132 Júlia Pascual Roig | 03/01/2026, targeta | 475,00 € | Apte |
| 135 Pau Guasch Ribera | 04/01/2026, bizum | 475,00 € | Apte |

### C04 · Curs de bussejador 1 estrella · primavera 2026
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 14/04/2026, dj 16/04/2026, dt 21/04/2026, dj 23/04/2026, dt 28/04/2026, dj 30/04/2026, dt 05/05/2026, dj 07/05/2026, dt 12/05/2026, dj 14/05/2026.
- **Piscina**, Piscina de Sant Adrià, 10:00-12:00: ds 18/04/2026, ds 25/04/2026, ds 09/05/2026, ds 16/05/2026, dg 17/05/2026.
- **Mar**, Palamós, 09:00-13:00: ds 06/06/2026, dg 07/06/2026, ds 20/06/2026, dg 21/06/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 149 Nil Rovira Tort | 01/04/2026, transferència | 400,00 € | Apte |
| 150 Mar Vendrell Sust | 02/04/2026, targeta | 400,00 € | Apte |
| 151 Adrià Nadal Ros | 03/04/2026, bizum | 400,00 € | No apte |
| 152 Paula Izquierdo Mas | 04/04/2026, targeta | 400,00 € | Apte |
| 153 Judit Canals Fàbregas | 05/04/2026, targeta | 400,00 € | Apte |

### C05 · Busseig amb nitrox · maig 2026
- **Teoria**, Aula FECDAS, 19:00-21:30: dc 20/05/2026, dc 27/05/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 115 Oriol Planas Rovira | 07/05/2026, targeta | 130,00 € | Apte |
| 116 Marta Casals Gil | 08/05/2026, bizum | 130,00 € | Apte |
| 118 Elena Navarro Ruiz | 09/05/2026, targeta | 130,00 € | Apte |
| 125 Gerard Esteve Comas | 10/05/2026, targeta | 130,00 € | Apte |
| 129 Víctor Sánchez Prat | 11/05/2026, targeta | 130,00 € | Apte |

### C06 · Batejos a la piscina · juny 2026
- **Piscina**, Piscina de Sant Adrià, 10:00-13:00: dg 28/06/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| G01 Mònica Ferreres Blai | 15/06/2026, targeta | 100,00 € | Fet |
| G02 Quim Armengol Sunyer | 16/06/2026, targeta | 100,00 € | Fet |
| G03 Alícia Montes Rubio | 17/06/2026, bizum | 100,00 € | Fet |
| G12 Emma Batalla Vives | 18/06/2026, transferència | 100,00 € | Fet |

### C07 · Reciclatge · 23 d'agost
- **Mar**, Palamós, 09:30-13:30: dg 23/08/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 126 Irene López Aguilar | 10/08/2026, targeta | 80,00 € | Fet |
| 127 Àlex Molins Tey | 11/08/2026, bizum | 80,00 € | Fet |
| 137 Daniel Ortega Pons | 12/08/2026, targeta | 80,00 € | Fet |

### C08 · Batejos de mar · 23 d'agost
- **Mar**, Palamós, 10:00-13:30: dg 23/08/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 155 Lourdes Mestre Gual | 10/08/2026, targeta | 100,00 € | Fet |
| G04 Joel Batalla Vives | 11/08/2026, targeta | 100,00 € | Fet |
| G05 Noemí Cortès Llull | 12/08/2026, bizum | 100,00 € | Fet |

### C09 · Curs de bussejador 2 estrelles · tardor 2026
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 06/10/2026, dj 08/10/2026, dt 13/10/2026, dj 15/10/2026, dt 20/10/2026, dj 22/10/2026, dt 27/10/2026, dj 29/10/2026, dt 03/11/2026.
- **Piscina**, Piscina de Sant Adrià, 10:00-12:00: ds 10/10/2026, ds 17/10/2026, ds 24/10/2026, ds 31/10/2026.
- **Mar**, Palamós, 09:00-13:00: dg 08/11/2026, ds 14/11/2026, ds 21/11/2026, dg 22/11/2026.
- Sense SVB inclòs (400 €).

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 138 Clàudia Vives Marí | 23/09/2026, targeta | 400,00 € | Apte |
| 140 Aina Comas Reig | 24/09/2026, bizum | 400,00 € | Apte |
| 141 Roger Tomàs Vall | 25/09/2026, targeta | 400,00 € | Apte |
| 142 Berta Llorens Pi | 26/09/2026, targeta | 400,00 € | No apte (pendent de reforç) |

### C10 · Administració d'oxigen · octubre 2026
- **Teoria**, Aula FECDAS, 10:00-14:00: ds 03/10/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 115 Oriol Planas Rovira | 20/09/2026, targeta | 75,00 € | Apte |
| 116 Marta Casals Gil | 21/09/2026, bizum | 75,00 € | Apte |
| 125 Gerard Esteve Comas | 22/09/2026, targeta | 75,00 € | Apte |
| 130 Helena Ribas Mora | 23/09/2026, targeta | 75,00 € | Apte |

### C11 · Vestit sec · novembre 2026
- **Mar**, Palamós, 09:00-14:00: ds 28/11/2026, dg 29/11/2026.
- Simpatitzant: 190 €.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 108 Albert Font Casals | 15/11/2026, targeta | 180,00 € | Apte |
| 111 Laia Prats Sala | 16/11/2026, targeta | 180,00 € | Apte |
| 147 Eduard Pons Abella | 17/11/2026, targeta | 180,00 € | Apte |
| 148 Sara Jiménez Costa | 18/11/2026, targeta | 180,00 € | Apte |

### C12 · Curs de bussejador 3 estrelles + oxigen · 2026-2027
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 17/11/2026, dj 19/11/2026, dt 24/11/2026, dj 26/11/2026, dt 01/12/2026, dj 03/12/2026, dj 10/12/2026, dt 15/12/2026, dj 17/12/2026, dt 12/01/2027.
- **Mar**, Palamós, 09:00-13:00: ds 16/01/2027, dg 17/01/2027, ds 30/01/2027, dg 31/01/2027.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 115 Oriol Planas Rovira | 04/11/2026, targeta | 475,00 € | — |
| 116 Marta Casals Gil | 05/11/2026, bizum | 475,00 € | — |
| 118 Elena Navarro Ruiz | 06/11/2026, targeta | 475,00 € | — |
| 125 Gerard Esteve Comas | 07/11/2026, targeta | 475,00 € | — |

### 9.1 Assistència i avaluacions
- Cursos B1E, B2E i B3E: tothom assisteix a totes les sessions passades, tret d'aquestes faltes: C01, el 143 falta el 28/10, el 6/11 i el 15/11/2025; C03, la 124 falta el 29/01/2026; C04, el 151 falta el 25/04, el 07/05 i el 16/05/2026; C09, la 142 falta el 20/10/2026; C12, el 125 falta el 03/12/2026.
- Pràctiques de piscina i de mar: «Assolit» per a tothom, tret de: 143 (C01), «No assolit» a les dues últimes sessions de mar; 151 (C04), «No assolit» a l'última; 152 (C04), «Necessita reforç» el 09/05/2026 («Buidat de màscara») i «Assolit» el 16/05/2026; 142 (C09), «Necessita reforç» el 21/11 i el 22/11/2026 («Control de la flotabilitat»).
- La 142 té una **proposta de reforç oberta**, sense data. És el cas perquè `cursos-demo` la programi.
- Els aptes tenen certificat i titulació nova amb la data de l'última sessió, i tràmit federatiu fet 15 dies després (C09: encara «en tràmit»).
- Llicència inclosa: només als cursos B1E.
- Incidències: C04, 06/06/2026, embarcació, «Sortida amb 40 minuts de retard»; C09, 14/11/2026, meteorologia, «Canvi de cala pel vent».

## 10. Sortides, medi ambient, xerrades i trobades fetes
Regles per a totes:
- **Inscripció:** el primer de la llista s'inscriu 21 dies abans, i cada un dels següents, un dia més tard. Les de S01 i les que caurien abans de l'1/09/2025, l'1/09/2025. Paguen el mateix dia, amb el mètode que hi ha al costat del número (T = targeta, B = Bizum, F = transferència, M = manual (efectiu), D = domiciliació). Gratuïtes: sense mètode.
- **Publicada** 25 dies abans; inscripcions tancades 2 dies abans; feta el mateix dia al vespre; tancada 10 dies després.
- Les sortides amb nivell demanen llicència vigent. Les que no diuen «oberta a no socis» són només per a socis.
- Descripció pública: 2 o 3 frases amb el lloc, el projecte i «Cal portar càmera; si no en tens, te la deixem» a les de medi ambient.

### 10.1 Fitxa de cada activitat
| Codi | Dia | Hora | Títol | Tipus | Subtipus | Projecte | Lloc | Punt de trobada | Nivell | Places | Preu | No socis | Estat | Origen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 | dg 21/09/2025 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Anemone Diving Center (Palamós) | B1E | 12 | 38,00 € | No | Tancada | I |
| S02 | dg 19/10/2025 | 08:15 | Cens als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Tancada | I |
| S03 | dg 09/11/2025 | 09:00 | Sortida de sèniors a la Llosa de Palamós | Sèniors | — | — | Llosa de Palamós | Anemone Diving Center (Palamós) | B1E | 8 | 38,00 € | No | Tancada | I |
| S04 | dg 16/11/2025 | 09:00 | Neteja de fons a la platja del Fòrum | Medi ambient | Neteja | Litoral net | Platja del Fòrum | Seu del club, Moll de la Vela 1 | B1E | 16 | Gratuïta | No | Tancada | I |
| X01 | dj 27/11/2025 | 19:00 | Xerrada: els derelictes de la Costa Brava | Xerrada | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 40 | Gratuïta | Oberta | Tancada | I |
| T01 | dg 14/12/2025 | 14:00 | Dinar de Nadal 2025 | Trobada | — | — | Barcelona | Restaurant (lloc de prova) | — | 60 | 35,00 € | No | Tancada | I |
| X02 | dl 26/01/2026 | 18:30 | La volta al món de Magallanes – J. S. Elcano | Xerrada | — | — | Casa del Mar | Carrer Albareda 1-13, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | R |
| X03 | dg 01/02/2026 | 09:30 | Parlem del Mar Roig! | Xerrada | — | — | Seu del club | Moll de la Vela 1, Sant Adrià de Besòs | — | 40 | Gratuïta | Oberta | Tancada | R |
| S05 | dg 08/02/2026 | 08:00 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Tancada | R |
| J01 | dv 13/03/2026 | 10:00 | Estand a la Mediterranean Diving Show | Jornada oberta | — | — | Fira de Cornellà | Estand 32, Fira de Cornellà | — | 30 | Gratuïta | Oberta | Tancada | R |
| X04 | dl 16/03/2026 | 18:30 | Documental «Perseguint el Granuja» i debat | Xerrada | — | — | Casa del Mar | Carrer Albareda 1-13, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | R |
| S06 | dg 29/03/2026 | 08:00 | Immersió al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Anemone Diving Center (Palamós) | B2E | 8 | 38,00 € | No | Cancel·lada | R |
| S07 | dl 30/03/2026 | 08:00 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Tancada | R |
| S08 | ds 04/04/2026 | 10:30 | Immersió al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Anemone Diving Center (Palamós) | B2E | 8 | 38,00 € | No | Tancada | R |
| S09 | ds 11/04/2026 | 08:00 | Cens ANERIS a Platja d'Aro | Medi ambient | Cens de biodiversitat | ANERIS | Platja d'Aro | Divers Centre d'Immersions, Av. de s'Agaró 136 | B1E | 8 | Gratuïta | No | Tancada | R |
| S10 | dg 19/04/2026 | 11:30 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Tancada | R |
| S11 | dv 01/05/2026 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Anemone Diving Center (Palamós) | B1E | 12 | 38,00 € | No | Tancada | R |
| S12 | ds 02/05/2026 | 08:15 | Immersió a les Gorgònies i Formigues | Immersió | — | — | Illes Formigues | Anemone Diving Center (Palamós) | B1E | 12 | 38,00 € | No | Tancada | R |
| S13 | dg 03/05/2026 | 09:30 | Cens a Blanes | Medi ambient | Cens de biodiversitat | MINKA | Blanes | Centre Blanes Sub | B1E | 10 | 35,00 € | No | Tancada | R |
| S14 | ds 23/05/2026 | 08:15 | Cens al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Anemone Diving Center (Palamós) | B2E | 8 | 38,00 € | No | Tancada | R |
| S15 | dg 24/05/2026 | 08:15 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Tancada | R |
| S16 | dg 31/05/2026 | 08:45 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Varadero Dive, Pl. de Pau Casals 10, Sant Feliu de Guíxols | B1E | 10 | 40,00 € | No | Tancada | R |
| S17 | ds 13/06/2026 | 09:30 | Cens ANERIS a Cadaqués | Medi ambient | Cens de biodiversitat | ANERIS | Cadaqués | Diving Center Cadaqués | B1E | 12 | Gratuïta | No | Tancada | R |
| S18 | ds 27/06/2026 | 09:00 | Neteja de la platja de Sant Adrià | Medi ambient | Neteja | Litoral net | Platja de Sant Adrià | Seu del club, Moll de la Vela 1 | — | 30 | Gratuïta | Oberta | Tancada | I |
| S19 | dg 12/07/2026 | 09:00 | Cens ANERIS a Platja d'Aro | Medi ambient | Cens de biodiversitat | ANERIS | Platja d'Aro | Centre Divers, Platja d'Aro | B1E | 10 | Gratuïta | No | Tancada | R |
| X05 | dl 13/07/2026 | 18:30 | Presentació del llibre «La criminalística en el medi aquàtic i subaquàtic» | Xerrada | — | — | Casa del Mar | Carrer Albareda, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | R |
| S20 | dj 06/08/2026 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Tancada | R |
| S21 | ds 22/08/2026 | 08:15 | Cens MINKA als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Anemone Diving Center (Palamós) | B1E | 14 | 38,00 € | No | Tancada | R |
| S22 | ds 22/08/2026 | 11:15 | Cens MINKA al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Anemone Diving Center (Palamós) | B2E | 10 | 38,00 € | No | Tancada | R |
| S23 | dj 24/09/2026 | 09:00 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Sant Feliu de Guíxols | B1E | 10 | 40,00 € | No | Tancada | R |
| S24 | dg 27/09/2026 | 08:15 | Seguiment SEBIOSUB als Ullastres | Medi ambient | Seguiment científic | SEBIOSUB | Ullastres | Anemone Diving Center (Palamós) | B1E | 7 | 38,00 € | No | Tancada | I |
| J02 | dl 28/09/2026 | 10:00 | Jornada de busseig inclusiu | Jornada oberta | — | — | Piscina de Sant Adrià | Piscina de Sant Adrià | — | 20 | Gratuïta | No | Tancada | R |
| S25 | dg 11/10/2026 | 08:15 | Seguiment SEBIOSUB a les Illes Formigues | Medi ambient | Seguiment científic | SEBIOSUB | Illes Formigues | Anemone Diving Center (Palamós) | B1E | 7 | 38,00 € | No | Tancada | I |
| S26 | dg 25/10/2026 | 09:00 | Plantada i seguiment de posidònia | Medi ambient | Restauració | Acció Posidònia | Palamós | Anemone Diving Center (Palamós) | B1E | 8 | Gratuïta | No | Tancada | I |
| S27 | ds 07/11/2026 | 11:00 | Cens ANERIS amb Blaumar | Medi ambient | Cens de biodiversitat | ANERIS | L'Escala (lloc de prova) | Centre Blaumar | B1E | 12 | Gratuïta | No | Tancada | R |
| S28 | dg 15/11/2026 | 08:00 | Projecte Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Tancada | R |
| S29 | dg 15/11/2026 | 11:30 | Projecte La Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Anemone Diving Center (Palamós) | B1E | 10 | 38,00 € | No | Feta | R |
| T02 | dg 13/12/2026 | 14:00 | Dinar de Nadal 2026 | Trobada | — | — | Barcelona | Restaurant (lloc de prova) | — | 60 | 35,00 € | No | Feta | R |

### 10.2 Participants
| Codi | Inscrits | Total | Nota |
|---|---|---|---|
| S01 | 124 B, 119 T, 132 T, 106 T, 107 T, 133 T, 108 F | 7 | No es presenta el 108 |
| S02 | 109 T, 137 T, 132 T, 119 T, 130 T, 110 T, 122 F, 118 T | 8 | — |
| S03 | 137 T, 132 T, 134 T, 130 T, 111 T | 5 | — |
| S04 | 130, 101, 105, 126, 106, 116, 125, 132, 119, 112 | 10 | — |
| X01 | 115, 112, 131, 132, 122, 136, 107, 127, 128; no socis: G06, G07, G11 | 12 | No es presenta el 128 |
| T01 | 118 B, 104 T, 101 B, 109 F, 143 B, 114 F, 122 T, 111 T, 113 F, 102 F, 107 T, 110 T, 124 B, 121 F, 116 B, 103 B, 117 T, 135 B | 18 | Preu de prova |
| X02 | 125, 129, 119, 131, 117, 137, 139, 110, 128, 145; no socis: G06, G07, G08, G11 | 14 | No es presenta el 145. Fins a les 20:30. Entrada lliure |
| X03 | 138, 122, 132, 135, 128, 117, 139, 142, 141, 137, 134, 136; no socis: G01, G09 | 14 | No es presenta el 136. Inscripcions fins al 22/01/2026: qui segons la regla s'hi apuntaria més tard, ho fa el 22/01 |
| S05 | 108 T, 132 T, 109 T, 135 B, 111 T, 130 T, 124 B | 7 | No es presenta el 124 |
| J01 | 102, 146, 128, 124, 105, 130, 117, 113, 112; no socis: G01, G02, G08 | 12 | No es presenta el 112. Del 13 al 15/03. Els inscrits són els voluntaris i visitants; sorteig d'una quota d'un any |
| X04 | 112, 101, 144, 110, 127, 109, 140, 113, 130; no socis: G06, G07, G11 | 12 | Fins a les 20:00. Entrada lliure |
| S06 | 132 T, 108 B, 105 T, 112 T, 120 T, 124 B | 6 | Cancel·lada el 27/03/2026: «Mala mar; es reprograma al 4 d'abril». Devolució del 100 % a tothom |
| S07 | 111 T, 134 F, 147 T, 129 B, 109 B, 138 T | 6 | — |
| S08 | 132 T, 108 F, 105 B, 112 B, 120 T, 124 B, 116 B | 7 | — |
| S09 | 115, 109, 127, 120, 138, 104, 148, 107 | 8 | Llista d'espera que no va entrar: 119, 117. Vaixell i ampolla coberts; 2 persones es van quedar a la llista d'espera |
| S10 | 103 B, 127 B, 135 B, 129 T, 102 T, 125 T, 147 T | 7 | — |
| S11 | 138 T, 132 T, 127 B, 105 T, 144 T, 145 T, 119 T, 147 T | 8 | S'havia inscrit el 112 (F): «Canvi de feina; anul·lat 10 dies abans, devolució íntegra» |
| S12 | 134 B, 138 T, 124 B, 148 T, 107 T, 108 B, 144 T, 123 F | 8 | No es presenta el 123 |
| S13 | 105 B, 140 B, 132 T, 135 B, 115 T, 122 T | 6 | — |
| S14 | 111 T, 120 T, 147 T, 124 B, 110 T, 132 T | 6 | — |
| S15 | 122 F, 112 T, 120 F, 138 T, 111 T, 148 T, 144 T | 7 | — |
| S16 | 132 T, 148 T, 126 T, 107 T, 147 T, 111 T, 137 T | 7 | — |
| S17 | 137, 108, 141, 138, 120, 140, 142, 122, 126, 107 | 10 | — |
| S18 | 144, 123, 119, 122, 130, 136, 129, 148, 116, 141, 135; no socis: G01, G09, G10 | 14 | — |
| S19 | 135, 145, 108, 116, 147, 117, 102, 111 | 8 | — |
| X05 | 152, 133, 148, 150, 127, 116, 103, 120; no socis: G06, G08, G11 | 11 | No es presenta el 120 |
| S20 | 105 T, 120 T, 141 T, 137 T, 126 T, 108 B | 6 | S'havia inscrit el 104 (B): «No puc venir; anul·lat 9 dies abans, devolució íntegra» |
| S21 | 108 T, 142 T, 127 B, 115 T, 153 T, 105 T, 130 T, 117 T, 134 T | 9 | — |
| S22 | 130 T, 117 B, 111 T, 104 T, 105 T | 5 | — |
| S23 | 147 F, 153 T, 109 T, 148 T, 108 B, 141 T | 6 | — |
| S24 | 105 F, 130 T, 124 B, 127 B, 115 T, 120 T, 144 T | 7 | No es presenta el 144. El projecte (15/09-15/10, 7 places) és real; el dia concret és inventat |
| J02 | — | 0 | Amb una fundació col·laboradora. SENSE cap llista de participants; només 4 voluntaris a les hores de voluntariat |
| S25 | 115 T, 138 T, 120 T, 105 T, 104 T, 130 T | 6 | Com S24 |
| S26 | 142, 135, 112, 110, 141, 108 | 6 | — |
| S27 | 117, 108, 101, 130, 138, 107, 111, 115, 134 | 9 | No es presenta el 134. La població del centre s'ha de comprovar |
| S28 | 144 T, 137 T, 111 T, 150 T, 132 T, 109 F, 142 T | 7 | — |
| S29 | 108 T, 149 F, 104 T, 129 B, 107 T, 111 T, 132 T | 7 | No es presenta el 132. Es deixa «Feta» SENSE resultats ambientals: és la feina pendent que veurà cursos-demo |
| T02 | 147 T, 105 T, 115 T, 128 B, 112 T, 139 F, 118 F, 103 F, 155 T, 124 B, 120 B, 125 T, 129 F, 113 F, 145 T, 152 T, 144 T, 127 B, 142 T, 116 B | 20 | No es presenta el 116. Data real; lloc i preu de prova |

### 10.3 Resultats ambientals (inventats)
| Codi | Residus | Espècies observades | Observacions |
|---|---|---|---|
| S02 | 1,20 kg | Mero, Medusa ou ferrat, Castanyola, Escórpora, Cranc ermità, Sípia, Gorgònia blanca, Nudibranqui vaqueta suïssa, Serrà, Morena, Nacra, Salpa, Pop, Corall vermell | Bona visibilitat, uns 12 m. Dos grups. |
| S04 | 46,50 kg | Posidònia, Cranc ermità | Sobretot plàstic, ampolles de vidre i xarxa vella. |
| S05 | 0,00 kg | Eriçó negre, Serrà, Mero, Salpa, Anèmona, Llagosta, Gorgònia blanca, Congre, Fadrí, Tord, Pop, Sípia, Esponja groga, Oblada | Aigua a 13 graus. Molts nudibranquis. |
| S07 | 0,30 kg | Pop, Estrella vermella, Reig, Nudibranqui vaqueta suïssa, Sard, Escórpora, Castanyola, Serrà, Esponja groga, Donzella, Cranc ermità, Nacra | Corrent moderat a la segona immersió. |
| S08 | 0,00 kg | Salpa, Estrella vermella, Tord, Sípia, Corall vermell, Serrà, Mero, Esponja groga, Pop, Nudibranqui flabel·lina, Oblada | Data nova de la sortida del 29 de març. |
| S09 | 0,80 kg | Anèmona, Donzella, Nudibranqui vaqueta suïssa, Gorgònia vermella, Salpa, Sard, Corall vermell, Nudibranqui flabel·lina, Morena, Oblada, Estrella vermella, Cranc ermità, Escórpora, Tord | Vaixell i ampolla inclosos. Sortida plena. |
| S10 | 0,15 kg | Llagosta, Tord, Corall vermell, Congre, Nudibranqui vaqueta suïssa, Salpa, Nacra, Donzella, Variada, Nudibranqui flabel·lina | Càmera deixada pel club a dues persones. |
| S13 | 2,10 kg | Reig, Fadrí, Anèmona, Eriçó negre, Posidònia, Mero, Sípia, Gorgònia blanca, Nudibranqui flabel·lina, Donzella, Congre, Medusa ou ferrat | Zona de roca i posidònia. |
| S14 | 0,00 kg | Congre, Sípia, Variada, Cranc ermità, Gorgònia blanca, Nudibranqui vaqueta suïssa, Corall vermell, Esponja groga | Seguiment de gorgònies al derelicte. |
| S15 | 0,25 kg | Variada, Escórpora, Nudibranqui flabel·lina, Nacra, Fadrí, Llagosta, Eriçó negre, Pop, Medusa ou ferrat | Un peix lluna a prop de la superfície. |
| S17 | 0,60 kg | Eriçó negre, Anèmona, Llagosta, Estrella vermella, Variada, Reig, Esponja groga, Sard, Morena, Fadrí, Donzella, Corall vermell, Congre | Amb la FECDAS. Aire i vaixell coberts. |
| S18 | 83,00 kg | Posidònia, Cranc ermità | Neteja de sorra i de primera línia d'aigua, sense bussejar. |
| S19 | 0,40 kg | Mero, Corall vermell, Anèmona, Castanyola, Sípia, Llagosta, Medusa ou ferrat, Oblada | Aigua a 24 graus, molt bona visibilitat. |
| S21 | 0,35 kg | Serrà, Corall vermell, Medusa ou ferrat, Esponja groga, Morena, Reig, Llagosta, Oblada | Dos grups, B1E i B2E. |
| S22 | 0,00 kg | Nacra, Cranc ermità, Medusa ou ferrat, Sípia, Pop, Escórpora, Corall vermell, Gorgònia vermella, Llagosta, Salpa | Segona sortida del mateix dia. |
| S24 | 0,10 kg | Tord, Estrella vermella, Medusa ou ferrat, Anèmona, Cranc ermità, Sard, Reig, Gorgònia blanca, Nudibranqui flabel·lina, Castanyola, Variada | Fotografies pujades a MINKA. 7 places, plena. |
| S25 | 0,00 kg | Morena, Estrella vermella, Esponja groga, Reig, Corall vermell, Medusa ou ferrat, Eriçó negre, Congre, Oblada, Salpa, Posidònia, Fadrí, Anèmona | Transsecte de 50 m amb dues parelles. |
| S26 | 0,00 kg | Anèmona, Cranc ermità, Donzella, Fadrí, Nudibranqui flabel·lina, Medusa ou ferrat, Castanyola, Pop, Serrà, Sípia | Revisió dels feixos marcats a la primavera. |
| S27 | 0,70 kg | Reig, Gorgònia vermella, Estrella vermella, Gorgònia blanca, Nacra, Corall vermell, Morena, Llagosta, Escórpora, Eriçó negre, Serrà, Castanyola, Nudibranqui vaqueta suïssa | Amb la FECDAS i Blaumar. |
| S28 | 0,20 kg | Morena, Llagosta, Serrà, Escórpora, Congre, Esponja groga, Corall vermell, Variada, Nudibranqui vaqueta suïssa, Mero | Cal portar càmera. |

### 10.4 Cartells i imatges
Tots són a `static/img/web/cris1954/`, amb permís (decisió 107). Les activitats que no surten aquí van sense cartell.

| Codi | Fitxer |
|---|---|
| X03 | `xerrada-mar-roig-2026-02-01.jpg` |
| S05 | `activitat-2026-02-08-llosa-palamos.jpeg` |
| J01 | `sorteig-fira-2026.jpeg` |
| S06 | `activitat-2026-03-29-boreas.jpg` |
| S07 | `activitat-2026-03-30-llosa-palamos.jpg` |
| S08 | `activitat-2026-04-04-boreas.jpg` |
| S09 | `activitat-2026-04-11-platja-daro-aneris.jpg` |
| S10 | `activitat-2026-04-19-llosa-palamos.jpg` |
| S11 | `activitat-2026-05-01-ullastres.jpg` |
| S12 | `activitat-2026-05-02-gorgonies-formigues.jpg` |
| S13 | `activitat-2026-05-03-blanes.jpg` |
| S14 | `activitat-2026-05-23-boreas.jpg` |
| S15 | `activitat-2026-05-24-llosa-palamos.jpg` |
| S16 | `activitat-2026-05-31-cova-del-dofi.png` |
| S17 | `activitat-2026-06-13-cadaques.png` |
| S20 | `activitat-2026-08-06-ullastres.png` |
| S21 | `activitat-2026-08-22-minka-ullastres.jpeg` |
| S22 | `activitat-2026-08-22-minka-boreas-llosa.jpeg` |
| S23 | `activitat-2026-09-24-cova-del-dofi.jpg` |
| J02 | `jornada-busseig-inclusiu.jpg` |
| S28 | `activitat-2026-11-15-ullastres.png` |
| S29 | `activitat-2026-11-15-llosa-palamos.png` |

### 10.5 Incidències
S07, meteorologia, «Corrent més fort del previst; segona immersió més curta». S12, embarcació, «Canvi de vaixell a última hora». S17, material, «Un regulador del centre canviat abans d'entrar». S28, retard, «Sortida 25 minuts tard». Cap incidència no parla de salut.

## 11. Activitats futures
Dates relatives a D (el dia de la càrrega): «dg +2» vol dir el segon diumenge després de D. Tot inventat. S'inscriuen entre D−10 i D−1.

| Codi | Quan | Títol | Tipus | Nivell | Places | Preu | Estat | Inscrits |
|---|---|---|---|---|---|---|---|---|
| F01 | dg +2, 08:15 | Cens a la Llosa de Palamós | Medi ambient, cens, MINKA | B1E | 10 | 38,00 € | Oberta, amb lloc | 115 T, 130 T, 132 T, 150 T; 116 pendent de pagar |
| F02 | dg +3, 08:15 | Immersió als Ullastres | Immersió | B1E | 6 | 38,00 € | Plena | 107 T, 111 T, 115 T, 120 T, 125 T, 138 T; espera: 124, 135, 152 |
| F03 | ds +3, 10:30 | Immersió al Boreas | Medi ambient, cens, MINKA | B2E | 8 | 38,00 € | Inscripcions tancades | 105 T, 108 T, 116 B, 119 T, 124 B |
| F04 | dj +4, 19:00 | Xerrada: història del busseig a Barcelona | Xerrada, a la seu, oberta a no socis | — | 40 | Gratuïta | Oberta | 103, 113, 114, 136, G06, G11 |
| F05 | ds +5, 10:00 | Neteja de fons a la platja del Fòrum | Medi ambient, neteja, Litoral net | B1E | 16 | Gratuïta | Oberta | 107, 124, 132, 142 |
| F06 | ds +6, 10:00 | Batejos a la piscina | Especialitat BATEIG, oberta a no socis | — | 6 | 100,00 € | Oberta | G09 T; 136 pendent de pagar |
| F07 | dg +7, 09:00 | Sortida de sèniors | Sèniors, Cova del Dofí | B1E | 8 | 40,00 € | Esborrany | — |
| F08 | dg +4, 08:15 | Immersió a les Illes Formigues | Immersió | B1E | 10 | 38,00 € | Cancel·lada a D−1: «El centre no té vaixell aquell dia» | 126 T, 127 B, 137 T; devolució **pendent que la decideixi el tresorer** |
| F09 | dt +4 fins a 9 setmanes després | Curs de bussejador 1 estrella · hivern 2027 | Curs B1E: 10 teòriques (dt i dj, 19:00-21:00), 5 de piscina (ds, 10:00-12:00), 4 de mar | — | 8 | 400,00 € | Oberta | 155 T, G09 T, Òscar Vilanova (157) pendent de pagar |
| F10 | dc +7 i +8, 19:00 | Busseig amb nitrox | Especialitat NITROX | B1E | 10 | 130,00 € | Esborrany | — |
| F11 | dv +5, 20:00 | Busseig nocturn | Especialitat NOCT | B1E | 6 | 90,00 € | Oberta | 130 T, 132 T |
| F12 | ds +8, 09:00 | Jornada oberta: vine a conèixer el club | Jornada oberta, a la seu, oberta a no socis | — | 50 | Gratuïta | Oberta | 101, 109, 111, G01, G02, G03, G10 |

Lloc i punt de trobada: els mateixos que les activitats iguals de l'apartat 10. El curs C12 també té sessions futures. El 155 i la G09 no tenen nivell: per això poden fer F09. Si algun inscrit no té llicència vigent aquell dia, l'activitat es crea amb els requisits en mode «només avisa», i es veu l'avís.

## 12. Material
### 12.1 Inventari (77 peces)
| Codi | Tipus | Talla | Litres | Compra | Cost | Propera revisió | Estat |
|---|---|---|---|---|---|---|---|
| ALE-01 | Aletes | 38-39 | — | 14/03/2023 | 42,00 € | — | Disponible |
| ALE-02 | Aletes | 38-39 | — | 14/03/2023 | 42,00 € | — | Disponible |
| ALE-03 | Aletes | 40-41 | — | 14/03/2023 | 42,00 € | — | Disponible |
| ALE-04 | Aletes | 40-41 | — | 14/03/2023 | 42,00 € | — | Disponible |
| ALE-05 | Aletes | 42-43 | — | 14/03/2023 | 42,00 € | — | Disponible |
| ALE-06 | Aletes | 42-43 | — | 14/03/2023 | 42,00 € | — | Disponible |
| ALE-07 | Aletes | 44-45 | — | 14/03/2023 | 42,00 € | — | Disponible |
| ALE-08 | Aletes | 44-45 | — | 14/03/2023 | 42,00 € | — | Disponible |
| MAS-01 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| MAS-02 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| MAS-03 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| MAS-04 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| MAS-05 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| MAS-06 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| MAS-07 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| MAS-08 | Màscara | única | — | 14/03/2023 | 35,00 € | — | Disponible |
| TUB-01 | Tub | única | — | 14/03/2023 | 12,00 € | — | Disponible |
| TUB-02 | Tub | única | — | 14/03/2023 | 12,00 € | — | Disponible |
| TUB-03 | Tub | única | — | 14/03/2023 | 12,00 € | — | Disponible |
| TUB-04 | Tub | única | — | 14/03/2023 | 12,00 € | — | Disponible |
| TUB-05 | Tub | única | — | 14/03/2023 | 12,00 € | — | Disponible |
| TUB-06 | Tub | única | — | 14/03/2023 | 12,00 € | — | Disponible |
| NEO-01 | Neoprè | S | — | 02/10/2023 | 145,00 € | — | Disponible |
| NEO-02 | Neoprè | S | — | 02/10/2023 | 145,00 € | — | Disponible |
| NEO-03 | Neoprè | M | — | 02/10/2023 | 145,00 € | — | Disponible |
| NEO-04 | Neoprè | M | — | 02/10/2023 | 145,00 € | — | Disponible |
| NEO-05 | Neoprè | M | — | 02/10/2023 | 145,00 € | — | Disponible |
| NEO-06 | Neoprè | L | — | 02/10/2023 | 145,00 € | — | Disponible |
| NEO-07 | Neoprè | L | — | 02/10/2023 | 145,00 € | — | Disponible |
| NEO-08 | Neoprè | XL | — | 02/10/2023 | 145,00 € | — | Disponible |
| ESC-01 | Escarpins | 38 | — | 02/10/2023 | 26,00 € | — | Disponible |
| ESC-02 | Escarpins | 40 | — | 02/10/2023 | 26,00 € | — | Disponible |
| ESC-03 | Escarpins | 41 | — | 02/10/2023 | 26,00 € | — | Disponible |
| ESC-04 | Escarpins | 42 | — | 02/10/2023 | 26,00 € | — | Disponible |
| ESC-05 | Escarpins | 43 | — | 02/10/2023 | 26,00 € | — | Disponible |
| ESC-06 | Escarpins | 44 | — | 02/10/2023 | 26,00 € | — | Disponible |
| PLO-01 | Ploms | joc 6 kg | — | 20/05/2021 | 18,00 € | — | Disponible |
| PLO-02 | Ploms | joc 6 kg | — | 20/05/2021 | 18,00 € | — | Disponible |
| PLO-03 | Ploms | joc 6 kg | — | 20/05/2021 | 18,00 € | — | Disponible |
| PLO-04 | Ploms | joc 6 kg | — | 20/05/2021 | 18,00 € | — | Disponible |
| PLO-05 | Ploms | joc 6 kg | — | 20/05/2021 | 18,00 € | — | Disponible |
| PLO-06 | Ploms | joc 6 kg | — | 20/05/2021 | 18,00 € | — | Donada de baixa: «Cinturó trencat» |
| JAQ-01 | Jaquet | S | — | 18/02/2022 | 245,00 € | — | Disponible |
| JAQ-02 | Jaquet | S | — | 18/02/2022 | 245,00 € | — | Disponible |
| JAQ-03 | Jaquet | M | — | 18/02/2022 | 245,00 € | — | Disponible |
| JAQ-04 | Jaquet | M | — | 18/02/2022 | 245,00 € | — | Disponible |
| JAQ-05 | Jaquet | L | — | 18/02/2022 | 245,00 € | — | Disponible |
| JAQ-06 | Jaquet | L | — | 18/02/2022 | 245,00 € | — | Disponible |
| REG-01 | Regulador | única | — | 18/02/2022 | 289,00 € | 20/11/2027 | Disponible |
| REG-02 | Regulador | única | — | 18/02/2022 | 289,00 € | 20/11/2027 | Disponible |
| REG-03 | Regulador | única | — | 18/02/2022 | 289,00 € | 20/11/2027 | Disponible |
| REG-04 | Regulador | única | — | 18/02/2022 | 289,00 € | 20/11/2027 | Disponible |
| REG-05 | Regulador | única | — | 18/02/2022 | 289,00 € | 15/12/2026 (vençuda) | Disponible |
| REG-06 | Regulador | única | — | 18/02/2022 | 289,00 € | 20/11/2027 | En revisió |
| ORD-01 | Ordinador | única | — | 11/06/2024 | 199,00 € | — | Disponible |
| ORD-02 | Ordinador | única | — | 11/06/2024 | 199,00 € | — | Disponible |
| ORD-03 | Ordinador | única | — | 11/06/2024 | 199,00 € | — | Disponible |
| ORD-04 | Ordinador | única | — | 11/06/2024 | 199,00 € | — | Disponible |
| BRU-01 | Brúixola | única | — | 11/06/2024 | 45,00 € | — | Disponible |
| BRU-02 | Brúixola | única | — | 11/06/2024 | 45,00 € | — | Disponible |
| BRU-03 | Brúixola | única | — | 11/06/2024 | 45,00 € | — | Disponible |
| BOI-01 | Boia | única | — | 11/06/2024 | 42,00 € | — | Disponible |
| BOI-02 | Boia | única | — | 11/06/2024 | 42,00 € | — | Disponible |
| BOI-03 | Boia | única | — | 11/06/2024 | 42,00 € | — | Disponible |
| BOI-04 | Boia | única | — | 11/06/2024 | 42,00 € | — | Disponible |
| LLA-01 | Llanterna | única | — | 11/06/2024 | 59,00 € | — | Disponible |
| LLA-02 | Llanterna | única | — | 11/06/2024 | 59,00 € | — | Disponible |
| LLA-03 | Llanterna | única | — | 11/06/2024 | 59,00 € | — | Disponible |
| LLA-04 | Llanterna | única | — | 11/06/2024 | 59,00 € | — | Disponible |
| GAN-01 | Ganivet de seguretat | única | — | 20/05/2021 | 25,00 € | — | Disponible |
| GAN-02 | Ganivet de seguretat | única | — | 20/05/2021 | 25,00 € | — | Disponible |
| AMP-01 | Ampolla | única | 12 | 09/09/2021 | 185,00 € | 10/01/2027 | Disponible |
| AMP-02 | Ampolla | única | 12 | 09/09/2021 | 185,00 € | 09/09/2027 | Disponible |
| AMP-03 | Ampolla | única | 12 | 09/09/2021 | 185,00 € | 09/09/2027 | Disponible |
| AMP-04 | Ampolla | única | 12 | 09/09/2021 | 185,00 € | 09/09/2027 | En revisió |
| AMQ-01 | Ampolla | única | 15 | 09/09/2021 | 205,00 € | 10/01/2027 | Disponible |
| AMQ-02 | Ampolla | única | 15 | 09/09/2021 | 205,00 € | 09/09/2027 | Disponible |

### 12.2 Revisions fetes
- Reguladors REG-01 a REG-06: 20/11/2025 (45,00 € cada un, apte) i, del 01 al 04, 18/11/2026 (apte). El REG-05 no s'hi va portar i la revisió li va vèncer el 15/12/2026. El REG-06 és al taller, amb nota «Pèrdua a la segona etapa». La factura del 2026 inclou els sis.
- Ampolles: 09/09/2025, inspecció visual apta, totes. L'AMP-04 és al taller des del 01/12/2026.

### 12.3 Lots assignats i entregats
Un lot és neoprè, jaquet, regulador i ampolla. Es lliura el dia de la sessió i es torna el mateix dia.

| Activitat | Quan | Persona | Peces |
|---|---|---|---|
| C01 | totes les sessions de piscina i de mar | 141 Roger Tomàs Vall | NEO-01, JAQ-01, REG-01, AMP-01 |
| C01 | totes les sessions de piscina i de mar | 142 Berta Llorens Pi | NEO-03, JAQ-03, REG-03, AMP-02 |
| C01 | totes les sessions de piscina i de mar | 143 Ivan Romero Salas | NEO-04, JAQ-04, REG-04, AMP-03 |
| C01 | totes les sessions de piscina i de mar | 144 Gemma Casas Brull | NEO-05, JAQ-05, REG-05, AMQ-01 |
| C01 | totes les sessions de piscina i de mar | 145 Martí Dalmau Oller | NEO-02, JAQ-02, REG-02, AMQ-02 |
| C04 | totes les sessions de piscina i de mar | 149 Nil Rovira Tort | NEO-01, JAQ-01, REG-01, AMP-01 |
| C04 | totes les sessions de piscina i de mar | 150 Mar Vendrell Sust | NEO-03, JAQ-03, REG-03, AMP-02 |
| C04 | totes les sessions de piscina i de mar | 151 Adrià Nadal Ros | NEO-04, JAQ-04, REG-04, AMP-03 |
| C04 | totes les sessions de piscina i de mar | 152 Paula Izquierdo Mas | NEO-05, JAQ-05, REG-05, AMQ-01 |
| C04 | totes les sessions de piscina i de mar | 153 Judit Canals Fàbregas | NEO-02, JAQ-02, REG-02, AMQ-02 |
| S11 | 01/05/2026 | 138 Clàudia Vives Marí | NEO-01, JAQ-01, REG-01, AMP-01 |
| S11 | 01/05/2026 | 132 Júlia Pascual Roig | NEO-03, JAQ-03, REG-03, AMP-02 |
| S20 | 06/08/2026 | 105 Sergi Mas Oliver | NEO-01, JAQ-01, REG-01, AMP-01 |
| S20 | 06/08/2026 | 120 Sílvia Marquès Pla | NEO-03, JAQ-03, REG-03, AMP-02 |
| S24 | 27/09/2026 | 105 Sergi Mas Oliver | NEO-01, JAQ-01, REG-01, AMP-01 |
| S24 | 27/09/2026 | 130 Helena Ribas Mora | NEO-03, JAQ-03, REG-03, AMP-02 |
| S28 | 15/11/2026 | 144 Gemma Casas Brull | NEO-01, JAQ-01, REG-01, AMP-01 |
| S28 | 15/11/2026 | 137 Daniel Ortega Pons | NEO-03, JAQ-03, REG-03, AMP-02 |

- **Lloguer al centre:** S12 i S21, equip complet per a dues persones de cada llista (les dues primeres), a la tarifa de l'apartat 3.4; llista enviada al centre 3 dies abans.
- **Equip propi:** la resta de participants de les immersions.
- **Sense tornar:** NEO-06 i ORD-02, lliurats a la 132 el 15/11/2026 (S28) i encara no tornats. És el cas perquè `material-demo` ho resolgui.
- **Lots típics per plantilla:** piscina, 1 de cada (aletes, màscara, tub, neoprè, ploms, jaquet, regulador, ampolla); mar, el mateix i escarpins.

## 13. Despeses, ingressos, ajut i voluntariat
### 13.1 Proveïdors (inventats)
| Codi | Nom | NIF |
|---|---|---|
| PV1 | Centre de busseig de Palamós (prova) | PROVA-NIF-01 |
| PV2 | Centre de busseig de la Costa Brava (prova) | PROVA-NIF-02 |
| PV3 | Piscina municipal (prova) | PROVA-NIF-03 |
| PV4 | Assegurances del Litoral (prova) | PROVA-NIF-04 |
| PV5 | Impremta del Port (prova) | PROVA-NIF-05 |
| PV6 | Taller de reguladors (prova) | PROVA-NIF-06 |
| PV7 | Material Subaquàtic Besòs (prova) | PROVA-NIF-07 |
| PV8 | Restaurant de Nadal (prova) | PROVA-NIF-08 |
| PV9 | Serveis web (prova) | PROVA-NIF-09 |

### 13.2 Despeses (50)
Número de factura: `PROVA-` i l'ordre d'aquesta taula. L'IVA és inclòs a l'import. Es paguen 5 dies després de la factura des de «Banc principal», tret de les que ho diuen. «Imputada a» vol dir repartida del tot a aquella activitat.

| Ordre | Data | Proveïdor | Categoria | Descripció | Import | IVA | Departament | Imputada a | Estat | Ajut |
|---|---|---|---|---|---|---|---|---|---|---|
| 001 | 15/09/2025 | PV4 | Altres | Assegurança de responsabilitat civil 2025-2026 | 640,00 € | exempt | General | — | Pagada | — |
| 002 | 27/09/2025 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S01) | 210,00 € | 36,45 € | Sortides | S01 | Pagada | — |
| 003 | 25/10/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S02) | 240,00 € | 41,65 € | Biologia i Medi Ambient | S02 | Pagada | — |
| 004 | 15/11/2025 | PV1 | Embarcació | Vaixell i ampolles, 5 persones (S03) | 150,00 € | 26,03 € | Sortides | S03 | Pagada | — |
| 005 | 20/11/2025 | PV6 | Altres | Revisió anual de 6 reguladors | 270,00 € | 46,86 € | Material | — | Pagada | — |
| 006 | 04/12/2025 | PV3 | Instal·lacions | Lloguer de la piscina, 5 sessions (C01) | 225,00 € | 39,05 € | Escola | C01 | Pagada | — |
| 007 | 05/12/2025 | PV1 | Embarcació | Sortides de mar, 4 dies i 6 persones (C01) | 600,00 € | 104,13 € | Escola | C01 | Pagada | — |
| 008 | 15/12/2025 | PV8 | Altres | Dinar de Nadal 2025, 18 coberts | 630,00 € | 57,27 € | General | T01 | Pagada | — |
| 009 | 22/01/2026 | PV5 | Altres | Cartells de les conferències | 48,00 € | 8,33 € | Història | X02 | Pagada | — |
| 010 | 10/02/2026 | PV7 | Altres | 2 jaquets i 4 màscares | 612,00 € | 106,21 € | Material | — | Pagada | — |
| 011 | 14/02/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S05) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S05 | Pagada | — |
| 012 | 05/03/2026 | PV3 | Instal·lacions | Lloguer de la piscina, 4 sessions (C03) | 180,00 € | 31,24 € | Escola | C03 | Pagada | — |
| 013 | 06/03/2026 | PV1 | Embarcació | Sortides de mar, 4 dies i 6 persones (C03) | 600,00 € | 104,13 € | Escola | C03 | Pagada | — |
| 014 | 06/03/2026 | PV5 | Altres | Lones i fulletons per a la fira | 189,00 € | 32,80 € | Comunicació | J01 | Pagada | — |
| 015 | 05/04/2026 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S07) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S07 | Pagada | — |
| 016 | 10/04/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S08) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S08 | Pagada | — |
| 017 | 17/04/2026 | PV2 | Embarcació | Vaixell i ampolles, 8 persones (S09) | 256,00 € | 44,43 € | Biologia i Medi Ambient | S09 | Pagada | J1 |
| 018 | 25/04/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S10) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S10 | Pagada | — |
| 019 | 05/05/2026 | PV7 | Altres | Boia (factura duplicada) | 42,00 € | 7,29 € | Material | — | Anul·lada | — |
| 020 | 07/05/2026 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S11) | 240,00 € | 41,65 € | Sortides | S11 | Pagada | — |
| 021 | 08/05/2026 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S12) | 240,00 € | 41,65 € | Sortides | S12 | Pagada | — |
| 022 | 09/05/2026 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S13) | 192,00 € | 33,32 € | Biologia i Medi Ambient | S13 | Pagada | — |
| 023 | 29/05/2026 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S14) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S14 | Pagada | — |
| 024 | 30/05/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S15) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S15 | Pagada | — |
| 025 | 02/06/2026 | PV7 | Altres | Bosses i guants per a les neteges | 96,00 € | 16,66 € | Biologia i Medi Ambient | S18 | Pagada | J1 |
| 026 | 06/06/2026 | PV2 | Embarcació | Vaixell i ampolles, 7 persones (S16) | 224,00 € | 38,88 € | Sortides | S16 | Pagada | — |
| 027 | 18/06/2026 | PV5 | Altres | Fitxes d'espècies plastificades | 74,00 € | 12,84 € | Biologia i Medi Ambient | — | Pagada | J1 |
| 028 | 19/06/2026 | PV2 | Embarcació | Vaixell i ampolles, 10 persones (S17) | 320,00 € | 55,54 € | Biologia i Medi Ambient | S17 | Pagada | J1 |
| 029 | 25/06/2026 | PV3 | Instal·lacions | Lloguer de la piscina, 5 sessions (C04) | 225,00 € | 39,05 € | Escola | C04 | Pagada | — |
| 030 | 26/06/2026 | PV1 | Embarcació | Sortides de mar, 4 dies i 6 persones (C04) | 600,00 € | 104,13 € | Escola | C04 | Pagada | — |
| 031 | 02/07/2026 | PV3 | Instal·lacions | Lloguer de la piscina, 1 sessions (C06) | 45,00 € | 7,81 € | Escola | C06 | Pagada | — |
| 032 | 18/07/2026 | PV2 | Embarcació | Vaixell i ampolles, 8 persones (S19) | 256,00 € | 44,43 € | Biologia i Medi Ambient | S19 | Pagada | J1 |
| 033 | 12/08/2026 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S20) | 180,00 € | 31,24 € | Sortides | S20 | Pagada | — |
| 034 | 28/08/2026 | PV1 | Embarcació | Vaixell i ampolles, 9 persones (S21) | 270,00 € | 46,86 € | Biologia i Medi Ambient | S21 | Pagada | — |
| 035 | 28/08/2026 | PV1 | Embarcació | Vaixell i ampolles, 5 persones (S22) | 150,00 € | 26,03 € | Biologia i Medi Ambient | S22 | Pagada | — |
| 036 | 28/08/2026 | PV1 | Embarcació | Sortides de mar, 1 dies i 4 persones (C07) | 100,00 € | 17,36 € | Escola | C07 | Pagada | — |
| 037 | 28/08/2026 | PV1 | Embarcació | Sortides de mar, 1 dies i 4 persones (C08) | 100,00 € | 17,36 € | Escola | C08 | Pagada | — |
| 038 | 14/09/2026 | PV4 | Altres | Assegurança de responsabilitat civil 2026-2027 | 665,00 € | exempt | General | — | Pagada | — |
| 039 | 30/09/2026 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S23) | 192,00 € | 33,32 € | Sortides | S23 | Pagada | — |
| 040 | 03/10/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S24) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S24 | Pagada | — |
| 041 | 17/10/2026 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S25) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S25 | Pagada | — |
| 042 | 31/10/2026 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S26) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S26 | Pagada | J1 |
| 043 | 18/11/2026 | PV6 | Altres | Revisió anual de 6 reguladors | 285,00 € | 49,46 € | Material | — | Pagada | — |
| 044 | 21/11/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S28) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S28 | Pagada | — |
| 045 | 21/11/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S29) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S29 | Pagada | — |
| 046 | 26/11/2026 | PV3 | Instal·lacions | Lloguer de la piscina, 4 sessions (C09) | 180,00 € | 31,24 € | Escola | C09 | Pagada | — |
| 047 | 27/11/2026 | PV1 | Embarcació | Sortides de mar, 4 dies i 5 persones (C09) | 500,00 € | 86,78 € | Escola | C09 | Pagada | — |
| 048 | 04/12/2026 | PV1 | Embarcació | Sortides de mar, 2 dies i 5 persones (C11) | 250,00 € | 43,39 € | Escola | C11 | Pagada | — |
| 049 | 14/12/2026 | PV8 | Altres | Dinar de Nadal 2026, 20 coberts | 700,00 € | 63,64 € | General | T02 | Per pagar | — |
| 050 | 16/12/2026 | PV9 | Altres | Allotjament web 2027 | 118,00 € | 20,48 € | Comunicació | — | Per pagar | — |

### 13.3 Altres ingressos
| Data | Tipus | Concepte | Import | Compte | Departament |
|---|---|---|---|---|---|
| 01/09/2025 | Altres | Saldo inicial de prova del banc | 6.200,00 € | Banc principal | General |
| 01/09/2025 | Altres | Saldo inicial de prova de la caixa | 180,00 € | Caixa | General |
| 12/03/2026 | Patrocini | Botiga de busseig (prova): patrocini de l'estand | 400,00 € | Banc principal | Comunicació |
| 20/07/2026 | Donació | Donació d'un particular (anònima) | 150,00 € | Banc principal | Biologia i Medi Ambient |
| 10/06/2026 | Ajut | Ajut J1, primer pagament (50 %) | 1.250,00 € | Banc principal | Biologia i Medi Ambient |
| 15/11/2026 | Altres | Venda de samarretes a la trobada | 96,00 € | Caixa | General |

### 13.4 Ajuts
- **J1, concedit i per justificar.** Convocatòria «Ciència ciutadana al litoral 2026» de «Fundació Mar Obert (prova)». Sol·licitud presentada el 20/02/2026, demanats 3.000,00 €, concedits 2.500,00 € el 25/05/2026. Primer pagament de 1.250,00 € el 10/06/2026. Despeses elegibles de l'01/03/2026 al 31/12/2026; justificació fins al 28/02/2027. Departament Biologia i Medi Ambient; responsable, `tresorer-demo`. S'hi enllacen les despeses marcades «J1» a la taula 13.2, amb l'import sencer: total 1.182,00 €. Encara falten 1.318,00 € per justificar, i és el que ha de veure el tresorer. Documents: memòria (feta), pressupost (fet), certificat bancari (pendent).
- **J2, en preparació.** «Neteges de platja 2027» d'«Ajuntament de prova»; tanca a D+25; demanats 1.200,00 €; dos documents de quatre a punt.
- **J3, denegat.** «Patrimoni marítim 2025» de «Fundació Mar Obert (prova)»; presentat el 30/09/2025, denegat el 15/12/2025; departament Història.
- **J4, detectat.** «Material esportiu 2027» d'«Ens de l'esport (prova)»; obre a D+30.

### 13.5 Voluntariat (sense noms, com demana l'app)
| Data | Hores | Funció | Departament | Descripció |
|---|---|---|---|---|
| 16/11/2025 | 18 | Neteja de fons | Biologia i Medi Ambient | 10 persones a la platja del Fòrum |
| 26/01/2026 | 6 | Organització d'acte | Història | Conferència a la Casa del Mar |
| 08/02/2026 | 10 | Pujada de dades a MINKA | Biologia i Medi Ambient | Cens de la Llosa |
| 13/03/2026 | 12 | Atenció a l'estand | Comunicació | Fira de Cornellà |
| 14/03/2026 | 14 | Atenció a l'estand | Comunicació | Fira de Cornellà |
| 15/03/2026 | 8 | Atenció a l'estand | Comunicació | Fira de Cornellà |
| 11/04/2026 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | ANERIS a Platja d'Aro |
| 13/06/2026 | 15 | Cens de biodiversitat | Biologia i Medi Ambient | ANERIS a Cadaqués |
| 27/06/2026 | 28 | Neteja de platja | Biologia i Medi Ambient | Platja de Sant Adrià |
| 28/09/2026 | 16 | Suport a l'aigua | Escola | Jornada de busseig inclusiu, 4 voluntaris |
| 25/10/2026 | 9 | Restauració | Biologia i Medi Ambient | Posidònia |
| 20/11/2026 | 5 | Revisió de l'inventari | Material | Recompte anual |
| 13/12/2026 | 7 | Organització d'acte | General | Dinar de Nadal |

### 13.6 Caixa, banc i períodes
- Arqueig de caixa: 31/12/2025, 31/03, 30/06 i 30/09/2026, sense diferències; el del 30/11/2026, amb 5,00 € de menys i ajust amb motiu «Canvi mal tornat».
- Traspàs de caixa a banc: 100,00 €, 01/12/2026.
- L'exercici de 2025 queda **tancat** el 31/01/2026. El 2026, obert.
- Conciliació bancària: feta fins al 30/11/2026. Al desembre, 6 moviments del banc sense casar, dos dels quals no tenen cap parella: comissió bancària de 4,50 € i transferència de 38,00 € amb el concepte «sortida ullastres».

## 14. Web, notícies, butlletí, missatges i avisos
Les pàgines publicades, el menú i les fotos, com fa ara `apps/website/demo_data.py`, amb les fotos enceses (només les del repositori; P-1130 B, decisió 130). A més:

### 14.1 Notícies
| Data | Títol | Text | Imatge | Estat |
|---|---|---|---|---|
| 20/11/2025 | Curs de bussejador 2 estrelles, nova edició | Al gener comença una nova edició del curs B2E, amb suport vital bàsic inclòs. | `curs-b2e-cartell.png` | Retirada el 14/01/2026, «Curs començat» |
| 09/02/2026 | Primer cens de l'any a la Llosa de Palamós | El 8 de febrer vam tornar a la Llosa per continuar el seguiment de la biodiversitat amb MINKA. | `activitat-2026-02-08-llosa-palamos.jpeg` | Publicada |
| 10/03/2026 | Ens veiem a la fira de Cornellà | Passa per l'estand 32 de la Mediterranean Diving Show, del 13 al 15 de març, i participa al sorteig d'una quota d'un any. | `sorteig-fira-2026.jpeg` | Publicada |
| 15/06/2026 | Cadaqués, amb el projecte ANERIS | Amb la FECDAS i el centre de Cadaqués vam sortir a censar la vida marina de la zona. | `activitat-2026-06-13-cadaques.png` | Publicada |
| 10/09/2026 | El CRIS, dins de SEBIOSUB | Del 15 de setembre al 15 d'octubre seguim els Ullastres i les Illes Formigues. Hi ha 7 places. | `guia-rapida-minka.png` | Publicada |
| 29/09/2026 | Tornem amb els batejos inclusius | Una jornada per descobrir el busseig i compartir l'aigua, cadascú al seu ritme. | `jornada-busseig-inclusiu.jpg` | Publicada |
| 05/11/2026 | Curs B3E amb administració d'oxigen | Deu teòriques i quatre pràctiques de mar. Cal ser B2E i tenir 50 immersions. | `curs-b3e-administracio-oxigen-cartell.png` | Publicada i destacada |
| 16/11/2026 | Doble sortida: Ullastres i Llosa | El 15 de novembre vam fer dues immersions de seguiment el mateix dia. | `activitat-2026-11-15-ullastres.png` | Publicada |
| D | Calendari de sortides de l'any que ve | Aviat publicarem les dates del primer trimestre. | — | Esborrany |

### 14.2 Butlletí
Subscriptors confirmats: els socis 101, 103, 106, 107, 109, 111, 115, 116, 118, 120, 122, 124, 125, 130, 132, 134, 135, 136, 138, 140, 142, 146, 148, 150, 152, 155 i els no socis G01, G02, G06, G08 i G09. Pendents de confirmar: G10. De baixa: 119 i 129, el 03/10/2026.

| Data | Assumpte | Contingut | Estat |
|---|---|---|---|
| 02/02/2026 | Febrer al CRIS | Cens a la Llosa, curs B2E i fira de Cornellà | Enviat |
| 01/04/2026 | Primavera sota l'aigua | Boreas, Platja d'Aro i curs de bussejador | Enviat |
| 01/07/2026 | Estiu de censos | ANERIS, llibre a la Casa del Mar i batejos | Enviat |
| 05/10/2026 | Tardor al CRIS | SEBIOSUB, curs B2E i vestit sec | Enviat |
| D | Bones festes i calendari | F01, F04, F09 i F12 | Esborrany |

### 14.3 Missatges de contacte
| Data | De | Missatge | Estat |
|---|---|---|---|
| 12/03/2026 | Alícia Montes | Voldria fer un bateig a la piscina, quan n'hi ha? | Respost |
| 18/05/2026 | Hèctor Lozano | Tinc l'Open Water de PADI. Puc venir a les vostres sortides? | Respost |
| 02/09/2026 | Pilar Escudé | Tinc fotografies antigues del club per si us interessen. | Respost |
| 09/11/2026 | Clara Noguera | El curs B1E del gener té places? | Llegit |
| D−2 | Biel Castells | Es pot fer voluntariat a les neteges sense ser soci? | Nou |
| D−1 | Joel Batalla | Vaig fer el bateig a l'agost i vull seguir. Què em recomaneu? | Nou |

### 14.4 Avisos de la campana sense llegir a D
| Per a | Avís |
|---|---|
| `secretaria-demo` | 3 altes per aprovar, 1 baixa i 1 canvi de tipus |
| `tresorer-demo` | Devolució pendent de F08, 2 factures per pagar i la quota retornada del 131 |
| `cursos-demo` | Reforç pendent de la 142; S29 sense resultats ambientals; llista d'espera a F02 |
| `material-demo` | REG-05 amb la revisió vençuda; AMP-01 i AMQ-01 vencen el gener; 2 peces sense tornar |
| `instructor-demo` | Properes sessions de C12 |
| `comunicacio-demo` | 2 missatges nous i un butlletí en esborrany |
| Socis 115, 130, 132 i 150 | Recordatori de F01 |
| Socis 116 i 125 | Llicència del 2027 per pagar |

## 15. Casos pendents que ha de trobar qui prova
| Rol | Què té per fer |
|---|---|
| Secretaria | Aprovar o rebutjar tres altes (una de menor), una baixa, un canvi de tipus i una homologació de PADI (156) |
| Tresorer | Decidir la devolució de F08, pagar dues factures, casar els moviments de desembre, gestionar el 131 i completar la justificació de J1 |
| Cursos i sortides | Oferir la plaça si algú falla a F02, publicar F07 i F10, posar els resultats de S29 i programar el reforç de la 142 |
| Material | Enviar a revisió el REG-05, fer tornar NEO-06 i ORD-02 i rebre l'AMP-04 i el REG-06 |
| Instructor | Passar llista i avaluar les properes sessions de C12 |
| Junta i President | Mirar un any sencer al quadre: quotes, marge per activitat, residus i espècies |
| Comunicació | Acabar el butlletí i la notícia en esborrany i respondre dos missatges |
| Soci | Pagar F01 i la llicència (116), acceptar una plaça de l'espera (124) i baixar el certificat d'un curs (130) |

## 16. Comprovacions finals
Tots els números surten de les taules d'aquest document fins al 22/12/2026, sense el suplement del 146, les quotes noves de D ni les inscripcions de l'apartat 11. Una prova automàtica ha de comprovar els recomptes i els imports; si l'app dona un import diferent per una regla seva, mana l'app i s'anota la diferència.

### 16.1 Recomptes
| Què | Valor |
|---|---|
| Fitxes de soci (sense comptar el pendent 157) | 56 |
| Socis actius / impagats / baixes | 52/1/3 |
| No socis de la llista G | 12 |
| Comptes d'administració | 12 |
| Cursos i especialitats de l'apartat 9 | 12 |
| Alumnes d'aquests cursos | 53 |
| Activitats de l'apartat 10 | 38 |
| De les quals, de medi ambient | 22 |
| Participacions a l'apartat 10, sense la cancel·lada | 320 |
| Residus recollits | 136,65 kg |
| Espècies diferents | 30 |
| Peces de material | 77 |
| Despeses | 50 |
| Hores de voluntariat | 160 |
| Activitats futures | 12 |

### 16.2 Ingressos cobrats per mes
| Mes | Quotes | Cursos | Sortides i trobades | Llicències | Total |
|---|---|---|---|---|---|
| 09/2025 | 790,00 € | 0,00 € | 380,00 € | 0,00 € | 1.170,00 € |
| 10/2025 | 395,00 € | 2.000,00 € | 380,00 € | 0,00 € | 2.775,00 € |
| 11/2025 | 215,00 € | 75,00 € | 280,00 € | 0,00 € | 570,00 € |
| 12/2025 | 70,00 € | 925,00 € | 350,00 € | 2.505,00 € | 3.850,00 € |
| 01/2026 | 360,00 € | 1.900,00 € | 266,00 € | 0,00 € | 2.526,00 € |
| 02/2026 | 450,00 € | 0,00 € | 0,00 € | 0,00 € | 450,00 € |
| 03/2026 | 790,00 € | 0,00 € | 608,00 € | 70,00 € | 1.468,00 € |
| 04/2026 | 360,00 € | 2.000,00 € | 970,00 € | 0,00 € | 3.330,00 € |
| 05/2026 | 360,00 € | 650,00 € | 774,00 € | 0,00 € | 1.784,00 € |
| 06/2026 | 360,00 € | 400,00 € | 0,00 € | 0,00 € | 760,00 € |
| 07/2026 | 215,00 € | 0,00 € | 228,00 € | 0,00 € | 443,00 € |
| 08/2026 | 0,00 € | 540,00 € | 532,00 € | 0,00 € | 1.072,00 € |
| 09/2026 | 880,00 € | 1.900,00 € | 734,00 € | 70,00 € | 3.584,00 € |
| 10/2026 | 180,00 € | 0,00 € | 532,00 € | 0,00 € | 712,00 € |
| 11/2026 | 270,00 € | 2.620,00 € | 315,00 € | 0,00 € | 3.205,00 € |
| 12/2026 | 70,00 € | 0,00 € | 385,00 € | 375,00 € | 830,00 € |
| **Total** | 5.765,00 € | 13.010,00 € | 6.734,00 € | 3.020,00 € | 28.529,00 € |

### 16.3 Resum de diners
| Concepte | Import |
|---|---|
| Cobraments de la taula 16.2 | 28.529,00 € |
| Altres ingressos (13.3), amb els saldos inicials | 8.276,00 € |
| Despeses pagades (13.2) | -12.424,00 € |
| Llicències pagades a la federació (cost de les tramitades o actives) | -2.800,00 € |
| Diferència de caixa del 30/11/2026 | -5,00 € |
| **Saldo final de banc i caixa** | **21.576,00 €** |

Les devolucions (S06, i una inscripció de S11 i una de S20, en total 304,00 €) són entrades i sortides pel mateix import i no surten als cobraments. La remesa retornada tampoc: només hi compta el pagament posterior amb targeta del 122. Tampoc no hi són els dos moviments del banc sense casar (13.6) ni el cost de les llicències incloses als cursos B1E.

### 16.4 Marge de cada activitat (cobrat menys despeses imputades)
| Codi | Cobrat | Despeses imputades | Marge |
|---|---|---|---|
| S01 | 266,00 € | 210,00 € | 56,00 € |
| S02 | 304,00 € | 240,00 € | 64,00 € |
| S03 | 190,00 € | 150,00 € | 40,00 € |
| T01 | 630,00 € | 630,00 € | 0,00 € |
| X02 | 0,00 € | 48,00 € | -48,00 € |
| S05 | 266,00 € | 210,00 € | 56,00 € |
| J01 | 0,00 € | 189,00 € | -189,00 € |
| S07 | 228,00 € | 180,00 € | 48,00 € |
| S08 | 266,00 € | 210,00 € | 56,00 € |
| S09 | 0,00 € | 256,00 € | -256,00 € |
| S10 | 266,00 € | 210,00 € | 56,00 € |
| S11 | 304,00 € | 240,00 € | 64,00 € |
| S12 | 304,00 € | 240,00 € | 64,00 € |
| S13 | 210,00 € | 192,00 € | 18,00 € |
| S14 | 228,00 € | 180,00 € | 48,00 € |
| S15 | 266,00 € | 210,00 € | 56,00 € |
| S16 | 280,00 € | 224,00 € | 56,00 € |
| S17 | 0,00 € | 320,00 € | -320,00 € |
| S18 | 0,00 € | 96,00 € | -96,00 € |
| S19 | 0,00 € | 256,00 € | -256,00 € |
| S20 | 228,00 € | 180,00 € | 48,00 € |
| S21 | 342,00 € | 270,00 € | 72,00 € |
| S22 | 190,00 € | 150,00 € | 40,00 € |
| S23 | 240,00 € | 192,00 € | 48,00 € |
| S24 | 266,00 € | 210,00 € | 56,00 € |
| S25 | 228,00 € | 180,00 € | 48,00 € |
| S26 | 0,00 € | 180,00 € | -180,00 € |
| S28 | 266,00 € | 210,00 € | 56,00 € |
| S29 | 266,00 € | 210,00 € | 56,00 € |
| T02 | 700,00 € | 700,00 € | 0,00 € |
| C01 | 2.000,00 € | 825,00 € | 1.175,00 € |
| C02 | 525,00 € | 0,00 € | 525,00 € |
| C03 | 2.375,00 € | 780,00 € | 1.595,00 € |
| C04 | 2.000,00 € | 825,00 € | 1.175,00 € |
| C05 | 650,00 € | 0,00 € | 650,00 € |
| C06 | 400,00 € | 45,00 € | 355,00 € |
| C07 | 240,00 € | 100,00 € | 140,00 € |
| C08 | 300,00 € | 100,00 € | 200,00 € |
| C09 | 1.600,00 € | 680,00 € | 920,00 € |
| C10 | 300,00 € | 0,00 € | 300,00 € |
| C11 | 720,00 € | 250,00 € | 470,00 € |
| C12 | 1.900,00 € | 0,00 € | 1.900,00 € |

Les de l'ANERIS i la de posidònia surten en negatiu a propòsit: les cobreix l'ajut J1, a nivell de departament. Als cursos B1E falta el cost de la llicència inclosa, que l'app hi suma com a despesa.

La taula tampoc no resta el cost d'ús del material del club (3.8), que l'app sí que resta: 374,00 € a la C01, 365,50 € a la C04, 17,00 € a cada una de la S11, la S20, la S24 i la S28, i 5,00 € a la S29.
