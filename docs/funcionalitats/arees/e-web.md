# E. Web pública, butlletí i editor

Part del [catàleg de funcionalitats](../cataleg.md). Llegit del codi de `master` f2f02360 (30/12/2026). Mòduls: 07 Web pública. Apps: `website`.

**Abans de llegir.** Gairebé tot el que veu un visitant depèn d'un interruptor d'«Ajustos → Web pública» que comença **apagat**: `website.public_home_enabled` (portada), `website.public_images_enabled` (fotos), `website.contact_enabled` (contacte), `website.newsletter_enabled` (butlletí), `website.youtube_enabled`, `website.video_upload_enabled`, `website.pdf_uploads_enabled`, `website.review_flow_enabled`, `website.client_exception_enabled` i `website.join_emails_enabled`. Amb l'interruptor apagat, la pantalla pública respon «no trobat» i el bloc corresponent no es pinta. La demo i el servidor de proves n'encenen uns quants (vegeu el paràgraf següent). Encendre'n un a producció espera el sí escrit del propietari (decisions 100 i 115), encara que la pregunta ja estigui resposta.

**A la demo** (`seed_demo_data`, conjunt «proves», `apps/website/demo_data.py`, R18-14, P-1110): es carreguen les fotos de `static/img/web/cris1954/`, es creen les pàgines inicials de cris1954.cat, **es publiquen** i s'encenen **només** `website.public_home_enabled` i, des de la #1027 (ENC-057, P-1130 = B), `website.public_images_enabled`: la web de la demo surt amb les fotos del club que ja són al repositori ([decisió 107](../../decisions/107-fotos-reals-del-club-per-a-plantilles-mostres-i-captures.md)). A producció, les fotos continuen apagades. També hi crea 3 missatges de contacte (nou, respost i tancat), 3 subscripcions (confirmada, pendent i de baixa) i un butlletí en esborrany. El conjunt «any» (`--conjunt any`, #1013), que és el que carrega el servidor de proves, hi afegeix notícies i butlletins ja enviats, encén també `website.contact_enabled` i `website.newsletter_enabled` i dona WP5 al Responsable de comunicació; hi surten les mateixes fotos. Els valors inicials de l'app no canvien. Fora de la demo i de l'entorn de proves, les pàgines queden en esborrany i no s'encén res.

Permisos de la web (matriu inicial): **WP1a** editar esborranys i triar destacades, **WP1b** publicar, programar, retirar i restaurar, **WP2** notícies, **WP3** fotos i fitxers, **WP6** butlletí, **WP9** menús, capçalera i peu, **WP10** patrons. Tots aquests els tenen l'Administrador, el President i el Responsable de comunicació, amb «veure i editar». WP1a i WP1b també admeten l'abast «només les seves pàgines». **WP4** (preguntes freqüents i tutorials): els mateixos tres rols i la Junta. **WP5** (missatges de contacte): la Secretaria i l'Administrador. **WP7** (llistat de subscriptors), **WP8** (motius de contacte) i **WP11** (missatges bloquejats): només l'Administrador.

## Web pública (el que veu el visitant)

<a id="e-01"></a>
### E-01 · Portada pública del club

- **Qui:** Qualsevol persona sense sessió (pública). Qui té sessió continua veient l'inici de la seva àrea (`core:home`).
- **On:** `/` (la vista `core.home`, que crida `website.public_pages.public_home`).
- **Entra i surt:** no s'hi entra res. Surt la primera pàgina publicada amb la plantilla «Portada», per ordre del menú. Si l'interruptor és apagat o no hi ha cap portada publicada, surt la pantalla d'entrada de sempre.
- **Estats:** només llegeix pàgines «publicada».
- **Ajustos i interruptors:** `website.public_home_enabled` (apagat d'inici; només el pot encendre l'Administrador, AJ07-12). `website.home_activities_count` (6) i `website.news_on_home` (3) limiten quantes activitats i notícies hi poden sortir.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.public_home_enabled`; la P-772 està resposta, definitiva el 14/12/2026, i ara espera el sí del propietari). A la demo és encesa (R18-14).
- **Depèn de:** E-13; E-02.
- **Alimenta:** A (Fer-se soci), a través del bloc «Fes-te soci»; C (Llista pública d'activitats), a través dels blocs d'activitats.

<a id="e-02"></a>
### E-02 · Veure una pàgina publicada de la web

- **Qui:** Qualsevol persona (pública).
- **On:** `/<adreça>/` (per exemple `/qui-som/`). És l'última ruta de la plataforma: qualsevol altra ruta passa al davant.
- **Entra i surt:** surt l'última versió publicada, pintada bloc per bloc. Els blocs amagats no surten. «Properes activitats», «Activitats fetes», «Activitats destacades» i «Sortida destacada» es pinten amb les dades públiques del 02, sense noms de persones. «Notícies recents» i «Preguntes d'un tema» es pinten amb dades del 07. «Subscripció al butlletí» i «Formulari de contacte» només surten si el seu interruptor és encès. Una pàgina en esborrany, retirada o inexistent dona «no trobat». «Fitxer» només surt amb l'interruptor dels PDF encès (E-25). L'adreça antiga d'una pàgina redirigeix (301) cap a l'adreça nova; des de la #972 l'adreça es canvia des de l'editor (E-46), i la redirecció es conserva encara que el canvi es fes amb la pàgina retirada. Porta la política de seguretat de contingut (CSP): tot ve del mateix origen i, només amb YouTube encès, també `youtube-nocookie.com`.
- **Estats:** només llegeix pàgines «publicada».
- **Ajustos i interruptors:** `website.public_images_enabled` (apagat: les fotos arriben buides); `website.newsletter_enabled`; `website.contact_enabled`; `website.youtube_enabled`; `website.pdf_uploads_enabled`.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona. Fora de la demo no hi ha cap pàgina publicada d'inici (vegeu E-19).
- **Depèn de:** E-13; E-20; E-21; E-25; E-26; E-27; E-46; C (Llista pública d'activitats i fitxa pública); C (Fotos d'activitat publicables); E-06.
- **Alimenta:** E-07; E-29; E-34; A (Fer-se soci).

<a id="e-03"></a>
### E-03 · Notícies a la web pública

- **Qui:** Qualsevol persona (pública).
- **On:** `/noticies/` (llista per pàgines) i `/noticies/<adreça>/` (detall).
- **Entra i surt:** surten les notícies publicades, de la més nova a la més antiga. El text s'escapa (no s'hi pot posar HTML). La foto només surt amb les imatges públiques enceses. Una notícia en esborrany, retirada o inexistent dona «no trobat».
- **Estats:** només llegeix notícies «publicada».
- **Ajustos i interruptors:** `website.news_page_size` (10 per pàgina, de 5 a 50); `website.public_images_enabled` (apagat).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** E-26; E-06.
- **Alimenta:** E-07; E-02 (bloc «Notícies recents»).

<a id="e-04"></a>
### E-04 · Ajuda pública: preguntes freqüents i cercador

- **Qui:** Qualsevol persona (pública). Al menú del soci surt com a «Ajuda i tutorials».
- **On:** `/ajuda/` (amb `?q=` per cercar).
- **Entra i surt:** s'hi escriu un text de cerca (fins a 100 caràcters). Surten les preguntes publicades, per temes, i la llista de tutorials publicats. Si la cerca no troba res i el contacte és encès, surt l'enllaç al formulari de contacte.
- **Estats:** només llegeix preguntes publicades.
- **Ajustos i interruptors:** `website.contact_enabled` (per a l'enllaç al contacte).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** E-27; E-28.
- **Alimenta:** E-07; E-29.

<a id="e-05"></a>
### E-05 · Tutorial públic i enllaç «Mira com es fa»

- **Qui:** Qualsevol persona (pública).
- **On:** `/ajuda/tutorials/<adreça>/`. L'enllaç «Mira com es fa» (etiqueta `{% mira_com_es_fa %}`) surt a la pantalla que té un tutorial publicat lligat. Avui només el porta la pantalla de pagar un càrrec (`templates/payments/charge.html`).
- **Entra i surt:** surten els passos, la foto i el vídeo propi del tutorial publicat. La foto només surt amb les imatges públiques enceses.
- **Estats:** només llegeix tutorials publicats.
- **Ajustos i interruptors:** `website.public_images_enabled` (apagat).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** E-28; E-06.
- **Alimenta:** E-07; B (Pagar un càrrec), amb l'enllaç d'ajuda.

<a id="e-06"></a>
### E-06 · Fotos i fitxers servits a la web pública

- **Qui:** Qualsevol persona (pública).
- **On:** `/web/fotos/<clau>/` (fotos de la biblioteca de la web; amb `?w=` per a les mides WebP) i `/web/fotos/activitat/<número>/` (fotos d'una activitat del 02).
- **Entra i surt:** surt la imatge (o el vídeo propi, que es pot servir a trossos; o, des de la #973, el PDF d'un bloc «Fitxer», que es descarrega). Cada petició torna a comprovar que la foto és activa i que surt a la versió vigent d'una pàgina, d'una notícia o d'un tutorial publicats. Una foto d'activitat només surt si el 02 encara la dona com a publicable (amb menors, si tothom que hi surt té el consentiment registrat, C-52); una de la biblioteca amb menors no surt mai (#958). Si no compleix alguna d'aquestes condicions, «no trobat».
- **Estats:** —
- **Ajustos i interruptors:** `website.public_images_enabled` (apagat d'inici; AJ07-8, només l'Administrador); un PDF depèn només de `website.pdf_uploads_enabled` (E-25).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.public_images_enabled`, espera la P-663, «qui la pot encendre», oberta). A la demo i al servidor de proves és encesa des de la #1027 (P-1130 = B).
- **Depèn de:** E-22; C (Fotos d'activitat amb permís web); A (Consentiments), a través del permís d'imatge de les persones que hi surten; F-35 (a la demo l'encén).
- **Alimenta:** E-02; E-03; E-05; E-25.

<a id="e-07"></a>
### E-07 · Mapa del web i robots per als cercadors

- **Qui:** Qualsevol persona (pública); pensat per als cercadors.
- **On:** `/sitemap.xml` i `/robots.txt`.
- **Entra i surt:** el sitemap llista les pàgines publicades, les notícies publicades, els tutorials publicats, `/noticies/` i `/ajuda/`. El robots.txt ho deixa indexar tot excepte `/convidat/` i `/en-construccio/`, i no anomena l'entrada de l'administració.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** E-13; E-26; E-28.
- **Alimenta:** —

## Editor de pàgines

<a id="e-08"></a>
### E-08 · Llista de pàgines i pàgina nova a partir d'una plantilla

- **Qui:** Administrador, President i Responsable de comunicació (WP1a, veure i editar). Amb l'abast «només les seves pàgines», el compte només veu la llista de les pàgines que té assignades i no en pot crear.
- **On:** Web pública → Pàgines i destacades → pestanya «Pàgines» (`/gestio/web/pagines/`).
- **Entra i surt:** la llista mostra el títol, l'adreça, l'estat i si hi ha canvis sense publicar. Des de la #970, amb el flux de revisió encès (E-12), també la marca «Enviada a revisió» i «Només les enviades a revisió» (`?estat=per-revisar`), per a qui pot publicar. A l'Administrador, també l'enllaç «Qui l'edita». Per crear una pàgina s'entren el títol, l'adreça i la plantilla, triada d'una llista tancada: Portada, Secció, Article, Projecte, Galeria o Captació. Surt una pàgina en esborrany amb el contingut d'exemple de la plantilla. Es rebutja una adreça repetida o que ja fa servir una pantalla de la plataforma.
- **Estats:** pàgina nova → esborrany.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (crear una pàgina no deixa cap entrada).
- **Estat:** funciona.
- **Depèn de:** E-12 (les pàgines enviades a revisió); E-22 (les fotos de l'exemple); E-19.
- **Alimenta:** E-09; E-46 (títol i adreça); F-38 (la cerca global).

<a id="e-09"></a>
### E-09 · Editar l'esborrany d'una pàgina amb l'editor de blocs

- **Qui:** Administrador, President i Responsable de comunicació (WP1a, veure i editar; o «només les seves pàgines»: fora de l'abast, «no trobat»).
- **On:** Web pública → Pàgines i destacades → pestanya «Pàgines» → una pàgina (`/gestio/web/pagines/<id>/`).
- **Entra i surt:** es pot afegir, canviar, pujar, baixar, duplicar, amagar, treure i reordenar blocs, i desfer i refer (fins a 50 passos per pàgina i sessió). Els tipus de bloc es trien en cinc grups:
  - **Text:** Títol, Text, Cita, Llista, Pregunta desplegable, Avís destacat.
  - **Mitjans:** Imatge, Galeria, Carrusel d'imatges, Imatge amb text, Mapa, Vídeo, Fitxer.
  - **Disposició:** Separador, Espai.
  - **Acció:** Botó, Crida «Fes-te soci», Subscripció al butlletí, Formulari de contacte.
  - **Dades del club:** Properes activitats, Activitats destacades, Activitats fetes, Notícies recents, Preguntes d'un tema, Xifres destacades, Targetes de projectes, Sortida destacada.

  Des de les #1138 i #1141 (ENC-158), tot això es fa sense tornar a carregar la pàgina: el bloc que es tria porta una barra d'accions sobre la vista prèvia, cada bloc surt a la llista amb una icona i un nom curt (fins a 40 caràcters), i els camps són en dues pestanyes, «Contingut» i «Aspecte». Un bloc es copia i s'enganxa (Ctrl+C i Ctrl+V), també en una altra pàgina, si allà es pot afegir. Si es perd la connexió, surt un avís i el canvi es pot tornar a enviar. Des de la #1165, el que s'escriu mentre un desat encara és en camí no es perd. Des de la #1168 (P-1302 = B, decisió 135), «Desfés» i «Refés» no desfan mai el canvi d'una altra persona: si algú ha desat després, s'apaguen amb un avís. Si algú altre ha canviat l'esborrany, el cursor torna a la llista de blocs. Sense JavaScript, funciona com abans.

  Des de les #1160 a #1162 i la #1198 (ENC-159), els textos s'escriuen directament sobre la vista prèvia: títols, textos, botons, cites, xifres i targetes. Una barra petita posa negreta, cursiva, enllaç i llista (Ctrl+B, Ctrl+I, Ctrl+K; amb Alt+F10 s'hi arriba amb el teclat), i el botó posat es veu marcat. Si s'enganxa un text del Word, només en queden els títols, la negreta, la cursiva, els enllaços i les llistes. Els blocs compartits, els elements d'una llista i els peus de foto s'escriuen encara al formulari, i sense JavaScript, tot. Una foto o un PDF que no es pot publicar es veu a l'editor i no es perd, i una galeria conserva l'ordre de les fotos.

  Des de la #973, «Bloc nou» només ofereix els blocs que ara sortirien a la web: el butlletí, el contacte, el vídeo i el fitxer demanen el seu interruptor encès. Els que només són fotos (Imatge, Galeria, Carrusel i Mapa) s'ofereixen sempre. El bloc **Secció** (1 a 3 columnes) existeix, però no es pot afegir des de l'editor (P-682); des de la #973, el servidor tampoc no l'accepta. El **Carrusel d'imatges** són de 2 a 24 fotos amb navegació pròpia, sense reproducció automàtica. El **Mapa** és una foto amb un enllaç `https:` a una pàgina de mapes: el mapa no s'incrusta. Les variants (fons, amplada, columnes…) són llistes tancades i el text admet un Markdown restringit, sense HTML. El selector de fotos mostra les miniatures (`/gestio/web/fotos/<ref>/`) i explica què demana una foto per sortir a la web. Al mateix editor també es desen el títol i la descripció per compartir: si són massa llargs, surt un avís. El títol i l'adreça de la pàgina són a «Títol i adreça» (E-46). Cada canvi desa l'esborrany validat; un camp obligatori buit només es rebutja en publicar. El desat automàtic del bloc triat avisa si una altra persona té la pàgina oberta i, si algú altre ha desat entremig, no trepitja el seu canvi: el servidor respon que l'esborrany ha canviat.
- **Estats:** pàgina en qualsevol estat; l'esborrany és únic per pàgina, amb un número de revisió.
- **Ajustos i interruptors:** `website.autosave_seconds` (20); `website.home_activities_count` (6) i `website.news_on_home` (3), que són el màxim que accepta el camp «Quantes».
- **Avisos i correus:** —
- **Registre d'activitat:** — (desar un esborrany no en deixa; sí que en deixa publicar, E-13).
- **Estat:** funciona.
- **Depèn de:** E-08; E-11; E-22; E-20; E-25 (el bloc «Fitxer»); E-27; C (Llista pública d'activitats).
- **Alimenta:** E-10; E-12; E-13; E-15; E-46.

<a id="e-10"></a>
### E-10 · Vista prèvia en viu i revisor de qualitat

- **Qui:** els mateixos comptes que E-09 (WP1a).
- **On:** dins de l'editor (`/gestio/web/pagines/<id>/previa/`, amb tema clar o fosc). Des de la #1198, comença amb la mida «Mòbil». Només s'obre amb sessió i des del mateix origen: mai amb una adreça pública.
- **Entra i surt:** surt l'esborrany pintat amb els blocs reals, amb fotos encara no publicades. El revisor només avisa, no bloqueja: fotos sense text alternatiu, ordre dels títols, enllaços interns trencats, seccions buides, blocs a mig fer, textos per compartir massa llargs, més d'un botó principal i, des de la #973, un bloc que no surt a la web perquè el seu interruptor és apagat. Un enllaç a una adreça antiga que redirigeix no compta com a trencat (#972). Des de la #1138 (ENC-158), cada avís del revisor porta al bloc de què parla. Des de la #1161 (ENC-159), s'hi poden escriure els textos (E-09), amb les mateixes regles de seguretat que la web.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** E-09; E-46 (les adreces antigues).
- **Alimenta:** E-13.

<a id="e-11"></a>
### E-11 · Patrons i blocs compartits

- **Qui:** desar una pàgina com a patró: Administrador, President i Responsable de comunicació (WP10, veure i editar). Inserir un patró o un bloc compartit: els mateixos rols, amb WP1a i l'abast complet. Fer compartit un bloc o canviar-ne el contingut: els mateixos rols, amb WP9 (veure i editar), des de la #924 (P-1202 = A, decisió 123); sense WP9 l'editor no n'ensenya els botons i el servei respon «no trobat».
- **On:** dins de l'editor (`/gestio/web/pagines/<id>/biblioteca/`).
- **Entra i surt:** es desa tota la pàgina com a patró amb nom (cada desada és una versió nova) o s'insereix un patró (se'n copien els blocs). Un bloc es pot fer compartit, i un bloc compartit es pot inserir en altres pàgines. Si se'n canvia el contingut, canvia a l'esborrany de totes les pàgines on surt; a la web, canvia quan es torna a publicar cada pàgina, perquè la publicació en fixa la versió.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.pattern_saved`, `website.shared_block_saved` (amb la versió anterior).
- **Estat:** funciona.
- **Depèn de:** E-09.
- **Alimenta:** E-09; E-13.

<a id="e-12"></a>
### E-12 · Enviar una pàgina a revisió abans de publicar

- **Qui:** qui té WP1a envia l'esborrany a revisió; qui té WP1b el publica (P-575: es configura amb els permisos).
- **On:** dins de l'editor (`/gestio/web/pagines/<id>/revisio/`).
- **Entra i surt:** l'esborrany queda marcat «a revisió» amb la seva revisió. Qualsevol canvi posterior en treu la marca, i publicar-la també (des de la #970; abans s'hi quedava). Amb el flux encès, només es pot publicar un esborrany enviat a revisió que no ha canviat des de llavors.
- **Estats:** esborrany → a revisió (marca); un canvi el torna a esborrany normal.
- **Ajustos i interruptors:** `website.review_flow_enabled` (apagat d'inici; AJ07-11, Administrador). Apagat, qui té WP1b publica directament.
- **Avisos i correus:** — (no s'avisa ningú que hi ha una pàgina per revisar). Des de la #970 hi ha la llista de les enviades a revisió (E-08) i el seu recompte, que encara no surt a l'Inici (MAN-21).
- **Registre d'activitat:** `website.page_review_requested`.
- **Estat:** apagada (interruptor `website.review_flow_enabled`; la P-575 està resposta: és configurable i l'Administrador l'encén des d'Ajustos quan vulgui).
- **Depèn de:** E-09.
- **Alimenta:** E-08 (la marca i el filtre); E-13.

<a id="e-13"></a>
### E-13 · Publicar una pàgina

- **Qui:** Administrador, President i Responsable de comunicació (WP1b, veure i editar; o «només les seves pàgines»).
- **On:** dins de l'editor (`/gestio/web/pagines/<id>/publica/`).
- **Entra i surt:** s'hi entra una nota opcional. Surt una versió nova numerada que no es pot modificar, i el públic veu aquesta versió. Abans es comprova el bloc sencer i que cada foto tingui autor, permís d'ús, text alternatiu i, si s'hi veuen persones, el consentiment. Una foto d'activitat ha de ser encara publicable al 02. Si algú altre ha canviat l'esborrany mentrestant, no es publica res.
- **Estats:** esborrany o publicada → publicada (versió n+1).
- **Ajustos i interruptors:** `website.review_flow_enabled` (vegeu E-12).
- **Avisos i correus:** —
- **Registre d'activitat:** `website.page_published` (versió anterior i nova, amb la nota).
- **Estat:** funciona.
- **Depèn de:** E-09; E-10; E-12; E-22; C (Fotos d'activitat amb permís web); A (Consentiments).
- **Alimenta:** E-01; E-02; E-06; E-07; E-14.

<a id="e-14"></a>
### E-14 · Versions d'una pàgina: comparar i tornar a una versió anterior

- **Qui:** veure i comparar versions: WP1a. «Torna a aquesta versió»: WP1b. En tots dos casos, l'Administrador, el President i el Responsable de comunicació.
- **On:** Web pública → Pàgines i destacades → pestanya «Pàgines» → una pàgina → Versions (`/gestio/web/pagines/<id>/versions/`); per tornar a una versió, `…/versions/<número>/`.
- **Entra i surt:** es comparen dues versions, o una versió amb l'esborrany, bloc per bloc (igual, canviat, afegit o tret), amb el nom curt de cada bloc des de la #1138. «Tornar a una versió» publica una còpia d'aquella versió com a versió nova. No se n'esborra cap.
- **Estats:** publicada → publicada (versió nova).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.page_published` (amb la nota «Torna a la versió N»).
- **Estat:** funciona.
- **Depèn de:** E-13.
- **Alimenta:** E-02.

<a id="e-15"></a>
### E-15 · Programar o anul·lar una publicació o una retirada

- **Qui:** Administrador, President i Responsable de comunicació (WP1b; o «només les seves pàgines»).
- **On:** Web pública → Pàgines i destacades → pestanya «Pàgines» → una pàgina → Versions (`…/programa/` i `…/programa/<id>/anulla/`).
- **Entra i surt:** s'hi entra l'acció (publicar o retirar) i el dia i l'hora, en hora de Barcelona. Surt una acció programada lligada a la revisió de l'esborrany, que es pot anul·lar. Des de la #971, la pantalla ho diu clar: es publica l'esborrany tal com és en programar-lo, i si algú el canvia, no es publica.
- **Estats:** acció programada → anul·lada (vegeu E-16 per a «feta» i «no s'ha pogut fer»).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.page_scheduled`, `website.schedule_cancelled`.
- **Estat:** funciona.
- **Depèn de:** E-09.
- **Alimenta:** E-16.

<a id="e-16"></a>
### E-16 · Fer les publicacions i retirades programades

- **Qui:** El sistema (tasca `website.run_scheduled_actions`, cada minut), en nom de qui la va programar.
- **On:** —
- **Entra i surt:** fa una sola vegada cada acció vençuda. Si qui la va programar ja no té permís, o l'esborrany ha canviat des que es va programar, no es publica res i l'acció queda «no s'ha pogut fer», amb el motiu, i qui la va programar en rep un avís.
- **Estats:** acció programada → feta / no s'ha pogut fer; pàgina → publicada o retirada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** des de la #971 (ENC-030 d), si falla, un avís a la safata de qui la va programar (A-89), amb el dia, l'hora, el motiu i l'enllaç a Versions (sense enllaç, si ja no hi té permís; un compte desactivat no en rep). Cap correu.
- **Registre d'activitat:** `website.page_published` o `website.page_retired` (els de E-13 i E-17).
- **Estat:** funciona.
- **Depèn de:** E-15.
- **Alimenta:** E-02; A-89 (l'avís a qui la va programar).

<a id="e-17"></a>
### E-17 · Retirar i recuperar una pàgina

- **Qui:** Administrador, President i Responsable de comunicació (WP1b; o «només les seves pàgines»).
- **On:** Web pública → Pàgines i destacades → pestanya «Pàgines» → una pàgina → Versions (`…/retira/` i `…/recupera/`); a la llista, «Recupera-la».
- **Entra i surt:** retirar fa que la pàgina deixi de sortir a la web; cap pàgina no s'esborra. Recuperar torna la pàgina a esborrany amb el contingut de l'última versió, o amb l'esborrany que ja hi havia, si n'hi havia un. El públic no la veu fins que es torna a publicar.
- **Estats:** publicada → retirada; retirada → esborrany.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.page_retired`, `website.page_recovered`.
- **Estat:** funciona.
- **Depèn de:** E-13.
- **Alimenta:** E-02; E-07.

<a id="e-18"></a>
### E-18 · Qui edita aquesta pàgina (editors per pàgina)

- **Qui:** només l'Administrador (M3, `core.accounts.manage`, protegit).
- **On:** Web pública → Pàgines i destacades → pestanya «Pàgines» → «Qui l'edita» (`/gestio/web/pagines/<id>/editors/`).
- **Entra i surt:** s'assigna o es retira una pàgina a un compte d'administrador que té WP1a o WP1b amb l'abast «només les seves pàgines». Cal una nota obligatòria, la casella de revisió del resum i un codi TOTP nou. Aquest compte només veurà i editarà les pàgines assignades. Retirar-la es confirma en una finestra (des de la #1156).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** — (no s'envia cap avís).
- **Registre d'activitat:** `website.page_editor_assigned`, `website.page_editor_removed` (amb el número del compte i la nota).
- **Estat:** funciona.
- **Depèn de:** F (Matriu de rols i permisos), per donar l'abast «només les seves pàgines»; A (Comptes d'administrador i rols).
- **Alimenta:** E-08; E-09; E-13.

<a id="e-19"></a>
### E-19 · Carregar les pàgines inicials de cris1954.cat

- **Qui:** qui instal·la la plataforma, amb l'ordre `python manage.py carrega_pagines_inicials --compte <entrada>`. El compte que s'hi dona ha de tenir WP1 i WP9.
- **On:** ordre del servidor; no té pantalla.
- **Entra i surt:** crea en esborrany les pàgines de cris1954.cat (`initial_pages.json`), el menú principal, el menú del peu i la capçalera i el peu, si encara no hi són. No publica res i no toca res del que ja existeixi; des de la #972, tampoc no torna a crear una pàgina que ha canviat d'adreça. A la demo, `seed_demo_data` també ho fa amb les fotos i, a més, publica les pàgines i encén la portada (R18-14) i les imatges (#1027). Des de la #1027 (P-1131 = C), els textos ja no porten codis interns com «(P-728)», i una prova falla si en torna a sortir cap; una pàgina que ja s'havia carregat conserva el text vell. Des de la #1065 (ENC-067) també hi ha «Avís legal» i «Política de galetes», amb un avís visible «Text provisional» (P-1132 = C, P-730 = B; hi falten la inscripció registral i el representant del club: P-1240), i la pàgina de cursos ensenya els propers cursos amb el preu de l'activitat, sense cap preu escrit (P-726 i P-727 = B). A producció, la secretaria ha de validar cada dada (adreça, telèfon, horari i enllaços) abans de publicar-les (H7 de la checklist). La «Política de galetes» diu també què es guarda al navegador de l'administració i de l'àrea personal: si és plegat «Com es fa» de la conciliació (B-47, #1193) i on tornar des de la barra del mòbil (F-31, #1194). Una pàgina que ja s'havia carregat conserva el text vell.
- **Estats:** pàgines noves → esborrany.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** els de E-21 (`website.menu_item_saved`, `website.chrome_saved`).
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** E-46 (les adreces canviades).
- **Alimenta:** E-08; E-21; F (Dades de demostració).

<a id="e-46"></a>
### E-46 · Canviar el títol i l'adreça d'una pàgina

- **Qui:** Administrador, President i Responsable de comunicació: una pàgina en esborrany, WP1a; una de publicada, WP1b (veure i editar, o «només les seves pàgines»). Des de la #972 (ENC-030 b).
- **On:** Web pública → Pàgines i destacades → pestanya «Pàgines» → una pàgina → «Títol i adreça» (`/gestio/web/pagines/<id>/dades/`).
- **Entra i surt:** el títol i l'adreça nous. En una pàgina publicada, el canvi es veu de seguida, sense tornar a publicar, i l'adreça antiga porta a la nova (301), també si es canvia mentre és retirada. Es rebutja una adreça repetida o que ja fa servir una pantalla de la plataforma. La plantilla, l'ordre, el color d'accent i «al menú» encara no es poden canviar ([MAN-34](../mancances.md#millora)).
- **Estats:** — (la pàgina no canvia d'estat).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.page_details_changed` (valor anterior i nou).
- **Estat:** funciona.
- **Depèn de:** E-08; E-09.
- **Alimenta:** E-02 (l'adreça i la redirecció); E-10; E-19.

## Activitats destacades, menú, fotos i vídeo

<a id="e-20"></a>
### E-20 · Activitats destacades de la web

- **Qui:** Administrador, President i Responsable de comunicació (WP1a amb l'abast complet; amb «només les seves pàgines», no).
- **On:** Web pública → Pàgines i destacades → pestanya «Activitats destacades» (`/gestio/web/destacades/`, `…/afegeix/`, `…/<id>/`).
- **Entra i surt:** es tria una activitat publicada del 02 (opcionalment, amb dates de visibilitat «des del» i «fins al»), se'n canvia l'ordre o es treu de la llista. Només es desa la referència, no cap còpia de les dades. A cada petició es tornen a llegir les dades públiques: una activitat que el 02 retira o que ja no és pública es marca a la pantalla i desapareix de la web sense fer res més.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.featured_added`, `website.featured_removed`, `website.featured_moved`.
- **Estat:** funciona.
- **Depèn de:** C (Publicar una activitat / llista pública d'activitats).
- **Alimenta:** E-02 (bloc «Activitats destacades»).

<a id="e-21"></a>
### E-21 · Menú principal, capçalera i peu de la web

- **Qui:** Administrador, President i Responsable de comunicació (WP9, veure i editar).
- **On:** Web pública → Menú, capçalera i peu (`/gestio/web/menu/`, `…/nou/`, `…/<id>/`, `…/<id>/treu/`).
- **Entra i surt:** per a cada enllaç s'entren el text, una pàgina o una adreça (`https:` o una ruta que existeixi) i l'ordre, amb submenú d'un sol nivell. La capçalera i el peu són un text, i cada desada en crea una versió nova. Al visitant, els enllaços a `/contacte/` i a `/butlleti/` s'amaguen mentre el seu interruptor és apagat. El menú del peu existeix (el creen les pàgines inicials), però aquesta pantalla només edita el menú principal.
- **Estats:** —
- **Ajustos i interruptors:** `website.contact_enabled`, `website.newsletter_enabled` (amaguen els enllaços).
- **Avisos i correus:** —
- **Registre d'activitat:** `website.menu_item_saved`, `website.menu_item_removed`, `website.chrome_saved`.
- **Estat:** funciona.
- **Depèn de:** E-13 (les pàgines que s'enllacen); E-19.
- **Alimenta:** E-01; E-02; E-03; E-04.

<a id="e-22"></a>
### E-22 · Biblioteca de fotos i fitxers de la web

- **Qui:** Administrador, President i Responsable de comunicació (WP3, veure i editar), però només a través del servei.
- **On:** no hi ha cap pantalla per pujar fotos, completar-ne l'autor o el permís, posar el punt focal o retirar-les. La P-843 es va respondre amb «cap pantalla nova» ([MAN-51](../mancances.md#millora)). Les fotos hi entren per tres camins: `seed_demo_data` (només en local i a la demo), les miniatures de YouTube (E-23) i el vídeo propi dels tutorials (E-24). Les fotos d'activitat del 02 no hi entren: es fan servir directament.
- **Entra i surt:** el servei accepta JPEG i PNG (i PDF, E-25: des de la #1061 se'n treuen les metadades) fins a la mida màxima. Torna a codificar cada imatge (cosa que en treu l'EXIF i el GPS) i en fa mides WebP de 480, 960 i 1600 px. Guarda l'autor (text o una persona de la 00), el permís d'ús, el text alternatiu, si s'hi veuen persones, si hi surten menors d'edat i el consentiment. Des de la #958 (P-1050 = B), una foto o un vídeo amb menors no es publica mai, perquè la biblioteca no pot dir qui hi surt; una foto amb persones d'abans, tampoc. Una foto retirada deixa de sortir a la web a la petició següent.
- **Estats:** foto activa → retirada.
- **Ajustos i interruptors:** `website.upload_max_mb` (10); `website.unknown_author` («C.R.I.S.»: el crèdit quan no se sap l'autor).
- **Avisos i correus:** —
- **Registre d'activitat:** `website.media_changed`, `website.media_retired`.
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** A (Persones), per lligar l'autor.
- **Alimenta:** E-06; E-08; E-09; E-13; E-25; E-26; E-28; E-44; E-23; E-24.

<a id="e-23"></a>
### E-23 · Vídeo de YouTube a la web (clic per carregar)

- **Qui:** qui edita la pàgina (WP1a) en tria el vídeo; el visitant el mira.
- **On:** bloc «Vídeo», amb l'origen «YouTube», de l'editor (E-09).
- **Entra i surt:** s'entra l'identificador del vídeo. En desar el bloc, el servidor baixa la miniatura i la desa a la biblioteca marcada «s'hi veuen persones» i sense consentiment. Per això el bloc no es pot publicar fins que algú amb WP3 la revisa. Abans del clic, el visitant només veu la miniatura i l'avís, i el navegador no demana res a Google. En prémer, es carrega `youtube-nocookie.com`.
- **Estats:** —
- **Ajustos i interruptors:** `website.youtube_enabled` (apagat; AJ07-15, Administrador); `website.youtube_notice` (text de l'avís, P-574 resposta).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.youtube_enabled`, espera la P-685, oberta: si a la miniatura s'hi poden veure persones).
- **Depèn de:** E-09; E-22.
- **Alimenta:** E-02.

<a id="e-24"></a>
### E-24 · Vídeo propi (bloc de vídeo i tutorials)

- **Qui:** pujar-lo: qui té WP4 a la fitxa del tutorial, si també té WP3. Al bloc «Vídeo» amb l'origen «Vídeo propi», es tria un vídeo que ja és a la biblioteca.
- **On:** Web pública → Ajuda de la web → pestanya «Tutorials» → un tutorial (camp «O puja un vídeo nou (MP4)»); bloc «Vídeo» de l'editor.
- **Entra i surt:** s'hi entra un MP4 (es comprova pel contingut), amb l'autor, el permís i si hi surten persones o menors d'edat (des de la #958; amb menors es desa, però no es publica mai). Les metadades del vídeo no se'n treuen. Es pinta si el fitxer es pot publicar.
- **Estats:** —
- **Ajustos i interruptors:** `website.video_upload_enabled` (apagat; AJ07-17, Administrador); `website.upload_max_mb` (10).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.video_upload_enabled`, espera les P-610 i P-687, obertes, i la prova a l'iPhone de la P-774).
- **Depèn de:** E-22; E-28.
- **Alimenta:** E-02; E-05.

<a id="e-25"></a>
### E-25 · Fitxers PDF a la web (bloc «Fitxer»)

- **Qui:** qui edita la pàgina (WP1a); la pujada, WP3.
- **On:** bloc «Fitxer» de l'editor (E-09).
- **Entra i surt:** un PDF de la biblioteca, que es descarrega com a fitxer. Des de la #973 el bloc es pinta a la web i el PDF es serveix, només amb l'interruptor encès; els PDF ja no depenen de l'interruptor de les fotos. No hi ha cap pantalla per pujar-ne: només des del codi (E-22, [MAN-51](../mancances.md#millora)). Des de la #1061 (ENC-065, P-691 = A), en pujar-lo es reescriu sense les metadades (el nom de qui l'ha fet), les dades de les fotos, les signatures, els fitxers adjunts ni el JavaScript; es rebutja un PDF amb contrasenya, malmès, sense cap pàgina o que costa més de 20 segons. Des de la #1259 (ENC-065), si una foto JPG del PDF en porta una altra d'enganxada al darrere, també es treu, i un PDF amb una foto escrita dins del contingut de la pàgina es rebutja, amb el que s'ha de fer per refer-lo (P-1337 = A, decisió 140; la regla del pla ja ho diu).
- **Estats:** —
- **Ajustos i interruptors:** `website.pdf_uploads_enabled` (apagat; AJ07-20, Administrador).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.pdf_uploads_enabled`, espera la pantalla per pujar-ne i el sí del propietari; la P-691 ja és feta).
- **Depèn de:** E-06 (servir el PDF); E-22.
- **Alimenta:** E-02; E-09 (s'ofereix a «Bloc nou» amb l'interruptor encès).

## Notícies i ajuda (administració)

<a id="e-26"></a>
### E-26 · Notícies: redactar, publicar i retirar

- **Qui:** Administrador, President i Responsable de comunicació (WP2, veure i editar).
- **On:** Web pública → Notícies (`/gestio/web/noticies/`, `…/nova/`, `…/<id>/`, `…/<id>/publica/`, `…/<id>/retira/`).
- **Entra i surt:** s'entren el títol, l'adreça, la data, el text i una foto de la biblioteca. Per publicar, la foto ha de complir les mateixes condicions que a les pàgines. Per retirar cal un motiu, en una finestra des de la #1143.
- **Estats:** esborrany → publicada → retirada.
- **Ajustos i interruptors:** `website.news_on_home` (3), per al bloc «Notícies recents».
- **Avisos i correus:** —
- **Registre d'activitat:** `website.news_published`, `website.news_retired` (amb el motiu).
- **Estat:** funciona.
- **Depèn de:** E-22.
- **Alimenta:** E-03; E-02; E-07.

<a id="e-27"></a>
### E-27 · Preguntes freqüents: temes, preguntes, publicar i retirar

- **Qui:** Administrador, President, Responsable de comunicació i Junta (WP4, veure i editar).
- **On:** Web pública → Ajuda de la web → pestanya «Preguntes freqüents» (`/gestio/web/ajuda/`, `…/temes/nou/`, `…/nova/`, `…/<id>/`, `…/<id>/publica/`).
- **Entra i surt:** s'entren el tema (nom i ordre) i la pregunta (tema, pregunta, resposta i ordre). Una pregunta es publica o es retira, i no s'esborra res.
- **Estats:** pregunta no publicada ↔ publicada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.help_published`, `website.help_retired`, `website.help_changed` (amb el valor anterior).
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** E-04; E-02 (bloc «Preguntes d'un tema»); F-38 (la cerca global).

<a id="e-28"></a>
### E-28 · Tutorials: crear, lligar a una pantalla, publicar i retirar

- **Qui:** Administrador, President, Responsable de comunicació i Junta (WP4, veure i editar).
- **On:** Web pública → Ajuda de la web → pestanya «Tutorials» (`/gestio/web/tutorials/`, `…/nou/`, `…/<id>/`, `…/<id>/publica/`).
- **Entra i surt:** s'entren el títol, l'adreça, els passos, una foto de la biblioteca, un vídeo (E-24), el codi de la pantalla on ha de sortir «Mira com es fa» i l'ordre. Un tutorial nou es desa sense publicar.
- **Estats:** no publicat ↔ publicat.
- **Ajustos i interruptors:** `website.video_upload_enabled` (per pujar-hi vídeo).
- **Avisos i correus:** —
- **Registre d'activitat:** `website.tutorial_published`, `website.tutorial_retired`, `website.tutorial_changed`.
- **Estat:** funciona.
- **Depèn de:** E-22; E-24.
- **Alimenta:** E-04; E-05; E-07; F-38 (la cerca global).

## Contacte

<a id="e-29"></a>
### E-29 · Enviar un missatge pel formulari de contacte

- **Qui:** Qualsevol persona (pública).
- **On:** `/contacte/` i el bloc «Formulari de contacte» de les pàgines.
- **Entra i surt:** s'entren el motiu (de la llista activa), el nom, el correu, el missatge i l'acceptació de la política de privacitat vigent. Surt un missatge «nou» que guarda la versió del text acceptat, i la mateixa resposta per a tothom. Un robot (camp parany o menys de 3 segons) o un origen que ha passat el límit rep la mateixa resposta i no es desa res. També hi surten les dades de contacte del club.
- **Estats:** missatge nou.
- **Ajustos i interruptors:** `website.contact_enabled` (apagat d'inici; AJ07-6, Administrador): apagat, «no trobat». `website.club_contact` (text de les dades del club, buit d'inici).
- **Avisos i correus:** plantilla `avis-missatge-contacte` (només amb el nom del motiu) als comptes amb WP5 que tenen algun rol del motiu.
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.contact_enabled`; la P-486 està resposta, decisió 115, i ara espera el sí del propietari).
- **Depèn de:** E-31; F (Textos legals), per a la política de privacitat; A (límit per origen de «Fer-se soci», compartit).
- **Alimenta:** E-30; E-45.

<a id="e-30"></a>
### E-30 · Safata de missatges de contacte: veure, respondre i tancar

- **Qui:** Secretaria i Administrador (WP5, veure i editar). Cada compte només veu els missatges dels motius que tenen algun dels seus rols.
- **On:** Web pública → Contacte → pestanya «Missatges» (`/gestio/web/contacte/`, `…/<id>/`, `…/<id>/respon/`, `…/<id>/tanca/`).
- **Entra i surt:** la resposta s'escriu i s'envia per correu des de cris@cris1954.cat. Tancar un missatge sense respondre demana un motiu sense dades del visitant. Un missatge fora de l'abast dona «no trobat». Els missatges acabats fa més dels mesos de conservació desapareixen de la safata (E-32). Des de la #1183 (ENC-121), els missatges es busquen pel motiu, el nom i el correu, es filtren pel dia que van arribar i pel motiu, i s'ordenen; cada compte continua veient només els seus. Des de la #1196 (ENC-129), també es filtren per estat.
- **Estats:** nou → respost; nou → tancat.
- **Ajustos i interruptors:** `website.contact_retention_months` (12).
- **Avisos i correus:** plantilla `resposta-contacte` al visitant (només el motiu i la resposta; el text que l'envolta es canvia a Ajustos des de la #956).
- **Registre d'activitat:** `website.contact_answered`, `website.contact_closed` (amb el motiu).
- **Estat:** funciona. Sense el formulari encès, només hi arriben els missatges de la demo.
- **Depèn de:** E-29; E-31; F-18 (text del correu).
- **Alimenta:** E-32; E-45; F-29 (els missatges nous són una xifra de la cua de feina de la secretaria des de la #881 i de la de l'Administrador des de la #944).

<a id="e-31"></a>
### E-31 · Motius de contacte i a qui arriba cada un

- **Qui:** Administrador (WP8, veure i editar).
- **On:** Web pública → Contacte → pestanya «Motius» (`/gestio/web/contacte/motius/`, `…/nou/`, `…/<id>/`).
- **Entra i surt:** s'entren el nom, l'ordre, si és actiu i els rols que el reben. Els motius inicials són Cursos, Sortides, Quotes, Llicències i Altres, tots cap a la Secretaria.
- **Estats:** actiu ↔ inactiu.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.contact_reason_changed` (abans i després).
- **Estat:** funciona.
- **Depèn de:** F (Matriu de rols i permisos), per a la llista de rols.
- **Alimenta:** E-29; E-30.

<a id="e-32"></a>
### E-32 · Bloquejar i anonimitzar els missatges de contacte antics

- **Qui:** El sistema (el bloqueig és automàtic, per data; l'anonimització la fa la tasca diària `website.purge_contact_messages`, a les 3.35).
- **On:** —
- **Entra i surt:** un missatge respost o tancat fa més de `website.contact_retention_months` queda bloquejat: surt de la safata i només es pot consultar amb E-33. Passats `website.contact_blocked_months` més, se n'esborren el nom, el correu, el text, la resposta i el motiu de tancament. En queden el motiu de contacte, les dates i l'estat.
- **Estats:** respost o tancat → bloquejat → anonimitzat.
- **Ajustos i interruptors:** `website.contact_retention_months` (12); `website.contact_blocked_months` (36, de 0 a 36).
- **Avisos i correus:** —
- **Registre d'activitat:** `website.contact_anonymised` (actor del sistema `website.contact_retention`, sense el contingut).
- **Estat:** funciona.
- **Depèn de:** E-30.
- **Alimenta:** E-33.

<a id="e-33"></a>
### E-33 · Consultar un missatge de contacte bloquejat

- **Qui:** Administrador (WP11, veure).
- **On:** Accés i RGPD → Missatges de contacte bloquejats (`/gestio/web/contacte/bloquejats/`, `…/<id>/`).
- **Entra i surt:** la llista (fins a 200) no mostra el contingut. Per veure'l cal escriure el motiu de la consulta.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `website.contact_blocked_viewed` (amb el motiu).
- **Estat:** funciona.
- **Depèn de:** E-32.
- **Alimenta:** —

## Butlletí

<a id="e-34"></a>
### E-34 · Subscriure's al butlletí des de la web i confirmar-ho

- **Qui:** Qualsevol persona (pública). Un soci amb sessió que obre `/butlleti/` va a la seva pàgina (E-36).
- **On:** `/butlleti/`, el bloc «Subscripció al butlletí», l'enllaç de la llista d'activitats quan és buida (C-20, des de la #1082) i `/butlleti/confirmar/<testimoni>/`.
- **Entra i surt:** s'entren el correu i l'acceptació del text vigent del butlletí. Tothom rep la mateixa resposta. Surt una subscripció pendent i un correu amb l'enllaç. Confirmar demana prémer un botó, no només obrir l'enllaç. En confirmar, si el correu és el d'entrada d'un compte personal actiu, també queda donat el consentiment de la 00.
- **Estats:** subscripció pendent → confirmada; l'enllaç caduca passades les hores de l'ajust.
- **Ajustos i interruptors:** `website.newsletter_enabled` (apagat d'inici; AJ07-4, Administrador): apagat, «no trobat». `website.newsletter_confirm_hours` (48).
- **Avisos i correus:** plantilla `confirmacio-butlleti` al correu entrat (a la cua, amb el límit per destinatari).
- **Registre d'activitat:** — (la traça és la del butlletí: esdeveniments «demanada» i «confirmada», amb la versió del text).
- **Estat:** apagada (interruptor `website.newsletter_enabled`, espera la P-42, oberta: confirmar Brevo i l'origen i el consentiment de la llista actual; i el sí del propietari).
- **Depèn de:** F (Textos legals), pel text del butlletí; A (límit per origen); A-31 (retirar el consentiment en dona de baixa); E-02; E-39; C-20 (l'enllaç).
- **Alimenta:** E-35; E-41 (a qui s'avisa que s'atura); E-40; E-43; E-45; E-47; A (Consentiments).

<a id="e-35"></a>
### E-35 · Donar-se de baixa del butlletí

- **Qui:** Qualsevol persona amb l'enllaç del correu (pública); també el programa de correu, amb la baixa d'un clic.
- **On:** `/butlleti/baixa/<testimoni>/`.
- **Entra i surt:** obrir l'enllaç només mostra la pàgina. Allà es pot triar una alternativa («Només les sortides i els cursos», «Un resum al mes») o donar-se de baixa. Si l'enllaç no és vàlid, es demana el correu i s'hi envia un enllaç nou, amb la mateixa resposta tant si està subscrit com si no. La baixa substitueix el correu per una adreça anonimitzada, retira el consentiment, desa un «no» per a l'excepció de client i amaga l'avís de l'inici. L'alternativa triada es desa, surt al llistat de subscriptors (E-47), i des de la #1032 (P-1073 = A) decideix quins butlletins rep (E-40).
- **Estats:** pendent o confirmada → baixa.
- **Ajustos i interruptors:** `website.newsletter_alternatives` (llista, una per línia). Funciona sempre, també amb el butlletí apagat.
- **Avisos i correus:** plantilla `enllac-baixa-butlleti` (quan l'enllaç no és vàlid).
- **Registre d'activitat:** — (esdeveniment de baixa del butlletí; la retirada del consentiment la registra la 00).
- **Estat:** funciona.
- **Depèn de:** E-34; E-40; E-43; F-18 (text del correu).
- **Alimenta:** E-40 (la preferència); E-41; E-47 (la preferència); A (Consentiments).

<a id="e-36"></a>
### E-36 · El butlletí des de l'àrea del soci

- **Qui:** El soci, o qualsevol persona amb compte personal, a la seva àrea. Un compte d'administrador rep «no trobat».
- **On:** Menú del soci → Configuració → Butlletí (`/socis/butlleti/`); l'entrada s'amaga si l'interruptor és apagat.
- **Entra i surt:** es pot subscriure al moment, sense doble confirmació, perquè el correu d'entrada ja és verificat. També pot triar l'alternativa, que decideix quins butlletins rep (E-40), o donar-se de baixa. Els avisos de quotes i activitats continuen arribant, perquè no són el butlletí. Des de la #991 (ENC-040), retirar el consentiment del butlletí al perfil (A-31) en dona de baixa al moment, també d'un enviament que ja és a la cua, i compta com un «no» per a l'excepció de client (E-41). Des de la #992 (ENC-040 b), si la persona canvia el correu d'entrada (A-11), la subscripció passa a l'adreça nova.
- **Estats:** sense subscripció → confirmada → baixa.
- **Ajustos i interruptors:** `website.newsletter_enabled` (apagat); `website.newsletter_alternatives`.
- **Avisos i correus:** —
- **Registre d'activitat:** `website.newsletter_subscribed` (amb l'origen «area»); `website.newsletter_moved` (canvi de correu, A-11); el consentiment, a la 00.
- **Estat:** apagada (interruptor `website.newsletter_enabled`, espera la P-42 i la P-1230).
- **Depèn de:** A-31 (consentiments); A-11 (canvi de correu); E-41 (el «no» d'un formulari); F (Textos legals).
- **Alimenta:** E-40; E-41 (un «no»); E-43; E-47.

<a id="e-37"></a>
### E-37 · Avís «Rep el butlletí» a l'inici del soci

- **Qui:** El soci, o una persona amb compte personal, a la seva àrea.
- **On:** inici de l'àrea personal (`core/home.html`); per tancar-lo, `/socis/butlleti/avis/tanca/`.
- **Entra i surt:** surt un avís discret si el compte no té cap subscripció amb el seu correu d'entrada i no l'ha tancat. Tancar-lo queda desat per compte.
- **Estats:** —
- **Ajustos i interruptors:** `website.newsletter_enabled` (apagat); cal que hi hagi un text del butlletí vigent.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.newsletter_enabled`, espera la P-42).
- **Depèn de:** E-36.
- **Alimenta:** E-36; A (Inici del soci).

<a id="e-38"></a>
### E-38 · Casella del butlletí en crear el compte i a «Fer-se soci»

- **Qui:** la persona que crea el compte personal o que fa «Fer-se soci» per a ella mateixa (els formularis són de A).
- **On:** el formulari de compte nou i el de «Fer-se soci» de A; el 07 hi posa el servei.
- **Entra i surt:** si es marca la casella, el consentiment de la 00 es dona al moment. La subscripció confirmada es crea en confirmar el correu del compte (senyal `email_verified`) o al moment, a «Fer-se soci» amb sessió. L'alta «per a una altra persona» no subscriu ningú. Si es marquen alhora aquesta casella i «No vull rebre informació d'activitats», val el «no» i no se subscriu ningú (#1032, P-1076 = A). Encendre l'interruptor més endavant no subscriu ningú a posteriori (P-706). Si l'adreça ja rebia el butlletí, el «no» li fa arribar un correu (#1064, E-41).
- **Estats:** sense subscripció → confirmada.
- **Ajustos i interruptors:** `website.newsletter_enabled` (apagat: només queda desat el consentiment).
- **Avisos i correus:** —
- **Registre d'activitat:** `website.newsletter_subscribed` (amb l'origen «signup» o «join»).
- **Estat:** apagada (interruptor `website.newsletter_enabled`, espera la P-42; la P-706 = A, decisió 131).
- **Depèn de:** A (Compte nou i verificació del correu); A (Fer-se soci); A (Consentiments); E-41 (el «no»).
- **Alimenta:** E-40; E-43; E-47.

<a id="e-39"></a>
### E-39 · Demanar la confirmació del butlletí en aprovar una alta

- **Qui:** El sistema, quan la Secretaria o l'Administrador aproven una alta (A).
- **On:** —
- **Entra i surt:** si el sol·licitant va acceptar el butlletí al formulari d'alta, se li envia el correu de doble confirmació a la seva adreça de contacte, amb la versió del text que va acceptar. No es fa si després de sol·licitar l'alta s'ha donat de baixa. Amb un menor de 14 anys, l'acceptació del representant no s'hi fa servir.
- **Estats:** subscripció pendent.
- **Ajustos i interruptors:** `website.newsletter_enabled` (apagat: no fa res).
- **Avisos i correus:** plantilla `confirmacio-butlleti` al sol·licitant.
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.newsletter_enabled`, espera la P-42; P-994 resposta provisional, decisió 120).
- **Depèn de:** A (Aprovar una alta).
- **Alimenta:** E-34 (la confirmació); E-47.

<a id="e-40"></a>
### E-40 · Redactar i enviar el butlletí

- **Qui:** Administrador, President i Responsable de comunicació (WP6, veure i editar). Veuen quants destinataris hi ha, mai qui són.
- **On:** Web pública → Butlletí (`/gestio/web/butlleti/`, `…/nou/`, `…/<id>/`, `…/<id>/envia/`); l'entrada del menú s'amaga si l'interruptor és apagat.
- **Entra i surt:** s'entren l'assumpte i el text de l'esborrany. Enviar demana confirmar-ho i es fa una sola vegada. Des de la #1032 (ENC-058, P-1073 = A), el formulari porta una casella per a cada alternativa de l'ajust, amb quantes subscripcions l'han triada (mai qui), totes marcades d'inici: qui l'envia desmarca les que no han de rebre aquell butlletí. Qui no n'ha triat cap el rep sempre, i des de la #1064 (ENC-066, P-1233 = B) les preferències antigues, que ja no són a l'ajust però algú encara té, també hi tenen casella, amb la marca «preferència antiga». Si amb la tria no l'ha de rebre ningú, no s'envia. Es crea un enviament per a cada subscripció confirmada que hi entra (també les de client, si E-41 és encès), que es posen a la cua en lots de 50 (tasca `website.send_newsletter_batch`). Surten els recomptes: destinataris, enviats, fallits i baixes posteriors. L'Administrador hi té el botó «Subscriptors» (E-47, des de la #974).
- **Estats:** butlletí esborrany → enviat.
- **Ajustos i interruptors:** `website.newsletter_enabled` (apagat: «no trobat»); `website.newsletter_alternatives` (les caselles).
- **Avisos i correus:** plantilla `butlleti` a cada subscriptor, amb l'enllaç de baixa i la baixa d'un clic (prioritat de butlletí dins del límit diari de la 00). El text que envolta el contingut es canvia a Ajustos des de la #956.
- **Registre d'activitat:** `website.newsletter_sent` (amb el nombre de destinataris i les alternatives desmarcades).
- **Estat:** apagada (interruptor `website.newsletter_enabled`, espera la P-42 i el sí del propietari; la P-1073, la P-1076, la P-1230 i la P-1233 ja són fetes, a les #1032 i #1064; la P-485, que el butlletí surti per la cua pròpia, està resposta).
- **Depèn de:** E-34; E-35 (la preferència); E-36; E-38; E-41; A (Cua de correu); F-18 (text del correu).
- **Alimenta:** E-35; E-47.

<a id="e-41"></a>
### E-41 · Butlletí per l'excepció de client (qui ha pagat)

- **Qui:** El sistema (reacció a l'esdeveniment `charge.paid`). La casella «No vull rebre informació d'activitats del C.R.I.S.» la marca la persona als formularis de A i de C.
- **On:** —
- **Entra i surt:** quan es paga una quota, una inscripció o una llicència, la persona queda subscrita al butlletí «com a client», sense doble confirmació, amb el correu de contacte o el d'un compte actiu. No es fa si ja té una subscripció (de qualsevol tipus) o si ha dit que no. En enviar, només reben el butlletí per aquesta via els socis actius i qui ha pagat una activitat, un curs o una llicència dins del termini. La casella i qualsevol baixa desen un «no» (com a empremta del correu), també amb l'interruptor apagat. Des de la #1032 (P-1076 = A), la casella atura també el butlletí a què l'adreça ja estava subscrita, confirmat o pendent; amb la sessió oberta, també retira el consentiment (A-31). En un formulari públic l'adreça encara no s'ha verificat: algú podria aturar el butlletí d'una altra persona. Per això, des de la #1064 (ENC-066, P-1230 = B), el butlletí s'atura al moment i surt un correu a l'adreça amb l'enllaç per tornar-s'hi a subscriure: a «Crea el compte» (també amb Google), «Fer-se soci» des de la web i la llicència de no socis, i només si l'adreça s'hi havia subscrit i ho havia confirmat, amb el butlletí encès. Des del taulell no surt cap correu, i a un client sense consentiment tampoc (P-1241 = A).
- **Estats:** sense subscripció → confirmada (de client); un «no» → baixa, també d'una subscripció amb consentiment.
- **Ajustos i interruptors:** `website.client_exception_enabled` (apagat d'inici; AJ07-24, Administrador); `website.client_exception_months` (12).
- **Avisos i correus:** `butlleti-aturat` a l'adreça que s'atura (text editable); a més, rep el butlletí de E-40.
- **Registre d'activitat:** `website.client_exception_added` (actor del sistema `website.client_exception`).
- **Estat:** apagada (interruptor `website.client_exception_enabled`; la P-710 està resposta, definitiva a la decisió 115, i ara espera el sí del propietari).
- **Depèn de:** B (Pagar un càrrec: esdeveniment `charge.paid`); A (Socis actius); A-06, A-08, A-42 i A-43 (la casella del «no»); E-34; F-18 (text del correu); C (Inscripcions, C-21 i C-23, i llicències, C-61 i C-64, amb la casella del «no»); E-35 i E-36 (un «no»).
- **Alimenta:** E-36 i E-38 (el «no»); E-40; E-47; A-31 (retira el consentiment).

<a id="e-47"></a>
### E-47 · Subscriptors del butlletí: veure'ls i exportar-los

- **Qui:** Administrador (WP7; ningú més, d'inici). Des de la #974 (ENC-030 a).
- **On:** Web pública → Butlletí → «Subscriptors» (`/gestio/web/butlleti/subscriptors/`).
- **Entra i surt:** el llistat, de 50 en 50, amb el correu, l'estat i la data. D'entrada surten els qui avui rebrien el butlletí; des de la #1206 (ENC-139), el filtre «Estat» ensenya els que encara no han confirmat el correu, a part i mai barrejats (P-1287, opció per defecte). Es busca pel correu, es filtra per dates i s'ordena (#1183). Si el correu és només d'una persona i el compte en pot obrir la fitxa, hi porta (A-49 o A-93); si és compartit, no. «Descarrega el CSV» (el nom del botó des de la #1018, ENC-049) dona el correu i la preferència de les files filtrades, protegit contra fórmules, i mai els pendents de confirmar; fins a la #1206 portava sempre tots els confirmats. No s'hi pot afegir ni treure ningú. Importar la llista actual de Brevo no és fet (P-42).
- **Estats:** — (només lectura).
- **Ajustos i interruptors:** `website.newsletter_enabled` (apagat: «no trobat»).
- **Avisos i correus:** —
- **Registre d'activitat:** `website.subscribers_exported` (quantes files, els filtres i l'empremta del fitxer; cap correu ni el text buscat).
- **Estat:** apagada (interruptor `website.newsletter_enabled`, espera la P-42).
- **Depèn de:** E-34; E-35 (la preferència); E-36; E-38; E-39; E-40 (el botó); E-41.
- **Alimenta:** el fitxer surt de l'app; A-93 (l'enllaç i la línia «Butlletí»); A-49 (l'enllaç).

## Correus per fer-se soci

<a id="e-42"></a>
### E-42 · Correu de benvinguda a qui crea un compte i no és soci

- **Qui:** El sistema (senyal `email_verified`, quan un compte personal nou confirma el correu).
- **On:** —
- **Entra i surt:** un sol correu informatiu del compte: què pot fer a la plataforma i l'enllaç a «Fer-se soci», sense ofertes ni preus. No s'envia si la persona ja té fitxa de soci, activa o impagada (des de la #904, decisió 125, amb el servei `members.has_membership`).
- **Estats:** —
- **Ajustos i interruptors:** `website.join_emails_enabled` (apagat; AJ07-23, Administrador). El text és editable (`texts-members.benvinguda-compte`).
- **Avisos i correus:** plantilla `benvinguda-compte` a la persona.
- **Registre d'activitat:** —
- **Estat:** apagada (interruptor `website.join_emails_enabled`; la P-770 està resposta, definitiva a la decisió 115, i ara espera el sí del propietari).
- **Depèn de:** A (Compte nou i verificació del correu); A (Té fitxa de soci?, actiu o impagat: A-70).
- **Alimenta:** A (Fer-se soci).

<a id="e-43"></a>
### E-43 · Seguiment per fer-se soci als subscrits que no són socis

- **Qui:** El sistema (tasca diària `website.send_join_followups`, a les 10.00).
- **On:** —
- **Entra i surt:** un sol correu, passats els dies de l'ajust des de la confirmació, als subscrits per consentiment (no als de client) que tenen un compte personal actiu i no tenen fitxa de soci (ni activa ni impagada, #904). Porta l'enllaç a «Fer-se soci» i la baixa d'un clic. No es repeteix.
- **Estats:** —
- **Ajustos i interruptors:** `website.join_emails_enabled` (apagat); `website.join_followup_days` (7; amb 0, no s'envia).
- **Avisos i correus:** plantilla `seguiment-fer-se-soci`.
- **Registre d'activitat:** — (esdeveniment «followup» de la subscripció).
- **Estat:** apagada (interruptor `website.join_emails_enabled`; la P-770 està resposta i ara espera el sí del propietari).
- **Depèn de:** E-34; E-36; E-38; A (Té fitxa de soci?, actiu o impagat: A-70).
- **Alimenta:** A (Fer-se soci); E-35.

## Serveis per a altres àrees

<a id="e-44"></a>
### E-44 · Exportar i anonimitzar les dades de la web d'una persona (RGPD)

- **Qui:** El sistema, quan A tramita una sol·licitud RGPD (mòdul «web» registrat a la base comuna).
- **On:** — (la pantalla és la de A).
- **Entra i surt:** l'exportació inclou els missatges de contacte, les subscripcions i les fotos de què la persona és autora (sense el fitxer), trobats pels seus correus. Si una adreça també és d'una altra persona activa, no es toca i el resum ho diu. L'anonimització buida els missatges (un missatge nou queda tancat), dona de baixa les subscripcions i canvia el crèdit de les fotos per «C.R.I.S.».
- **Estats:** missatge → anonimitzat (i tancat, si era nou); subscripció → baixa.
- **Ajustos i interruptors:** `website.unknown_author`.
- **Avisos i correus:** —
- **Registre d'activitat:** `website.media_author_anonymised`; la resta, al registre de l'RGPD de A.
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** A (Sol·licituds RGPD: exportar i esborrar); E-22.
- **Alimenta:** A (Sol·licituds RGPD).

<a id="e-45"></a>
### E-45 · Recomptes de la web per al dashboard

- **Qui:** El sistema; els mostra el dashboard (F) a qui té DB1.
- **On:** — (servei `website.counts`).
- **Entra i surt:** surten dues xifres sense cap persona: els subscriptors confirmats i els missatges de contacte nous.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** E-30; E-34; E-29.
- **Alimenta:** F (Dashboard i panells).

## Notes

- **Cap pantalla per a la biblioteca de fotos (E-22).** No es poden pujar fotos, completar-ne l'autor o el permís, posar-hi el punt focal ni retirar-les des de l'app (la P-843 es va respondre amb «cap pantalla nova»). A producció, les úniques fotos seran les d'activitat del 02, les miniatures de YouTube i el que es carregui a mà. La T-M07-47 (cerca de la persona autora) espera aquesta pantalla.
- **WP7, «Veure i exportar el llistat de subscriptors»:** té pantalla des de la #974 ([E-47](#e-47)), apagada amb el butlletí. No hi ha cap importació de la llista actual de Brevo (P-42).
- **Dades de la pàgina sense pantalla.** Des de la #972 el títol i l'adreça es canvien des de l'editor ([E-46](#e-46)). Després de crear una pàgina, encara no es poden canviar la plantilla, el color d'accent, «al menú» ni l'ordre ([MAN-34](../mancances.md#millora)).
- **Bloc «Fitxer» (PDF):** des de la #973 es pinta a la web i l'editor només l'ofereix amb l'interruptor encès (E-25). La pujada de PDF és apagada i no té pantalla (`website.pdf_uploads_enabled`); des de la #1061, un PDF es neteja en pujar-lo (P-691 = A).
- **Bloc «Secció»:** existeix al catàleg, però no es pot afegir des de l'editor (P-682 = A, decisió 131); des de la #973, el servidor també ho rebutja.
- **Blocs compartits:** des de la #924 (P-1202 = A, decisió 123) el codi demana WP9 per fer-los i canviar-los, com diu la matriu («Menús, capçalera, peu i blocs compartits»); inserir-ne un continua sent de WP1a. Amb la configuració inicial no canvia res per a ningú.
- **Excepció de client i correus per fer-se soci:** `website.client_exception_enabled` (AJ07-24) i `website.join_emails_enabled` (AJ07-23) tenen permís, i les P-710 i P-770 són definitives (decisió 115): només falta el sí del propietari per encendre'ls a producció. Els comentaris del codi ja ho diuen així des de la #931 (ENC-010).
- **Textos dels correus de la web:** des de la #956 (ENC-018), `resposta-contacte`, `butlleti` i `enllac-baixa-butlleti` es canvien a Ajustos (F-18), i des de la #1064 `butlleti-aturat`. `confirmacio-butlleti` i `avis-missatge-contacte` continuen al codi.
- **Menú del peu:** les pàgines inicials el creen, però la pantalla de menú (E-21) només edita el menú principal.
- **Avisos que falten:** des de la #971, qui programa una publicació rep un avís si falla (E-16). Encara ningú no en rep cap quan s'envia una pàgina a revisió (E-12) ni quan es retira o se li assigna una pàgina (E-18).
- **«Mira com es fa» (E-05):** només és a la pantalla de pagar un càrrec. Els tutorials lligats a altres pantalles no surten enlloc fins que la pantalla no hi posi l'etiqueta.
- **Demo:** des de la #1027 (P-1130 = B), la web de la demo i la del servidor de proves surten amb les fotos del club que ja són al repositori: els dos conjunts de `seed_demo_data` encenen les imatges públiques. Una base que ja era carregada no canvia sola. A producció, l'interruptor continua apagat (P-663).
- **Missatges de contacte nous:** des de la #881 són una xifra de la cua de feina de la secretaria a l'Inici de l'administració ([F-29](f-dashboard-configuracio.md#f-29)), a més del correu als comptes del motiu i de la xifra al dashboard. Des de la #944 també ho són a la cua de l'administrador, cadascú amb els motius dels seus rols.
- **Límit del contacte i del butlletí:** comparteixen el límit per origen de «Fer-se soci» (marcat `shortcut:` al codi). Si algú fa moltes altes des d'una adreça, se li bloquegen també el contacte i el butlletí.
