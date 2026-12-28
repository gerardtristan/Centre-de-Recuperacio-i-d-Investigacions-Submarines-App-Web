# ENC-170 (a2) · El camp de data amb el calendari

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 22:05 | 8aef58d2 | 212 unitàries i 22 e2e (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** en triar la data d'una activitat o d'una sessió, un calendari ensenya els caps de setmana, els festius, els dies que el club tanca i el que ja hi ha programat. La data també es pot continuar escrivint.

## Què s'ha fet
- **Un sol camp de data** (`apps/core/dates.py`), a les dates d'una activitat i de cada sessió. A sota, la data en paraules; sota la data límit, també quants dies són abans de l'inici.
- **«Obre el calendari»:** es tria amb el ratolí o amb el teclat (fletxes, Inici, Fi, Re Pàg, Av Pàg i Retorn). Al mòbil surt el selector del telèfon.
- **El que hi ha programat:** només el que el compte pot veure. De la resta no se'n diu ni que hi sigui.

Especificació: [ENC-170](../plans/millores-2026-12/lot-e.md#enc-170), amb la llista dels formularis que encara no el tenen.

## Decisions i perquè
- **El camp és el del navegador.** Així funciona sense JavaScript i al mòbil sense fer res més.
- **Els terminis només s'ensenyen.** Cap càlcul no ha canviat. Si han de ser «N dies abans», és la P-1277.

## Problemes trobats
- En una finestra estreta, la graella de botons no hi cabia: allà l'enllaç obre el mes en una pestanya, per consultar-lo.

## Com se sap que funciona
A `apps/activities/tests/test_camp_de_data_enc170.py` (què veu cada rol, el mes, els terminis) i, al navegador, `test_camp_de_data_enc170.py` (ratolí, teclat, sense JavaScript i mòbil).

## Evidències
- El calendari obert, [1280 px](captures/2026-12-27_2205_ENC-170-camp_calendari-obert-1280.png); el formulari, [390 px](captures/2026-12-27_2205_ENC-170-camp_formulari-390.png); el mes sense JavaScript, [390 px](captures/2026-12-27_2205_ENC-170-camp_mes-sense-javascript-390.png).
  *27/12/2026 22:05 (Europa/Madrid) · local, dades d'exemple · commit 8aef58d2*

## Termes nous
- Cap.
