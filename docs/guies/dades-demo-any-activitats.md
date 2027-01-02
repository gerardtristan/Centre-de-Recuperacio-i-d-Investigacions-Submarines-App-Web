# Dades de demostració: catàlegs, titulacions, cursos, activitats i medi ambient

Part de la guia [Dades de demostració](dades-demo-any.md), que n'és l'índex i en diu les regles. Les taules les llegeix la càrrega (`apps/core/demo_year.py`): un número d'apartat és a un sol fitxer.

### 3.2 Tipus d'activitat, subtipus i projectes
«Com és» diu les característiques del tipus: només el que és de busseig porta un lloc del catàleg i demana nivell. «Ja hi és»: dada inicial de l'app.

| Tipus | Departament | Com és | Origen |
|---|---|---|---|
| Immersió | Sortides | Busseig; inscripció; preu; web | Ja hi és: «Sortida de busseig» |
| Medi ambient | Biologia i Medi Ambient | Busseig; inscripció; preu; medi ambient; web | Ja hi és: «Sortida de medi ambient» |
| Sèniors | Sortides | Busseig; inscripció; preu; web | Ja hi és |
| Jornada oberta | Sortides | Busseig; inscripció; preu; web | Ja hi és |
| Xerrada | Història | Inscripció; web | I |
| Trobada | Sortides | Inscripció; preu; web | I |
| Reunió | General | Inscripció | Ja hi és, sense inscripció: el club l'activa |
| Assemblea | General | Inscripció | Ja hi és |
| Jornada amb entitats | Sortides | Web | I: sense inscripció ni llista de participants |

| Subtipus | Centre de cost | Origen |
|---|---|---|
| Neteja | Neteges | Ja hi és |
| Cens de biodiversitat | Censos de biodiversitat | I |
| Seguiment científic | Censos de biodiversitat | I |
| Restauració | Restauració | I |

L'app només distingeix si un projecte és actiu o acabat: el que encara es prepara és actiu, i ho diuen l'objectiu i les dates de les seves activitats.

| Projecte | Objectiu | Estat a D | Creat | Acabat | Origen |
|---|---|---|---|---|---|
| MINKA | Censar la biodiversitat marina amb fotografies que es pugen al portal de ciència ciutadana MINKA | En marxa | 01/09/2024 | — | R |
| ANERIS | Projecte europeu de cens de biodiversitat marina, amb la FECDAS i centres de busseig del litoral | Acabat | 01/09/2024 | 20/11/2026 | R |
| SEBIOSUB | Seguiment de la biodiversitat dels Ullastres i les Illes Formigues, amb FEDAS Patrimoni Natural | Acabat | 01/09/2024 | 31/10/2026 | R |
| Acció Posidònia | Seguiment i recuperació de prades de posidònia | En marxa | 01/09/2024 | — | R (nom); activitat I |
| Litoral net | Neteges de platja i de fons a prop de la seu | En marxa | 01/09/2024 | — | I |
| Fons sense xarxes | Retirar xarxes i cordes abandonades dels derelictes, amb el vistiplau de la confraria. En preparació: la prova pilot és a la primavera del 2027 | En preparació | 01/12/2026 | — | I |

### 3.3 Llocs
Ubicació aproximada, per al mapa.

| Lloc | Zona | Nivell habitual | Nota pública | Latitud | Longitud |
|---|---|---|---|---|---|
| Ullastres | Palafrugell-Palamós | B1E | Muntanyes submarines amb gorgònies | 41.8864 | 3.2075 |
| Llosa de Palamós | Palamós | B1E | Escull amb molta vida, ideal per a fotografia | 41.8335 | 3.1385 |
| Boreas | Palamós | B2E | Derelicte, entre 22 i 32 m | 41.8305 | 3.1245 |
| Illes Formigues | Palamós-Calella | B1E | Parets i canals | 41.8625 | 3.1870 |
| Cova del Dofí | Sant Feliu de Guíxols | B1E | Cova oberta | 41.7745 | 3.0420 |
| Platja d'Aro | Baix Empordà | B1E | Zona de censos ANERIS | 41.8130 | 3.0690 |
| Cadaqués | Alt Empordà | B1E | Costa rocosa | 42.2870 | 3.2830 |
| Blanes | La Selva | B1E | Roca i posidònia | 41.6700 | 2.7960 |
| L'Escala (lloc de prova) | Alt Empordà | B1E | Badia oberta, amb roca i posidònia | 42.1270 | 3.1380 |
| Palamós | Baix Empordà | — | Pràctiques de mar dels cursos | 41.8440 | 3.1290 |
| Llançà | Alt Empordà | — | Pràctiques de mar dels cursos tècnics | 42.3640 | 3.1600 |
| Platja del Fòrum | Sant Adrià de Besòs | — | A prop de la seu | 41.4090 | 2.2290 |
| Platja de Sant Adrià | Sant Adrià de Besòs | — | Neteges | 41.4190 | 2.2400 |
| Seu del club | Moll de la Vela 1, Sant Adrià de Besòs | — | Xerrades | 41.4150 | 2.2330 |
| Casa del Mar | Carrer Albareda, Barcelona | — | Conferències | 41.3745 | 2.1760 |
| Aula FECDAS | Barcelona | — | Teoria dels cursos | — | — |
| Piscina de Sant Adrià | Sant Adrià de Besòs | — | Pràctiques i batejos | 41.4300 | 2.2190 |

Preu estàndard d'uns quants llocs: és el que l'app proposa en crear-hi una sortida, i no canvia les ja creades.

| Lloc | Preu | Vigent des de | Introduït |
|---|---|---|---|
| Ullastres | 36,00 € | 01/09/2024 | 01/09/2024 |
| Llosa de Palamós | 36,00 € | 01/09/2024 | 01/09/2024 |
| Illes Formigues | 36,00 € | 01/09/2024 | 01/09/2024 |
| Ullastres | 38,00 € | 01/08/2025 | 15/07/2025 |
| Llosa de Palamós | 38,00 € | 01/08/2025 | 15/07/2025 |
| Illes Formigues | 38,00 € | 01/08/2025 | 15/07/2025 |
| Cova del Dofí | 40,00 € | 01/08/2025 | 15/07/2025 |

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
| IN1E | Instructor 1 estrella | Curs | 600 € | Només s'ofereix quan la federació ho convoca: fitxa inactiva des de l'1/06/2025 | 18 | B3E | 6 teòriques, 2 de piscina i 2 de mar; avaluació de la federació | `cursos-10-instructor-1-estrella.jpg` |

Preus de la temporada anterior, vigents fins al 31/07/2025. El 15/07/2025 s'hi posen els de dalt, amb data d'entrada en vigor l'1/08/2025.

| Codi | Preu | No soci | Altres preus |
|---|---|---|---|
| B1E | 380 € | — | — |
| B2E | 380 € | — | — |
| B3E | 380 € | — | 450 € amb oxigen |
| SVB | 70 € | — | — |
| O2 | 70 € | — | — |
| NITROX | 120 € | — | — |
| SEC | 170 € | 200 € | — |
| NOCT | 85 € | — | — |
| INTROTEC | 280 € | 320 € | — |
| RECICL | 75 € | — | — |
| BATEIG | 90 € | — | — |

### 3.9 Festius i dies de club tancat
Els que es repeteixen cada any, un sol cop. Els altres, amb la data.

| Dia | Nom | Mena | Cada any |
|---|---|---|---|
| 01/01/2024 | Cap d'Any | Festiu | Sí |
| 06/01/2024 | Reis | Festiu | Sí |
| 01/05/2024 | Festa del Treball | Festiu | Sí |
| 24/06/2024 | Sant Joan | Festiu | Sí |
| 15/08/2024 | La Mare de Déu d'Agost | Festiu | Sí |
| 11/09/2024 | Diada Nacional de Catalunya | Festiu | Sí |
| 12/10/2024 | Festa del 12 d'octubre | Festiu | Sí |
| 01/11/2024 | Tots Sants | Festiu | Sí |
| 06/12/2024 | Dia de la Constitució | Festiu | Sí |
| 08/12/2024 | La Immaculada | Festiu | Sí |
| 25/12/2024 | Nadal | Festiu | Sí |
| 26/12/2024 | Sant Esteve | Festiu | Sí |
| 26/03/2027 | Divendres Sant | Festiu | No |
| 29/03/2027 | Dilluns de Pasqua | Festiu | No |
| 24/12/2026 | Club tancat per Nadal | Tancat | No |
| 31/12/2026 | Club tancat per Nadal | Tancat | No |
| 02/01/2027 | Club tancat: inventari | Tancat | No |

### 8.1 Titulacions
Totes de la FECDAS i verificades per la secretaria, excepte on es diu. Els nivells guanyats als cursos els crea l'app en tancar el curs.

| Núm. | Soci | Nivell | Any | Nota |
|---|---|---|---|---|
| 63 | Josep Oriol Batet Riba | B3E | 1991 | — |
| 64 | Imma Castellví Roure | B2E | 1992 | — |
| 65 | Narcís Pagès Torrent | B2E | 1992 | — |
| 66 | Eulàlia Gispert Mas | B2E | 1993 | — |
| 67 | Ferran Obiols Prat | B3E | 1993 | — |
| 68 | Lluïsa Marimon Coll | B1E | 2014 | — |
| 70 | Jaume Rosselló Pi | B2E | 2015 | — |
| 71 | Elisenda Trias Mora | B1E | 2015 | — |
| 72 | Carles Viladomat Serra | B3E | 2015 | — |
| 73 | Mireia Fontanals Rius | B2E | 2016 | PADI Advanced Open Water, homologada a B2E el 20/05/2023 |
| 74 | Esteve Comellas Grau | B2E | 2016 | — |
| 76 | Bernat Armadans Coll | B2E | 2017 | — |
| 77 | Olga Ventura Nicolau | B1E | 2017 | — |
| 78 | Tomàs Riudor Sala | B2E | 2017 | — |
| 80 | Eloi Masdeu Ribas | B2E | 2018 | — |
| 82 | Joan Ramon Sentís Bosch | B2E | 2019 | — |
| 83 | Roser Alemany Duran | B1E | 2019 | — |
| 84 | Guillem Perarnau Vila | B1E | 2019 | — |
| 85 | Natàlia Estruch Camí | B1E | 2020 | — |
| 86 | Isidre Palau Ginesta | B2E | 2020 | — |
| 88 | Arnau Pedrosa Llobet | B1E | 2021 | — |
| 89 | Carlota Ribalta Serrat | B1E | 2022 | — |
| 90 | Octavi Solé Fargas | B2E | 2022 | — |
| 93 | Bruna Salvat Pinyol | B1E | 2023 | — |
| 94 | Raimon Cirera Bonet | B2E | 2023 | — |
| 97 | Ignasi Bertran Camps | B1E | 2024 | — |
| 98 | Maria Teresa Canut Roig | B3E | 2019 | — |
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
| 158 | Pol Esquerra Vila | B1E | 2023 | PADI Open Water Diver; homologació a B1E feta el 20/10/2026 |
| 165 | Marçal Tubau Riera | B2E | 2023 | PADI Advanced Open Water; homologació a B2E feta el 04/11/2026 |
| 170 | Sònia Carbonell Pla | B1E | 2023 | PADI Open Water Diver; homologació a B1E **en tràmit** (demanada el 16/11/2026 i enviada a la federació el 18/11/2026) |
| 173 | Martí Fàbrega Vidal | B1E | 2023 | — |

Per a les inscripcions, el nivell equivalent del 147, el 148 i el 156 compta des de l'alta.

### 8.3 Titulacions que declaren els socis
Les apunta cada persona des de «Les meves titulacions». Dues esperen que la secretaria les miri.

| Núm. | Nivell | Agència | Any | Dia | Com queda | Motiu o nota |
|---|---|---|---|---|---|---|
| 146 | Open Water Diver | PADI | 2021 | 20/11/2025 | Verificada el 25/11/2025 | Homologació demanada l'01/12/2025 i rebutjada el 22/12/2025: «La federació demana el certificat original, i el centre on la va fer ja ha tancat» |
| 161 | B1E | FECDAS | 2022 | 28/09/2026 | Rebutjada el 02/10/2026 | El carnet que ens ha ensenyat és d'un bateig, no d'un curs |
| 169 | Advanced Open Water Diver | PADI | 2024 | 08/11/2026 | La retira el 09/11/2026 | S'havia equivocat de nivell |
| 169 | Open Water Diver | PADI | 2024 | 09/11/2026 | Per verificar | — |
| 157 | Open Water Diver | PADI | 2019 | 15/12/2026 | Per verificar | — |

### 8.8 Homologacions de no socis
Persones que venen a les neteges i a les xerrades i que tenen el títol d'una altra agència. Porten els papers a la secretaria, que els carrega i demana l'homologació per elles.

| Núm. | Nivell | Agència | Any | Demanada | Enviada | Tancada | Com queda |
|---|---|---|---|---|---|---|---|
| G25 | Advanced Open Water Diver | PADI | 2009 | 03/03/2025 | 05/03/2025 | 12/03/2025 | B2E |
| G06 | Open Water Diver | PADI | 1998 | 12/05/2025 | 13/05/2025 | 23/05/2025 | B1E |
| G07 | Open Water Diver | PADI | 2001 | 06/10/2025 | 10/10/2025 | 14/10/2025 | Rebutjada: «El nom del carnet no coincideix amb el del document d'identitat» |
| G21 | Open Water Diver | PADI | 1996 | 08/06/2026 | 10/06/2026 | 15/06/2026 | B1E |

## 9. Cursos i especialitats
Inscripció: el primer alumne de la llista s'inscriu 13 dies abans de la primera sessió, i cada un dels següents, un dia més tard. Paguen el mateix dia. La fitxa de cada curs es publica 30 dies abans. El dossier del club diu que el B1E inclou un any de soci: aquí la quota es cobra a part, com fa l'app.

| Codi | Catàleg | Títol | Dates | Places | Alumnes | Preu | Instructor | Estat a D | Origen | Cartell |
|---|---|---|---|---|---|---|---|---|---|---|
| C13 | B1E | Curs de bussejador 1 estrella · tardor 2024 | 01/10/2024 - 24/11/2024 | 8 | 5 | 380,00 € | Sergi Mas Oliver | Tancada | I | — |
| C14 | SVB | Suport vital bàsic · octubre 2024 | 26/10/2024 - 26/10/2024 | 12 | 8 | 70,00 € | Núria Coll Bru | Tancada | I | — |
| C15 | O2 | Administració d'oxigen · novembre 2024 | 30/11/2024 - 30/11/2024 | 12 | 6 | 70,00 € | David Rius Pons | Tancada | I | — |
| C16 | B2E | Curs de bussejador 2 estrelles · hivern 2025 | 14/01/2025 - 23/02/2025 | 8 | 4 | 380,00 € | David Rius Pons | Tancada | I | — |
| C17 | NITROX | Busseig amb nitrox · febrer 2025 | 05/02/2025 - 12/02/2025 | 10 | 7 | 120,00 € | Núria Coll Bru | Tancada | I | — |
| C22 | IN1E | Instructor 1 estrella · primavera 2025 | 07/02/2025 - 25/05/2025 | 4 | 2 | 600,00 € | Sergi Mas Oliver | Tancada | I | — |
| C18 | SEC | Vestit sec · març 2025 | 08/03/2025 - 09/03/2025 | 6 | 6 | 170,00 € | Sergi Mas Oliver | Tancada | I | — |
| C19 | B3E | Curs de bussejador 3 estrelles + oxigen · primavera 2025 | 18/03/2025 - 04/05/2025 | 6 | 4 | 450,00 € | David Rius Pons | Tancada | I | — |
| C20 | B1E | Curs de bussejador 1 estrella · primavera 2025 | 08/04/2025 - 08/06/2025 | 8 | 4 | 380,00 € | Sergi Mas Oliver | Tancada | I | — |
| C21 | RECICL | Reciclatge · abril 2025 | 12/04/2025 - 12/04/2025 | 6 | 4 | 75,00 € | Núria Coll Bru | Tancada | I | — |
| C23 | BATEIG | Batejos a la piscina · maig 2025 | 11/05/2025 - 11/05/2025 | 6 | 5 | 90,00 € | Núria Coll Bru | Tancada | I | — |
| C24 | INTROTEC | Introtec · maig 2025 | 14/05/2025 - 25/05/2025 | 6 | 3 | 280,00 € | David Rius Pons | Tancada | I | — |
| C25 | NOCT | Busseig nocturn · juny 2025 | 20/06/2025 - 20/06/2025 | 6 | 6 | 85,00 € | Núria Coll Bru | Tancada | I | — |
| C26 | BATEIG | Batejos de mar · juliol 2025 | 20/07/2025 - 20/07/2025 | 6 | 4 | 90,00 € | Núria Coll Bru | Tancada | I | — |
| C27 | SVB | Suport vital bàsic · setembre 2025 | 20/09/2025 - 20/09/2025 | 12 | 7 | 75,00 € | Núria Coll Bru | Tancada | I | — |
| C01 | B1E | Curs de bussejador 1 estrella · tardor 2025 | 14/10/2025 - 30/11/2025 | 8 | 5 | 400,00 € | Sergi Mas Oliver | Tancada | I | — |
| C02 | SVB | Suport vital bàsic · desembre 2025 | 13/12/2025 - 13/12/2025 | 12 | 7 | 75,00 € | Núria Coll Bru | Tancada | I | — |
| C03 | B2E | Curs de bussejador 2 estrelles · hivern 2026 | 13/01/2026 - 01/03/2026 | 8 | 5 | 475,00 € | David Rius Pons | Tancada | I | — |
| C28 | BATEIG | Batejos a la piscina · març 2026 | 08/03/2026 - 08/03/2026 | 6 | 5 | 100,00 € | Núria Coll Bru | Tancada | I | — |
| C04 | B1E | Curs de bussejador 1 estrella · primavera 2026 | 14/04/2026 - 21/06/2026 | 8 | 5 | 400,00 € | Sergi Mas Oliver | Tancada | I | — |
| C05 | NITROX | Busseig amb nitrox · maig 2026 | 20/05/2026 - 27/05/2026 | 10 | 5 | 130,00 € | David Rius Pons | Tancada | I | — |
| C06 | BATEIG | Batejos a la piscina · juny 2026 | 28/06/2026 - 28/06/2026 | 6 | 4 | 100,00 € | Núria Coll Bru | Tancada | I | — |
| C29 | NOCT | Busseig nocturn · juliol 2026 | 10/07/2026 - 10/07/2026 | 6 | 6 | 90,00 € | David Rius Pons | Tancada | I | — |
| C07 | RECICL | Reciclatge · 23 d'agost | 23/08/2026 - 23/08/2026 | 6 | 3 | 80,00 € | Sergi Mas Oliver | Tancada | R | `activitat-2026-08-23-reciclatges-i-batejos.jpeg` |
| C08 | BATEIG | Batejos de mar · 23 d'agost | 23/08/2026 - 23/08/2026 | 6 | 3 | 100,00 € | Núria Coll Bru | Tancada | R | `activitat-2026-08-23-reciclatges-i-batejos-quadrat.png` |
| C10 | O2 | Administració d'oxigen · octubre 2026 | 03/10/2026 - 03/10/2026 | 12 | 4 | 75,00 € | Núria Coll Bru | Tancada | I | — |
| C09 | B2E | Curs de bussejador 2 estrelles · tardor 2026 | 06/10/2026 - 22/11/2026 | 8 | 4 | 400,00 € | David Rius Pons | Feta | I | `curs-b2e-cartell.png` |
| C30 | INTROTEC | Introtec · octubre 2026 | 14/10/2026 - 18/10/2026 | 6 | 4 | 300,00 € | Núria Coll Bru | Tancada | I | — |
| C12 | B3E | Curs de bussejador 3 estrelles + oxigen · 2026-2027 | 17/11/2026 - 05/02/2027 | 6 | 4 | 475,00 € | Sergi Mas Oliver | En curs | I | `curs-b3e-administracio-oxigen-cartell.png` |
| C11 | SEC | Vestit sec · novembre 2026 | 28/11/2026 - 29/11/2026 | 6 | 4 | 180,00 € | Sergi Mas Oliver | Tancada | I | `curs-vestit-sec.jpeg` |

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
- **Mar**, Palamós, 09:00-13:00: dv 15/01/2027, dv 22/01/2027, dv 29/01/2027, dv 05/02/2027.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 115 Oriol Planas Rovira | 04/11/2026, targeta | 475,00 € | — |
| 116 Marta Casals Gil | 05/11/2026, bizum | 475,00 € | — |
| 118 Elena Navarro Ruiz | 06/11/2026, targeta | 475,00 € | — |
| 125 Gerard Esteve Comas | 07/11/2026, targeta | 475,00 € | — |

### C13 · Curs de bussejador 1 estrella · tardor 2024
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 01/10/2024, dj 03/10/2024, dt 08/10/2024, dj 10/10/2024, dt 15/10/2024, dj 17/10/2024, dt 22/10/2024, dj 24/10/2024, dt 29/10/2024, dj 31/10/2024.
- **Piscina**, Piscina de Sant Adrià, 10:00-12:00: ds 05/10/2024, ds 12/10/2024, ds 19/10/2024, ds 26/10/2024, ds 02/11/2024.
- **Mar**, Palamós, 09:00-13:00: ds 16/11/2024, dg 17/11/2024, ds 23/11/2024, dg 24/11/2024.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 81 Queralt Vilaseca Torra | 18/09/2024, targeta | 380,00 € | Apte |
| 91 Txell Camps Oriola | 19/09/2024, targeta | 380,00 € | Apte |
| 96 Albà Tarrés Soler | 20/09/2024, bizum | 380,00 € | Apte |
| G13 Arlet Bosacoma Pi | 21/09/2024, targeta | 380,00 € | Apte |
| G14 Ismael Ruscalleda Font | 22/09/2024, targeta | 380,00 € | Apte |

### C14 · Suport vital bàsic · octubre 2024
- **Teoria**, Aula FECDAS, 10:00-14:00: ds 26/10/2024.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 118 Elena Navarro Ruiz | 13/10/2024, targeta | 70,00 € | Apte |
| 125 Gerard Esteve Comas | 14/10/2024, targeta | 70,00 € | Apte |
| 129 Víctor Sánchez Prat | 15/10/2024, bizum | 70,00 € | Apte |
| 73 Mireia Fontanals Rius | 16/10/2024, targeta | 70,00 € | Apte |
| 80 Eloi Masdeu Ribas | 17/10/2024, bizum | 70,00 € | Apte |
| 84 Guillem Perarnau Vila | 18/10/2024, targeta | 70,00 € | Apte |
| 101 Teresa Roca Vidal | 19/10/2024, transferència | 70,00 € | Apte |
| 110 Marc Riera Soler | 20/10/2024, targeta | 70,00 € | Apte |

### C15 · Administració d'oxigen · novembre 2024
- **Teoria**, Aula FECDAS, 10:00-14:00: ds 30/11/2024.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 67 Ferran Obiols Prat | 17/11/2024, targeta | 70,00 € | Apte |
| 98 Maria Teresa Canut Roig | 18/11/2024, targeta | 70,00 € | Apte |
| 108 Albert Font Casals | 19/11/2024, targeta | 70,00 € | Apte |
| 117 Xavier Torres Marín | 20/11/2024, bizum | 70,00 € | Apte |
| 123 Miquel Sabaté Llop | 21/11/2024, transferència | 70,00 € | Apte |
| 63 Josep Oriol Batet Riba | 22/11/2024, transferència | 70,00 € | Apte |

### C16 · Curs de bussejador 2 estrelles · hivern 2025
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 14/01/2025, dj 16/01/2025, dt 21/01/2025, dj 23/01/2025, dt 28/01/2025, dj 30/01/2025, dt 04/02/2025, dj 06/02/2025, dt 11/02/2025.
- **Piscina**, Piscina de Sant Adrià, 10:00-12:00: ds 18/01/2025, ds 25/01/2025, ds 01/02/2025, ds 08/02/2025.
- **Mar**, Palamós, 09:00-13:00: ds 15/02/2025, dg 16/02/2025, ds 22/02/2025, dg 23/02/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 84 Guillem Perarnau Vila | 01/01/2025, targeta | 380,00 € | Apte |
| 85 Natàlia Estruch Camí | 02/01/2025, bizum | 380,00 € | Apte |
| 89 Carlota Ribalta Serrat | 03/01/2025, targeta | 380,00 € | No apte |
| 93 Bruna Salvat Pinyol | 04/01/2025, bizum | 380,00 € | Apte |

### C17 · Busseig amb nitrox · febrer 2025
- **Teoria**, Aula FECDAS, 19:00-21:30: dc 05/02/2025, dc 12/02/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 105 Sergi Mas Oliver | 23/01/2025, targeta | 120,00 € | Apte |
| 108 Albert Font Casals | 24/01/2025, targeta | 120,00 € | Apte |
| 111 Laia Prats Sala | 25/01/2025, targeta | 120,00 € | Apte |
| 73 Mireia Fontanals Rius | 26/01/2025, targeta | 120,00 € | Apte |
| 80 Eloi Masdeu Ribas | 27/01/2025, bizum | 120,00 € | Apte |
| 76 Bernat Armadans Coll | 28/01/2025, bizum | 120,00 € | Apte |
| 124 Raquel Moreno Cano | 29/01/2025, bizum | 120,00 € | Apte |

### C18 · Vestit sec · març 2025
- **Mar**, Palamós, 09:00-14:00: ds 08/03/2025, dg 09/03/2025.
- Llista d'espera que no va entrar: 73.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 67 Ferran Obiols Prat | 23/02/2025, targeta | 170,00 € | Apte |
| 98 Maria Teresa Canut Roig | 24/02/2025, targeta | 170,00 € | Apte |
| 115 Oriol Planas Rovira | 25/02/2025, targeta | 170,00 € | Apte |
| 116 Marta Casals Gil | 26/02/2025, bizum | 170,00 € | Apte |
| 80 Eloi Masdeu Ribas | 27/02/2025, bizum | 170,00 € | Apte |
| 109 Anna Costa Mir | 28/02/2025, targeta | 170,00 € | Apte |

### C19 · Curs de bussejador 3 estrelles + oxigen · primavera 2025
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 18/03/2025, dj 20/03/2025, dt 25/03/2025, dt 01/04/2025, dj 03/04/2025, dt 08/04/2025, dj 10/04/2025, dt 15/04/2025.
- **Mar**, Palamós, 09:00-13:00: ds 26/04/2025, dg 27/04/2025, ds 03/05/2025, dg 04/05/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 73 Mireia Fontanals Rius | 05/03/2025, targeta | 450,00 € | Apte |
| 72 Carles Viladomat Serra | 06/03/2025, transferència | 450,00 € | Apte |
| 80 Eloi Masdeu Ribas | 07/03/2025, bizum | 450,00 € | Apte |
| 129 Víctor Sánchez Prat | 08/03/2025, bizum | 450,00 € | Apte |

### C20 · Curs de bussejador 1 estrella · primavera 2025
- **Teoria**, Aula FECDAS, 19:00-21:00: dt 08/04/2025, dj 10/04/2025, dt 22/04/2025, dj 24/04/2025, dt 29/04/2025, dj 01/05/2025, dt 06/05/2025, dj 08/05/2025, dt 13/05/2025, dj 15/05/2025.
- **Piscina**, Piscina de Sant Adrià, 10:00-12:00: ds 12/04/2025, ds 26/04/2025, ds 03/05/2025, ds 10/05/2025, ds 17/05/2025.
- **Mar**, Palamós, 09:00-13:00: ds 31/05/2025, dg 01/06/2025, ds 07/06/2025, dg 08/06/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 95 Ester Fabregat Mora | 26/03/2025, targeta | 380,00 € | Apte |
| 99 Hug Serradell Mir | 27/03/2025, bizum | 380,00 € | No apte |
| G15 Mariona Colomines Vall | 28/03/2025, targeta | 380,00 € | Apte |
| G16 Enric Subirana Mas | 29/03/2025, targeta | 380,00 € | Apte |

### C21 · Reciclatge · abril 2025
- **Mar**, Palamós, 09:30-13:30: ds 12/04/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 83 Roser Alemany Duran | 30/03/2025, targeta | 75,00 € | Fet |
| 97 Ignasi Bertran Camps | 31/03/2025, targeta | 75,00 € | Fet |
| 106 Montserrat Vila Puig | 01/04/2025, targeta | 75,00 € | Fet |
| 64 Imma Castellví Roure | 02/04/2025, transferència | 75,00 € | Fet |

### C22 · Instructor 1 estrella · primavera 2025
- **Teoria**, Aula FECDAS, 18:00-21:00: dv 07/02/2025, dv 21/02/2025, dv 14/03/2025, dv 28/03/2025, dv 11/04/2025, dv 09/05/2025.
- **Piscina**, Piscina de Sant Adrià, 12:30-14:30: ds 12/04/2025, ds 10/05/2025.
- **Mar**, Palamós, 09:00-14:00: ds 24/05/2025, dg 25/05/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 67 Ferran Obiols Prat | 25/01/2025, targeta | 600,00 € | Apte |
| 98 Maria Teresa Canut Roig | 26/01/2025, targeta | 600,00 € | Apte |

### C23 · Batejos a la piscina · maig 2025
- **Piscina**, Piscina de Sant Adrià, 10:00-13:00: dg 11/05/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| G17 Jofre Palomeras Coll | 28/04/2025, transferència | 90,00 € | Fet |
| G18 Núria Vallverdú Tosas | 29/04/2025, targeta | 90,00 € | Fet |
| G01 Mònica Ferreres Blai | 30/04/2025, targeta | 90,00 € | Fet |
| G19 Rut Solanes Pijoan | 01/05/2025, bizum | 90,00 € | Fet |
| 87 Meritxell Boada Pich | 02/05/2025, targeta | 90,00 € | Fet |

### C24 · Introtec · maig 2025
- **Teoria**, Aula FECDAS, 19:00-21:00: dc 14/05/2025.
- **Mar**, Llançà, 09:00-14:00: ds 24/05/2025, dg 25/05/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 117 Xavier Torres Marín | 01/05/2025, targeta | 280,00 € | Apte |
| 115 Oriol Planas Rovira | 02/05/2025, targeta | 280,00 € | Apte |
| 108 Albert Font Casals | 03/05/2025, targeta | 280,00 € | Apte |

### C25 · Busseig nocturn · juny 2025
- **Mar**, Palamós, 20:00-22:00: dv 20/06/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 130 Helena Ribas Mora | 07/06/2025, targeta | 85,00 € | Apte |
| 132 Júlia Pascual Roig | 08/06/2025, targeta | 85,00 € | Apte |
| 138 Clàudia Vives Marí | 09/06/2025, targeta | 85,00 € | Apte |
| 76 Bernat Armadans Coll | 10/06/2025, bizum | 85,00 € | Apte |
| 120 Sílvia Marquès Pla | 11/06/2025, targeta | 85,00 € | Apte |
| 127 Àlex Molins Tey | 12/06/2025, bizum | 85,00 € | Apte |

### C26 · Batejos de mar · juliol 2025
- **Mar**, Palamós, 10:00-13:30: dg 20/07/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| G02 Quim Armengol Sunyer | 07/07/2025, targeta | 90,00 € | Fet |
| G20 Andreu Llavina Serra | 08/07/2025, targeta | 90,00 € | Fet |
| G22 Mar Domingo Ripoll | 09/07/2025, bizum | 90,00 € | Fet |
| 79 Anna Maria Claramunt Pujades | 10/07/2025, transferència | 90,00 € | Fet |

### C27 · Suport vital bàsic · setembre 2025
- **Teoria**, Aula FECDAS, 10:00-14:00: ds 20/09/2025.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 85 Natàlia Estruch Camí | 07/09/2025, bizum | 75,00 € | Apte |
| 93 Bruna Salvat Pinyol | 08/09/2025, bizum | 75,00 € | Apte |
| 95 Ester Fabregat Mora | 09/09/2025, targeta | 75,00 € | Apte |
| 96 Albà Tarrés Soler | 10/09/2025, bizum | 75,00 € | Apte |
| 91 Txell Camps Oriola | 11/09/2025, targeta | 75,00 € | Apte |
| 97 Ignasi Bertran Camps | 12/09/2025, targeta | 75,00 € | Apte |
| 138 Clàudia Vives Marí | 13/09/2025, targeta | 75,00 € | Apte |

### C28 · Batejos a la piscina · març 2026
- **Piscina**, Piscina de Sant Adrià, 10:00-13:00: dg 08/03/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| G23 Genís Trullàs Bou | 23/02/2026, targeta | 100,00 € | Fet |
| G24 Blanca Serrahima Pou | 24/02/2026, targeta | 100,00 € | Fet |
| 92 Lluís Anton Molas Rovira | 25/02/2026, transferència | 100,00 € | Fet |
| G10 Biel Castells Omedes | 26/02/2026, bizum | 100,00 € | Fet |
| 146 Laura Benet Rosell | 27/02/2026, targeta | 100,00 € | Fet |

### C29 · Busseig nocturn · juliol 2026
- **Mar**, Palamós, 20:30-22:30: dv 10/07/2026.
- Llista d'espera que no va entrar: 153.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 150 Mar Vendrell Sust | 27/06/2026, targeta | 90,00 € | Apte |
| 152 Paula Izquierdo Mas | 28/06/2026, targeta | 90,00 € | Apte |
| 145 Martí Dalmau Oller | 29/06/2026, targeta | 90,00 € | Apte |
| 96 Albà Tarrés Soler | 30/06/2026, bizum | 90,00 € | Apte |
| 95 Ester Fabregat Mora | 01/07/2026, targeta | 90,00 € | Apte |
| 148 Sara Jiménez Costa | 02/07/2026, targeta | 90,00 € | Apte |

### C30 · Introtec · octubre 2026
- **Teoria**, Aula FECDAS, 19:00-21:00: dc 14/10/2026.
- **Mar**, Llançà, 09:00-14:00: ds 17/10/2026, dg 18/10/2026.

| Alumne | Inscripció i pagament | Import | Resultat |
|---|---|---|---|
| 66 Eulàlia Gispert Mas | 01/10/2026, targeta | 300,00 € | Apte |
| 80 Eloi Masdeu Ribas | 02/10/2026, bizum | 300,00 € | Apte |
| 73 Mireia Fontanals Rius | 03/10/2026, targeta | 300,00 € | Apte |
| 129 Víctor Sánchez Prat | 04/10/2026, bizum | 300,00 € | Apte |

### 9.1 Assistència i avaluacions
Tothom assisteix a totes les sessions passades i té «Assolit» a totes les pràctiques, tret del que diu aquesta taula. Les avaluacions les fa l'instructor de la sessió.

| Curs | Alumne | Dies | Què passa | Nota |
|---|---|---|---|---|
| C01 | 143 | 28/10/2025, 06/11/2025, 15/11/2025 | Falta | — |
| C01 | 143 | 29/11/2025, 30/11/2025 | No assolit | — |
| C03 | 124 | 29/01/2026 | Falta | — |
| C04 | 151 | 25/04/2026, 07/05/2026, 16/05/2026 | Falta | — |
| C04 | 151 | 21/06/2026 | No assolit | — |
| C04 | 152 | 09/05/2026 | Necessita reforç | Buidat de màscara |
| C09 | 142 | 20/10/2026 | Falta | — |
| C09 | 142 | 14/11/2026 | Sense avaluar | — |
| C09 | 142 | 21/11/2026, 22/11/2026 | Necessita reforç | Control de la flotabilitat |
| C12 | 125 | 03/12/2026 | Falta | — |
| C12 | — | 17/12/2026 | Sense llista | — |
| C13 | 96 | 15/10/2024 | Falta | — |
| C13 | G14 | 12/10/2024 | Necessita reforç | Equalització a dos metres |
| C16 | 89 | 30/01/2025, 08/02/2025 | Falta | — |
| C16 | 89 | 22/02/2025, 23/02/2025 | No assolit | — |
| C19 | 129 | 10/04/2025 | Falta | — |
| C20 | 99 | 24/04/2025, 15/05/2025 | Falta | — |
| C20 | 99 | 07/06/2025, 08/06/2025 | No assolit | — |
| C22 | 98 | 28/03/2025 | Falta | — |

Qui no és apte, i per què:

| Curs | Alumne | Motiu |
|---|---|---|
| C01 | 143 | No assoleix les dues últimes pràctiques de mar. |
| C04 | 151 | No assoleix l'última pràctica de mar. |
| C09 | 142 | Pendent de reforç: control de la flotabilitat. |
| C16 | 89 | No completa les dues últimes immersions de navegació. |
| C20 | 99 | No assoleix les dues últimes pràctiques de mar. |

Incidències:

| Curs | Dia | Mena | Descripció |
|---|---|---|---|
| C04 | 06/06/2026 | Embarcació | Sortida amb 40 minuts de retard |
| C09 | 14/11/2026 | Meteorologia | Canvi de cala pel vent |
| C16 | 16/02/2025 | Meteorologia | Onatge a la badia: la immersió es fa a recer del port |
| C22 | 10/05/2025 | Material | Dues ampolles amb poca pressió, canviades abans d'entrar |

- La 142 té una **proposta de reforç oberta**, sense data. És el cas perquè `cursos-demo` la programi.
- Els aptes tenen certificat i titulació nova amb la data de l'última sessió, i tràmit federatiu fet 15 dies després (C09: encara «en tràmit», i el del 141, per enviar).
- Llicència inclosa: només als cursos B1E.

### 9.2 Reforços respostos
La proposta la fa l'instructor del curs i la respon `cursos-demo`. La de la 142 al C09 encara espera resposta.

| Curs | Alumne | Proposat el | Classes | Per què | Resposta | Respost el | Classe o motiu |
|---|---|---|---|---|---|---|---|
| C13 | G14 | 13/10/2024 | 1 | Equalització a dos metres | Rebutjat | 14/10/2024 | Ho treballarem a la piscina de dissabte, amb tot el grup |
| C04 | 152 | 10/05/2026 | 1 | Buidat de màscara | Confirmat | 12/05/2026 | 17/05/2026, 12:00-13:00, Piscina de Sant Adrià |

### 9.3 Instructors: quants en calen, quan poden i canvis
En aquestes sessions en calen dos i només n'hi ha un de posat: són els forats del quadrant.

| Curs | Mena | En calen |
|---|---|---|
| F09 | Piscina | 2 |
| F09 | Mar | 2 |
| F06 | Piscina | 2 |

Quan pot cadascú, dit des de «La meva disponibilitat». «Cada setmana» repeteix aquell dia.

| Instructor | Pot | Del | Fins al | Cada setmana | Hores |
|---|---|---|---|---|---|
| Sergi Mas Oliver | Sí | ds +1 | — | Sí | 08:00-14:00 |
| Sergi Mas Oliver | No | D+40 | D+46 | No | — |
| Núria Coll Bru | Sí | dt +1 | — | Sí | 18:00-22:00 |
| Núria Coll Bru | Sí | dj +1 | — | Sí | 18:00-22:00 |
| Núria Coll Bru | Sí | ds +1 | — | Sí | 08:00-15:00 |
| David Rius Pons | Sí | dg +1 | — | Sí | 08:00-15:00 |
| David Rius Pons | No | D+2 | D+12 | No | — |

Un canvi fet des de «Qui falta avui?»: qui hi havia, qui la dona i quan es va canviar.

| Curs | Dia | Hi havia | La dona | Canviat el |
|---|---|---|---|---|
| C12 | 10/12/2026 | Sergi Mas Oliver | David Rius Pons | 08/12/2026 |

L'únic instructor a dos llocs alhora, posat expressament perquè el calendari ensenyi un xoc: el club encara ha de dir qui fa una de les dues sessions.

| Instructor | Dia | Un curs | L'altre |
|---|---|---|---|
| Núria Coll Bru | ds +10 | F09 | F23 |

## 10. Sortides, medi ambient, xerrades i trobades fetes
Regles per a totes:
- **Inscripció:** el primer de la llista s'inscriu 21 dies abans, i cada un dels següents, un dia més tard. Les que caurien abans de l'1/09/2024, l'1/09/2024; un soci nou, l'endemà de l'alta. Paguen el mateix dia, amb el mètode que hi ha al costat del número (T = targeta, B = Bizum, F = transferència, M = manual (efectiu), D = domiciliació). Gratuïtes: sense mètode.
- **Publicada** 25 dies abans; inscripcions tancades 2 dies abans; feta el mateix dia al vespre; tancada 10 dies després.
- Les sortides amb nivell demanen llicència vigent. Les que no diuen «oberta a no socis» són només per a socis.
- Descripció pública: 2 o 3 frases amb el lloc, el projecte i «Cal portar càmera; si no en tens, te la deixem» a les de medi ambient.

### 10.1 Fitxa de cada activitat
| Codi | Dia | Hora | Títol | Tipus | Subtipus | Projecte | Lloc | Punt de trobada | Nivell | Places | Preu | No socis | Estat | Origen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S61 | dg 08/09/2024 | 09:00 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Centre de busseig de la Costa Brava (prova), Sant Feliu de Guíxols | B1E | 10 | 38,00 € | No | Tancada | I |
| R01 | dt 10/09/2024 | 19:00 | Reunió de planificació de la temporada 2024-2025 | Reunió | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 20 | Gratuïta | No | Tancada | I |
| S30 | dg 15/09/2024 | 08:15 | Cens als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| S31 | dg 29/09/2024 | 09:30 | Neteja de la platja de Sant Adrià | Medi ambient | Neteja | Litoral net | Platja de Sant Adrià | Seu del club, Moll de la Vela 1 | — | 30 | Gratuïta | Oberta | Tancada | I |
| J03 | ds 05/10/2024 | 10:30 | Jornada de portes obertes | Jornada oberta | — | — | Piscina de Sant Adrià | Piscina de Sant Adrià | — | 30 | Gratuïta | Oberta | Tancada | I |
| S34 | dg 06/10/2024 | 08:15 | Seguiment SEBIOSUB a les Illes Formigues | Medi ambient | Seguiment científic | SEBIOSUB | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 7 | 36,00 € | No | Tancada | I |
| S32 | dg 13/10/2024 | 08:15 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| S33 | dg 20/10/2024 | 09:00 | Plantada de posidònia | Medi ambient | Restauració | Acció Posidònia | Palamós | Centre de busseig de Palamós (prova) | B1E | 8 | Gratuïta | No | Tancada | I |
| X06 | dj 24/10/2024 | 19:00 | Xerrada: la gorgònia vermella, un bosc sota l'aigua | Xerrada | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 40 | Gratuïta | Oberta | Tancada | I |
| S62 | dg 27/10/2024 | 08:15 | Immersió a les Illes Formigues | Immersió | — | — | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 12 | 36,00 € | No | Tancada | I |
| S63 | dg 10/11/2024 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Centre de busseig de Palamós (prova) | B1E | 12 | 36,00 € | No | Tancada | I |
| S35 | ds 16/11/2024 | 09:00 | Neteja de fons a la platja del Fòrum | Medi ambient | Neteja | Litoral net | Platja del Fòrum | Seu del club, Moll de la Vela 1 | B1E | 16 | Gratuïta | No | Tancada | I |
| X07 | dj 21/11/2024 | 19:00 | Xerrada: els primers bussos de Barcelona | Xerrada | — | — | Casa del Mar | Carrer Albareda 1-13, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | I |
| S36 | dg 01/12/2024 | 09:30 | Cens a Blanes | Medi ambient | Cens de biodiversitat | MINKA | Blanes | Centre de busseig de Blanes (prova) | B1E | 10 | 34,00 € | No | Tancada | I |
| T03 | dg 15/12/2024 | 14:00 | Dinar de Nadal 2024 | Trobada | — | — | Barcelona | Restaurant (lloc de prova) | — | 60 | 34,00 € | No | Tancada | I |
| S37 | dg 12/01/2025 | 09:00 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| X08 | dj 16/01/2025 | 19:00 | Xerrada: com fotografiar espècies per a la ciència | Xerrada | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 40 | Gratuïta | Oberta | Tancada | I |
| S64 | dg 26/01/2025 | 09:00 | Immersió a la Llosa de Palamós | Immersió | — | — | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Cancel·lada | I |
| R02 | dt 28/01/2025 | 19:00 | Assemblea general ordinària 2025 | Assemblea | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 80 | Gratuïta | No | Tancada | I |
| S38 | dg 09/02/2025 | 08:15 | Cens al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Centre de busseig de Palamós (prova) | B2E | 8 | 36,00 € | No | Tancada | I |
| X09 | dj 20/02/2025 | 19:00 | Documental i debat: el mar que no veiem | Xerrada | — | — | Casa del Mar | Carrer Albareda 1-13, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | I |
| S65 | dg 23/02/2025 | 09:00 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Centre de busseig de la Costa Brava (prova), Sant Feliu de Guíxols | B1E | 10 | 38,00 € | No | Tancada | I |
| S39 | dg 02/03/2025 | 10:00 | Neteja de la platja de Blanes | Medi ambient | Neteja | Litoral net | Blanes | Centre de busseig de Blanes (prova) | — | 30 | Gratuïta | Oberta | Tancada | I |
| S40 | dg 16/03/2025 | 08:30 | Cens ANERIS a Platja d'Aro | Medi ambient | Cens de biodiversitat | ANERIS | Platja d'Aro | Centre de busseig de la Costa Brava (prova), al port de Platja d'Aro | B1E | 10 | Gratuïta | No | Tancada | I |
| X10 | dj 27/03/2025 | 19:00 | Xerrada: planificar una immersió amb corrent | Xerrada | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 40 | Gratuïta | Oberta | Tancada | I |
| S41 | dg 30/03/2025 | 08:15 | Cens als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| S66 | ds 05/04/2025 | 09:00 | Sortida de sèniors a la Llosa de Palamós | Sèniors | — | — | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 8 | 36,00 € | No | Tancada | I |
| S42 | dg 06/04/2025 | 09:00 | Seguiment de la posidònia plantada | Medi ambient | Restauració | Acció Posidònia | Palamós | Centre de busseig de Palamós (prova) | B1E | 8 | Gratuïta | No | Tancada | I |
| S43 | dg 13/04/2025 | 08:15 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| S67 | ds 19/04/2025 | 09:30 | Setmana Santa a Cadaqués | Immersió | — | — | Cadaqués | Centre de busseig de Cadaqués (prova) | B1E | 12 | 42,00 € | No | Tancada | I |
| S44 | dg 27/04/2025 | 09:30 | Cens a Blanes | Medi ambient | Cens de biodiversitat | MINKA | Blanes | Centre de busseig de Blanes (prova) | B1E | 10 | 34,00 € | No | Tancada | I |
| S45 | ds 10/05/2025 | 09:30 | Cens ANERIS a Cadaqués | Medi ambient | Cens de biodiversitat | ANERIS | Cadaqués | Centre de busseig de Cadaqués (prova) | B1E | 12 | Gratuïta | No | Tancada | I |
| S46 | ds 17/05/2025 | 09:00 | Neteja de fons a la platja del Fòrum | Medi ambient | Neteja | Litoral net | Platja del Fòrum | Seu del club, Moll de la Vela 1 | B1E | 16 | Gratuïta | No | Tancada | I |
| S68 | dg 18/05/2025 | 08:15 | Immersió a les Illes Formigues | Immersió | — | — | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 12 | 36,00 € | No | Tancada | I |
| X11 | dj 22/05/2025 | 19:00 | Xerrada: el que les xarxes deixen al fons | Xerrada | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 40 | Gratuïta | Oberta | Tancada | I |
| S47 | dg 25/05/2025 | 08:15 | Cens al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Centre de busseig de Palamós (prova) | B2E | 8 | 36,00 € | No | Tancada | I |
| S48 | dg 01/06/2025 | 08:15 | Cens als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| S49 | ds 14/06/2025 | 09:00 | Neteja de la platja de Sant Adrià | Medi ambient | Neteja | Litoral net | Platja de Sant Adrià | Seu del club, Moll de la Vela 1 | — | 30 | Gratuïta | Oberta | Tancada | I |
| S69 | dg 15/06/2025 | 08:15 | Immersió al Boreas | Immersió | — | — | Boreas | Centre de busseig de Palamós (prova) | B2E | 8 | 36,00 € | No | Tancada | I |
| R03 | dt 17/06/2025 | 19:00 | Reunió d'instructors | Reunió | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 20 | Gratuïta | No | Tancada | I |
| S50 | ds 28/06/2025 | 08:15 | Cens a les Illes Formigues | Medi ambient | Cens de biodiversitat | MINKA | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| T04 | ds 05/07/2025 | 21:00 | Sopar d'estiu 2025 | Trobada | — | — | Barcelona | Restaurant (lloc de prova) | — | 60 | 28,00 € | No | Tancada | I |
| S70 | dg 06/07/2025 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Centre de busseig de Palamós (prova) | B1E | 12 | 36,00 € | No | Tancada | I |
| S51 | dg 13/07/2025 | 09:00 | Cens ANERIS a Platja d'Aro | Medi ambient | Cens de biodiversitat | ANERIS | Platja d'Aro | Centre de busseig de la Costa Brava (prova), al port de Platja d'Aro | B1E | 10 | Gratuïta | No | Tancada | I |
| S52 | ds 26/07/2025 | 08:15 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| S71 | ds 09/08/2025 | 09:00 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Centre de busseig de la Costa Brava (prova), Sant Feliu de Guíxols | B1E | 10 | 38,00 € | No | Tancada | I |
| S53 | dg 24/08/2025 | 08:15 | Cens als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Centre de busseig de Palamós (prova) | B1E | 10 | 36,00 € | No | Tancada | I |
| S72 | ds 30/08/2025 | 09:30 | Immersió a Blanes | Immersió | — | — | Blanes | Centre de busseig de Blanes (prova) | B1E | 10 | 34,00 € | No | Tancada | I |
| S54 | dg 07/09/2025 | 08:15 | Seguiment SEBIOSUB als Ullastres | Medi ambient | Seguiment científic | SEBIOSUB | Ullastres | Centre de busseig de Palamós (prova) | B1E | 7 | 38,00 € | No | Tancada | I |
| R04 | dt 09/09/2025 | 19:00 | Reunió de planificació de la temporada 2025-2026 | Reunió | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 20 | Gratuïta | No | Tancada | I |
| S01 | dg 21/09/2025 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Centre de busseig de Palamós (prova) | B1E | 12 | 38,00 € | No | Tancada | I |
| S73 | dg 28/09/2025 | 08:15 | Immersió a les Illes Formigues | Immersió | — | — | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 12 | 38,00 € | No | Tancada | I |
| S55 | dg 05/10/2025 | 08:15 | Seguiment SEBIOSUB a les Illes Formigues | Medi ambient | Seguiment científic | SEBIOSUB | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 7 | 38,00 € | No | Tancada | I |
| S74 | dg 12/10/2025 | 09:30 | Sortida de sèniors a Cadaqués | Sèniors | — | — | Cadaqués | Centre de busseig de Cadaqués (prova) | B1E | 8 | 40,00 € | No | Tancada | I |
| S02 | dg 19/10/2025 | 08:15 | Cens als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | I |
| X12 | dj 23/10/2025 | 19:00 | Xerrada: la història dels vestits de bus | Xerrada | — | — | Casa del Mar | Carrer Albareda 1-13, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | I |
| S03 | dg 09/11/2025 | 09:00 | Sortida de sèniors a la Llosa de Palamós | Sèniors | — | — | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 8 | 38,00 € | No | Tancada | I |
| S04 | dg 16/11/2025 | 09:00 | Neteja de fons a la platja del Fòrum | Medi ambient | Neteja | Litoral net | Platja del Fòrum | Seu del club, Moll de la Vela 1 | B1E | 16 | Gratuïta | No | Tancada | I |
| X01 | dj 27/11/2025 | 19:00 | Xerrada: els derelictes de la Costa Brava | Xerrada | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 40 | Gratuïta | Oberta | Tancada | I |
| S56 | dg 07/12/2025 | 09:00 | Seguiment de la posidònia plantada | Medi ambient | Restauració | Acció Posidònia | Palamós | Centre de busseig de Palamós (prova) | B1E | 8 | Gratuïta | No | Tancada | I |
| T01 | dg 14/12/2025 | 14:00 | Dinar de Nadal 2025 | Trobada | — | — | Barcelona | Restaurant (lloc de prova) | — | 60 | 35,00 € | No | Tancada | I |
| S75 | dg 18/01/2026 | 09:00 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Centre de busseig de la Costa Brava (prova), Sant Feliu de Guíxols | B1E | 10 | 40,00 € | No | Tancada | I |
| X02 | dl 26/01/2026 | 18:30 | La volta al món de Magallanes – J. S. Elcano | Xerrada | — | — | Casa del Mar | Carrer Albareda 1-13, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | R |
| R05 | dc 28/01/2026 | 19:00 | Assemblea general ordinària 2026 | Assemblea | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 80 | Gratuïta | No | Tancada | I |
| X03 | dg 01/02/2026 | 09:30 | Parlem del Mar Roig! | Xerrada | — | — | Seu del club | Moll de la Vela 1, Sant Adrià de Besòs | — | 40 | Gratuïta | Oberta | Tancada | R |
| S05 | dg 08/02/2026 | 08:00 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | R |
| J01 | dv 13/03/2026 | 10:00 | Estand a la Mediterranean Diving Show | Jornada oberta | — | — | Fira de Cornellà | Estand 32, Fira de Cornellà | — | 30 | Gratuïta | Oberta | Tancada | R |
| X04 | dl 16/03/2026 | 18:30 | Documental «Perseguint el Granuja» i debat | Xerrada | — | — | Casa del Mar | Carrer Albareda 1-13, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | R |
| S57 | dg 22/03/2026 | 09:00 | Neteja de fons a la platja del Fòrum | Medi ambient | Neteja | Litoral net | Platja del Fòrum | Seu del club, Moll de la Vela 1 | B1E | 16 | Gratuïta | No | Tancada | I |
| S06 | dg 29/03/2026 | 08:00 | Immersió al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Centre de busseig de Palamós (prova) | B2E | 8 | 38,00 € | No | Cancel·lada | R |
| S07 | dl 30/03/2026 | 08:00 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | R |
| S08 | ds 04/04/2026 | 10:30 | Immersió al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Centre de busseig de Palamós (prova) | B2E | 8 | 38,00 € | No | Tancada | R |
| S09 | ds 11/04/2026 | 08:00 | Cens ANERIS a Platja d'Aro | Medi ambient | Cens de biodiversitat | ANERIS | Platja d'Aro | Centre de busseig de la Costa Brava (prova), al port de Platja d'Aro | B1E | 8 | Gratuïta | No | Tancada | R |
| S10 | dg 19/04/2026 | 11:30 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | R |
| S11 | dv 01/05/2026 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Centre de busseig de Palamós (prova) | B1E | 12 | 38,00 € | No | Tancada | R |
| S12 | ds 02/05/2026 | 08:15 | Immersió a les Gorgònies i Formigues | Immersió | — | — | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 12 | 38,00 € | No | Tancada | R |
| S13 | dg 03/05/2026 | 09:30 | Cens a Blanes | Medi ambient | Cens de biodiversitat | MINKA | Blanes | Centre de busseig de Blanes (prova) | B1E | 10 | 35,00 € | No | Tancada | R |
| S14 | ds 23/05/2026 | 08:15 | Cens al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Centre de busseig de Palamós (prova) | B2E | 8 | 38,00 € | No | Tancada | R |
| S15 | dg 24/05/2026 | 08:15 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | R |
| S16 | dg 31/05/2026 | 08:45 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Centre de busseig de la Costa Brava (prova), Sant Feliu de Guíxols | B1E | 10 | 40,00 € | No | Tancada | R |
| S17 | ds 13/06/2026 | 09:30 | Cens ANERIS a Cadaqués | Medi ambient | Cens de biodiversitat | ANERIS | Cadaqués | Centre de busseig de Cadaqués (prova) | B1E | 12 | Gratuïta | No | Tancada | R |
| S18 | ds 27/06/2026 | 09:00 | Neteja de la platja de Sant Adrià | Medi ambient | Neteja | Litoral net | Platja de Sant Adrià | Seu del club, Moll de la Vela 1 | — | 30 | Gratuïta | Oberta | Tancada | I |
| T05 | ds 04/07/2026 | 21:00 | Sopar d'estiu 2026 | Trobada | — | — | Barcelona | Restaurant (lloc de prova) | — | 60 | 30,00 € | No | Tancada | I |
| S19 | dg 12/07/2026 | 09:00 | Cens ANERIS a Platja d'Aro | Medi ambient | Cens de biodiversitat | ANERIS | Platja d'Aro | Centre de busseig de la Costa Brava (prova), al port de Platja d'Aro | B1E | 10 | Gratuïta | No | Tancada | R |
| X05 | dl 13/07/2026 | 18:30 | Presentació del llibre «La criminalística en el medi aquàtic i subaquàtic» | Xerrada | — | — | Casa del Mar | Carrer Albareda, Barcelona | — | 80 | Gratuïta | Oberta | Tancada | R |
| S58 | ds 18/07/2026 | 08:15 | Cens a les Illes Formigues | Medi ambient | Cens de biodiversitat | MINKA | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | I |
| S20 | dj 06/08/2026 | 08:15 | Immersió als Ullastres | Immersió | — | — | Ullastres | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | R |
| S21 | ds 22/08/2026 | 08:15 | Cens MINKA als Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Centre de busseig de Palamós (prova) | B1E | 14 | 38,00 € | No | Tancada | R |
| S22 | ds 22/08/2026 | 11:15 | Cens MINKA al Boreas | Medi ambient | Cens de biodiversitat | MINKA | Boreas | Centre de busseig de Palamós (prova) | B2E | 10 | 38,00 € | No | Tancada | R |
| R06 | dj 10/09/2026 | 19:00 | Reunió de planificació de la temporada 2026-2027 | Reunió | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 20 | Gratuïta | No | Tancada | I |
| S23 | dj 24/09/2026 | 09:00 | Immersió a la Cova del Dofí | Immersió | — | — | Cova del Dofí | Sant Feliu de Guíxols | B1E | 10 | 40,00 € | No | Tancada | R |
| S24 | dg 27/09/2026 | 08:15 | Seguiment SEBIOSUB als Ullastres | Medi ambient | Seguiment científic | SEBIOSUB | Ullastres | Centre de busseig de Palamós (prova) | B1E | 7 | 38,00 € | No | Tancada | I |
| J02 | dl 28/09/2026 | 10:00 | Jornada de busseig inclusiu | Jornada amb entitats | — | — | Piscina de Sant Adrià | Piscina de Sant Adrià | — | 20 | Gratuïta | No | Tancada | R |
| S25 | dg 11/10/2026 | 08:15 | Seguiment SEBIOSUB a les Illes Formigues | Medi ambient | Seguiment científic | SEBIOSUB | Illes Formigues | Centre de busseig de Palamós (prova) | B1E | 7 | 38,00 € | No | Tancada | I |
| S59 | dg 18/10/2026 | 09:30 | Neteja de fons a la platja del Fòrum | Medi ambient | Neteja | Litoral net | Platja del Fòrum | Seu del club, Moll de la Vela 1 | B1E | 16 | Gratuïta | No | Tancada | I |
| S26 | dg 25/10/2026 | 09:00 | Plantada i seguiment de posidònia | Medi ambient | Restauració | Acció Posidònia | Palamós | Centre de busseig de Palamós (prova) | B1E | 8 | Gratuïta | No | Tancada | I |
| S27 | ds 07/11/2026 | 11:00 | Cens ANERIS a l'Escala | Medi ambient | Cens de biodiversitat | ANERIS | L'Escala (lloc de prova) | Centre de busseig de l'Escala (prova) | B1E | 12 | Gratuïta | No | Tancada | R |
| S28 | dg 15/11/2026 | 08:00 | Projecte Ullastres | Medi ambient | Cens de biodiversitat | MINKA | Ullastres | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Tancada | R |
| S29 | dg 15/11/2026 | 11:30 | Projecte La Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Feta | R |
| X13 | dj 26/11/2026 | 19:00 | Xerrada: dos anys de censos, què hem après | Xerrada | — | — | Seu del club | Seu del club, Moll de la Vela 1 | — | 40 | Gratuïta | Oberta | Feta | I |
| S60 | dg 06/12/2026 | 08:15 | Cens a la Llosa de Palamós | Medi ambient | Cens de biodiversitat | MINKA | Llosa de Palamós | Centre de busseig de Palamós (prova) | B1E | 10 | 38,00 € | No | Feta | I |
| T02 | dg 13/12/2026 | 14:00 | Dinar de Nadal 2026 | Trobada | — | — | Barcelona | Restaurant (lloc de prova) | — | 60 | 35,00 € | No | Feta | R |

### 10.2 Participants
| Codi | Inscrits | Total | Nota |
|---|---|---|---|
| S61 | 102 T, 80 B, 130 T, 98 T, 89 T, 73 T, 124 T | 7 | No es presenta el 102 |
| R01 | 101, 110, 105, 112, 106, 108, 102, 111, 80 | 9 | No es presenta el 108 |
| S30 | 137 T, 116 T, 118 T, 93 B, 125 T, 68 T, 63 T, 132 T | 8 | No es presenta el 116 |
| S31 | 70, 84, 100, 116, 62, 108, 69, 90, 136, 86; no socis: G05, G20, G25 | 13 | No es presenta el 108 |
| J03 | 90, 132, 80, 73, 92, 67, 98, 70, 77, 117, 122, 121; no socis: G18, G19, G22 | 15 | No es presenta el 77 |
| S34 | 98 T, 73 T, 89 T, 67 T, 133 T, 120 T, 118 T | 7 | Llista d'espera que no va entrar: 80, 97. No es presenta el 98 |
| S32 | 133 T, 118 T, 123 T, 80 B, 77 T, 66 T, 88 B | 7 | No es presenta el 77 |
| S33 | 94, 71, 101, 72, 98, 77 | 6 | No es presenta el 94 |
| X06 | 131, 138, 101, 126, 98, 102, 120, 97, 69, 124, 86; no socis: G05, G20, G21 | 14 | — |
| S62 | 83 T, 85 B, 129 T, 108 T, 132 T, 93 B, 76 B, 111 T | 8 | S'havia inscrit el 120 (T): «No puc venir; anul·lat 9 dies abans, devolució íntegra» |
| S63 | 77 T, 98 T, 76 B, 84 T, 83 T, 71 T | 6 | — |
| S35 | 115, 80, 67, 68, 77, 138, 124, 64, 73 | 9 | No es presenta el 67 |
| X07 | 130, 114, 107, 66, 121, 109, 117, 76, 113, 120, 90, 73; no socis: G06, G11, G21 | 15 | No es presenta el 76 |
| S36 | 123 T, 89 T, 86 T, 76 B, 85 B, 107 T | 6 | — |
| T03 | 126 T, 99 B, 104 T, 82 T, 100 F, 69 F, 98 T, 92 F, 111 T, 72 T, 95 T, 131 T, 123 T, 67 T, 114 T, 96 B, 136 T, 113 T, 71 T, 79 T, 76 B, 133 T | 22 | — |
| S37 | 93 B, 120 T, 77 T, 97 T, 91 T | 5 | — |
| X08 | 121, 133, 124, 128, 120, 79, 81, 87, 118, 104; no socis: G06, G07, G25 | 13 | No es presenta el 79 |
| S64 | 84 T, 102 T, 117 T, 94 T, 83 T, 129 T | 6 | Cancel·lada el 24/01/2025: «Temporal de llevant; el centre tanca el port». Devolució del 100 % a tothom |
| R02 | 83, 77, 109, 111, 96, 117, 70, 104, 106, 74, 88, 66, 62, 71, 134, 80, 97, 73, 79, 63, 68, 72, 98, 95, 86, 64 | 26 | — |
| S38 | 102 T, 94 T, 98 T, 108 T, 115 T, 70 T | 6 | — |
| X09 | 128, 139, 94, 92, 83, 80, 132, 79, 70, 74, 99, 125; no socis: G05, G11, G20, G21 | 16 | No es presenta el 94 |
| S65 | 90 T, 125 T, 131 T, 132 T, 126 T, 122 T | 6 | — |
| S39 | 62, 72, 74, 92, 115, 114, 116, 63, 88; no socis: G01, G09, G19 | 12 | No es presenta el 88 |
| S40 | 130, 134, 138, 83, 63, 91, 105, 84 | 8 | — |
| X10 | 86, 72, 123, 98, 99, 69, 137, 110, 112; no socis: G11, G21, G25 | 12 | — |
| S41 | 73 T, 131 T, 70 T, 67 T, 71 T, 84 T, 88 B, 96 B, 63 T, 76 B | 10 | Llista d'espera que no va entrar: 116, 104 |
| S66 | 66 T, 101 T, 64 T, 67 T, 105 T, 122 T | 6 | — |
| S42 | 98, 70, 67, 63, 80, 94 | 6 | — |
| S43 | 126 T, 93 B, 81 T, 116 T, 94 T, 132 T, 72 T, 80 B | 8 | — |
| S67 | 73 T, 86 T, 94 T, 120 T, 67 T, 131 T, 64 T, 83 T, 97 T, 124 T, 116 T, 109 T | 12 | Llista d'espera que no va entrar: 70, 132 |
| S44 | 94 T, 134 T, 84 T, 85 B, 120 T, 91 T, 118 T | 7 | — |
| S45 | 97, 140, 73, 71, 134, 102, 96, 116, 124 | 9 | — |
| S46 | 67, 76, 98, 97, 73, 140, 85, 106, 138, 115, 84 | 11 | — |
| S68 | 67 T, 94 T, 83 T, 93 B, 124 T, 80 B, 137 T, 133 T | 8 | Canvi de data: era el 04/05/2025 i es va moure el 22/04/2025 per la previsió de mar |
| X11 | 139, 102, 71, 138, 80, 121, 72, 116, 135, 69, 140; no socis: G08, G11, G25 | 14 | No es presenta el 135 |
| S47 | 85 B, 64 T, 101 T, 73 T, 80 B, 84 T, 94 T, 66 T | 8 | Llista d'espera que no va entrar: 103, 104. No es presenta el 66 |
| S48 | 85 B, 122 T, 110 T, 107 T, 120 T, 133 T, 73 T, 84 T | 8 | — |
| S49 | 100, 73, 85, 114, 130, 121, 98, 80, 118, 67, 70, 99; no socis: G01, G19, G25 | 15 | — |
| S69 | 105 T, 66 T, 116 T, 76 B, 104 T, 85 B, 64 T, 102 T | 8 | Llista d'espera que no va entrar: 134, 70 |
| R03 | 107, 103, 138, 84, 108, 104, 110 | 7 | No es presenta el 138 |
| S50 | 132 T, 119 T, 120 T, 95 T, 84 T, 67 T, 68 T | 7 | — |
| T04 | 120 T, 117 T, 133 T, 140 T, 73 T, 134 T, 71 T, 128 T, 138 T, 101 T, 119 T, 64 T, 99 B, 92 F, 98 T, 83 T, 88 B, 124 T, 105 T, 67 T | 20 | — |
| S70 | 93 B, 130 T, 76 B, 68 T, 81 T, 134 T, 140 T, 72 T, 94 T | 9 | S'havia inscrit el 132 (T): «No puc venir; anul·lat 9 dies abans, devolució íntegra» |
| S51 | 98, 80, 77, 66, 85, 112, 116 | 7 | No es presenta el 98 |
| S52 | 73 T, 80 B, 108 T, 83 T, 129 T, 120 T | 6 | No es presenta el 120 |
| S71 | 106 T, 115 T, 132 T, 98 T, 71 T, 135 T | 6 | No es presenta el 71 |
| S53 | 76 B, 96 B, 73 T, 71 T, 63 T, 85 B, 130 T | 7 | No es presenta el 73 |
| S72 | 98 T, 112 T, 80 B, 115 T, 132 T, 116 T | 6 | — |
| S54 | 84 T, 95 T, 110 T, 130 T, 109 T, 119 T, 88 B | 7 | Llista d'espera que no va entrar: 120, 83 |
| R04 | 107, 84, 112, 103, 109, 105, 104, 111, 67 | 9 | No es presenta el 111 |
| S01 | 124 B, 119 T, 132 T, 106 T, 107 T, 133 T, 108 F | 7 | No es presenta el 108 |
| S73 | 95 T, 118 T, 86 T, 85 B, 116 T, 84 T, 133 T, 124 T | 8 | No es presenta el 116 |
| S55 | 88 B, 120 T, 81 T, 125 T, 131 T, 77 T | 6 | — |
| S74 | 77 T, 73 T, 63 T, 102 T, 108 T, 118 T | 6 | — |
| S02 | 109 T, 137 T, 132 T, 119 T, 130 T, 110 T, 122 F, 118 T | 8 | — |
| X12 | 67, 64, 136, 104, 112, 129, 62, 138, 124, 115, 103, 73, 130; no socis: G06, G07, G08, G20 | 17 | — |
| S03 | 137 T, 132 T, 134 T, 130 T, 111 T | 5 | — |
| S04 | 130, 101, 105, 126, 106, 116, 125, 132, 119, 112 | 10 | — |
| X01 | 115, 112, 131, 132, 122, 136, 107, 127, 128; no socis: G06, G07, G11 | 12 | No es presenta el 128 |
| S56 | 80, 97, 132, 85, 106, 116 | 6 | No es presenta el 132 |
| T01 | 118 B, 104 T, 101 B, 109 F, 143 B, 114 F, 122 T, 111 T, 113 F, 102 F, 107 T, 110 T, 124 B, 121 F, 116 B, 103 B, 117 T, 135 B | 18 | Preu de prova |
| S75 | 124 T, 97 T, 120 T, 84 T, 68 T, 107 T | 6 | No es presenta el 97 |
| X02 | 125, 129, 119, 131, 117, 137, 139, 110, 128, 145; no socis: G06, G07, G08, G11 | 14 | No es presenta el 145. Fins a les 20:30. Entrada lliure |
| R05 | 107, 62, 137, 99, 86, 68, 115, 70, 101, 104, 81, 92, 121, 132, 136, 124, 112, 119, 141, 109, 130, 145, 135, 67, 79, 129, 98, 117 | 28 | — |
| X03 | 138, 122, 132, 135, 128, 117, 139, 142, 141, 137, 134, 136; no socis: G01, G09 | 14 | No es presenta el 136. Inscripcions fins al 22/01/2026: qui segons la regla s'hi apuntaria més tard, ho fa el 22/01 |
| S05 | 108 T, 132 T, 109 T, 135 B, 111 T, 130 T, 124 B | 7 | No es presenta el 124 |
| J01 | 102, 146, 128, 124, 105, 130, 117, 113, 112; no socis: G01, G02, G08 | 12 | No es presenta el 112. Del 13 al 15/03. Els inscrits són els voluntaris i visitants; sorteig d'una quota d'un any |
| X04 | 112, 101, 144, 110, 127, 109, 140, 113, 130; no socis: G06, G07, G11 | 12 | Fins a les 20:00. Entrada lliure |
| S57 | 64, 102, 141, 145, 124, 147, 66, 97, 140 | 9 | No es presenta el 66 |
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
| T05 | 70 T, 139 T, 136 T, 120 T, 87 T, 98 T, 81 T, 97 T, 148 T, 116 T, 117 T, 67 T, 138 T, 146 T, 145 T, 69 F, 151 T, 144 T, 135 T, 92 F, 84 T | 21 | No es presenta el 87 |
| S19 | 135, 145, 108, 116, 147, 117, 102, 111 | 8 | — |
| X05 | 152, 133, 148, 150, 127, 116, 103, 120; no socis: G06, G08, G11 | 11 | No es presenta el 120 |
| S58 | 82 T, 80 B, 86 T, 133 T, 77 T, 126 T, 119 T, 95 T | 8 | No es presenta el 95 |
| S20 | 105 T, 120 T, 141 T, 137 T, 126 T, 108 B | 6 | S'havia inscrit el 104 (B): «No puc venir; anul·lat 9 dies abans, devolució íntegra» |
| S21 | 108 T, 142 T, 127 B, 115 T, 153 T, 105 T, 130 T, 117 T, 134 T | 9 | — |
| S22 | 130 T, 117 B, 111 T, 104 T, 105 T | 5 | — |
| R06 | 106, 107, 105, 109, 112, 108, 110, 111, 101, 104 | 10 | — |
| S23 | 147 F, 153 T, 109 T, 148 T, 108 B, 141 T | 6 | — |
| S24 | 105 F, 130 T, 124 B, 127 B, 115 T, 120 T, 144 T | 7 | No es presenta el 144. El projecte (15/09-15/10, 7 places) és real; el dia concret és inventat |
| J02 | — | 0 | Amb una fundació col·laboradora. SENSE cap llista de participants; només 4 voluntaris a les hores de voluntariat |
| S25 | 115 T, 138 T, 120 T, 105 T, 104 T, 130 T | 6 | Com S24 |
| S59 | 94, 106, 145, 70, 64, 140, 152, 101, 115, 165 | 10 | No es presenta el 152 |
| S26 | 142, 135, 112, 110, 141, 108 | 6 | — |
| S27 | 117, 108, 101, 130, 138, 107, 111, 115, 134 | 9 | No es presenta el 134 |
| S28 | 144 T, 137 T, 111 T, 150 T, 132 T, 109 F, 142 T | 7 | — |
| S29 | 108 T, 149 F, 104 T, 129 B, 107 T, 111 T, 132 T | 7 | No es presenta el 132. Es deixa «Feta» SENSE resultats ambientals: és la feina pendent que veurà cursos-demo |
| X13 | 113, 64, 124, 84, 91, 87, 92, 136, 155, 156, 101, 81, 170, 157; no socis: G05, G07, G11, G20 | 18 | — |
| S60 | 82 T, 126 T, 67 T, 103 T, 70 T, 93 B, 64 T, 158 T | 8 | No es presenta el 67 |
| T02 | 147 T, 105 T, 115 T, 128 B, 112 T, 139 F, 118 F, 103 F, 155 T, 124 B, 120 B, 125 T, 129 F, 113 F, 145 T, 152 T, 144 T, 127 B, 142 T, 116 B | 20 | No es presenta el 116. Data real; lloc i preu de prova |

### 10.3 Resultats ambientals (inventats)
| Codi | Residus | Espècies observades | Observacions |
|---|---|---|---|
| S30 | 0,15 kg | Escórpora, Serrà, Tord, Esponja groga, Mero, Oblada, Morena, Donzella, Salpa, Nudibranqui vaqueta suïssa | Dos grups de tres bussejadors amb càmera. |
| S31 | 6,38 kg | Eriçó negre, Oblada | Un pneumàtic i trossos de corda. |
| S34 | 0,25 kg | Sípia, Castanyola, Fadrí, Estrella vermella, Eriçó negre, Congre, Reig | Dos grups de tres bussejadors amb càmera. |
| S32 | 0,40 kg | Gorgònia vermella, Variada, Donzella, Pop, Corall vermell, Castanyola, Gorgònia blanca, Oblada, Serrà, Sard | Bona visibilitat, uns 15 m. |
| S33 | 0,90 kg | Posidònia, Nudibranqui vaqueta suïssa, Mero, Sard | Algunes mates desplaçades pel temporal. |
| S35 | 3,83 kg | Sard, Eriçó negre | Molts filtres i gots de plàstic. |
| S36 | 1,20 kg | Fadrí, Sípia, Serrà, Posidònia, Donzella, Mero, Reig, Nudibranqui vaqueta suïssa, Salpa, Castanyola, Congre, Estrella vermella | Aigua a 15 graus i una mica de mar de fons. |
| S37 | 0,00 kg | Variada, Posidònia, Fadrí, Nudibranqui vaqueta suïssa, Estrella vermella, Serrà, Donzella, Gorgònia blanca | Aigua a 13 graus i poca llum. |
| S38 | 0,00 kg | Mero, Congre, Sard, Esponja groga, Nudibranqui flabel·lina, Tord, Sípia, Corall vermell | Aigua a 14 graus i corrent fluix. |
| S39 | 4,44 kg | Cranc ermità, Posidònia | Un pneumàtic i trossos de corda. |
| S40 | 0,00 kg | Anèmona, Nudibranqui flabel·lina, Salpa, Eriçó negre, Sard, Nacra, Escórpora, Pop, Fadrí, Gorgònia blanca, Congre, Mero | Dos grups de tres bussejadors amb càmera. |
| S41 | 1,20 kg | Esponja groga, Eriçó negre, Congre, Morena, Sípia, Cranc ermità, Tord, Corall vermell, Donzella, Llagosta, Sard, Reig | Aigua a 14 graus i corrent fluix. |
| S42 | 0,60 kg | Posidònia, Esponja groga, Escórpora, Estrella vermella | Nova zona marcada amb boies petites. |
| S43 | 0,40 kg | Esponja groga, Escórpora, Salpa, Castanyola, Estrella vermella, Donzella, Gorgònia vermella, Anèmona, Gorgònia blanca, Congre, Corall vermell, Eriçó negre | Visibilitat justa, uns 6 m. |
| S44 | 1,20 kg | Salpa, Eriçó negre, Sípia, Serrà, Llagosta, Posidònia, Estrella vermella, Reig | Visibilitat justa, uns 6 m. |
| S45 | 1,20 kg | Gorgònia vermella, Corall vermell, Gorgònia blanca, Salpa, Donzella, Esponja groga, Eriçó negre, Castanyola, Tord, Serrà, Nudibranqui vaqueta suïssa | Aigua a 16 graus, bona visibilitat. |
| S46 | 4,21 kg | Cranc ermità, Variada | Un pneumàtic i trossos de corda. |
| S47 | 1,20 kg | Eriçó negre, Morena, Sípia, Estrella vermella, Donzella, Salpa, Llagosta, Serrà, Nudibranqui vaqueta suïssa | Termoclina a 18 m. |
| S48 | 0,25 kg | Medusa ou ferrat, Castanyola, Serrà, Escórpora, Esponja groga, Nudibranqui vaqueta suïssa, Llagosta, Morena, Gorgònia blanca | Dos grups de tres bussejadors amb càmera. |
| S49 | 7,47 kg | Eriçó negre, Variada | Molts filtres i gots de plàstic. |
| S50 | 0,00 kg | Sard, Morena, Eriçó negre, Anèmona, Posidònia, Estrella vermella, Castanyola, Llagosta | Mar plana i molta llum. |
| S51 | 0,00 kg | Anèmona, Nacra, Tord, Mero, Reig, Pop, Congre, Esponja groga, Medusa ou ferrat, Estrella vermella, Sard | Dos grups de tres bussejadors amb càmera. |
| S52 | 0,60 kg | Salpa, Estrella vermella, Tord, Fadrí, Pop, Nudibranqui flabel·lina, Anèmona, Sípia, Donzella | Mar plana i molta llum. |
| S53 | 0,90 kg | Donzella, Oblada, Sípia, Estrella vermella, Nudibranqui flabel·lina, Variada, Llagosta | Termoclina a 18 m: 24 graus a dalt i 16 a baix. |
| S54 | 0,40 kg | Fadrí, Mero, Salpa, Reig, Gorgònia blanca, Donzella, Esponja groga, Sípia, Pop, Congre, Corall vermell | Mar plana i molta llum. |
| S55 | 0,25 kg | Anèmona, Reig, Serrà, Nudibranqui vaqueta suïssa, Nudibranqui flabel·lina, Nacra, Tord, Llagosta, Gorgònia vermella, Variada, Salpa, Gorgònia blanca | Bona visibilitat, uns 15 m. |
| S02 | 1,20 kg | Mero, Medusa ou ferrat, Castanyola, Escórpora, Cranc ermità, Sípia, Gorgònia blanca, Nudibranqui vaqueta suïssa, Serrà, Morena, Salpa, Pop, Corall vermell, Nacra | Bona visibilitat, uns 12 m. Dos grups. |
| S04 | 46,50 kg | Sard, Cranc ermità | Sobretot plàstic, ampolles de vidre i xarxa vella. |
| S56 | 0,00 kg | Posidònia, Nudibranqui flabel·lina, Gorgònia blanca, Esponja groga | Algunes mates desplaçades pel temporal. |
| S05 | 0,00 kg | Eriçó negre, Serrà, Mero, Salpa, Anèmona, Llagosta, Gorgònia blanca, Congre, Fadrí, Tord, Pop, Sípia, Esponja groga, Oblada, Sard, Donzella, Gorgònia vermella, Nacra, Nudibranqui flabel·lina, Nudibranqui vaqueta suïssa | Aigua a 13 graus. Molts nudibranquis. |
| S57 | 2,06 kg | Cranc ermità, Sard | Un pneumàtic i trossos de corda. |
| S07 | 0,30 kg | Pop, Estrella vermella, Reig, Nudibranqui vaqueta suïssa, Sard, Escórpora, Castanyola, Serrà, Esponja groga, Donzella, Cranc ermità, Mero | Corrent moderat a la segona immersió. |
| S08 | 0,00 kg | Salpa, Estrella vermella, Tord, Sípia, Corall vermell, Serrà, Mero, Esponja groga, Pop, Nudibranqui flabel·lina, Oblada | Data nova de la sortida del 29 de març. |
| S09 | 0,80 kg | Anèmona, Donzella, Nudibranqui vaqueta suïssa, Gorgònia vermella, Salpa, Sard, Nudibranqui flabel·lina, Morena, Oblada, Estrella vermella, Cranc ermità, Escórpora, Tord | Vaixell i ampolla inclosos. Sortida plena. |
| S10 | 0,15 kg | Llagosta, Tord, Corall vermell, Congre, Nudibranqui vaqueta suïssa, Salpa, Donzella, Variada, Nudibranqui flabel·lina, Castanyola | Càmera deixada pel club a dues persones. |
| S13 | 2,10 kg | Reig, Fadrí, Anèmona, Eriçó negre, Posidònia, Mero, Sípia, Gorgònia blanca, Nudibranqui flabel·lina, Donzella, Congre, Pop | Zona de roca i posidònia. |
| S14 | 0,00 kg | Congre, Sípia, Variada, Cranc ermità, Gorgònia blanca, Nudibranqui vaqueta suïssa, Corall vermell, Esponja groga | Seguiment de gorgònies al derelicte. |
| S15 | 0,25 kg | Variada, Escórpora, Nudibranqui flabel·lina, Fadrí, Llagosta, Eriçó negre, Pop | Un peix lluna a prop de la superfície. |
| S17 | 0,60 kg | Eriçó negre, Anèmona, Llagosta, Estrella vermella, Variada, Reig, Esponja groga, Sard, Morena, Fadrí, Donzella, Corall vermell, Congre, Nacra | Amb la FECDAS. Aire i vaixell coberts. |
| S18 | 83,00 kg | Oblada, Cranc ermità | Neteja de sorra i de primera línia d'aigua, sense bussejar. |
| S19 | 0,40 kg | Mero, Anèmona, Castanyola, Sípia, Llagosta, Medusa ou ferrat, Oblada, Pop | Aigua a 24 graus, molt bona visibilitat. |
| S58 | 0,15 kg | Salpa, Mero, Reig, Anèmona, Esponja groga, Posidònia, Cranc ermità | Dos grups de tres bussejadors amb càmera. |
| S21 | 0,35 kg | Serrà, Corall vermell, Medusa ou ferrat, Esponja groga, Morena, Reig, Llagosta, Oblada | Dos grups, B1E i B2E. |
| S22 | 0,00 kg | Cranc ermità, Medusa ou ferrat, Sípia, Pop, Escórpora, Corall vermell, Gorgònia vermella, Llagosta, Salpa | Segona sortida del mateix dia. |
| S24 | 0,10 kg | Tord, Estrella vermella, Medusa ou ferrat, Anèmona, Cranc ermità, Sard, Reig, Gorgònia blanca, Nudibranqui flabel·lina, Castanyola, Variada | Fotografies pujades a MINKA. 7 places, plena. |
| S25 | 0,00 kg | Morena, Estrella vermella, Esponja groga, Reig, Corall vermell, Medusa ou ferrat, Eriçó negre, Congre, Oblada, Salpa, Posidònia, Fadrí, Anèmona | Transsecte de 50 m amb dues parelles. |
| S59 | 2,79 kg | Sard, Salpa | Molts filtres i gots de plàstic. |
| S26 | 0,00 kg | Anèmona, Cranc ermità, Donzella, Fadrí, Nudibranqui flabel·lina, Medusa ou ferrat, Castanyola, Pop, Serrà, Sípia, Posidònia | Revisió dels feixos marcats a la primavera. |
| S27 | 0,70 kg | Reig, Gorgònia vermella, Estrella vermella, Gorgònia blanca, Nacra, Morena, Llagosta, Escórpora, Eriçó negre, Serrà, Castanyola, Nudibranqui vaqueta suïssa | Amb la FECDAS i el centre de l'Escala. |
| S28 | 0,20 kg | Morena, Llagosta, Serrà, Escórpora, Congre, Esponja groga, Corall vermell, Variada, Nudibranqui vaqueta suïssa, Mero, Gorgònia vermella | Aigua a 17 graus, bona visibilitat. |
| S60 | 0,00 kg | Congre, Gorgònia blanca, Llagosta, Sard, Serrà, Nudibranqui flabel·lina, Pop | Aigua a 14 graus, poca llum. Encara falta passar llista. |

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

### 10.6 Mesures de cada activitat de medi ambient
Dades pròpies de cada activitat de medi ambient. La suma dels cinc residus és la de la taula 10.3.

| Codi | Zona | Fondària mitjana (m) | Fondària màxima (m) | Exemplars comptats | Exemplars per espècie | Plàstic (kg) | Metall (kg) | Vidre (kg) | Xarxes i cordes (kg) | Altres residus (kg) | Hores de voluntariat |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S30 | Centre | 21 | 28 | 130 | Escórpora 2, Serrà 10, Tord 11, Esponja groga 21, Mero 3, Oblada 30, Morena 2, Donzella 17, Salpa 32, Nudibranqui vaqueta suïssa 2 | 0,11 | 0,00 | 0,01 | 0,03 | 0,00 | 16 |
| S31 | Est | 0 | 1 | 84 | Eriçó negre 18, Oblada 66 | 3,33 | 1,02 | 0,89 | 0,76 | 0,38 | 39 |
| S34 | Nord | 18 | 25 | 89 | Sípia 3, Castanyola 56, Fadrí 8, Estrella vermella 9, Eriçó negre 11, Congre 1, Reig 1 | 0,18 | 0,00 | 0,02 | 0,05 | 0,00 | 14 |
| S32 | Sud | 10 | 22 | 156 | Gorgònia vermella 4, Variada 11, Donzella 1, Pop 2, Corall vermell 14, Castanyola 63, Gorgònia blanca 12, Oblada 21, Serrà 7, Sard 21 | 0,28 | 0,00 | 0,04 | 0,08 | 0,00 | 14 |
| S33 | Centre | 8 | 12 | 45 | Posidònia 40, Nudibranqui vaqueta suïssa 1, Mero 3, Sard 1 | 0,63 | 0,00 | 0,09 | 0,18 | 0,00 | 12 |
| S35 | Nord | 3 | 8 | 19 | Sard 1, Eriçó negre 18 | 2,02 | 0,61 | 0,53 | 0,45 | 0,22 | 27 |
| S36 | Est | 12 | 18 | 174 | Fadrí 8, Sípia 3, Serrà 9, Posidònia 16, Donzella 20, Mero 2, Reig 4, Nudibranqui vaqueta suïssa 1, Salpa 26, Castanyola 77, Congre 2, Estrella vermella 6 | 0,84 | 0,00 | 0,12 | 0,24 | 0,00 | 12 |
| S37 | Oest | 14 | 22 | 94 | Variada 21, Posidònia 12, Fadrí 8, Nudibranqui vaqueta suïssa 3, Estrella vermella 3, Serrà 2, Donzella 24, Gorgònia blanca 21 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 10 |
| S38 | Sud | 23 | 32 | 53 | Mero 3, Congre 2, Sard 3, Esponja groga 22, Nudibranqui flabel·lina 1, Tord 2, Sípia 3, Corall vermell 17 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 12 |
| S39 | Nord | 0 | 1 | 20 | Cranc ermità 5, Posidònia 15 | 2,32 | 0,71 | 0,62 | 0,53 | 0,26 | 36 |
| S40 | Nord | 5 | 16 | 85 | Anèmona 1, Nudibranqui flabel·lina 5, Salpa 20, Eriçó negre 20, Sard 11, Nacra 2, Escórpora 4, Pop 3, Fadrí 11, Gorgònia blanca 4, Congre 2, Mero 2 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 16 |
| S41 | Oest | 22 | 28 | 56 | Esponja groga 15, Eriçó negre 11, Congre 2, Morena 1, Sípia 3, Cranc ermità 1, Tord 1, Corall vermell 1, Donzella 3, Llagosta 4, Sard 11, Reig 3 | 0,84 | 0,00 | 0,12 | 0,24 | 0,00 | 20 |
| S42 | Nord | 8 | 12 | 70 | Posidònia 38, Esponja groga 20, Escórpora 4, Estrella vermella 8 | 0,42 | 0,00 | 0,06 | 0,12 | 0,00 | 12 |
| S43 | Oest | 14 | 22 | 139 | Esponja groga 8, Escórpora 4, Salpa 4, Castanyola 56, Estrella vermella 2, Donzella 5, Gorgònia vermella 17, Anèmona 6, Gorgònia blanca 13, Congre 1, Corall vermell 3, Eriçó negre 20 | 0,28 | 0,00 | 0,04 | 0,08 | 0,00 | 16 |
| S44 | Oest | 10 | 18 | 108 | Salpa 42, Eriçó negre 14, Sípia 3, Serrà 19, Llagosta 3, Posidònia 23, Estrella vermella 2, Reig 2 | 0,84 | 0,00 | 0,12 | 0,24 | 0,00 | 14 |
| S45 | Est | 13 | 21 | 134 | Gorgònia vermella 6, Corall vermell 14, Gorgònia blanca 5, Salpa 16, Donzella 5, Esponja groga 17, Eriçó negre 14, Castanyola 35, Tord 2, Serrà 17, Nudibranqui vaqueta suïssa 3 | 0,84 | 0,00 | 0,12 | 0,24 | 0,00 | 18 |
| S46 | Oest | 3 | 8 | 6 | Cranc ermità 2, Variada 4 | 2,21 | 0,67 | 0,58 | 0,50 | 0,25 | 33 |
| S47 | Sud | 25 | 32 | 50 | Eriçó negre 9, Morena 1, Sípia 2, Estrella vermella 6, Donzella 16, Salpa 2, Llagosta 3, Serrà 10, Nudibranqui vaqueta suïssa 1 | 0,84 | 0,00 | 0,12 | 0,24 | 0,00 | 16 |
| S48 | Nord | 17 | 28 | 156 | Medusa ou ferrat 1, Castanyola 98, Serrà 11, Escórpora 1, Esponja groga 18, Nudibranqui vaqueta suïssa 1, Llagosta 4, Morena 1, Gorgònia blanca 21 | 0,18 | 0,00 | 0,02 | 0,05 | 0,00 | 16 |
| S49 | Est | 0 | 1 | 11 | Eriçó negre 1, Variada 10 | 3,91 | 1,19 | 1,04 | 0,89 | 0,44 | 45 |
| S50 | Est | 13 | 25 | 131 | Sard 4, Morena 3, Eriçó negre 17, Anèmona 1, Posidònia 12, Estrella vermella 9, Castanyola 84, Llagosta 1 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 14 |
| S51 | Oest | 10 | 16 | 67 | Anèmona 1, Nacra 1, Tord 8, Mero 3, Reig 2, Pop 2, Congre 2, Esponja groga 23, Medusa ou ferrat 6, Estrella vermella 7, Sard 12 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 14 |
| S52 | Nord | 15 | 22 | 70 | Salpa 36, Estrella vermella 7, Tord 2, Fadrí 11, Pop 1, Nudibranqui flabel·lina 5, Anèmona 1, Sípia 2, Donzella 5 | 0,42 | 0,00 | 0,06 | 0,12 | 0,00 | 12 |
| S53 | Oest | 15 | 28 | 83 | Donzella 1, Oblada 60, Sípia 1, Estrella vermella 6, Nudibranqui flabel·lina 7, Variada 6, Llagosta 2 | 0,63 | 0,00 | 0,09 | 0,18 | 0,00 | 14 |
| S54 | Nord | 14 | 28 | 124 | Fadrí 6, Mero 3, Salpa 36, Reig 3, Gorgònia blanca 13, Donzella 18, Esponja groga 21, Sípia 2, Pop 1, Congre 1, Corall vermell 20 | 0,28 | 0,00 | 0,04 | 0,08 | 0,00 | 14 |
| S55 | Oest | 9 | 25 | 137 | Anèmona 7, Reig 4, Serrà 23, Nudibranqui vaqueta suïssa 5, Nudibranqui flabel·lina 5, Nacra 1, Tord 10, Llagosta 4, Gorgònia vermella 11, Variada 12, Salpa 48, Gorgònia blanca 7 | 0,18 | 0,00 | 0,02 | 0,05 | 0,00 | 12 |
| S02 | Centre | 24 | 28 | 211 | Mero 2, Medusa ou ferrat 7, Castanyola 140, Escórpora 4, Cranc ermità 7, Sípia 2, Gorgònia blanca 11, Nudibranqui vaqueta suïssa 7, Serrà 11, Morena 1, Salpa 8, Pop 2, Corall vermell 8, Nacra 1 | 0,84 | 0,00 | 0,12 | 0,24 | 0,00 | 16 |
| S04 | Centre | 4 | 8 | 14 | Sard 9, Cranc ermità 5 | 24,18 | 7,44 | 6,51 | 5,58 | 2,79 | 18 |
| S56 | Est | 5 | 12 | 58 | Posidònia 34, Nudibranqui flabel·lina 7, Gorgònia blanca 12, Esponja groga 5 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 12 |
| S05 | Est | 12 | 22 | 276 | Eriçó negre 8, Serrà 4, Mero 3, Salpa 42, Anèmona 12, Llagosta 3, Gorgònia blanca 5, Congre 1, Fadrí 8, Tord 2, Pop 1, Sípia 2, Esponja groga 20, Oblada 69, Sard 23, Donzella 14, Gorgònia vermella 41, Nacra 1, Nudibranqui flabel·lina 9, Nudibranqui vaqueta suïssa 8 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 10 |
| S57 | Est | 4 | 8 | 25 | Cranc ermità 12, Sard 13 | 1,10 | 0,32 | 0,28 | 0,24 | 0,12 | 27 |
| S07 | Est | 12 | 22 | 104 | Pop 3, Estrella vermella 4, Reig 4, Nudibranqui vaqueta suïssa 6, Sard 13, Escórpora 3, Castanyola 28, Serrà 1, Esponja groga 23, Donzella 10, Cranc ermità 7, Mero 2 | 0,21 | 0,00 | 0,03 | 0,06 | 0,00 | 12 |
| S08 | Nord | 27 | 32 | 104 | Salpa 34, Estrella vermella 6, Tord 2, Sípia 2, Corall vermell 14, Serrà 15, Mero 2, Esponja groga 9, Pop 2, Nudibranqui flabel·lina 9, Oblada 9 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 14 |
| S09 | Sud | 11 | 16 | 182 | Anèmona 1, Donzella 24, Nudibranqui vaqueta suïssa 8, Gorgònia vermella 14, Salpa 26, Sard 5, Nudibranqui flabel·lina 4, Morena 2, Oblada 72, Estrella vermella 6, Cranc ermità 7, Escórpora 2, Tord 11 | 0,56 | 0,00 | 0,08 | 0,16 | 0,00 | 12 |
| S10 | Oest | 14 | 22 | 184 | Llagosta 1, Tord 10, Corall vermell 4, Congre 1, Nudibranqui vaqueta suïssa 7, Salpa 24, Donzella 7, Variada 6, Nudibranqui flabel·lina 4, Castanyola 120 | 0,11 | 0,00 | 0,01 | 0,03 | 0,00 | 14 |
| S13 | Est | 6 | 18 | 82 | Reig 4, Fadrí 8, Anèmona 8, Eriçó negre 8, Posidònia 17, Mero 2, Sípia 3, Gorgònia blanca 3, Nudibranqui flabel·lina 8, Donzella 18, Congre 1, Pop 2 | 1,47 | 0,00 | 0,21 | 0,42 | 0,00 | 12 |
| S14 | Centre | 26 | 32 | 69 | Congre 2, Sípia 1, Variada 22, Cranc ermità 10, Gorgònia blanca 19, Nudibranqui vaqueta suïssa 8, Corall vermell 6, Esponja groga 1 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 12 |
| S15 | Oest | 18 | 22 | 39 | Variada 12, Escórpora 4, Nudibranqui flabel·lina 6, Fadrí 1, Llagosta 3, Eriçó negre 12, Pop 1 | 0,18 | 0,00 | 0,02 | 0,05 | 0,00 | 14 |
| S17 | Nord | 13 | 21 | 95 | Eriçó negre 19, Anèmona 5, Llagosta 1, Estrella vermella 3, Variada 12, Reig 2, Esponja groga 22, Sard 6, Morena 1, Fadrí 8, Donzella 11, Corall vermell 1, Congre 1, Nacra 3 | 0,42 | 0,00 | 0,06 | 0,12 | 0,00 | 15 |
| S18 | Nord | 0 | 1 | 48 | Oblada 42, Cranc ermità 6 | 43,16 | 13,28 | 11,62 | 9,96 | 4,98 | 28 |
| S19 | Est | 7 | 16 | 258 | Mero 1, Anèmona 12, Castanyola 161, Sípia 3, Llagosta 2, Medusa ou ferrat 9, Oblada 69, Pop 1 | 0,28 | 0,00 | 0,04 | 0,08 | 0,00 | 16 |
| S58 | Nord | 15 | 25 | 51 | Salpa 6, Mero 1, Reig 2, Anèmona 8, Esponja groga 4, Posidònia 24, Cranc ermità 6 | 0,11 | 0,00 | 0,01 | 0,03 | 0,00 | 16 |
| S21 | Nord | 15 | 28 | 108 | Serrà 16, Corall vermell 24, Medusa ou ferrat 4, Esponja groga 24, Morena 3, Reig 3, Llagosta 1, Oblada 33 | 0,25 | 0,00 | 0,03 | 0,07 | 0,00 | 18 |
| S22 | Nord | 25 | 32 | 60 | Cranc ermità 10, Medusa ou ferrat 6, Sípia 2, Pop 2, Escórpora 1, Corall vermell 6, Gorgònia vermella 20, Llagosta 3, Salpa 10 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 10 |
| S24 | Centre | 20 | 28 | 184 | Tord 11, Estrella vermella 8, Medusa ou ferrat 6, Anèmona 1, Cranc ermità 3, Sard 10, Reig 4, Gorgònia blanca 15, Nudibranqui flabel·lina 6, Castanyola 105, Variada 15 | 0,07 | 0,00 | 0,01 | 0,02 | 0,00 | 14 |
| S25 | Centre | 14 | 25 | 181 | Morena 1, Estrella vermella 4, Esponja groga 18, Reig 1, Corall vermell 13, Medusa ou ferrat 2, Eriçó negre 24, Congre 2, Oblada 72, Salpa 30, Posidònia 5, Fadrí 8, Anèmona 1 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 12 |
| S59 | Centre | 4 | 8 | 43 | Sard 7, Salpa 36 | 1,47 | 0,44 | 0,39 | 0,33 | 0,16 | 30 |
| S26 | Sud | 7 | 12 | 199 | Anèmona 1, Cranc ermità 4, Donzella 11, Fadrí 1, Nudibranqui flabel·lina 2, Medusa ou ferrat 4, Castanyola 140, Pop 1, Serrà 1, Sípia 3, Posidònia 31 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 9 |
| S27 | Est | 7 | 18 | 83 | Reig 4, Gorgònia vermella 5, Estrella vermella 9, Gorgònia blanca 13, Nacra 1, Morena 1, Llagosta 1, Escórpora 2, Eriçó negre 2, Serrà 12, Castanyola 28, Nudibranqui vaqueta suïssa 5 | 0,49 | 0,00 | 0,07 | 0,14 | 0,00 | 18 |
| S28 | Nord | 17 | 28 | 78 | Morena 3, Llagosta 4, Serrà 11, Escórpora 4, Congre 1, Esponja groga 14, Corall vermell 3, Variada 12, Nudibranqui vaqueta suïssa 6, Mero 2, Gorgònia vermella 18 | 0,14 | 0,00 | 0,02 | 0,04 | 0,00 | 14 |
| S60 | Centre | 13 | 22 | 40 | Congre 2, Gorgònia blanca 9, Llagosta 2, Sard 11, Serrà 8, Nudibranqui flabel·lina 5, Pop 3 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 14 |

Altres dades pròpies, només d'unes quantes activitats.

| Codi | Camp | Valor |
|---|---|---|
| S05 | Codi de la campanya | MINKA-2026-02 |
| S05 | Com s'ha comptat | Transsecte; Fotografia |
| S05 | Pujat al portal | Sí |
| S05 | Dia que s'ha pujat | 10/02/2026 |
| S07 | Codi de la campanya | MINKA-2026-03 |
| S07 | Com s'ha comptat | Transsecte; Fotografia |
| S07 | Pujat al portal | Sí |
| S07 | Dia que s'ha pujat | 02/04/2026 |
| S10 | Codi de la campanya | MINKA-2026-04 |
| S10 | Com s'ha comptat | Fotografia; Cens lliure |
| S10 | Pujat al portal | Sí |
| S10 | Dia que s'ha pujat | 22/04/2026 |
| S18 | Cost del material gastat | 24,60 € |
| S57 | Cost del material gastat | 18,90 € |
| S59 | Cost del material gastat | 31,25 € |
| S31 | Cost del material gastat | 15,00 € |
| S25 | Com s'ha comptat | Quadrat; Fotografia |
| S25 | Codi de la campanya | SEBIOSUB-F2 |
| S24 | Com s'ha comptat | Quadrat; Fotografia |
| S24 | Codi de la campanya | SEBIOSUB-F1 |
| S28 | Pujat al portal | No |
| S28 | Com s'ha comptat | Fotografia |
| X02 | Idioma | Castellà |
| X02 | S'hi arriba sense escales | Sí |
| X13 | Idioma | Català |
| X13 | S'hi arriba sense escales | Sí |
| X05 | Idioma | Castellà |
| F04 | Idioma | Català |
| F04 | S'hi arriba sense escales | Sí |
| F18 | Idioma | Català |
| T02 | S'hi arriba sense escales | Sí |
| T02 | Dia límit per avisar el restaurant | 09/12/2026 |
| J03 | S'hi arriba sense escales | No |
| S11 | On s'aparca | Al port, zona blava; el cap de setmana és gratuït |
| S12 | On s'aparca | Al port, zona blava; el cap de setmana és gratuït |
| F02 | On s'aparca | Al port, zona blava; el cap de setmana és gratuït |
| S16 | On s'aparca | Al passeig, davant del centre de busseig |

### 10.7 Activitats fetes a mitges
Estan «Fetes» i encara no tancades. A cada una li falta una cosa diferent, perquè hi hagi feina.

| Codi | Què hi falta | Qui ho fa |
|---|---|---|
| S29 | Els resultats ambientals, i dues peces de material sense tornar | cursos-demo i material-demo |
| S60 | Passar llista: 103, 70 i 158 són sense marcar | cursos-demo |
| X13 | El resum, les fotos i les hores de voluntariat | cursos-demo |
| C09 | Programar el reforç de la 142 i posar-li l'avaluació del 14/11, enviar a la federació la titulació del 141 i acabar la tramitació de les altres | cursos-demo, instructor3-demo i secretaria-demo |
| T02 | La factura del restaurant | tresorer-demo |

### 10.8 Dades pròpies
Camps que el club s'ha creat des de l'app. Els valors són a la taula 10.6, amb el mateix nom de columna.

| Camp | Tipus de dada | Unitat | Opcions | On surt | Tipus d'activitat | Obligatori | Ajuda |
|---|---|---|---|---|---|---|---|
| Zona | Una opció | — | Nord; Sud; Est; Oest; Centre | Resultats | Medi ambient | No | La part del lloc on s'ha treballat |
| Fondària mitjana | Nombre | m | — | Resultats | Medi ambient | No | — |
| Fondària màxima | Nombre | m | — | Resultats | Medi ambient | No | — |
| Exemplars comptats | Nombre | — | — | Resultats | Medi ambient | No | La suma de totes les espècies |
| Exemplars per espècie | Text llarg | — | — | Resultats | Medi ambient | No | Espècie i nombre, separats per comes |
| Plàstic | Nombre | kg | — | Resultats | Medi ambient | No | — |
| Metall | Nombre | kg | — | Resultats | Medi ambient | No | — |
| Vidre | Nombre | kg | — | Resultats | Medi ambient | No | — |
| Xarxes i cordes | Nombre | kg | — | Resultats | Medi ambient | No | — |
| Altres residus | Nombre | kg | — | Resultats | Medi ambient | No | — |
| Hores de voluntariat | Nombre | h | — | Resultats | Medi ambient | Sí | De totes les persones, sense noms |
| Codi de la campanya | Text curt | — | — | Resultats | Medi ambient | No | El que fa servir el projecte |
| Com s'ha comptat | Diverses opcions | — | Transsecte; Quadrat; Fotografia; Cens lliure | Resultats | Medi ambient | No | — |
| Pujat al portal | Sí o no | — | — | Resultats | Medi ambient | No | Si les observacions ja són al portal de ciència ciutadana |
| Dia que s'ha pujat | Data | — | — | Resultats | Medi ambient | No | — |
| Cost del material gastat | Import | — | — | Resultats | Medi ambient | No | Bosses, guants i etiquetes |
| Idioma | Una opció | — | Català; Castellà; Anglès | Fitxa | Xerrada | No | — |
| S'hi arriba sense escales | Sí o no | — | — | Fitxa | Xerrada; Trobada; Jornada oberta | No | — |
| On s'aparca | Text curt | — | — | Fitxa | Immersió; Sèniors | No | — |
| Dia límit per avisar el restaurant | Data | — | — | Fitxa | Trobada | No | — |

### 10.9 Programa del dia sencer
La resta d'activitats només en tenen l'hora de trobada.

| Codi | De | A | Què | Qui |
|---|---|---|---|---|
| J03 | 10:30 | 11:00 | Benvinguda i repartiment de material | Recepció |
| J03 | 11:00 | 12:30 | Primer tast a la piscina | Instructors del club |
| J03 | 12:30 | 13:00 | Preguntes i com fer-se soci | Secretaria |
| J01 | 10:00 | 14:00 | Atenció a l'estand, torn del matí | Junta |
| J01 | 16:00 | 20:00 | Atenció a l'estand, torn de la tarda | Voluntaris |
| S17 | 09:30 | 10:15 | Trobada, permisos i repartiment de zones | Medi ambient |
| S17 | 10:15 | 12:30 | Primera immersió i cens | Caps de grup |
| S17 | 12:30 | 14:00 | Dinar i còpia de les fotografies | — |
| S17 | 14:30 | 16:30 | Segona immersió | Caps de grup |
| S17 | 16:30 | 17:30 | Identificació d'espècies | Medi ambient |
| F12 | 09:00 | 09:30 | Benvinguda a la seu | Recepció |
| F12 | 09:30 | 11:00 | Com funciona el club: cursos, sortides i material | Junta |
| F12 | 11:00 | 11:30 | Esmorzar | — |
| F12 | 11:30 | 13:00 | Taller d'identificació d'espècies | Medi ambient |
| F25 | 21:00 | 23:30 | Sopar | — |
| F25 | 23:30 | — | Sorteig de l'any | Junta |

### 10.10 Casos de les inscripcions
A més dels inscrits de les taules 10.2 i 11: el que els passa després. «T» i «M», el mètode de pagament; sense mètode, queda per pagar.

| Codi | Qui | Dia | Hora | Què passa | Detall |
|---|---|---|---|---|---|
| S37 | 120 | 10/01/2025 | 19:00 | S'accepta el que li falta | Ens ha ensenyat el comprovant de la llicència d'enguany |
| S37 | 91 | 10/01/2025 | 19:05 | S'accepta el que li falta | Renova amb un altre club i ja l'ha pagada |
| S59 | 165 | 16/10/2026 | 19:00 | S'accepta el que li falta | La llicència és a la federació: ens ha ensenyat el número provisional |
| F01 | 115 | D−1 | 19:30 | S'accepta el que li falta | Ja ha pagat la llicència nova: la tindrà abans de sortir |
| S58 | 110 | 28/06/2026 | 10:00 | S'inscriu | — |
| S58 | — | 10/07/2026 | 09:00 | Passen els terminis | La del 110 caduca sense pagar |
| S28 | 130 | 27/10/2026 | 10:00 | S'inscriu | T |
| S28 | 130 | 06/11/2026 | 10:00 | El club l'esborra | Ha trucat a secretaria: aquell cap de setmana treballa |
| S28 | 130 | 09/11/2026 | 10:00 | Devolució feta | Ha avisat amb més d'una setmana |
| X13 | 130 | 08/11/2026 | 21:00 | Guarda l'activitat | — |
| S43 | 120 | 20/03/2025 | 21:00 | S'inscriu | T |
| S43 | 120 | 24/03/2025 | 21:00 | Demana la baixa | Aquell diumenge tinc un casament |
| S43 | 120 | 25/03/2025 | 11:00 | Se li accepta la baixa | Cap problema, encara hi som molt a temps |
| S43 | 120 | 26/03/2025 | 10:00 | Devolució feta | Ha avisat amb temps i la plaça no s'ha hagut de pagar |
| S44 | 132 | 03/04/2025 | 21:00 | S'inscriu | T |
| S44 | 132 | 07/04/2025 | 21:00 | Demana la baixa | Aquell cap de setmana tinc una trobada familiar |
| S44 | 132 | 10/04/2025 | 11:00 | Se li accepta la baixa | D'acord, et traiem de la llista |
| S44 | 132 | 11/04/2025 | 10:00 | Devolució feta | Ha avisat amb temps i la plaça no s'ha hagut de pagar |
| S48 | 132 | 08/05/2025 | 21:00 | S'inscriu | T |
| S48 | 132 | 12/05/2025 | 21:00 | Demana la baixa | Aquell diumenge seré fora |
| S48 | 132 | 17/05/2025 | 11:00 | Se li accepta la baixa | El centre encara no ha tancat la llista |
| S48 | 132 | 19/05/2025 | 10:00 | Devolució feta | Ha avisat amb temps i la plaça no s'ha hagut de pagar |
| S50 | 83 | 04/06/2025 | 21:00 | S'inscriu | T |
| S50 | 83 | 06/06/2025 | 21:00 | Demana la baixa | No he trobat ningú amb qui compartir cotxe |
| S50 | 83 | 14/06/2025 | 11:00 | Se li accepta la baixa | D'acord: el centre ens ha confirmat que no ens cobra la plaça |
| S50 | 83 | 16/06/2025 | 10:00 | Devolució feta | Ha avisat amb temps i la plaça no s'ha hagut de pagar |
| S52 | 68 | 02/07/2025 | 21:00 | S'inscriu | T |
| S52 | 68 | 04/07/2025 | 21:00 | Demana la baixa | He avançat les vacances i no hi seré |
| S52 | 68 | 16/07/2025 | 11:00 | Se li accepta la baixa | D'acord. Perdona la tardança: esperàvem la resposta del centre |
| S52 | 68 | 17/07/2025 | 10:00 | Devolució feta | Ha avisat amb temps i la plaça no s'ha hagut de pagar |
| S10 | 132 | 26/03/2026 | 21:00 | S'inscriu | T |
| S10 | 132 | 31/03/2026 | 21:00 | Demana la baixa | Aquell diumenge treballo |
| S10 | 132 | 07/04/2026 | 11:00 | Se li accepta la baixa | D'acord, encara hi som a temps |
| S10 | 132 | 08/04/2026 | 10:00 | Devolució feta | Ha avisat amb temps i la plaça no s'ha hagut de pagar |
| F15 | 129 | D−9 | 18:00 | S'inscriu | T |
| F15 | 134 | D−4 | 20:00 | S'inscriu | — |
| F15 | 117 | D−4 | 20:10 | S'inscriu | — |
| F15 | 129 | D−3 | 20:00 | Demana la baixa | Em canvien el torn de la feina i no hi podré anar |
| F15 | 129 | D−3 | 20:30 | Se li accepta la baixa | D'acord: hi ha gent esperant i encara hi som a temps |
| F15 | 134 | D−3 | 21:00 | No vol la plaça | — |
| F15 | 129 | D−2 | 10:00 | Devolució feta | La plaça l'ha agafat algú de la llista d'espera |
| F15 | — | D−1 | 21:30 | Passen els terminis | El 117 no ha contestat en 48 hores |
| F15 | 150 | D−1 | 22:00 | Accepta la plaça | T |
| F02 | 152 | D−1 | 10:00 | Puja a la llista | 2: Comparteix cotxe amb dues persones que ja hi van |
| F02 | 120 | D−1 | 12:00 | Demana la baixa | Aquell diumenge és l'aniversari de la meva filla |
| F02 | 120 | D−1 | 12:30 | Se li accepta la baixa | Cap problema: passem la plaça al primer de la llista |
| F01 | 127 | D−8 | 20:00 | S'inscriu | T |
| F01 | 127 | D−3 | 09:00 | Demana la baixa | Me'n vaig fora aquell cap de setmana |
| F01 | 127 | D−3 | 12:00 | Se li accepta la baixa | D'acord, et traiem de la llista |
| F01 | 127 | D−2 | 10:00 | Devolució no feta | El centre ja ha cobrat la plaça del vaixell i no s'ha pogut omplir |
| F03 | 108 | D−8 | 20:00 | S'inscriu | T |
| F03 | 108 | D−1 | 20:00 | El club l'esborra | Ha trucat a secretaria: aquell dissabte treballa |
| F03 | 119 | D−2 | 20:00 | Demana la baixa | M'ha sortit un altre pla |
| F03 | 119 | D−1 | 13:00 | No se li accepta la baixa | El centre ja té la llista tancada. Si trobes qui hi vagi en lloc teu, ho canviem |
| C12 | 125 | D−1 | 20:30 | Demana la baixa | Ara treballo els divendres i no podré fer les sessions de mar |
| F21 | 151 | D−6 | 19:30 | S'inscriu | — |
| F21 | 151 | D−5 | 09:30 | S'esborra | Ja el faré a la tardor |
| F11 | 153 | D−9 | 20:00 | S'inscriu | — |
| F11 | 156 | D−9 | 20:10 | S'inscriu | — |
| F11 | 153 | D−1 | 20:00 | El club l'esborra | No ha pagat abans de tancar les inscripcions |
| F11 | 156 | D−1 | 20:05 | El club l'esborra | No ha pagat abans de tancar les inscripcions |
| F12 | 160 | D−7 | 18:00 | S'inscriu sense autorització | — |
| F12 | 163 | D−6 | 18:00 | S'inscriu sense autorització | — |
| F12 | 163 | D−4 | 18:00 | Arriba l'autorització | — |
| F12 | 164 | D−6 | 18:10 | S'inscriu sense autorització | — |
| F12 | 164 | D−4 | 18:10 | Arriba l'autorització | — |
| F12 | 164 | D−3 | 18:00 | Es desfà l'autorització | El pare ha avisat que aquell dia no l'hi podran portar; potser hi va amb l'avi |
| F26 | — | D−12 | 10:30 | Els requisits bloquegen | — |
| F20 | 124 | D−8 | 21:00 | Guarda l'activitat | — |
| F16 | 130 | D−7 | 21:00 | Guarda l'activitat | — |
| F25 | 130 | D−7 | 21:02 | Guarda l'activitat | — |
| F08 | 130 | D−7 | 21:04 | Guarda l'activitat | — |
| F05 | 116 | D−5 | 22:00 | Guarda l'activitat | — |

### 10.11 No socis que s'inscriuen al taulell
Persones noves, sense fitxa ni compte: al web cal tenir-ne. Els menors de 14 anys, amb les dades del representant. Telèfon `+34 600 000 3xx`; correu `nom.cognom@example.org`.

| Codi | Nom i cognoms | Naixement | Telèfon | Dia | Paga | Representant |
|---|---|---|---|---|---|---|
| F04 | Cesc Borrell Nadal | 07/03/1971 | 301 | D−6 | — | — |
| F13 | Lia Torrents Bosc | 19/10/1996 | 302 | D−5 | — | — |
| F06 | Judith Amat Roure | 25/01/1990 | 303 | D−2 | — | — |
| F06 | Bruna Ferrer Amat | 14/05/2015 | — | D−4 | M | Judith Amat Roure, 303 |
| F12 | Èric Solé Puig | 02/09/2014 | — | D−3 | — | Marta Puig Sanz, 304 |

### 10.12 Missatges als inscrits
| Codi | Dia | Hora | Assumpte | Text |
|---|---|---|---|---|
| S17 | 10/06/2026 | 18:00 | Dissabte, a les 9.30 al port de Cadaqués | Porteu esmorzar i dinar. El cotxe es deixa a l'aparcament de l'entrada del poble: des d'allà són deu minuts a peu. |
| S28 | 13/11/2026 | 18:00 | Canvi d'hora del vaixell | Sortim a les 8.15 i no a les 8.00. El punt de trobada és el mateix. |
| T02 | 11/12/2026 | 12:00 | Últims detalls del dinar | Si hi ha res que no mengeu, digueu-nos-ho avui. |
| F13 | D−1 | 18:00 | Què cal portar a la neteja | Guants, aigua i calçat tancat. Les bosses i les pinces, les posa el club. |

### 10.13 Comentaris d'«Impacte ambiental»
| Codi | Dia | Hora | Qui | Comentari | Fitxers | Retirat |
|---|---|---|---|---|---|---|
| S05 | 08/02/2026 | 21:00 | cursos-demo | Ja tinc les fotos de tothom. Demà començo a identificar-les. | full-recompte-especies | — |
| S05 | 09/02/2026 | 19:20 | admin-demo | Hi ha dues fotos repetides de la gorgònia del segon grup: compta-la un sol cop. | — | — |
| S05 | 10/02/2026 | 20:10 | cursos-demo | Fet. Tot pujat a MINKA. | — | — |
| S10 | 20/04/2026 | 19:00 | cursos-demo | Comparat amb el febrer, hem vist més castanyoles i menys eriçons. Ho tornem a mirar al maig. | castanyola | — |
| S15 | 25/05/2026 | 19:00 | cursos-demo | Quarta vegada a la Llosa aquest any: ja podem començar la comparació de la temporada. | — | — |
| S18 | 27/06/2026 | 20:30 | cursos-demo | L'Ajuntament ha recollit les bosses a les 13.00. El pes és el de la seva bàscula. | residus-sacs-platja | — |
| S18 | 28/06/2026 | 10:00 | cursos-demo | Falta sumar-hi les burilles. | — | 28/06/2026: Ja hi eren sumades |
| S26 | 26/10/2026 | 18:00 | cursos-demo | De les 40 mates plantades al 2024, en queden 31 de vives. Cal tornar-hi a la primavera. | palamos-plantada-posidonia; informe-posidonia | — |
| S28 | 16/11/2026 | 19:00 | cursos-demo | Falta pujar les fotos del segon grup al portal. | — | — |
| S28 | 18/11/2026 | 20:00 | admin-demo | Les tinc jo, les passo aquest cap de setmana. | — | — |

### 10.14 Documents de recerca i adjunts
Fitxers de la taula 18. Sense activitat, són del departament; amb activitat, són adjunts d'abans d'aquella sortida.

| Document | Títol | Projecte | Activitat | Dia | Retirat |
|---|---|---|---|---|---|
| protocol-mostreig | Protocol de mostreig en transsecte | — | — | 12/09/2024 | — |
| protocol-neteja | Protocol d'una neteja de fons | Litoral net | — | 20/09/2024 | — |
| informe-cens-ullastres | Informe del cens als Ullastres, tardor de 2025 | MINKA | — | 03/11/2025 | — |
| informe-posidonia | Seguiment de la posidònia plantada | Acció Posidònia | — | 15/12/2025 | — |
| informe-gorgonies-boreas | Seguiment de les gorgònies del Boreas | MINKA | — | 02/06/2026 | — |
| informe-sebiosub | Resum de camp SEBIOSUB, Illes Formigues | SEBIOSUB | — | 20/10/2026 | — |
| informe-cens-ullastres | Informe del cens del 19 d'octubre | — | S02 | 27/10/2025 | — |
| protocol-neteja | Com ens repartim les zones | — | S18 | 20/06/2026 | — |
| informe-cens-ullastres | Informe del cens del 15 de novembre | — | S28 | 17/11/2026 | 18/11/2026: És l'informe de l'any passat |

### 10.15 Fotos de les sortides de medi ambient
Imatges de la taula 17, amb el seu peu. «Web» diu si es pot publicar.

| Codi | Imatge | Autor | Hi surt gent | Web | Retirada |
|---|---|---|---|---|---|
| S31 | residus-pneumatic | 108 | No | Sí | — |
| S34 | formigues-canal | 73 | No | Sí | — |
| S33 | palamos-plantada-posidonia | 101 | No | Sí | — |
| S36 | blanes-posidonia | 109 | No | Sí | — |
| S37 | llosa-palamos-replans | 109 | No | Sí | — |
| S38 | boreas-proa | 73 | No | Sí | — |
| S02 | ullastres-cim | 115 | No | Sí | — |
| S05 | llosa-palamos-vida | 109 | No | Sí | — |
| S05 | gorgonia-vermella | 115 | No | Sí | — |
| S07 | mero | 111 | No | Sí | — |
| S08 | boreas-pont | 108 | No | Sí | — |
| S09 | platja-aro-transsecte | 109 | Amb consentiment | Sí | — |
| S10 | castanyola | 129 | No | Sí | — |
| S13 | blanes-pop | 115 | No | Sí | — |
| S14 | boreas-interior | 111 | Sense consentiment | No | — |
| S15 | llosa-palamos-peix-lluna | 138 | No | Sí | — |
| S17 | cadaques-nacres | 108 | No | Sí | — |
| S18 | sant-adria-platja | 109 | No | Sí | — |
| S18 | residus-ampolles | 109 | No | Sí | — |
| S19 | platja-aro-roques | 111 | No | No | — |
| S21 | ullastres-paret-gorgonies | 115 | No | Sí | — |
| S25 | formigues-dues-aigues | 138 | No | Sí | — |
| S26 | posidonia | 109 | No | Sí | — |
| S57 | forum-platja | 109 | No | Sí | — |
| S59 | forum-fons | 109 | No | Sí | — |
| S28 | ullastres-fons-gorgonies | 111 | No | Sí | — |
| S28 | congre | 111 | No | No | 20/11/2026: És d'una altra sortida |

### 10.16 Fotos dels carnets de titulació
Carnets de prova, amb «MOSTRA» a sobre, pujats pel titular a partir del 15/12/2026, el dia que s'encén l'interruptor.

| Núm. | Dia | Anvers | Revers |
|---|---|---|---|
| 147 | 15/12/2026 | carnet-pons-davant | carnet-pons-darrere |
| 156 | 15/12/2026 | carnet-farran-davant | carnet-farran-darrere |
| 170 | 16/12/2026 | carnet-carbonell-davant | carnet-carbonell-darrere |
| 148 | 18/12/2026 | carnet-jimenez-davant | — |

## 11. Activitats futures
«Com» és l'activitat feta de què copia el lloc, el punt de trobada, les sessions i l'instructor, si no se'n diu un altre; «duplicada», que es va fer amb «Duplica» i després se'n va posar el preu d'ara. Dates relatives a D (el dia de la càrrega): «dg +2» vol dir el segon diumenge després de D. Tot inventat. S'inscriuen entre D−10 i D−1.

| Codi | Quan | Títol | Tipus | Nivell | Places | Preu | Estat | Inscrits | Com |
|---|---|---|---|---|---|---|---|---|---|
| F01 | dg +2, 08:15 | Cens a la Llosa de Palamós | Medi ambient, cens, MINKA | B1E | 10 | 38,00 € | Oberta, amb lloc | 115 T, 130 T, 132 T, 150 T; 116 pendent de pagar | S29 |
| F02 | dg +3, 08:15 | Immersió als Ullastres | Immersió | B1E | 6 | 38,00 € | Plena | 107 T, 111 T, 115 T, 120 T, 125 T, 138 T; espera: 124, 135, 152 | S01 |
| F03 | ds +3, 10:30 | Immersió al Boreas | Medi ambient, cens, MINKA | B2E | 5 | 38,00 € | Inscripcions tancades | 105 T, 116 B, 119 T, 124 B; espera: 120 | S08 |
| F04 | dj +4, 19:00 | Xerrada: història del busseig a Barcelona | Xerrada, a la seu, oberta a no socis | — | 40 | Gratuïta | Oberta | 103, 113, 114, 136, G06, G11 | X13 |
| F05 | ds +5, 10:00 | Neteja de fons a la platja del Fòrum | Medi ambient, neteja, Litoral net | B1E | 16 | Gratuïta | Oberta | 111, 124, 132, 142 | S04 |
| F06 | dg +6, 10:00 | Batejos a la piscina | Especialitat BATEIG, oberta a no socis | — | 6 | 100,00 € | Oberta | G09 T; 136 pendent de pagar | C28 |
| F07 | dg +7, 09:00 | Sortida de sèniors | Sèniors, Cova del Dofí | B1E | 8 | 40,00 € | Esborrany | — | S16 |
| F08 | dg +4, 08:15 | Immersió a les Illes Formigues | Immersió | B1E | 10 | 38,00 € | Cancel·lada a D−1: «El centre no té vaixell aquell dia» | 126 T, 127 B, 137 T; devolució **pendent que la decideixi el tresorer** | S12 |
| F09 | dt +4 fins a 7 setmanes després | Curs de bussejador 1 estrella · hivern 2027 | Curs B1E: 10 teòriques (dt i dj, 19:00-21:00), 5 de piscina (ds, 10:00-12:00), 4 de mar | — | 8 | 400,00 € | Oberta | 155 T, G09 T, Òscar Vilanova (174) pendent de pagar | C01 amb Núria Coll Bru |
| F10 | dc +7 i +8, 19:00 | Busseig amb nitrox | Especialitat NITROX | B1E | 10 | 130,00 € | Esborrany | — | C05 |
| F11 | dv +5, 20:30 | Busseig nocturn | Especialitat NOCT | B1E | 4 | 90,00 € | Inscripcions tancades | 130 T, 132 T; espera: 157 | C29 |
| F12 | ds +8, 09:00 | Jornada oberta: vine a conèixer el club | Jornada oberta, a la seu, oberta a no socis | — | 50 | Gratuïta | Oberta | 101, 109, 111, G01, G02, G03, G10 | J03 |
| F13 | D+3, 09:30 | Neteja d'hivern a la platja de Sant Adrià | Medi ambient, neteja, Litoral net, oberta a no socis | — | 30 | Gratuïta | Oberta; les inscripcions es tanquen a D+1 | 66, 73, 97, 162, 167, G05, G09, G18 | S49 |
| F14 | D+10, 19:00 | Reunió de la comissió de medi ambient | Reunió, a la seu | — | 20 | Gratuïta | Oberta | 101, 103, 109, 111, 67 | R06 |
| F15 | dg +5, 09:30 | Cens a Blanes | Medi ambient, cens, MINKA | B1E | 8 | 38,00 € | Plena | 67 T, 73 T, 80 B, 84 T, 105 T, 132 T, 138 T, 150 T; espera: 97, 170 | S13 |
| F16 | dg +8, 09:30 | Cens a Cadaqués | Medi ambient, cens, MINKA | B1E | 12 | 40,00 € | Oberta | 98 T, 115 T, 148 T | S45 |
| F17 | ds +9, 09:00 | Seguiment de la posidònia | Medi ambient, restauració, Acció Posidònia | B1E | 8 | Gratuïta | Oberta | 98, 108, 135, 142 | S56 |
| F18 | dj +6, 19:00 | Xerrada: el Besòs i el mar | Xerrada, a la seu, oberta a no socis | — | 40 | Gratuïta | Oberta | 69, 79, 87, 166, 172, G20, G21, G25 | X13 |
| F19 | dg +9, 09:00 | Sortida de sèniors a la Llosa de Palamós | Sèniors | B1E | 8 | 38,00 € | Esborrany | — | S66, duplicada |
| F20 | dg +10, 08:15 | Immersió als Ullastres, primavera | Immersió | B1E | 12 | 38,00 € | Oberta, amb pocs inscrits | 76 B | S01 |
| F21 | ds +11, 10:00 | Suport vital bàsic · primavera 2027 | Especialitat SVB | — | 12 | 75,00 € | Oberta | 162 T, 167 B; 172 pendent de pagar | C02 amb Sergi Mas Oliver |
| F22 | dg +11, 08:15 | Cens a les Illes Formigues | Medi ambient, cens, MINKA | B1E | 10 | 38,00 € | Oberta | 80 B, 84 T | S50 |
| F23 | ds +10, 10:00 | Administració d'oxigen · primavera 2027 | Especialitat O2 | — | 12 | 75,00 € | Esborrany | — | C10 |
| F24 | dg +12, 08:15 | Fons sense xarxes: prova pilot al Boreas | Medi ambient, neteja, Fons sense xarxes | B2E | 8 | Gratuïta | Esborrany | — | S14 |
| F25 | dv +9, 21:00 | Sopar de primavera | Trobada | — | 60 | 30,00 € | Oberta | 71 T, 87 T, 103 B, 166 F | T05 |
| F26 | dc +3, 10:00 | Immersió entre setmana als Ullastres | Immersió | B1E | 6 | 38,00 € | Inscripcions tancades: a D−1 a les 20.00, sense ningú apuntat | — | S01 |

Lloc i punt de trobada: els mateixos que les activitats iguals de l'apartat 10. El curs C12 també té sessions futures. El 155 i la G09 no tenen nivell: per això poden fer F09. La 157 espera una plaça a F11 amb la titulació encara per verificar: la inscripció surt «per revisar». Si algun inscrit no té llicència vigent aquell dia, l'activitat es crea amb els requisits en mode «només avisa», i es veu l'avís.
