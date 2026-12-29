# ENC-143 · «Cursos», «Activitats» i «Reforços»: els llistats (la part de servidor)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 05:11 | c2ccbd0a | 2.551 unitàries i 68 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** els cursos i les activitats ja no comparteixen llistat, i els reforços per resoldre tenen el seu. Cada pantalla torna al llistat bo i el marca al menú. Els enllaços que algú tingués desats continuen portant on toca, i cap permís no canvia.

## Què s'ha fet
- **Dues adreces noves:** `activitats/cursos/` i `activitats/reforc/`. `activitats/` es queda per a les activitats. Els dos llistats són la mateixa vista i la mateixa plantilla, una per classe.
- **«Tipus»**, a la columna, al filtre i a l'ordre. D'una activitat és el tipus de sortida; d'un curs, la fitxa del catàleg. També s'hi troben els desactivats.
- **«Reforços»** era un filtre del llistat. Ara diu quantes propostes té cada curs. Amb AC11 surten tots; amb AC10b, els que fa l'instructor, que són els que ja podia obrir.
- **El menú sap la classe** a totes les pantalles d'una activitat, també a les de material i de marge: ho posa `apps/activities/middleware.py`, i cap vista no ho ha de recordar.
- **El dashboard:** «Places lliures» i «Poca ocupació» sumen cursos i activitats. Ara enllacen als dos llistats, cadascun amb els seus.

Encàrrec: [ENC-143](../plans/millores-2026-12/lot-e.md#enc-143), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md). El menú és a [ENC-143](ENC-143.md).

## Decisions i perquè
- **Una adreça antiga redirigeix** (`?classe=course`, `?estat=reforc`) i conserva els altres filtres. Així no cal mantenir el filtre «Classe», que ja no té sentit.
- **La consulta de la classe només es fa si el menú la demana**, i no diu res de si l'activitat es pot veure: el permís el comprova cada vista, com sempre.
- **El correu amb el programa** deia que la fitxa era a «Cursos i sortides». Ara diu «a la web del club», que val sigui quin sigui el nom del llistat públic.

## Problemes trobats
- **Una xifra del dashboard hauria deixat de quadrar amb el seu llistat** en separar-los, sense cap error. Una prova nova segueix els dos enllaços i en suma les files.

## Seguretat i privacitat
«Cursos» i «Activitats» demanen AC7; «Reforços», AC11 o AC10b; sense, «no trobat». A «Reforços» no hi surt cap alumne ni cap motiu. El text que es busca no va mai a l'adreça.

## Com se sap que funciona
`test_llistats_cursos_activitats_enc143.py`, `test_xifres_al_llistat_enc129.py`, les proves del menú i, al navegador, `test_activitats_admin.py` i `test_passar_llista.py`.

## Què queda
El botó «Activitat nova» del dibuix és de l'ENC-142 (b). La plataforma no té cerca global ni exportació d'aquests llistats: no hi havia res per adaptar.

## Captures
![Cursos, 1280 px](captures/2026-12-29_0511_ENC-143_cursos-1280.png)
![Cursos, 390 px](captures/2026-12-29_0511_ENC-143_cursos-390.png)
![Activitats, 1280 px](captures/2026-12-29_0511_ENC-143_activitats-1280.png)
![Activitats, 390 px](captures/2026-12-29_0511_ENC-143_activitats-390.png)
![Reforços, 1280 px](captures/2026-12-29_0511_ENC-143_reforcos-1280.png)

*29/12/2026 05:11 (Europa/Madrid) · local, dades inventades · commit c2ccbd0a*
