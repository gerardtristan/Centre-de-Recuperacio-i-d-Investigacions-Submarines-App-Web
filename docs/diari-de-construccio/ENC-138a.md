# ENC-138 (a) · El llistat de no socis i els permisos de la seva fitxa

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 15:27 | 7ee43e1f | 5.174 unitàries i 17 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** la secretaria ja pot veure qui fa servir el club sense ser-ne soci: alumnes, assistents i llicències d'un dia. El llistat diu quan es va donar d'alta cada persona i què té per pagar, i s'hi pot buscar, filtrar i ordenar com al de socis. També queda fet el permís del telèfon i l'adreça, que farà servir la fitxa.

## Què s'ha fet
- **El llistat, amb el patró comú** ([especificació](../plans/millores-2026-12/lot-c.md#enc-138), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)): nom, correu, data d'alta i pagaments. Es busca pel nom o el correu, i es filtra per pagaments, per data d'alta i per qui no té compte.
- **P24 passa a dir «No socis: llistat i fitxa»** i el té també la secretaria.
- **P25, nou: «Telèfon i adreça dels no socis».** Secretaria i administrador, tot; responsable de cursos, només de qui és a les seves activitats.
- **L'adreça antiga del llistat porta a la nova.**
- **La regla [RN-M01-109](../planning.md#M01-7-regles)** té el text nou.

## Decisions i perquè
- **Les activitats surten del llistat.** L'especificació no les hi posa, i a la fitxa del soci demanen els seus permisos (AC7 i AC8). Aniran a la fitxa, a la part (b).
- **«Sense compte» vol dir el mateix que a «Enllaços de convidat»:** una persona activa sense cap compte personal. Una prova compara les dues pantalles.
- **Un càrrec retornat també compta com a pendent**, perquè s'ha de tornar a pagar.
- **La migració no toca cap permís que algú ja hagi donat.** Només crea els que no hi són, i desfer-la només treu els que va crear.

## Problemes trobats
- La imatge i el text de l'especificació no deien el mateix: la imatge porta una columna d'activitats i un botó «Crea un usuari». Mana el text, i s'ha apuntat a l'especificació.
- La primera prova dels imports posava un càrrec com a anul·lat directament, i la base de dades ho va rebutjar perquè li faltava el motiu. La prova l'anul·la ara amb el servei de sempre.

## Com se sap que funciona
- Cada rol: entren la secretaria, el tresorer i l'administrador; la resta rep «no trobat», també a l'adreça antiga.
- El llistat no porta mai el document, la data de naixement, el telèfon ni l'adreça.
- Una persona anonimitzada surt amb la referència, sense correu, i cap cerca no la troba.
- Un text posat a l'adreça no busca res: la cerca només va per formulari.
- El llistat fa les mateixes consultes amb una persona que amb nou.

## Evidències
- El llistat, vist per la secretaria, a [1280 px](captures/2026-12-28_1524_ENC-138a_no-socis-1280.png) i [390 px](captures/2026-12-28_1524_ENC-138a_no-socis-390.png).
  *28/12/2026 15:24 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 7ee43e1f*
- Sortida de proves · commit 7ee43e1f · executada el 28/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (permisos, rutes, navegació, llistats i les proves del llistat)
  5174 passed
  $ pytest -m e2e (la del llistat, accessibilitat, menú, navegació i el conjunt mínim)
  17 passed
  ```
- Fragment de codi: `apps/members/views/admin_non_members.py · commit 7ee43e1f · 28/12/2026`
  ```python
  if data.get("sense_compte"):  # els mateixos que a «Enllaços de convidat» (`guest_links`)
      personal = Account.objects.filter(person=OuterRef("pk"), kind=Account.Kind.PERSONAL)
      people = people.filter(~Exists(personal), status=Person.Status.ACTIVE)
  ```

## Termes nous
Cap.
