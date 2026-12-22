# DEMO-ANY-2 · Un any de dades de demostració: els comptes, els socis i els preus del primer dia

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:36 | 9e8dcf2b i 46c53f8d | 7 unitàries noves | [A comprovar] |

**En tres línies:** el conjunt «any» ja té gent. L'1 de setembre del 2025 s'obren els dotze comptes d'administració, s'importen els quaranta socis de l'antic programa i queden publicats els textos legals, els departaments i els preus de les llicències. Tot el que ve després (cursos, sortides, quotes) es construeix damunt d'aquestes persones.

## Què s'ha fet
- **Els dotze comptes d'administració** de l'apartat 2, amb el rol, el doble factor de proves i la contrasenya de la càrrega.
- **Els quaranta socis d'abans de l'1/09/2025**, importats amb la data d'alta i la d'última renovació del document, i 38 comptes personals amb el correu verificat i les polítiques acceptades.
- **Les tretze persones que no són sòcies** (l'apartat 7 i la Sònia, la mare de la G12).
- **Els nivells i les titulacions** que no surten de cap curs del club, verificades per la secretaria.
- **Departaments, centres de cost, preus de les llicències i textos legals**, vàlids des del primer dia.

## Decisions i perquè
- **Els importats fan servir el mateix ajudant que les dades de proves d'ara**, que escriu el mateix que la importació real. La importació definitiva és darrere d'un interruptor de seguretat, i la persona del primer administrador ha d'existir abans.
- **Les quotes «Anterior a l'any de demostració» són només una data**: la d'última renovació. No creen cap càrrec, com a la importació de debò.
- **L'ordre dels nivells va de deu en deu.** És únic a tota la llista: així els de PADI queden just després de l'equivalent de la FECDAS i en compleixen els requisits.

## Problemes trobats
- L'ajust de la primera llicència no el pot canviar l'administrador: la càrrega fallava. Ara el tria el tresorer, que és qui té el permís.

## Com se sap que funciona
- La prova carrega el dia sencer i comprova comptes, rols, dates d'alta, carnets, consentiments, titulacions i preus, i que tot el registre d'activitat porta la data de l'1/09/2025.
- Les proves dels conjunts de dades que ja hi havia continuen en verd.

## Evidències
- Sortida de proves · commit 46c53f8d · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/members/tests/test_demo_year.py
  7 passed
  $ pytest -q apps/core/tests/test_demo_year.py (i les proves de seed_demo_data i demo_data)
  68 passed
  ```

## Termes nous
- Cap.
