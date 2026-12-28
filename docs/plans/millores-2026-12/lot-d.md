# Lot D. Llicències i homologacions

**Què s'hi guanya:** el tipus de llicència es tria d'una llista, els documents que envien els socis es guarden al seu lloc i una homologació diu en quin pas és.
**Peticions:** D1 a D3 · **Respostes:** 5 = A i 6 = A · **Depèn de:** l'ENC-119 per a les seccions plegables i l'ENC-126 per a «Afegeix-ne un de nou».

<a id="enc-133"></a>
## ENC-133 · Afegir una llicència amb el tipus d'una llista · PILOT · S · `risc:alt` (mòdul 01, congelat)

- **Què cal fer:** a la fitxa del soci, «Afegeix una llicència» obre el formulari del 06 («Ja en té una», `licences_declare`, ENC-045) amb la persona ja posada. El formulari de text lliure es retira. Es compleix així la decisió 052: el 06 és l'únic amo de les llicències.
- **On:** `apps/licences/declare_views.py` (acceptar la persona des de la fitxa, amb `?soci=`) i `apps/members/views/admin_licences.py` (`licence_add` ja només porta al formulari nou). Els `LicenceRecord` antics es veuen com a històric i passen al 06 per la pantalla de l'ENC-012.
- **`licence_edit` es queda** (correcció del 27/12/2026, en fer l'encàrrec): és on la secretaria confirma la caducitat que ha declarat un soci (RN-M01-77 i RN-M06-26) i on posa la data a un registre antic que no és d'any natural. Només serveix per als registres que encara no són al 06; quan hi passen, ja es corregeixen allà. Si s'ha de retirar: [P-1291](../../decisions/pendents.md).
- **Permís:** LC3 (`licences.declare_existing`) i veure la fitxa (P4), en lloc de P19 amb edició. Tots els té la secretaria. El propi soci no es pot afegir cap llicència des de la fitxa, com abans (S-M01-22).
- **El que canvia amb el formulari del 06** (RN-M06-14): demana el número de la llicència i no n'accepta cap de caducada; el formulari antic no demanava número i acceptava qualsevol data ([P-1292](../../decisions/pendents.md)).
- **Com surt a la fitxa:** la fitxa ensenya la còpia del 01, que arriba amb `licence.issued` per la cua. En desar des de la fitxa, l'esdeveniment es lliura al moment, perquè en tornar-hi la llicència ja hi sigui.
- **Criteris d'acceptació:** (1) el tipus es tria del catàleg actiu, amb «Afegeix-ne un de nou» per a qui té LC8; (2) en desar es torna a la fitxa i la llicència hi surt; (3) l'enllaç antic porta al formulari nou; (4) un registre antic no es perd ni es canvia; (5) arribar des de la fitxa no gasta la cerca de persones ni deixa triar-ne una altra.

<a id="enc-134"></a>
## ENC-134 · Documents d'una llicència · PILOT i DISSENY · L, en dues PR · `risc:alt` (fitxers privats i dades personals)

![Proposta: els documents d'una llicència](../../../design/wireframes/millores-2026-12/d2.png)

- **Què cal fer:** a la llicència i a la fitxa del soci, una secció «Documents» on es puja i s'obre la foto de la targeta de la llicència, el carnet d'una altra agència o el justificant de la federació. El soci també els puja i els veu des de «La meva llicència».
- **Dades (06):** `LicenceDocumentType` (nom, actiu, `is_identity`; inicials: «Foto de la llicència», «Carnet d'una altra agència», «Justificant de la federació» i «Document d'identitat») i `LicenceAttachment` (llicència, tipus, fitxer privat, qui, quan, retirat amb motiu). `PrivateFile.Kind.LICENCE_DOCUMENT`, a `ENCRYPTED_KINDS` i a `ERASABLE_KINDS`, amb la seva carpeta.
- **Fitxers:** JPG, PNG, WebP i PDF, comprovats pel contingut (`validate_upload`), fins a `UPLOAD_MAX_BYTES`. De les fotos se'n treuen les metadades: es tornen a codificar sempre com a JPG, amb la rotació aplicada i 2.000 px de costat llarg com a màxim.
- **Correccions del 28/12/2026, en fer la part (a):**
  - **Cap HEIC.** Pillow no l'obre sense una biblioteca nova, i sense obrir-lo no se'n poden treure la ubicació ni ensenyar-lo. Es rebutja i el missatge diu què cal fer. El dibuix de dalt encara l'anomena: la pantalla no l'ha d'oferir.
  - **Un PDF es desa tal com arriba**, com els de les titulacions: netejar-lo trencaria la signatura d'un justificant.
  - **La còpia del DNI, només en foto.** En un PDF, la marca d'aigua és una capa que es pot treure.
  - **El nom del fitxer el posa la plataforma**, no el soci (`PrivateFile.download_name`): el dibuix ensenya «llicencia-davant.jpg», però un nom com «DNI Maria Puig.jpg» és una dada personal. La pantalla diu el tipus, qui i quan.
  - **El DNI també pot anar lligat a una homologació** (`LicenceAttachment.filing`), que no té cap llicència.
  - **També s'esborra** si el tràmit es cancel·la, es rebutja o no es tramita a temps, i si es desmarca la casella.
  - **Només s'obren per la vista de les llicències** (`licence_document` a l'administració, `document` a l'àrea del soci): l'adreça general dels fitxers privats no els obre mai, perquè allà no hi ha marca d'aigua.
- **Correccions del 28/12/2026, en fer la part (b):**
  - **La llicència no tenia cap fitxa a l'administració.** Els documents són en una pàgina pròpia, que s'obre des del llistat i des de la fitxa del soci.
  - **A la fitxa del soci, la secció** ensenya els documents de cada llicència i els obre; pujar i retirar es fa a la pàgina de la llicència.
  - **Qui marca la casella no és la secretaria**, que no té l'LC8: són el tresorer, el president o l'administrador.
  - **El tipus «Document d'identitat» no es desactiva ni canvia de nom:** un tràmit demanaria un document que no es pot pujar.
  - **Màxim de documents:** 10 per llicència i 2 fotos del DNI ([P-1284](../../decisions/pendents.md)).
- **Permís nou LC12** (`licences.documents`, «Documents de les llicències»; «Cons.» o «Sí»): secretaria i administrador, «Sí». El soci, sobre les seves, sense permís de la matriu.
- **Conservació:** `licences.document_retention_months` (12 mesos després que caduqui la llicència; d'1 a 72). El fitxer s'esborra i la fila queda sense fitxer, amb el patró de les fotos de titulacions (VC-57).
- **La còpia del DNI:** el propietari confirma que cal en bastants casos, sobretot a les llicències. Es demana només quan el tràmit la necessita:
  - Cada tipus de llicència porta la casella **«Demana còpia del DNI»**, que es marca al catàleg (LC8). Les homologacions, amb l'ajust `activities.filing_identity_copy`. D'inici, cap de marcada: les marca el club segons el que demani la federació ([P-1272](../../decisions/pendents.md)).
  - Si és marcada, la llicència diu «Falta la còpia del DNI» i el soci la pot pujar des de «La meva llicència», amb una frase que diu per a què és i quan s'esborra.
  - L'obre qui té LC12 **i** C2 (el permís del número de document). S'ensenya amb una marca d'aigua, «Només per a la tramitació de la llicència», també en baixar-la.
  - S'esborra sola quan la llicència queda vigent o la homologació, resolta, i com a molt als `licences.identity_copy_days` (30; de 1 a 90).
  - **Per què així:** l'AEPD considera excessiu demanar una còpia si n'hi ha prou de comprovar el document. Per això va lligada a un tràmit que la demana, i a l'alta de soci continua comprovant-se a la vista (RN-M01-99).
- **Regla del pla:** [RN-M06-29](../../planning.md#M06-7-regles), nova, amb aquests punts; ajustos VC-82 a VC-84.
- **PR:** (a) models, serveis, permís i conservació; (b) pantalles de l'administració i del soci.
- **Criteris d'acceptació:** (1) un `.jpg` que per dins és una altra cosa es rebutja; (2) només l'obren qui té LC12 i el titular, i cada obertura queda al registre; (3) la foto desada no porta ubicació; (4) sense la casella marcada, el DNI no es demana ni es pot pujar, encara que s'enviï el seu codi; amb la casella, desapareix sol en acabar el tràmit i queda la fila que diu qui i quan; (5) passat el termini, el fitxer no hi és i la llicència sí; (6) en un esborrat RGPD s'esborren tots; (7) surten a l'exportació RGPD de la persona; (8) cap text de la pantalla no parla de dades de salut.

<a id="enc-135"></a>
## ENC-135 · Una homologació, pas a pas · DISSENY i PILOT · S · `risc:baix` (la part de servidor, `risc:alt`: migracions i permís)

![Proposta: la línia de passos d'una homologació](../../../design/wireframes/millores-2026-12/d3.png)

- **Què cal fer:** la línia de passos «Demanada», «Enviada a la federació» i «Resolta» (Tramite) i, a cada pas, només el botó següent: «He enviat la sol·licitud a la federació» i, després, «Registra la titulació nova» o «La federació l'ha rebutjada». Al llistat, el filtre «A la federació des de fa més de N dies».
- **On:** `templates/activities/filing_detail.html` i `filings.html` (DISSENY); el filtre, a `filings_view` (`apps/activities/views/admin_filings.py`), amb `?espera=1` (PILOT). Els estats (`CertificationFiling`) no canvien, i `apps/activities/filings.py` canvia en dos punts: el `select_related` del llistat i `mark_done`, que rebutja una tramitació encara no enviada (RN-M02-51).
- **Configurable:** `activities.filing_waiting_days` (30; d'1 a 365), el valor del filtre.
- **Criteris d'acceptació:** (1) mai no surten alhora el botó d'enviar i el de resoldre; (2) una ruta cridada fora de pas es rebutja (tancar com a feta una de només demanada, que el servidor acceptava, també); (3) cada pas fet ensenya qui i quan; (4) el mateix amb les tramitacions dels cursos (primera estrella), amb els seus textos.
