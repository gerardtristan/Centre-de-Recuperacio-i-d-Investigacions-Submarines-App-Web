# Dades de demostració: comptes i persones inventades

**Per a qui és:** qui prova la plataforma en local o a l'entorn de proves (la junta, la secretaria, el tresorer, qui revisa). **Estat:** guia de la sessió MILLORES (16/12/2026), segons les decisions [090](../decisions/090-respostes-del-propietari-del-13-11-entorn-de-proves-i-branques-de-nit.md) i [099](../decisions/099-servidor-de-proves-al-portatil.md).

Tot és **inventat**: noms de fauna marina, passaports `PROVA…`, correus `@example.org` (un domini reservat: no arriba a ningú), telèfons `+34 600 000 …` i cap IBAN. Mai en producció.

## Els dos conjunts
- **El de proves** (aquesta guia): `python manage.py seed_demo_data`. Pocs casos, un de cada, per a les proves automàtiques i les captures.
- **Un any de vida del club**: `python manage.py seed_demo_data --conjunt any`. Socis, quotes, cursos, sortides, material i diners de setembre del 2025 fins avui, amb les dades de [dades-demo-any.md](dades-demo-any.md). La contrasenya de tots els comptes surt de la variable `DEMO_PASSWORD`; sense la variable, val la de sempre.

Una base només en pot tenir un.

## Com es carreguen
- L'ordre és `python manage.py seed_demo_data` (llavor 1954, sempre les mateixes dades). Només corre en local o a l'entorn de proves, amb una base de dades **buida**; si no, es nega i no crea res.
- Al final, l'ordre escriu aquests mateixos comptes per pantalla.

## Contrasenya
Tots els comptes (d'administració i personals) fan servir la contrasenya de proves única: `contrasenya-de-proves-1954`.

L'administració demana, a més, un codi de doble factor. En local, el secret de prova el diu l'ordre en acabar (és públic, no protegeix res); a l'entorn de proves és el del servidor.

## Comptes d'administració
Entrada: `/gestio/entrar/`, amb el nom d'usuari.

| Nom d'usuari | Rol | Per provar |
|---|---|---|
| `admin-demo` | Administrador | Permisos, ajustos, tot |
| `secretaria-demo` | Secretaria | Altes, socis, titulacions |
| `tresorer-demo` | Tresorer | Quotes, remeses, conciliació |
| `president-demo` | President | Vista de la junta (sense usuaris ni permisos) |
| `instructor-demo` | Instructor (és soci i té llicència tècnica) | Llistes, avaluacions, resultats |
| `cursos-demo` | Responsable de cursos i sortides | Catàleg, activitats, inscripcions |

## Comptes personals (socis amb compte)
Entrada: `/entrar/`, amb el correu.

| Correu | Qui és | Estat |
|---|---|---|
| `ple.dret.pagat@example.org` | Pau Llobarro Prova | Ple dret pagat, carnet vàlid |
| `exempt.edat@example.org` | Biel Sard Prova | 14 anys, compte propi |
| `importat.declarada@example.org` | Ferran Rap Cluber | Importat de Cluber, caducitat declarada |
| `canvi.pendent@example.org` | Clara Dorada Prova | Canvi a ple dret pendent |
| `suplement.pendent@example.org` | Oriol Serrà Prova | Canvi aprovat, suplement pendent |
| `suplement.vencut@example.org` | Jordi Corball Prova | Canvi aprovat, suplement vençut |
| `baixa.pendent@example.org` | Arnau Sard Prova | Baixa pendent |
| `mandat.caducat@example.org` | Gina Serrà Mandat | Mandat caducat |
| `mandat.revocat@example.org` | Iu Donzella Mandat | Mandat revocat |
| `remesa.reintent@example.org` | Txell Llobarro Remesa | Remesa amb reintent |
| `remesa.mandat.bloquejat@example.org` | Martí Pop Remesa | Mandat bloquejat |
| `remesa.sense.correu@example.org` | Quim Rap Remesa | Soci pendent, sense correu a la fitxa |
| `aina.escorpora@example.org` | Aina Escórpora | Ple dret actiu |
| `roger.molva@example.org` | Roger Molva | Ple dret actiu |
| `berta.sipia@example.org` | Berta Sípia | Ple dret actiu |
| `eloi.orada@example.org` | Eloi Orada | Simpatitzant actiu |

## Persones i socis sense compte
No poden entrar, però surten a les llistes, les fitxes i les inscripcions. Tots tenen el correu `nom.cognom@example.org` (sense accents).

| Grup | Qui |
|---|---|
| Socis actius | Laia Mero Prova (simpatitzant, `simpatitzant.pagat@…`), Marta Rap Prova (impagat, `impagat@…`), Anna Pop Prova (baixa programada), Mia Donzella Prova (10 anys, sense correu propi), Pol Pop Prova (16 anys, sense correu propi), Quim Rajada, Mireia Gerret, Carlota Cavallot, Nil Alatxa, Marc Clòtxina, Jana Bonítol (simpatitzant), Ramon Aranya, Pere Sargo, Lluc Esparrall |
| Importats de Cluber | Núria Corball Cluber (llicència amb caducitat desconeguda) |
| Socis pendents (quota sense pagar) | Gal·la Moll, Dani Sorell |
| Socis impagats (quota retornada) | Rut Mòlla, Hug Garota |
| Socis de baixa | Joan Dorada Baixa, Teo Tonyina, Alba Castanyola |
| Altes pendents d'aprovar | Ona Llobarro Pendent (`alta.adult@…`), Èric Mero Pendent (menor, sense correu propi) |
| No socis (es poden inscriure com a convidats) | Lia Escurçana, Nuri Gambeta, Orestes Capellà, Sira Verat |
| Persones de la llavor (amb quota de prova, sense fitxa de soci) | Biel Mero, Núria Pop, Marta Dorada, Clara Pop, Clara Donzella, Núria Rap, Arnau Dorada, Jordi Llobarro, Oriol Pop, Pau Dorada, Laia Llobarro, Clara Rap |

## Titulacions i catàleg
- Dues agències inventades i cinc nivells (1, 2 i 3 estrelles i dos d'una altra agència), tres cursos «Bussejador … (prova)» i especialitats al catàleg.
- Titulacions declarades i importades de socis i d'alguna persona que no ho és: unes verificades i d'altres per verificar (secretaria, «Titulacions…» a la fitxa).
- Llocs de sortida i d'entrenament amb noms genèrics i preu, i un tipus de sortida nou («Bateig de mar»).

## Activitats
Totes porten «(prova)» al títol; les dates són relatives al dia que es carrega l'ordre.

| Tipus | Estats que hi ha |
|---|---|
| Sortides d'immersió | oberta, plena amb llista d'espera, tancada a inscripcions, en esborrany, cancel·lada i feta |
| Sèniors, jornada oberta i bateig de mar | oberta (la jornada i el bateig, amb convidats que no són socis) |
| Medi ambient | dues sortides fetes amb els resultats (residus i espècies, inventats) |
| Curs de Bussejador 1 estrella | un acabat (alumnes avaluats, tres aptes amb certificat i titulació del club, i un no apte) i un d'obert amb llista d'espera |
| Curs de Bussejador 2 estrelles | en marxa |
| Curs de Bussejador 3 estrelles | en esborrany |
| Especialitats | una oberta (orientació) i una cancel·lada (fotografia) |

Les inscripcions són d'uns quants socis actius, uns amb el pagament fet i d'altres pendents.

## Web pública
L'ordre deixa la web **viva** (R18-14, P-1110, decisions [106](../decisions/106-editor-visual-de-la-web-publica.md), [107](../decisions/107-fotos-reals-del-club-per-a-plantilles-mostres-i-captures.md) i 126, del 18/12/2026), però **només a la demo i a l'entorn de proves**:
- **Pàgines publicades:** les pàgines inicials de cris1954.cat (Inici, Formació, Galeria d'activitats, Galeria, Avís legal i Política de galetes), amb el seu menú i les fotos que ja són al repositori amb el seu permís (`static/img/web/cris1954/`, decisió 107). Cap foto nova ni cap carpeta personal. Si una pàgina no es pot publicar (per exemple, falta una foto), es queda en esborrany i l'ordre ho diu al final.
- **Dos interruptors:** `website.public_home_enabled` (la portada) i `website.public_images_enabled` (les fotos, [P-1130](../decisions/pendents.md) B, decisió 130) passen a «Sí», amb registre d'activitat i la nota «Pàgines inicials de la demostració». Qui no ha entrat veu la portada a `/`, amb les fotos del club que ja són al repositori i cap altra. Cap altre interruptor no canvia: YouTube, el butlletí, el contacte i el flux de revisió continuen apagats, i es canvien des de l'app (Ajustos).
- **Contacte, butlletí i subscripcions:** com abans (missatges en cada estat, tres subscripcions i un butlletí en esborrany), tot inventat.
- **Producció:** l'ordre es nega a córrer fora de desenvolupament amb `DEBUG` o de l'entorn de proves, i el pas de la web torna a comprovar-ho: a producció no publica cap pàgina ni encén cap interruptor.

## Què no fa
- No omple cap ajust amb valors reals del club: els ajustos queden amb els valors inicials i es canvien des de l'app (amb registre). L'única excepció són la portada i les fotos de la web pública (només a la demo i al staging, vegeu dalt).
- No encén cap altre interruptor.
