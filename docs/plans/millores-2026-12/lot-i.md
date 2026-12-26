# Lot I. Recursos de Moxen

**Què s'hi guanya:** que es notin. Els 38 recursos són al repositori, però 9 només surten en pantalles en construcció, 5 enlloc, i la resta han perdut el gest que els feia reconeixibles.
**Petició:** I1 i la llista del propietari del 26/12/2026 · **Respostes:** 14 = A (estructura i gest) · **Depèn de:** cada recurs va amb la pantalla del seu lot; no hi ha cap PR que «posi recursos» sola.

<a id="enc-157"></a>
## ENC-157 · Estructura i gest · DISSENY · M la base, i S per recurs · `risc:mitja`

- **Què cal fer, un cop:**
  1. Canviar la regla D20 a [`design-system.md`](../../design-system.md): «Oleaje és l'única animació contínua. Un recurs pot tenir el seu **gest**: un moviment curt (fins a 600 ms), una sola vegada, que respon a una acció o ensenya un canvi. Amb `prefers-reduced-motion` no n'hi ha. Cap gest retarda una acció (decisió 134).»
  2. Una pantalla de comparació a «En construcció» (DX1): a l'esquerra, una captura de l'original; a la dreta, el nostre, funcionant.
- **Per a cada recurs:** la tasca no es tanca fins que el propietari l'ha vist a la comparació i ha dit que sí. Fins ara es comprovava que la peça hi fos, no que s'hi assemblés.

| Recurs | Gest | On | Lot |
|---|---|---|---|
| **Solapas** | La pestanya creix en obrir-se i les altres li fan lloc en arrossegar | Barra de pestanyes | H (ENC-155) |
| **Tramite** | La línia s'omple fins al pas nou | Homologació i intent de pagament | D (ENC-135) i G (ENC-131) |
| **Teletipo** | La fila activa llisca amb el teclat | Cerca global i llistats | H (ENC-153) |
| Recoveco | La secció s'obre amb el contingut que baixa | Seccions de les fitxes | A (ENC-119) |
| Parrilla | Els veïns s'aparten | Dreceres i blocs del dashboard | H (ENC-154) i B |
| Averia | La pregunta següent surt segons la resposta | Crear una activitat | E (ENC-142) |
| Camilla i Comanda | El resum s'omple a mesura que es tria | Inscripció presencial i material | E (ENC-144) i F (ENC-148) |
| Marcador | La cinta cau i es queda | Guardar una activitat | ENC-167 |
| Cartola i Gastos | Les barres i l'anell es dibuixen un cop | Pendents i finances per àmbit | ENC-166 |
| Horario, Reasigna, Asueto i Solape | La sessió vola cap a qui la fa; els xocs es cusen | Calendari de l'administració | ENC-165 |
| Probador, Expositor, Fototeca i Pregon | La vista prèvia canvia en triar | Editor de pàgines | J |

- **Els tres primers:** Solapas, Tramite i Teletipo, perquè són a les pantalles de cada dia. El propietari ens deixa la tria.
- **Límits:** cap codi carregat des de fora, cap dada personal al navegador, els colors i la lletra del C.R.I.S., i el contrast comprovat. Autentico i Emisor calculen al servidor.
- **Criteris d'acceptació:** (1) amb el moviment reduït, la pantalla fa el mateix sense moure's; (2) cap gest passa de 600 ms ni bloqueja un clic; (3) la comparació hi és per a cada recurs de la taula que es doni per fet; (4) el propietari els veu amb el compte d'administrador (DX1, ENC-130).

## On va cada recurs

El que va demanar el propietari per a cada un (16/11 i 26/12/2026), com està avui i qui ho porta endavant. «Ja hi és» vol dir que la pantalla funciona; el gest hi arriba amb l'ENC-157.

| Recurs | Per a què el vol | Avui | Qui ho fa |
|---|---|---|---|
| Solapas | Navegar per l'administració sense perdre on eres | Només a les fitxes | ENC-155 i 156 |
| Reasigna · Asueto · Solape | El calendari de l'administració: canviar qui dona una sessió, el detall d'un dia, els xocs | En construcció; Solape, enlloc | ENC-165 |
| Horario | El calendari de tothom, també dels socis | Ja hi és, a «Les meves activitats» | ENC-165 (administració) |
| Cartola | Les dates dels pagaments | En construcció | ENC-166 |
| Gastos | Ingressos, costos i benefici, triant l'àmbit (les sortides de Minka, un curs) | En construcció; l'anell ja surt al marge i a les despeses | ENC-166 |
| Marcador | Guardar una activitat, soci o no | En construcció | ENC-167 |
| Antefirma | Les signatures de correu de la junta i del club | En construcció | ENC-168 |
| Autentico | Validar pagaments, socis i sol·licituds | Ja hi és, al carnet | El segell, en aprovar una alta (ENC-136) i en confirmar un pagament (ENC-131) |
| Averia | Publicar activitats | En construcció | ENC-142 |
| Camilla · Comanda | Apuntar-se i pagar | Els passos hi són, el disseny no | ENC-144 i 148 |
| Tramite · Deposito | La part de pagament i les transferències | Ja hi són | ENC-131 i 135 |
| Vigencia | El temps que queda de llicències i quotes | Ja hi és | ENC-157 |
| Emisor | Factures | El segell ja surt al rebut | Amb les factures (09) |
| Recoveco | Preguntes freqüents | Ja hi és | ENC-119 (fitxes) |
| Errata | Un camp que falta o és erroni | Ja hi és, a tots els formularis | ENC-157 |
| Avisador | Permisos «veure» i «veure i editar» | Ja hi és | ENC-157 |
| Baliza · Apoderado | Notificacions i verificacions | Ja hi són, a la safata d'avisos | ENC-127 |
| Parrilla | Dashboard configurable | Ja hi és | ENC-154 (dreceres) |
| Ramillete · Oleaje · Eclipse · Duermevela | La barra del soci, la portada i el tema clar o fosc | Ja hi són | ENC-157 |
| Convite | Entrar a una activitat, amb les fotos del lloc | Ja hi és | ENC-157; el mapa 3D, al mòdul 12 |
| Desfile · Vistazo | Projectes i sortides a la web | Desfile ja hi és; Vistazo es va retirar perquè no anava amb el dit | ENC-160: una secció «Projectes» amb Vistazo a l'ordinador i Desfile al mòbil |
| Probador · Pregon · Fototeca · Expositor | La web sense codi i les fotos | Fototeca, Probador i Expositor, en part; Pregon, en construcció | ENC-160 i 161; les fotos de fauna, al mòdul 12 |
| Monograma | Els avatars marins | Ja hi és | Mòdul 12 |
| Teletipo · Amanuense | Els xats | En construcció | Mòdul 10. Teletipo, també a la cerca (ENC-153) |
| Seguir | La part social | En construcció | Mòdul 12 |

Els 20 principis d'animació i les 20 regles de disseny que acompanyen la llista ja són al [sistema de disseny](../../design-system.md#15-regles-b-c-i-d-dels-recursos-externs), i la revisió de cada recurs els fa servir de llista de comprovació.

<a id="enc-165"></a>
## ENC-165 · El calendari de l'administració · PILOT i DISSENY · L, en dues PR · `risc:mitja` · després de l'ENC-142

- **Què cal fer:** un calendari amb totes les activitats i sessions: setmana en graella (Horario), agenda al mòbil i, en obrir un dia, el detall del que s'hi ha de fer (Asueto): sessions, material que surt i torna, i qui hi és.
- **Xocs (Solape):** un mateix instructor, una peça o un lloc a la mateixa hora surt marcat i en una llista. Els calcula el servidor amb les comprovacions que ja hi ha (`sessions.instructor_warnings` i RN-M03-02).
- **Canviar qui dona una sessió (Reasigna):** si algú falta, es proposen els instructors lliures que compleixen els requisits. Res no es desa fins a «Confirma», i s'avisa els afectats.
- **Permís:** qui gestiona activitats, tot (AC7); l'instructor, les seves sessions i sense reassignar.
- **PR:** (a) calendari, dia i xocs; (b) reassignar.
- **Criteris d'acceptació:** (1) l'instructor no hi veu cap sessió d'altri; (2) un instructor amb una altra sessió a la mateixa hora no es proposa; (3) si mentrestant algú ha canviat la sessió, confirmar avisa i no trepitja res; (4) tot el que es fa arrossegant es pot fer amb botons; (5) la pantalla en construcció desapareix i la seva adreça porta a la nova.

<a id="enc-166"></a>
## ENC-166 · Finances per àmbit i pagaments pendents per antiguitat · PILOT i DISSENY · M, en dues PR · `risc:alt` (diners)

- **Què cal fer:** (a) **Finances per àmbit (Gastos):** ingressos, costos i benefici, triant departament, tipus d'activitat, subtipus, projecte o curs, i encenent i apagant els que es volen sumar. Per exemple, només les sortides de Minka, o només un curs concret. (b) **Pendents per antiguitat (Cartola):** els càrrecs pendents i retornats en trams, amb el total de cada un.
- **On:** els càlculs són els de `apps/margins/reports.py`; no se'n fa cap de nou. Els pendents surten de `core.Charge`.
- **Configurable:** `treasury.aging_buckets` (30 i 60 dies).
- **Permís:** MG8 (`expenses.reports`) per a (a); T1 per a (b), i el nom del pagador, amb P4.
- **Criteris d'acceptació:** (1) la suma dels àmbits encesos és la de l'informe per departament del mateix període; (2) un ingrés o una despesa mai no compta dues vegades; (3) l'anell té la taula equivalent; (4) la suma dels trams és el total pendent; (5) sense P4 no hi ha cap nom.

<a id="enc-167"></a>
## ENC-167 · Guardar una activitat · PILOT i DISSENY · S · `risc:mitja` (migració petita)

- **Què cal fer:** el punt de llibre (Marcador) a cada activitat, a l'àrea del soci i a la web. Amb compte, es desa al servidor (`activities.SavedActivity`) i surt a «Guardades»; sense compte, el navegador només recorda els identificadors, i s'ofereix crear el compte o rebre el butlletí.
- **Criteris d'acceptació:** (1) la llista la veu només qui l'ha feta; (2) en entrar, les del navegador passen al compte i s'esborren d'allà; (3) una activitat retirada o cancel·lada surt amb el seu estat; (4) una activitat no publicada no es pot guardar; (5) en un esborrat RGPD, les files s'esborren; (6) no es diu a ningú qui l'ha guardada.

<a id="enc-168"></a>
## ENC-168 · Signatures de correu · DISSENY i PILOT · S · `risc:baix`

- **Què cal fer:** fer funcional la pantalla d'Antefirma: es tria la plantilla i el color del club, s'escriuen el càrrec i el contacte, i es copia la signatura amb format o com a text. Una per a cada persona de la junta i una de general.
- **Criteris d'acceptació:** (1) no es desa cap nom ni cap telèfon personal: el que s'escriu només és a la pantalla; (2) la signatura es veu bé enganxada a un correu, també en fosc; (3) només porta el correu, l'adreça i el logotip del club, i cap imatge de fora.
