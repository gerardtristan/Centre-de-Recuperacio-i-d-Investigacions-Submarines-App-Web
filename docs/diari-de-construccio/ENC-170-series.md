# ENC-170 (b) · Sessions que es repeteixen

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 09:35 | fba908b8, de1f7525 i b98fe745 | 453 unitàries i 25 e2e (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** a un curs o a una sortida es poden afegir de cop «cada dilluns, 6 sessions». La plataforma proposa les dates, se salta els festius i els dies que el club tanca, i diu quins i per què. No desa res fins que algú ho confirma.

## Què s'ha fet
- **La proposta:** dia de la setmana, des de quan, quantes i a quines hores. Cada data es pot canviar o treure abans de desar.
- **Desar:** totes o cap, amb les mateixes regles, permís i registre que una sessió sola. Els inscrits reben un sol avís, no un per sessió.
- **Quatre retocs del camp de data i del calendari del club:** si la sessió ha caducat, es pregunta abans de perdre el formulari; l'avís de les 00:00 només surt quan ningú no ha triat l'hora; la llista enganxada no accepta intervals ni línies enormes, i un any mal escrit es diu a tot arreu.

Especificació: [ENC-170](../plans/millores-2026-12/lot-e.md#enc-170).

## Decisions i perquè
- **La proposta va a l'adreça de la pàgina.** Així funciona sense JavaScript i el que es desa és sempre el que es veu.
- **Dos clics seguits:** el segon troba que les sessions ja hi són i no n'afegeix cap més.
- **Fins a 52 en un cop:** un any de setmanes. Més és un número mal escrit, i cada sessió s'ha de cancel·lar d'una en una.
- **Fora de les dates de l'activitat, avisa i prou** (P-1278).

## Problemes trobats
- El dia del canvi d'hora, les 02:30 no hi són (març) o hi són dues vegades (octubre): es diu quin dia és i no es desa res.

## Després de la revisió
La pantalla deia que tot havia anat bé en dos casos en què no era cert:
- **Hores que no eren les escrites.** Es podia canviar la regla a dalt i desar la proposta d'abans. Ara, amb dates a la pantalla, la regla és un text amb «Canvia la regla», i el missatge final diu quantes sessions, quins dies i a quina hora.
- **Una sèrie diferent es donava per ja desada.** Un segon grup a la mateixa hora i lloc, o la mateixa sèrie fins a les 22:00, no es desaven. Ara també es comparen l'hora final, la pràctica i els instructors.

A més: si no hi ha cap dia lliure, es diu i no hi ha botó de desar; si n'hi ha menys dels demanats, es diu quants. Una prova amb dues peticions alhora comprova el bloqueig, i falla si es treu.

## Com se sap que funciona
`apps/activities/tests/test_series_enc170.py` i, al navegador, `test_sessions_repetides_enc170.py` (teclat, dos clics i sense JavaScript).

## Evidències
- Les dates proposades, [1280 px](captures/2026-12-28_0935_ENC-170-series_dates-proposades-1280.png) i [390 px](captures/2026-12-28_0935_ENC-170-series_dates-proposades-390.png).
  *28/12/2026 09:35 (Europa/Madrid) · local, dades d'exemple · commit b98fe745*

## Termes nous
- Cap.
