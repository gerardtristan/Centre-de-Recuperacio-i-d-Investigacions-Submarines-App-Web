# Lot D. Llicències i homologacions

**Què s'hi guanya:** el tipus de llicència es tria d'una llista, els documents que envien els socis es guarden al seu lloc i una homologació diu en quin pas és.
**Peticions:** D1 a D3 · **Respostes:** 5 = A i 6 = A · **Depèn de:** l'ENC-119 per a les seccions plegables i l'ENC-126 per a «Afegeix-ne un de nou».

<a id="enc-133"></a>
## ENC-133 · Afegir una llicència amb el tipus d'una llista · PILOT · S · `risc:alt` (mòdul 01, congelat)

- **Què cal fer:** a la fitxa del soci, «Afegeix una llicència» obre el formulari del 06 («Ja en té una», `licences_declare`, ENC-045) amb la persona ja posada. El formulari de text lliure es retira. Es compleix així la decisió 052: el 06 és l'únic amo de les llicències.
- **On:** `apps/licences/declare_views.py` (acceptar la persona des de la fitxa) i `apps/members/views/admin_licences.py` (retirar `licence_add` i `licence_edit`). Els `LicenceRecord` antics es veuen com a històric i passen al 06 per la pantalla de l'ENC-012.
- **Permís:** LC3 (`declare`), en lloc de P19 amb edició. Tots dos els té la secretaria.
- **Criteris d'acceptació:** (1) el tipus es tria del catàleg actiu, amb «Afegeix-ne un de nou» per a qui té LC8; (2) en desar es torna a la fitxa i la llicència hi surt; (3) l'enllaç antic porta al formulari nou; (4) un registre antic no es perd ni es canvia; (5) arribar des de la fitxa no gasta la cerca de persones ni deixa triar-ne una altra.

<a id="enc-134"></a>
## ENC-134 · Documents d'una llicència · PILOT i DISSENY · L, en dues PR · `risc:alt` (fitxers privats i dades personals)

![Proposta: els documents d'una llicència](../../../design/wireframes/millores-2026-12/d2.png)

- **Què cal fer:** a la llicència i a la fitxa del soci, una secció «Documents» on es puja i s'obre la foto de la targeta de la llicència, el carnet d'una altra agència o el justificant de la federació. El soci també els puja i els veu des de «La meva llicència».
- **Dades (06):** `LicenceDocumentType` (nom, actiu, `is_identity`; inicials: «Foto de la llicència», «Carnet d'una altra agència», «Justificant de la federació» i «Document d'identitat», aquest **desactivat**) i `LicenceAttachment` (llicència, tipus, fitxer privat, qui, quan, retirat amb motiu). `PrivateFile.Kind.LICENCE_DOCUMENT`, a `ENCRYPTED_KINDS` i a `ERASABLE_KINDS`, amb la seva carpeta.
- **Fitxers:** JPG, PNG, WebP, HEIC i PDF, comprovats pel contingut (`validate_upload`), fins a `UPLOAD_MAX_BYTES`. De les fotos se'n treuen les metadades (com `card_photos.strip_*`).
- **Permís nou LC12** (`licences.documents`, «Documents de les llicències»; «Cons.» o «Sí»): secretaria i administrador, «Sí». El soci, sobre les seves, sense permís de la matriu.
- **Conservació:** `licences.document_retention_months` (12 mesos després que caduqui la llicència; d'1 a 72). El fitxer s'esborra i la fila queda sense fitxer, amb el patró de les fotos de titulacions (VC-57).
- **El DNI:** el tipus existeix però no surt enlloc. Per activar-lo cal la resposta a la [P-1272](../../decisions/pendents.md): que la federació n'exigeixi la còpia per a un tràmit. Encès, demana per a quin tràmit és i s'esborra quan es tanca. El motiu: l'AEPD considera excessiu demanar-ne còpia si n'hi ha prou de comprovar-lo, i la plataforma ja ho fa a la vista (RN-M01-99).
- **Regla del pla:** RN-M06-29 nova amb aquests punts.
- **PR:** (a) models, serveis, permís i conservació; (b) pantalles de l'administració i del soci.
- **Criteris d'acceptació:** (1) un `.jpg` que per dins és una altra cosa es rebutja; (2) només l'obren qui té LC12 i el titular, i cada obertura queda al registre; (3) la foto desada no porta ubicació; (4) el tipus «Document d'identitat» no es pot triar encara que s'enviï el seu codi; (5) passat el termini, el fitxer no hi és i la llicència sí; (6) en un esborrat RGPD s'esborren tots; (7) surten a l'exportació RGPD de la persona; (8) cap text de la pantalla no parla de dades de salut.

<a id="enc-135"></a>
## ENC-135 · Una homologació, pas a pas · DISSENY i PILOT · S · `risc:baix`

![Proposta: la línia de passos d'una homologació](../../../design/wireframes/millores-2026-12/d3.png)

- **Què cal fer:** la línia de passos «Demanada», «Enviada a la federació» i «Resolta» (Tramite) i, a cada pas, només el botó següent: «He enviat la sol·licitud a la federació» i, després, «Registra la titulació nova» o «La federació l'ha rebutjada». Al llistat, el filtre «A la federació des de fa més de N dies».
- **On:** `templates/activities/filing_detail.html` i `filings.html`. Els estats (`CertificationFiling`) i `apps/activities/filings.py` no canvien.
- **Configurable:** `activities.filing_waiting_days` (30; d'1 a 365), el valor del filtre.
- **Criteris d'acceptació:** (1) mai no surten alhora el botó d'enviar i el de resoldre; (2) una ruta cridada fora de pas es rebutja, com ara; (3) cada pas fet ensenya qui i quan; (4) el mateix amb les tramitacions dels cursos (primera estrella), amb els seus textos.
