# Lot B. Avisos i dashboard

**Què s'hi guanya:** la safata només ensenya el que falta fer, i cada xifra del dashboard és exacta i porta al llistat d'on surt.
**Peticions:** B1 a B3 · **Respostes:** 1 = A · **Depèn de:** l'ENC-129, dels llistats del lot A.

<a id="enc-127"></a>
## ENC-127 · Treure els avisos llegits · PILOT · S · `risc:alt`

![Proposta: la safata amb «Treu»](../../../design/wireframes/millores-2026-12/b1.png)

- **Què cal fer:** a cada avís llegit, «Treu»; a dalt, «Treu tots els llegits». S'esborren de veritat. L'avís «Dades antigues que cal mirar», que mirava la safata per no repetir-se, passa a mirar el registre d'activitat.
- **On:** `apps/core/notices.py`, `apps/core/views/notices.py`, `templates/core/avisos.html` i `apps/core/locked_data.py` (`notify_kept`). Val per a l'administració i per a l'àrea del soci, que comparteixen la vista.
- **Configurable:** `core.notices_keep_read_days` (0 = no se'n treu cap sol; fins a 365): la tasca diària treu els llegits de fa més dies.
- **Criteris d'acceptació:** (1) un avís no llegit no es pot treure; (2) l'avís d'un altre compte respon «no trobat»; (3) «Treu tots els llegits» només toca els que la pàgina ensenyava, com «Marca-ho tot com a llegit»; (4) el comptador del menú no canvia; (5) amb 0 dies, la tasca no esborra res.

<a id="enc-128"></a>
## ENC-128 · Xifres exactes al dashboard · PILOT · M · `risc:alt` (privacitat)

- **Què cal fer:** qui té DB1 (`dashboard.view`) veu totes les xifres exactes. Qui no el té no veu ni l'entrada del menú ni la pàgina, com ara. Desapareixen «menys de N», l'arrodoniment «≈» i l'ocultació d'una segona cel·la.
- **On:** `apps/dashboard/privacy.py` (es retira), `panels.py`, la plantilla i els ajustos `dashboard.min_group_size` i `dashboard.total_rounding_step`, que es retiren amb una migració reversible.
- **Regla del pla (RN-M08-02), text nou:** «**Xifres exactes.** Qui pot veure el dashboard (DB1) hi veu els recomptes exactes, també els petits. El dashboard no mostra cap nom, i el detall demana el permís del seu mòdul (RN-M08-05). Substitueix el llindar de grups petits i l'arrodoniment (P-487, P-644 i P-847; decisió 134).» També canvia la CA-M08-03.
- **Criteris d'acceptació:** (1) amb un sol impagat, diu «1»; (2) el total és la suma exacta del desglossament, també a la taula alternativa del gràfic; (3) sense DB1, l'adreça respon «no trobat» i el menú no la porta; (4) cap bloc no ensenya cap nom.
- **Avís:** un recompte d'una sola persona la pot identificar. Per això DB1 només s'ha de donar a qui li calgui; avui el tenen vuit rols, i es treu a la matriu sense programar res.

<a id="enc-129"></a>
## ENC-129 · Cada xifra porta al seu llistat, ja filtrat · PILOT · M · `risc:mitja` · després de l'ENC-120 i l'ENC-121

![Proposta: cada xifra enllaça al seu llistat](../../../design/wireframes/millores-2026-12/b2.png)

- **Què cal fer:** cada `Indicator` porta, a més de `detail_route`, els filtres que reprodueixen el seu càlcul per al període triat.
- **On:** `apps/dashboard/details.py` (nou: els filtres i l'enllaç de cada compte), `indicators.py` i els llistats de destí, que resolen el filtre amb la mateixa consulta que la xifra.

| Indicador | Destí i filtre | Permís del destí |
|---|---|---|
| Socis actius, sols i per tipus | Llistat de socis: estat actiu | P4 |
| Altes del període | Llistat de socis: data d'alta, del primer dia del període a avui | P4 sencer (el «Cons.» no filtra per data) |
| Socis impagats | Quotes i impagats: estat impagat | P10 |
| Llicències per renovar | Llicències: estat «Per renovar»; amb C6, la que caduca abans primer | LC4 |
| Places lliures | Activitats: obertes, «Places a les properes: amb places lliures». El resum del llistat diu quantes activitats i quantes places | AC7 |
| Poca ocupació | Activitats: obertes, «Places a les properes: amb poca ocupació» | AC7 |
| Material per revisar | Revisions: ja només ensenya les vençudes o dins de l'avís | MT11 |
| Ajuts que tanquen aviat | Calendari dels ajuts, dins del tram d'avís (`?tram=avis`) | AJ3 |
| Ingressos i despeses per departament | Un enllaç per departament a l'informe, amb el període. Els ingressos són la suma de les línies «Ajuts» i «Altres ingressos» | MG8 |
| Despeses sense factura, nombre i import | El seu llistat, amb la data de la factura dins del període | MG2 |
| Missatges de contacte pendents | La safata, estat «Nou» | WP5, i que li arribin tots els pendents |

- **Sense filtre, com fins ara («Veure el detall»):** els percentatges, les altes i baixes per mes, les inscripcions per setmana, el material en ús, els ajuts concedits, els mandats i els saldos. No són el nombre de files de cap llistat.
- **Quan no hi ha enllaç encara que hi hagi el permís:** si el compte trobaria un altre nombre. Passa amb un pendent d'un motiu que no li arriba, i amb una alta del període d'una persona anonimitzada, que compta però no surt a cap llistat.
- **Criteris d'acceptació:** (1) una prova per indicador: el total del destí és la xifra del bloc; (2) sense el permís del destí, la xifra surt sense enllaç (RN-M08-05); (3) si l'indicador és d'un dia passat i el llistat només sap l'estat d'avui, l'enllaç no surt i el bloc diu «Xifra del dd/mm/aaaa», perquè no portaria a la mateixa xifra. Tots els períodes contenen avui (P-641): només passa amb una xifra desada a la memòria cau abans de mitjanit; (4) l'enllaç no porta cap dada personal.
- **Substitueix** la resposta A de la P-661 (l'enllaç, sense període).
- **En dues PR:** (a) socis, quotes, llicències, material i missatges; (b) places, poca ocupació, ajuts, departaments i despeses sense factura.

<a id="enc-173"></a>
## ENC-173 · Quant triga cada tràmit (Lapso) · PILOT i DISSENY · M · `risc:mitja` · després de l'ENC-129

- **Què cal fer:** un bloc del dashboard que diu on s'encallen les coses. Per a cada tràmit, el temps habitual (la mediana), el dels més lents (el 10 % que més triga) i quina etapa ho frena. En clicar-ne una, com es reparteixen i l'enllaç als que encara estan oberts.

| Tràmit | Etapes, amb dates que ja es desen |
|---|---|
| Alta de soci | Sol·licitud, aprovació, pagament confirmat |
| Llicència | Demanada, tramitada, tancada |
| Homologació | Demanada, enviada a la federació, resolta |
| Cobrament | Càrrec creat, pagat |
| Baixa d'una activitat | Demanada, resolta |

- **On:** `apps/dashboard/indicators.py`, amb un servei de lectura a cada mòdul. Cap dada nova.
- **Configurable:** `dashboard.duration_min_cases` (5): amb menys casos, diu «Encara n'hi ha pocs» i no fa cap mitjana.
- **Permís:** DB1. El bloc no porta cap nom; el detall demana el permís del seu mòdul (RN-M08-05).
- **Criteris d'acceptació:** (1) la mediana i els lents surten bé amb una taula de casos coneguda; (2) un tràmit obert no compta com a acabat, i surt a part; (3) els dies es compten en l'hora del club; (4) el gràfic té la taula equivalent; (5) una etapa saltada no dona temps negatius.
