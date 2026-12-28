# ENC-138 (c) · Editar qui no és soci i fer-lo soci

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 17:53 | 77e9cbf7 | 4.108 unitàries i 52 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** la fitxa de qui no és soci ja té accions. «Edita les dades» en corregeix les dades i en deixa el valor anterior al registre. «Fes-lo soci» obre l'alta presencial ja omplerta: la persona és la mateixa i no perd cap inscripció ni cap pagament.

## Què s'ha fet
- **«Edita les dades»** ([especificació](../plans/millores-2026-12/lot-c.md#enc-138), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)): el formulari i el servei de la fitxa del soci, amb només els camps que qui edita pot veure.
- **«Fes-lo soci»**: el flux d'alta de sempre, sobre la persona que ja hi és. A l'adreça només hi va el número de la fitxa.
- **«Llicències» i «Titulacions»**, cadascuna amb el permís del seu mòdul.
- **«Butlletí»**: si el rep en aquell correu, quan el butlletí està encès i només amb el permís dels subscriptors.

## Decisions i perquè
- **L'alta no canvia el que la fitxa ja diu.** Si el nom, el document o l'adreça escrits són uns altres, l'alta es rebutja i diu quins. Així ningú no canvia les dades d'una persona sense passar per «Edita les dades», que ho deixa al registre.
- **El que falta es pot deixar buit; el que hi ha no es pot buidar.** Molts no socis no tenen telèfon o cognoms desats, i corregir una adreça no ha d'obligar a inventar-los.
- **La línia del butlletí demana el permís dels subscriptors.** És l'opció més prudent, i la pregunta queda oberta ([P-1279](../decisions/pendents.md)).

## Problemes trobats
- Entre obrir la fitxa i desar, la persona pot passar a ser sòcia o tenir una alta pendent. El servei ho torna a mirar amb la fila bloquejada: porta a la fitxa de soci, o diu que ja n'hi ha una, i mai no en crea una segona. En editar, si l'alta s'aprova just mentre es desa, el canvi es desfà.
- La revisió independent va trobar que uns cognoms escrits a l'alta es perdien si la fitxa no en tenia, i que una segona alta, tot i no crear-se, omplia dades i enviava un altre rebut. Arreglat, amb una prova de cada cosa.

## Com se sap que funciona
- Criteri 3: el nombre de persones no canvia, i la inscripció i el càrrec d'abans són de la mateixa persona quan l'alta s'aprova.
- Criteri 6: el registre té el valor anterior, el nou i qui ho ha canviat.
- Amb la matriu buida, un camp sense permís no surt al formulari; si la petició el porta igualment, no es desa.
- Al navegador: editar, veure el canvi a la fitxa, fer-la sòcia i trobar-hi l'alta pendent.

## Evidències
- La fitxa amb les accions, a [1280 px](captures/2026-12-28_1753_ENC-138c_fitxa-1280.png) i [390 px](captures/2026-12-28_1753_ENC-138c_fitxa-390.png), i l'alta omplerta, a [1280 px](captures/2026-12-28_1753_ENC-138c_alta-1280.png).
  *28/12/2026 17:27 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 77e9cbf7*
- Proves · commit 77e9cbf7 · executades el 28/12/2026 en local (PostgreSQL 16), en tandes: 4.108 unitàries (mòdul de socis, llistat de llicències, previsualitzacions, navegació i subscriptors) i 52 de navegador. Dotze de tipus de soci i d'exempts van fallar per la base compartida de la tanda; repetides soles, passen. La suite sencera la passa el CI.
- Fragment de codi: `apps/members/join.py · commit 77e9cbf7 · 28/12/2026`
  ```python
  elif person is not None:
      person = _check_existing(person, fields)
      created, warning = False, _complete(person, fields, by, request)
  ```

## Termes nous
Cap.
