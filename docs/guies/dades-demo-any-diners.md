# Dades de demostració: departaments, preus, despeses, ajuts i banc

Part de la guia [Dades de demostració](dades-demo-any.md), que n'és l'índex i en diu les regles. Les taules les llegeix la càrrega (`apps/core/demo_year.py`): un número d'apartat és a un sol fitxer.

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

### 3.7 Tipus de llicència i preus (inventats: el cost real de la federació encara no se sap)
| Tipus | Cost federació | Preu soci | Recàrrec no soci |
|---|---|---|---|
| Aficionat (any natural) | 65,00 € | 65,00 € | 20,00 € |
| Aficionat (365 dies) | 70,00 € | 70,00 € | 20,00 € |
| Tècnic (any natural) | 90,00 € | 90,00 € | 20,00 € |
| Aficionat (un dia) | 12,00 € | 12,00 € | 20,00 € (tipus inactiu, com ara) |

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

Canvis de les llistes, que fa el tresorer:

| Data | Llista | Element | Què li passa |
|---|---|---|---|
| 02/09/2024 | Proveïdors | Copisteria del Barri (prova) | Nou |
| 02/09/2024 | Categories | Formació | Nou |
| 30/06/2025 | Proveïdors | Copisteria del Barri (prova) | Desactivat |
| 30/06/2025 | Categories | Formació | Desactivat |

### 13.2 Despeses (126)
Número de factura: `PROVA-` i l'ordre d'aquesta taula. L'IVA és inclòs a l'import. Es paguen 5 dies després de la factura des de «Banc principal», tret de les que ho diuen. «Imputada a» vol dir repartida del tot a aquella activitat; les repartides entre unes quantes són a 13.7, amb els documents i les correccions.

| Ordre | Data | Proveïdor | Categoria | Descripció | Import | IVA | Departament | Imputada a | Estat | Ajut |
|---|---|---|---|---|---|---|---|---|---|---|
| 051 | 10/09/2024 | PV7 | Altres | Cartells de fauna per a la seu | 52,00 € | 9,02 € | Biologia i Medi Ambient | — | Pagada | — |
| 052 | 14/09/2024 | PV2 | Embarcació | Vaixell i ampolles, 7 persones (S61) | 210,00 € | 36,45 € | Sortides | S61 | Pagada | — |
| 053 | 16/09/2024 | PV4 | Altres | Assegurança de responsabilitat civil 2024-2025 | 615,00 € | exempt | General | — | Pagada | — |
| 054 | 21/09/2024 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S30) | 224,00 € | 38,88 € | Biologia i Medi Ambient | S30 | Pagada | — |
| 055 | 26/09/2024 | PV7 | Altres | Guants, bosses i sacs (S31) | 50,00 € | 8,68 € | Biologia i Medi Ambient | S31 | Pagada | — |
| 056 | 12/10/2024 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S34) | 196,00 € | 34,02 € | Biologia i Medi Ambient | S34 | Pagada | — |
| 057 | 19/10/2024 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S32) | 196,00 € | 34,02 € | Biologia i Medi Ambient | S32 | Pagada | — |
| 058 | 26/10/2024 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S33) | 168,00 € | 29,16 € | Biologia i Medi Ambient | S33 | Pagada | — |
| 059 | 02/11/2024 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S62) | 224,00 € | 38,88 € | Sortides | S62 | Pagada | — |
| 060 | 13/11/2024 | PV7 | Altres | Guants, bosses i sacs (S35) | 42,00 € | 7,29 € | Biologia i Medi Ambient | S35 | Pagada | — |
| 061 | 16/11/2024 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S63) | 168,00 € | 29,16 € | Sortides | S63 | Pagada | — |
| 062 | 16/11/2024 | PV5 | Altres | Cartells (X07) | 42,00 € | 7,29 € | Història | X07 | Pagada | — |
| 063 | 19/11/2024 | PV6 | Altres | Revisió anual de 6 reguladors | 255,00 € | 44,26 € | Material | — | Pagada | — |
| 064 | 28/11/2024 | PV3 | Instal·lacions | Lloguer de la piscina, 5 sessions (C13) | 225,00 € | 39,05 € | Escola | C13 | Pagada | — |
| 065 | 29/11/2024 | PV1 | Embarcació | Sortides de mar, 4 dies i 6 persones (C13) | 600,00 € | 104,13 € | Escola | C13 | Pagada | — |
| 066 | 07/12/2024 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S36) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S36 | Pagada | — |
| 067 | 16/12/2024 | PV8 | Altres | Dinar de Nadal 2024, 22 coberts | 748,00 € | 68,00 € | General | T03 | Pagada | — |
| 068 | 14/01/2025 | PV9 | Altres | Allotjament web 2025 | 110,00 € | 19,09 € | Comunicació | — | Pagada | — |
| 069 | 18/01/2025 | PV1 | Embarcació | Vaixell i ampolles, 5 persones (S37) | 140,00 € | 24,30 € | Biologia i Medi Ambient | S37 | Pagada | — |
| 070 | 15/02/2025 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S38) | 168,00 € | 29,16 € | Biologia i Medi Ambient | S38 | Pagada | — |
| 071 | 15/02/2025 | PV5 | Altres | Cartells (X09) | 42,00 € | 7,29 € | Història | X09 | Pagada | — |
| 072 | 20/02/2025 | PV7 | Altres | Dos neoprens i un ordinador | 486,00 € | 84,35 € | Material | — | Pagada | — |
| 073 | 27/02/2025 | PV7 | Altres | Guants, bosses i sacs (S39) | 48,00 € | 8,33 € | Biologia i Medi Ambient | S39 | Pagada | — |
| 074 | 27/02/2025 | PV3 | Instal·lacions | Lloguer de la piscina, 4 sessions (C16) | 180,00 € | 31,24 € | Escola | C16 | Pagada | — |
| 075 | 28/02/2025 | PV1 | Embarcació | Sortides de mar, 4 dies i 5 persones (C16) | 500,00 € | 86,78 € | Escola | C16 | Pagada | — |
| 076 | 01/03/2025 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S65) | 180,00 € | 31,24 € | Sortides | S65 | Pagada | — |
| 077 | 14/03/2025 | PV1 | Embarcació | Sortides de mar, 2 dies i 7 persones (C18) | 350,00 € | 60,74 € | Escola | C18 | Pagada | — |
| 078 | 22/03/2025 | PV2 | Embarcació | Vaixell i ampolles, 8 persones (S40) | 240,00 € | 41,65 € | Biologia i Medi Ambient | S40 | Pagada | — |
| 079 | 05/04/2025 | PV1 | Embarcació | Vaixell i ampolles, 10 persones (S41) | 280,00 € | 48,60 € | Biologia i Medi Ambient | S41 | Pagada | — |
| 080 | 11/04/2025 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S66) | 168,00 € | 29,16 € | Sortides | S66 | Pagada | — |
| 081 | 12/04/2025 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S42) | 168,00 € | 29,16 € | Biologia i Medi Ambient | S42 | Pagada | J5 |
| 082 | 17/04/2025 | PV1 | Embarcació | Sortides de mar, 1 dies i 5 persones (C21) | 125,00 € | 21,69 € | Escola | C21 | Pagada | — |
| 083 | 19/04/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S43) | 224,00 € | 38,88 € | Biologia i Medi Ambient | S43 | Pagada | — |
| 084 | 25/04/2025 | PV2 | Embarcació | Vaixell i ampolles, 12 persones (S67) | 360,00 € | 62,48 € | Sortides | S67 | Pagada | — |
| 085 | 03/05/2025 | PV2 | Embarcació | Vaixell i ampolles, 7 persones (S44) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S44 | Pagada | — |
| 086 | 09/05/2025 | PV1 | Embarcació | Sortides de mar, 4 dies i 5 persones (C19) | 500,00 € | 86,78 € | Escola | C19 | Pagada | — |
| 087 | 14/05/2025 | PV7 | Altres | Guants, bosses i sacs (S46) | 46,00 € | 7,98 € | Biologia i Medi Ambient | S46 | Pagada | — |
| 088 | 15/05/2025 | PV3 | Instal·lacions | Lloguer de la piscina, 1 sessions (C23) | 45,00 € | 7,81 € | Escola | C23 | Pagada | — |
| 089 | 16/05/2025 | PV2 | Embarcació | Vaixell i ampolles, 9 persones (S45) | 270,00 € | 46,86 € | Biologia i Medi Ambient | S45 | Pagada | — |
| 090 | 24/05/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S68) | 224,00 € | 38,88 € | Sortides | S68 | Pagada | — |
| 091 | 29/05/2025 | PV3 | Instal·lacions | Lloguer de la piscina, 2 sessions (C22) | 90,00 € | 15,62 € | Escola | C22 | Pagada | — |
| 092 | 30/05/2025 | PV1 | Embarcació | Sortides de mar, 2 dies i 3 persones (C22) | 150,00 € | 26,03 € | Escola | C22 | Pagada | — |
| 093 | 30/05/2025 | PV1 | Embarcació | Sortides de mar, 2 dies i 4 persones (C24) | 200,00 € | 34,71 € | Escola | C24 | Pagada | — |
| 094 | 31/05/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S47) | 224,00 € | 38,88 € | Biologia i Medi Ambient | S47 | Pagada | — |
| 095 | 05/06/2025 | PV5 | Altres | Fulletons de les activitats | 76,00 € | 13,19 € | Comunicació | — | Pagada | — |
| 096 | 07/06/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S48) | 224,00 € | 38,88 € | Biologia i Medi Ambient | S48 | Pagada | — |
| 097 | 11/06/2025 | PV7 | Altres | Guants, bosses i sacs (S49) | 54,00 € | 9,37 € | Biologia i Medi Ambient | S49 | Pagada | — |
| 098 | 12/06/2025 | PV3 | Instal·lacions | Lloguer de la piscina, 5 sessions (C20) | 225,00 € | 39,05 € | Escola | C20 | Pagada | — |
| 099 | 13/06/2025 | PV1 | Embarcació | Sortides de mar, 4 dies i 5 persones (C20) | 500,00 € | 86,78 € | Escola | C20 | Pagada | — |
| 100 | 21/06/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S69) | 224,00 € | 38,88 € | Sortides | S69 | Pagada | — |
| 101 | 25/06/2025 | PV1 | Embarcació | Sortides de mar, 1 dies i 7 persones (C25) | 175,00 € | 30,37 € | Escola | C25 | Pagada | — |
| 102 | 04/07/2025 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S50) | 196,00 € | 34,02 € | Biologia i Medi Ambient | S50 | Pagada | — |
| 103 | 06/07/2025 | PV8 | Altres | Sopar d'estiu 2025, 20 coberts | 560,00 € | 50,91 € | General | T04 | Pagada | — |
| 104 | 12/07/2025 | PV1 | Embarcació | Vaixell i ampolles, 9 persones (S70) | 252,00 € | 43,74 € | Sortides | S70 | Pagada | — |
| 105 | 19/07/2025 | PV2 | Embarcació | Vaixell i ampolles, 7 persones (S51) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S51 | Pagada | — |
| 106 | 25/07/2025 | PV1 | Embarcació | Sortides de mar, 1 dies i 5 persones (C26) | 125,00 € | 21,69 € | Escola | C26 | Pagada | — |
| 107 | 01/08/2025 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S52) | 168,00 € | 29,16 € | Biologia i Medi Ambient | S52 | Pagada | — |
| 108 | 15/08/2025 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S71) | 180,00 € | 31,24 € | Sortides | S71 | Pagada | — |
| 109 | 30/08/2025 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S53) | 196,00 € | 34,02 € | Biologia i Medi Ambient | S53 | Pagada | — |
| 110 | 05/09/2025 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S72) | 180,00 € | 31,24 € | Sortides | S72 | Pagada | — |
| 111 | 13/09/2025 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S54) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S54 | Pagada | — |
| 001 | 15/09/2025 | PV4 | Altres | Assegurança de responsabilitat civil 2025-2026 | 640,00 € | exempt | General | — | Pagada | — |
| 002 | 27/09/2025 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S01) | 210,00 € | 36,45 € | Sortides | S01 | Pagada | — |
| 112 | 04/10/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S73) | 240,00 € | 41,65 € | Sortides | S73 | Pagada | — |
| 113 | 11/10/2025 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S55) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S55 | Pagada | — |
| 114 | 18/10/2025 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S74) | 192,00 € | 33,32 € | Sortides | S74 | Pagada | — |
| 115 | 18/10/2025 | PV5 | Altres | Cartells (X12) | 42,00 € | 7,29 € | Història | X12 | Pagada | — |
| 003 | 25/10/2025 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S02) | 240,00 € | 41,65 € | Biologia i Medi Ambient | S02 | Pagada | — |
| 004 | 15/11/2025 | PV1 | Embarcació | Vaixell i ampolles, 5 persones (S03) | 150,00 € | 26,03 € | Sortides | S03 | Pagada | — |
| 005 | 20/11/2025 | PV6 | Altres | Revisió anual de 6 reguladors | 270,00 € | 46,86 € | Material | — | Pagada | — |
| 006 | 04/12/2025 | PV3 | Instal·lacions | Lloguer de la piscina, 5 sessions (C01) | 225,00 € | 39,05 € | Escola | C01 | Pagada | — |
| 007 | 05/12/2025 | PV1 | Embarcació | Sortides de mar, 4 dies i 6 persones (C01) | 600,00 € | 104,13 € | Escola | C01 | Pagada | — |
| 116 | 13/12/2025 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S56) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S56 | Pagada | J5 |
| 008 | 15/12/2025 | PV8 | Altres | Dinar de Nadal 2025, 18 coberts | 630,00 € | 57,27 € | General | T01 | Pagada | — |
| 117 | 13/01/2026 | PV9 | Altres | Allotjament web 2026 | 114,00 € | 19,79 € | Comunicació | — | Pagada | — |
| 009 | 22/01/2026 | PV5 | Altres | Cartells de les conferències | 48,00 € | 8,33 € | Història | X02 | Pagada | — |
| 118 | 24/01/2026 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S75) | 192,00 € | 33,32 € | Sortides | S75 | Pagada | — |
| 010 | 10/02/2026 | PV7 | Altres | 2 jaquets i 4 màscares | 612,00 € | 106,21 € | Material | — | Pagada | — |
| 011 | 14/02/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S05) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S05 | Pagada | — |
| 012 | 05/03/2026 | PV3 | Instal·lacions | Lloguer de la piscina, 4 sessions (C03) | 180,00 € | 31,24 € | Escola | C03 | Pagada | — |
| 013 | 06/03/2026 | PV1 | Embarcació | Sortides de mar, 4 dies i 6 persones (C03) | 600,00 € | 104,13 € | Escola | C03 | Pagada | — |
| 014 | 06/03/2026 | PV5 | Altres | Lones i fulletons per a la fira | 189,00 € | 32,80 € | Comunicació | J01 | Pagada | — |
| 119 | 12/03/2026 | PV3 | Instal·lacions | Lloguer de la piscina, 1 sessions (C28) | 45,00 € | 7,81 € | Escola | C28 | Pagada | — |
| 120 | 19/03/2026 | PV7 | Altres | Guants, bosses i sacs (S57) | 42,00 € | 7,29 € | Biologia i Medi Ambient | S57 | Pagada | — |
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
| 121 | 05/07/2026 | PV8 | Altres | Sopar d'estiu 2026, 21 coberts | 630,00 € | 57,27 € | General | T05 | Pagada | — |
| 122 | 15/07/2026 | PV1 | Embarcació | Sortides de mar, 1 dies i 7 persones (C29) | 175,00 € | 30,37 € | Escola | C29 | Pagada | — |
| 032 | 18/07/2026 | PV2 | Embarcació | Vaixell i ampolles, 8 persones (S19) | 256,00 € | 44,43 € | Biologia i Medi Ambient | S19 | Pagada | J1 |
| 123 | 24/07/2026 | PV1 | Embarcació | Vaixell i ampolles, 8 persones (S58) | 240,00 € | 41,65 € | Biologia i Medi Ambient | S58 | Pagada | — |
| 033 | 12/08/2026 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S20) | 180,00 € | 31,24 € | Sortides | S20 | Pagada | — |
| 034 | 28/08/2026 | PV1 | Embarcació | Vaixell i ampolles, 9 persones (S21) | 270,00 € | 46,86 € | Biologia i Medi Ambient | S21 | Pagada | — |
| 035 | 28/08/2026 | PV1 | Embarcació | Vaixell i ampolles, 5 persones (S22) | 150,00 € | 26,03 € | Biologia i Medi Ambient | S22 | Pagada | — |
| 036 | 28/08/2026 | PV1 | Embarcació | Sortides de mar, 1 dies i 4 persones (C07) | 100,00 € | 17,36 € | Escola | C07 | Pagada | — |
| 037 | 28/08/2026 | PV1 | Embarcació | Sortides de mar, 1 dies i 4 persones (C08) | 100,00 € | 17,36 € | Escola | C08 | Pagada | — |
| 038 | 14/09/2026 | PV4 | Altres | Assegurança de responsabilitat civil 2026-2027 | 665,00 € | exempt | General | — | Pagada | — |
| 039 | 30/09/2026 | PV2 | Embarcació | Vaixell i ampolles, 6 persones (S23) | 192,00 € | 33,32 € | Sortides | S23 | Pagada | — |
| 040 | 03/10/2026 | PV1 | Embarcació | Vaixell i ampolles, 7 persones (S24) | 210,00 € | 36,45 € | Biologia i Medi Ambient | S24 | Pagada | — |
| 124 | 15/10/2026 | PV7 | Altres | Guants, bosses i sacs (S59) | 44,00 € | 7,64 € | Biologia i Medi Ambient | S59 | Pagada | — |
| 125 | 15/10/2026 | PV7 | Altres | Boies i cordes de marcatge | 138,00 € | 23,95 € | Material | — | Pagada | — |
| 041 | 17/10/2026 | PV1 | Embarcació | Vaixell i ampolles, 6 persones (S25) | 180,00 € | 31,24 € | Biologia i Medi Ambient | S25 | Pagada | — |
| 126 | 23/10/2026 | PV1 | Embarcació | Sortides de mar, 2 dies i 5 persones (C30) | 250,00 € | 43,39 € | Escola | C30 | Pagada | — |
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
«Activitat»: l'ingrés compta al marge d'aquella activitat. Els ajuts porten el codi de 13.4.

| Data | Tipus | Concepte | Import | Compte | Departament | Activitat |
|---|---|---|---|---|---|---|
| 01/09/2024 | Altres | Saldo inicial de prova del banc | 6.200,00 € | Banc principal | General | — |
| 01/09/2024 | Altres | Saldo inicial de prova de la caixa | 180,00 € | Caixa | General | — |
| 10/12/2024 | Ajut | J7, pagament únic | 90,00 € | Banc principal | Biologia i Medi Ambient | — |
| 15/12/2024 | Altres | Venda de samarretes al dinar de Nadal | 72,00 € | Caixa | General | — |
| 06/03/2025 | Donació | Donació d'un particular (anònima) | 60,00 € | Banc principal | Història | — |
| 10/06/2025 | Ajut | J5, primer pagament (50 %) | 250,00 € | Banc principal | Biologia i Medi Ambient | — |
| 12/03/2026 | Patrocini | Botiga de busseig (prova): patrocini de l'estand | 400,00 € | Banc principal | Comunicació | J01 |
| 15/05/2026 | Ajut | J5, segon pagament | 250,00 € | Banc principal | Biologia i Medi Ambient | — |
| 10/06/2026 | Ajut | J1, primer pagament (50 %) | 1.250,00 € | Banc principal | Biologia i Medi Ambient | — |
| 20/07/2026 | Donació | Donació d'un particular (anònima) | 150,00 € | Banc principal | Biologia i Medi Ambient | — |
| 15/11/2026 | Altres | Venda de samarretes a la trobada | 96,00 € | Caixa | General | — |

### 13.4 Ajuts
Un de cada estat. Els responsables són `tresorer-demo` si la taula dels fets no diu res més. Una convocatòria amb «Còpia de» surt de copiar l'anterior, i la sol·licitud també.

- **J1, concedit i per justificar.** S'hi enllacen les despeses marcades «J1» a la taula 13.2, amb l'import sencer: total 1.182,00 €. Encara falten 1.318,00 € per justificar, i és el que ha de veure el tresorer. El paquet que hi ha generat no porta la despesa 042: encara no en té el comprovant.
- **J2, en preparació.** Dos documents de quatre a punt, i el responsable ha canviat.
- **J3, denegat.** La nota diu què cal millorar, i es torna a veure a la còpia de l'any següent (J6), que és presentada i espera resposta.
- **J4, detectat.** Encara no s'ha mirat si el club hi té dret.
- **J5, justificat.** Amb pròrroga i dues versions enviades: la segona respon un requeriment. Al desembre de 2026 el comprovant de la despesa 081 es marca il·legible, i l'app avisa que era en un paquet ja enviat.
- **J7, justificat i tancat.** Una de les despeses s'hi imputa només en part.
- **J8, tancat sense presentar**, i **J9, no elegible.**

Convocatòries:

| Codi | Organisme | Convocatòria | Edició | Obre | Tanca | Màxim | Resposta en | Despeses des de | Despeses fins a | Justificació | Còpies tapades | Requisits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| J1 | Fundació Mar Obert (prova) | Ciència ciutadana al litoral | 2026 | 15/01/2026 | 28/02/2026 | 5.000,00 € | 100 dies | 01/03/2026 | 31/12/2026 | 28/02/2027 | Sí | Entitat sense ànim de lucre amb activitat al litoral català |
| J2 | Ajuntament de prova | Neteges de platja | 2027 | 01/12/2026 | D+25 | 1.500,00 € | 90 dies | 01/03/2027 | 31/10/2027 | 30/11/2027 | No se sap | Entitat inscrita al registre municipal |
| J3 | Fundació Mar Obert (prova) | Patrimoni marítim | 2025 | 01/09/2025 | 30/09/2025 | 2.000,00 € | 80 dies | — | — | — | Sí | Projecte de conservació amb pressupost |
| J4 | Ens de l'esport (prova) | Material esportiu | 2027 | D+30 | — | — | — | — | — | — | No se sap | — |
| J5 | Fundació Mar Obert (prova) | Acció Posidònia | 2025 | 15/01/2025 | 28/02/2025 | 1.000,00 € | 90 dies | 01/10/2024 | 31/12/2025 | 31/01/2026 | Sí | Seguiment de l'herbassar durant un any sencer |
| J6 | Fundació Mar Obert (prova) | Patrimoni marítim | 2026 | 01/10/2026 | 31/10/2026 | 2.000,00 € | 80 dies | 01/01/2027 | 31/12/2027 | 28/02/2028 | Sí | Projecte de conservació amb pressupost |
| J7 | Ajuntament de prova | Microajuts per a neteges | 2024 | 02/09/2024 | 20/09/2024 | 100,00 € | 30 dies | 01/09/2024 | 31/12/2024 | 31/01/2025 | No | Entitat inscrita al registre municipal |
| J8 | Ens de l'esport (prova) | Esport per a joves | 2026 | 02/03/2026 | 30/04/2026 | 3.000,00 € | 120 dies | — | — | — | No se sap | Un programa estable per a menors de 18 anys |
| J9 | Ajuntament de prova | Entitats del districte | 2026 | 07/01/2026 | 06/02/2026 | 800,00 € | 60 dies | — | — | — | No se sap | Seu social al districte |

Sol·licituds:

| Codi | Departament | Demanat | Documents | Còpia de |
|---|---|---|---|---|
| J1 | Biologia i Medi Ambient | 3.000,00 € | Memòria; Pressupost | — |
| J2 | Biologia i Medi Ambient | 1.200,00 € | Memòria; Pressupost; Estatuts del club; Certificat bancari | — |
| J3 | Història | 1.500,00 € | Memòria; Pressupost | — |
| J4 | Material | — | — | — |
| J5 | Biologia i Medi Ambient | 600,00 € | Memòria; Pressupost; Calendari de seguiment | — |
| J6 | Història | 1.500,00 € | Memòria; Pressupost | J3 |
| J7 | Biologia i Medi Ambient | 90,00 € | Full de sol·licitud | — |
| J8 | Escola | 1.800,00 € | Projecte; Pressupost | — |
| J9 | General | 500,00 € | Memòria | — |

Què els va passant:

| Data | Codi | Fet | Detall | Text |
|---|---|---|---|---|
| 03/09/2024 | J7 | Detectat | — | — |
| 05/09/2024 | J7 | Elegible | — | El club ja és al registre municipal. |
| 18/09/2024 | J7 | Presentat | — | — |
| 15/10/2024 | J7 | Concedit | 90,00 € | — |
| 10/01/2025 | J7 | Enllaç | 055: 50,00 € | — |
| 10/01/2025 | J7 | Enllaç | 060: 40,00 € | — |
| 20/01/2025 | J7 | Paquet enviat | — | — |
| 20/01/2025 | J5 | Detectat | — | — |
| 24/01/2025 | J5 | Elegible | — | La plantada és de l'octubre i el seguiment dura tot l'any. |
| 14/02/2025 | J5 | Presentat | — | — |
| 28/02/2025 | J7 | Tancat | — | L'Ajuntament ha donat la justificació per bona. |
| 20/05/2025 | J5 | Concedit | 500,00 € | — |
| 08/09/2025 | J3 | Detectat | — | — |
| 10/09/2025 | J3 | Elegible | — | El club és una entitat sense ànim de lucre i compleix les bases. |
| 22/09/2025 | J5 | Enllaç | 111 | — |
| 23/09/2025 | J5 | Enllaç tret | 111 | — |
| 30/09/2025 | J3 | Presentat | — | — |
| 15/12/2025 | J3 | Denegat | El pressupost de la convocatòria s'ha exhaurit. | Concretar quines peces es restauren i amb quin calendari. |
| 12/01/2026 | J9 | Detectat | — | — |
| 19/01/2026 | J9 | No elegible | — | La seu social ha de ser al districte i la del club no ho és. |
| 20/01/2026 | J5 | Pròrroga | 28/02/2026 | L'última sortida va ser al desembre i el centre factura a mes vençut. |
| 26/01/2026 | J1 | Detectat | — | — |
| 02/02/2026 | J1 | Elegible | — | El club és una entitat sense ànim de lucre i compleix les bases. |
| 12/02/2026 | J5 | Paquet enviat | — | — |
| 20/02/2026 | J1 | Presentat | — | — |
| 03/03/2026 | J5 | Requeriment | 17/03/2026 | Hi falta la factura de la plantada de l'octubre de 2024. |
| 10/03/2026 | J8 | Detectat | — | — |
| 11/03/2026 | J5 | Enllaç | 058 | — |
| 12/03/2026 | J5 | Paquet enviat | — | — |
| 16/03/2026 | J8 | Elegible | — | El curs de bateig per a joves hi encaixa. |
| 02/04/2026 | J8 | Tancat | — | El termini s'acaba i el projecte no és a punt. |
| 08/04/2026 | J8 | Canvi desfet | — | L'Ens ha allargat el termini fins al 30 d'abril. |
| 27/04/2026 | J8 | Tancat | — | No hi ha prou instructors per fer un programa de tot l'any. |
| 25/05/2026 | J1 | Concedit | 2.500,00 € | — |
| 10/06/2026 | J1 | Requeriment del club | 28/02/2027 | Certificat bancari: el demana la justificació. |
| 05/10/2026 | J6 | Detectat | — | — |
| 09/10/2026 | J6 | Elegible | — | Les bases són les mateixes de l'any passat. |
| 29/10/2026 | J6 | Presentat | — | — |
| D−21 | J2 | Detectat | — | — |
| D−14 | J2 | Elegible | — | Les bases demanen el mateix que els microajuts del 2024. |
| D−10 | J2 | Responsable | junta-demo | La junta ja parla amb l'Ajuntament de les neteges. |
| D−7 | J2 | Documents a punt | 2 | — |
| D−6 | J4 | Detectat | — | — |
| D−4 | J1 | Paquet | — | — |

### 13.5 Voluntariat (sense noms, com demana l'app)
| Data | Hores | Funció | Departament | Descripció |
|---|---|---|---|---|
| 15/09/2024 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens als Ullastres (S30) |
| 29/09/2024 | 39 | Neteja | Biologia i Medi Ambient | Neteja de la platja de Sant Adrià (S31) |
| 06/10/2024 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Seguiment SEBIOSUB a les Illes Formigues (S34) |
| 13/10/2024 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a la Llosa de Palamós (S32) |
| 20/10/2024 | 12 | Restauració | Biologia i Medi Ambient | Plantada de posidònia (S33) |
| 16/11/2024 | 27 | Neteja | Biologia i Medi Ambient | Neteja de fons a la platja del Fòrum (S35) |
| 01/12/2024 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a Blanes (S36) |
| 12/01/2025 | 10 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a la Llosa de Palamós (S37) |
| 09/02/2025 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Cens al Boreas (S38) |
| 02/03/2025 | 36 | Neteja | Biologia i Medi Ambient | Neteja de la platja de Blanes (S39) |
| 16/03/2025 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens ANERIS a Platja d'Aro (S40) |
| 30/03/2025 | 20 | Cens de biodiversitat | Biologia i Medi Ambient | Cens als Ullastres (S41) |
| 06/04/2025 | 12 | Restauració | Biologia i Medi Ambient | Seguiment de la posidònia plantada (S42) |
| 13/04/2025 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a la Llosa de Palamós (S43) |
| 27/04/2025 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a Blanes (S44) |
| 10/05/2025 | 18 | Cens de biodiversitat | Biologia i Medi Ambient | Cens ANERIS a Cadaqués (S45) |
| 17/05/2025 | 33 | Neteja | Biologia i Medi Ambient | Neteja de fons a la platja del Fòrum (S46) |
| 25/05/2025 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens al Boreas (S47) |
| 01/06/2025 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens als Ullastres (S48) |
| 14/06/2025 | 45 | Neteja | Biologia i Medi Ambient | Neteja de la platja de Sant Adrià (S49) |
| 28/06/2025 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a les Illes Formigues (S50) |
| 13/07/2025 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Cens ANERIS a Platja d'Aro (S51) |
| 26/07/2025 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a la Llosa de Palamós (S52) |
| 24/08/2025 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Cens als Ullastres (S53) |
| 07/09/2025 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Seguiment SEBIOSUB als Ullastres (S54) |
| 05/10/2025 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Seguiment SEBIOSUB a les Illes Formigues (S55) |
| 19/10/2025 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens als Ullastres (S02) |
| 16/11/2025 | 18 | Neteja de fons | Biologia i Medi Ambient | 10 persones a la platja del Fòrum |
| 07/12/2025 | 12 | Restauració | Biologia i Medi Ambient | Seguiment de la posidònia plantada (S56) |
| 26/01/2026 | 6 | Organització d'acte | Història | Conferència a la Casa del Mar |
| 08/02/2026 | 10 | Pujada de dades a MINKA | Biologia i Medi Ambient | Cens de la Llosa |
| 13/03/2026 | 12 | Atenció a l'estand | Comunicació | Fira de Cornellà |
| 14/03/2026 | 14 | Atenció a l'estand | Comunicació | Fira de Cornellà |
| 15/03/2026 | 8 | Atenció a l'estand | Comunicació | Fira de Cornellà |
| 22/03/2026 | 27 | Neteja | Biologia i Medi Ambient | Neteja de fons a la platja del Fòrum (S57) |
| 30/03/2026 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a la Llosa de Palamós (S07) |
| 04/04/2026 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Immersió al Boreas (S08) |
| 11/04/2026 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | ANERIS a Platja d'Aro |
| 19/04/2026 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a la Llosa de Palamós (S10) |
| 03/05/2026 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a Blanes (S13) |
| 23/05/2026 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Cens al Boreas (S14) |
| 24/05/2026 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a la Llosa de Palamós (S15) |
| 13/06/2026 | 15 | Cens de biodiversitat | Biologia i Medi Ambient | ANERIS a Cadaqués |
| 27/06/2026 | 28 | Neteja de platja | Biologia i Medi Ambient | Platja de Sant Adrià |
| 12/07/2026 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens ANERIS a Platja d'Aro (S19) |
| 18/07/2026 | 16 | Cens de biodiversitat | Biologia i Medi Ambient | Cens a les Illes Formigues (S58) |
| 22/08/2026 | 18 | Cens de biodiversitat | Biologia i Medi Ambient | Cens MINKA als Ullastres (S21) |
| 22/08/2026 | 10 | Cens de biodiversitat | Biologia i Medi Ambient | Cens MINKA al Boreas (S22) |
| 27/09/2026 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Seguiment SEBIOSUB als Ullastres (S24) |
| 28/09/2026 | 16 | Suport a l'aigua | Escola | Jornada de busseig inclusiu, 4 voluntaris |
| 11/10/2026 | 12 | Cens de biodiversitat | Biologia i Medi Ambient | Seguiment SEBIOSUB a les Illes Formigues (S25) |
| 18/10/2026 | 30 | Neteja | Biologia i Medi Ambient | Neteja de fons a la platja del Fòrum (S59) |
| 25/10/2026 | 9 | Restauració | Biologia i Medi Ambient | Posidònia |
| 07/11/2026 | 18 | Cens de biodiversitat | Biologia i Medi Ambient | Cens ANERIS amb Blaumar (S27) |
| 15/11/2026 | 14 | Cens de biodiversitat | Biologia i Medi Ambient | Projecte Ullastres (S28) |
| 20/11/2026 | 5 | Revisió de l'inventari | Material | Recompte anual |
| 13/12/2026 | 7 | Organització d'acte | General | Dinar de Nadal |

### 13.6 Caixa, banc i períodes
- Arqueig de caixa: 31/12/2025, 31/03, 30/06 i 30/09/2026, sense diferències; el del 30/11/2026, amb 5,00 € de menys i ajust amb motiu «Canvi mal tornat».
- Traspàs de caixa a banc: 100,00 €, 01/12/2026.
- L'exercici de 2025 queda **tancat** el 31/01/2026. El 2026, obert.
- Conciliació bancària: feta fins al 30/11/2026. Al desembre, 6 moviments del banc sense casar, dos dels quals no tenen cap parella: comissió bancària de 4,50 € i transferència de 38,00 € amb el concepte «sortida ullastres».

### 13.7 Documents, correccions i repartiments
Cada despesa es registra amb la factura, i l'endemà de pagar-la s'hi adjunta el comprovant del banc. Com que les factures són d'empreses, el tresorer marca que no cal tapar-hi cap compte. Aquí hi ha les que se'n surten. A les corregides, el detall és el que s'hi havia posat per error.

| Ordre | Data | Què li passa | Detall |
|---|---|---|---|
| 051 | 18/09/2024 | Repartida a mà | S30: 30,00 €; S34: 16,00 € |
| 063 | 20/02/2025 | Arriba la factura | — |
| 068 | 15/01/2025 | Corregida | Departament: General |
| 095 | 06/06/2025 | Corregida | Import: 67,00 € |
| 095 | 12/06/2025 | Repartida per participants | S49; S50 |
| 017 | 24/04/2026 | Comprovant amb còpia tapada | Hi surt el compte personal del patró |
| 027 | 18/06/2026 | Repartida a parts iguals | S17; S19 |
| 027 | 22/06/2026 | Factura il·legible | L'escaneig ha sortit tallat |
| 027 | 24/06/2026 | Arriba la factura | — |
| 125 | — | Sense factura | — |
| 042 | — | Sense comprovant | — |
| 043 | 25/11/2026 | Factura il·legible | No s'hi llegeix el número |
| 045 | — | Comprovant per mirar | — |
| 046 | — | Sense comprovant | — |
| 126 | — | Sense comprovant | — |
| 081 | D−9 | Comprovant il·legible | No s'hi llegeix la data |

### 13.8 Períodes i marges
Un període per mes. Les activitats es tanquen deu dies després d'acabar, tret de les que queden a mitges (10.7).

| Data | Períodes | Fet | Detall | Motiu |
|---|---|---|---|---|
| 31/01/2025 | 09/2024 a 12/2024 | Tancar | 063 | El taller n'enviarà un duplicat |
| 31/01/2026 | 01/2025 a 12/2025 | Tancar | — | — |
| 09/02/2026 | 12/2025 | Reobrir | — | Cal repassar el marge del curs de tardor abans de l'assemblea |
| 09/02/2026 | 12/2025 | Recalcular | C01 | — |
| 10/02/2026 | 12/2025 | Tancar | — | — |

Costos previstos, que entra el tresorer:

| Data | Activitat | Categoria | Import | Nota |
|---|---|---|---|---|
| 20/01/2026 | C03 | Instal·lacions | 180,00 € | 4 sessions de piscina |
| 20/01/2026 | C03 | Embarcació | 600,00 € | 4 dies per a 6 persones |
| 22/04/2026 | S12 | Embarcació | 210,00 € | 7 places |
| D−9 | F01 | Embarcació | 300,00 € | 10 places |
| D−9 | F02 | Embarcació | 180,00 € | 6 places |
| D−9 | F06 | Instal·lacions | 45,00 € | 1 sessió de piscina |
| D−9 | F09 | Instal·lacions | 225,00 € | 5 sessions de piscina |
| D−9 | F09 | Embarcació | 800,00 € | 4 dies per a 8 persones |
| D−8 | F16 | Embarcació | 360,00 € | 12 places |
| D−8 | F20 | Embarcació | 360,00 € | Vaixell sencer, encara que hi vagin pocs |
| D−8 | F24 | Embarcació | 240,00 € | La paga el club: és la prova del projecte |
