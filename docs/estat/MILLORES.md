# Estat de la sessió MILLORES (16/12/2026)

Sessió que agafa el document del propietari «Problemes Plataforma CRIS» (16 pàgines, captures de la demo) i en fa les millores que són petites i segures, amb PR petites i el CI com a porta. Les peticions grans o que contradiuen una decisió no es construeixen: són preguntes A a D al tauler (P-1100 a P-1111). Les noves que he afegit jo van marcades amb **NOVA**.

Format de les files: tasca, estat (per fer, en curs, feta, bloquejada), data, PR i nota. Les PR de la sessió porten el títol «MILLORES · …».

**Una advertència sobre la demo que va provar el propietari.** Diverses coses que el document diu que «no hi són» ja són a `master` (per exemple, la safata «Per revisar» amb la revisió d'un pagament, i «Documents de recerca» al menú d'Activitats, T-DX-306). La demo que es va provar sembla anterior a `master`. **NOVA:** convé que la demo digui de quin commit és (vegeu «Per a DISSENY o el PILOT»).

## Tasques de la sessió

| Tasca | Estat | Data | PR | Nota |
|---|---|---|---|---|
| A1 (document p. 1) Inici de sessió: cap menú ni barra lateral a les pantalles d'entrada; qui ja ha entrat va al seu inici | en curs | 16/12/2026 | — | Carril A. `risc:alt` (autenticació). Causa: `login_view` no redirigeix i `base.html` pinta el menú si hi ha una sessió d'administració vàlida |
| A2 (p. 14) «Què has de fer ara»: tota la fila és l'enllaç, amb «Ves-hi» a la dreta | en curs | 16/12/2026 | — | Carril A. `risc:baix` |
| B1 (p. 1) La safata «Per revisar» no mostra els comptadors a 0; si tot és a 0, diu «Res per revisar ara» | en curs | 16/12/2026 | — | Carril B. `risc:baix`. **NOVA** (l'estat «tot al dia») |
| B2 (p. 2) Les files «A revisar» del llistat complet d'intents porten el botó «Revisa» | en curs | 16/12/2026 | — | Carril B. `risc:baix` |
| B3 (p. 3) Botó per registrar un pagament a mà | per fer | — | — | Només si és trivial; si no, és una pregunta (veure l'informe del carril B) |
| C1 (p. 6) «El de l'ajust general»: es diu quin és el valor i hi ha un enllaç a l'ajust | en curs | 16/12/2026 | — | Carril C. `risc:baix`. El ressaltat de l'ajust és per a DISSENY |
| C2 (p. 5) Participants: el nom enllaça a la fitxa del soci, només amb el permís que ja la protegeix | en curs | 16/12/2026 | — | Carril C. El pop-up és un pas posterior |
| C3 (p. 6) Títol automàtic amb el nivell i el lloc si el nom és buit | en curs | 16/12/2026 | — | Carril C |
| C4 (p. 15) Dades de demostració riques i llistat de comptes de demostració (tot inventat) | en curs | 16/12/2026 | — | Carril C |

## Ja fet a `master` (no s'ha de fer res)

| Petició | On és |
|---|---|
| Revisar un pagament amb context (esperat i notificat, nota, «Marca com a pagat» amb M14) | P0-6b, `templates/payments/review_close.html` |
| Afegir un document de recerca i entrada al menú | T-DX-306 (#782) |
| Una fitxa d'activitat única amb sessions i programa editables | T-M02-06a i c1 a c4 |
| Les pàgines i les fotos de cris1954.cat | decisions 106 i 107, `apps/website/initial_pages.json` (carregades com a esborrany; la portada és darrere d'un interruptor apagat) |

## Preguntes al propietari (tauler, A a D amb recomanació)

| ID | Pregunta | Recomanació |
|---|---|---|
| P-1100 | Preu per sortida: al lloc o al centre | A: tres nivells (activitat, lloc, centre) |
| P-1101 | Instructor obligatori a cada curs | A: per publicar |
| P-1102 | Llocs: ubicació, centre nou al moment, camps no obligatoris | A |
| P-1103 | Nivells en llista i requisits acumulables | A |
| P-1104 | Acceptar els requisits que falten a un participant | A |
| P-1105 | Titulacions que declara el soci i homologació manual | A |
| P-1106 | El soci es dona de baixa d'una activitat | A |
| P-1107 | Crear comptes d'administrador des de l'app | A (contrasenya temporal generada) |
| P-1108 | Llistat de persones sense fitxa de soci | A |
| P-1109 | L'editor de pàgines: nivell «WordPress» | A (carrusel i mapa sense tercers) |
| P-1110 | Una web ja viva a la demo i d'on surten les fotos | A (només demo i staging) |
| P-1111 | Què es registra d'una sortida de medi ambient | A |

## Per a DISSENY o el PILOT (no ho he tocat: són fitxers d'altres sessions)

- La matriu de permisos: que una cel·la amb «Sí» tingui un color o una caixa diferent (i una icona, perquè el color sol no és accessible). Document p. 12. Fitxers de la #800.
- L'inici d'administració: els enllaços en llista com a botons i la targeta «Aparença» fora del final de la pàgina (la T-DX-05b la va posar a l'inici). Document p. 4. Decisió del propietari del 16/11.
- Ressaltar l'element al qual duu un avís o un enllaç («highlight»), amb una peça nova al sistema de disseny. Document p. 1 i p. 6.
- El menú del carnet a l'àrea de soci amb un sol element («Demana un carnet nou»): que surti directament. Document p. 15. Fitxer `_ramillete.html`.
- **NOVA:** una marca de versió a la demo («commit i data de la desplegada») perquè qui prova sàpiga si veu l'última versió.

## Queda per a la següent volta (sense preguntes; reversible)

- Altes pendents: una fitxa de detall amb tota la informació de la sol·licitud (p. 11).
- Quotes i impagats: el nom del soci com a enllaç a la fitxa (p. 9). Conciliació: enllaç a la importació de l'extracte (p. 10). Comptes i saldos: enllaç per compte als moviments (p. 9).
- Calendari d'ajuts: les pantalles que falten del 09 (alta de convocatòria, fitxa amb documents, accions i estat; p. 10). El model i els serveis ja existeixen; és una tasca gran i els fitxers són privats i xifrats (`risc:alt`).
- **NOVA:** que l'«Inici» de l'administració i el de l'àrea de socis usin el mateix patró «fila sencera + Ves-hi» que A2.
