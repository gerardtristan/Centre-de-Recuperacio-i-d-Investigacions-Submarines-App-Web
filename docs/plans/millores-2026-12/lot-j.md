# Lot J. Editor de pàgines

**Què s'hi guanya:** s'edita la pàgina, no un formulari al costat d'una fotografia de la pàgina.
**Petició:** J1 i els recursos nous del 26/12/2026 (Montaje, Reflujo, Alambique, Probador i Fototeca) · **Respostes:** 16 = una edició com la de WordPress, i 17 = A · **Depèn de:** res. Són fitxers d'`apps/website`: pot anar en paral·lel amb qualsevol lot.

![Proposta: escriure sobre la pàgina](../../../design/wireframes/millores-2026-12/j1.jpg)

## Regles del lot

1. **El motor es queda:** la llista de blocs validada al servidor, les plantilles, els patrons, les versions, la publicació programada, el revisor i els permisos per pàgina. Cap migració de pàgines.
2. **El catàleg és tancat** (106, RN-M07-15): es tria entre fons, amplades i mides de la llista, mai un color o un estil lliure.
3. **Tot el que es fa arrossegant es pot fer amb botons i teclat.**
4. **Al mòbil** s'editen textos i fotos; les pàgines es munten a l'ordinador.
5. **La política de seguretat de la web no s'afluixa** (`style-src 'self'`, cap guió de fora).

**On:** `apps/website/editor.py`, `editor_views.py`, `editor_live.py` i `blocks.py`; `static/js/editor-web.js`; `templates/website/admin/page_editor.html`.

<a id="enc-158"></a>
## ENC-158 · J-1. Triar i moure un bloc sense recarregar · PILOT i DISSENY · L · `risc:mitja`

- **Què cal fer:** clicar un bloc el tria a l'instant, amb una barra a sobre: puja, baixa, duplica i treu. A l'esquerra, la llista de blocs amb icona i nom curt. A la dreta, el panell amb «Contingut» i «Aspecte». El servidor torna només el bloc canviat.
- **Criteris d'acceptació:** (1) triar un bloc no fa cap càrrega de pàgina ni mou la posició; (2) desfer i refer funcionen amb cada acció; (3) si dues persones editen la mateixa pàgina, la segona rep l'avís d'ara i no trepitja res; (4) els noms no passen de 40 caràcters i no porten emojis ni Markdown; (5) un bloc es copia i s'enganxa amb `Ctrl+C` i `Ctrl+V`, també en una altra pàgina que l'admeti; (6) si es perd la connexió, l'editor ho diu, guarda els canvis a la pàgina oberta i els torna a enviar; (7) cada avís del revisor porta al seu bloc.

<a id="enc-159"></a>
## ENC-159 · J-2. Escriure sobre la pàgina · PILOT · L · `risc:alt` (dependència nova) · després de l'ENC-158

- **Què cal fer:** títols, textos i botons s'escriuen on són. Als textos, una barra flotant amb negreta, cursiva, enllaç i llista.
- **Dependència:** ProseMirror (llicència MIT), desat al repositori amb la versió i la llicència, i carregat només a l'editor. Llegeix i escriu el Markdown que ja es desa.
- **Criteris d'acceptació:** (1) obrir i desar una pàgina sense tocar-la no en canvia ni un caràcter, provat amb totes les pàgines inicials; (2) enganxar des del Word només deixa el format permès; (3) un enllaç `javascript:` es rebutja al servidor; (4) accents, l·l i el teclat del mòbil funcionen; (5) la web pública no carrega aquest codi; (6) sense la peça, el camp de text d'ara continua funcionant.

<a id="enc-160"></a>
## ENC-160 · J-3. «+» entre blocs i seccions ja fetes · DISSENY i PILOT · M · `risc:mitja` · després de l'ENC-158

![Proposta: afegir un bloc o una secció](../../../design/wireframes/millores-2026-12/j2.jpg)

- **Què cal fer:** «+» entre dos blocs, o «/» en una línia buida, obre un tauler amb cercador i els blocs per grups: Text, Fotos, Columnes, Botons i Coses del club. A sota, seccions ja fetes amb miniatura: «Foto amb text», «Tres targetes» i «Crida per fer-se soci». Són els patrons d'ara, editables.
- **Secció «Projectes»:** els projectes del club (Minka, mostreig d'aigua…) amb les seves fotos. A l'ordinador, la foto segueix el cursor sobre la llista (Vistazo); al mòbil i amb el teclat, un carril de targetes (Desfile). Només fotos publicables.
- **Criteris d'acceptació:** (1) el bloc surt on s'ha clicat, no al final; (2) el cercador accepta sinònims («imatge», «foto»); (3) només s'ofereixen els blocs que la pàgina admet; (4) una secció inserida és independent del patró.

<a id="enc-161"></a>
## ENC-161 · J-4. Fotos sense sortir de la pàgina · PILOT i DISSENY · M · `risc:alt` (fitxers) · després de l'ENC-158

- **Què cal fer:** deixar anar una foto des de l'ordinador, «Substitueix», retall i punt central, sobre la mateixa foto. S'accepten també WebP i HEIC (els mòbils), que el servidor converteix: canvia la P-633.
  - **HEIC, de moment no** (30/12/2026): cap biblioteca no compleix alhora les tres condicions de la decisió [141](../../decisions/141-respostes-del-propietari-del-30-12-2026-tarda.md). Es rebutja i es demana en JPG, com als comentaris i als documents de llicència ([P-1374](../../decisions/pendents.md)). El criteri 2 es compleix perquè no se'n desa cap.
- **Permís:** qui pot editar la pàgina hi pot pujar fotos, amb les mateixes comprovacions que la biblioteca: contingut real, mida, metadades tretes, text alternatiu i consentiment si hi surten persones.
- **Criteris d'acceptació:** (1) sense text alternatiu no es publica, i es demana al moment; (2) una HEIC amb ubicació es desa sense; (3) el retall no perd l'original; (4) la foto queda a la biblioteca; (5) qui només edita una pàgina no pot esborrar fotos d'altres.

<a id="enc-162"></a>
## ENC-162 · J-5. Arrossegar a la pàgina i columnes · PILOT i DISSENY · M · `risc:mitja` · després de l'ENC-160

- **Què cal fer:** arrossegar els blocs sobre la pàgina mateixa, i columnes d'1 a 3 amb blocs a dins. Es retira la P-682, que no deixava afegir «Secció».
- **Criteris d'acceptació:** (1) al mòbil, les columnes s'apilen en l'ordre de lectura; (2) no es pot posar una columna dins d'una altra; (3) la línia d'on caurà el bloc es veu, i el lector de pantalla diu on ha quedat.

<a id="enc-176"></a>
## ENC-176 · El mapa de la web (Alambique) · PILOT i DISSENY · L, en dues PR · `risc:mitja` · després de l'ENC-158

![Proposta: el mapa de pàgines i enllaços](../../../design/wireframes/millores-2026-12/j_mapa.png)

- **Què cal fer:** una pantalla on cada pàgina és una targeta amb la seva miniatura, i cada enllaç o entrada de menú, un cable fins a la pàgina on porta. En clicar una pàgina, només es veuen els seus cables.
  1. **Mirar:** en vermell, els enllaços trencats i els que van a una pàgina retirada; en gris, les pàgines on no arriba ningú.
  2. **Connectar:** arrossegar un cable des del «Menú» afegeix la pàgina al menú. Des d'un botó, en tria la destinació; el text del botó no canvia.
- **On:** `apps/website/menus.py` i un servei que llegeix els enllaços dels blocs (`blocks.walk`). El mapa no es desa: es calcula. Només es desa on ha posat cadascú les targetes.
- **Permís:** WP1a per mirar; WP9 per al menú; per canviar un botó, el permís d'aquella pàgina. El canvi va a l'esborrany, i s'ha de publicar com qualsevol altre.
- **PR:** (a) mirar i enllaços trencats; (b) connectar.
- **Criteris d'acceptació:** (1) hi surten tots els enllaços interns: botons, textos, menú, peu i blocs compartits; (2) els enllaços de fora es compten, però no es visiten; (3) hi ha la mateixa informació en una taula, i s'hi pot fer tot sense arrossegar; (4) retirar una pàgina enllaçada avisa i diu des d'on; (5) amb 100 pàgines, s'obre en menys d'un segon.

<a id="enc-177"></a>
## ENC-177 · Aspecte de tota la pàgina i vista per amplades (Montaje, Reflujo i Probador) · DISSENY i PILOT · M · `risc:mitja` · després de l'ENC-158

- **Què cal fer:**
  1. **Aspecte:** un panell que canvia tota la pàgina alhora: color d'accent (`Page.accent` ja hi és, però fins ara cap pantalla no el canviava), parella de lletres i forma de les cantonades. Es tria entre opcions del club que ja compleixen el contrast; no hi ha color ni lletra lliures.
  2. **Amplades:** a més dels botons de mòbil, tauleta i ordinador, la vora de la vista prèvia s'estira i les peces van al seu lloc nou. Un regle diu l'amplada i on canvia la composició.
  3. **Plantilles:** en crear una pàgina, es trien amb una miniatura de debò que s'obre en gran, i no d'una llista de noms.
- **On:** `static/js/probador-previa.js` i `apps/website/page_templates.py`.
- **Criteris d'acceptació:** (1) la vista prèvia és la pàgina de debò a aquella amplada, no un dibuix; (2) canviar l'aspecte no toca cap text i es desfà amb «Desfés»; (3) les parelles de lletres són fitxers del repositori amb la seva llicència, cap de fora; (4) amb el moviment reduït, les peces canvien de lloc sense animació; (5) l'amplada es pot canviar amb les fletxes.

<a id="enc-178"></a>
## ENC-178 · La biblioteca de fotos del club (Fototeca) · PILOT i DISSENY · L, en dues PR · `risc:alt` (fitxers, imatge de persones i migració) · després de l'ENC-161

- **Què cal fer:** un sol lloc per a les fotos, amb carpetes, etiquetes i cercador. Se'n trien unes quantes amb un rectangle o amb Maj, i s'arrosseguen a una carpeta. Des d'allà, «Fes-la servir a…» la posa a una pàgina, una notícia, una sortida o un curs, sense tornar-la a pujar.
- **Dades (07):** `MediaFolder` i `MediaTag`, i `MediaAsset.folder`. Les fotos d'una activitat o d'uns resultats es queden al seu mòdul i surten a la biblioteca com una carpeta de només lectura.
- **Consentiment:** cada foto porta a la vista si hi surten persones, menors i si hi ha el consentiment. Fer-la servir a la web torna a passar les comprovacions de sempre: ser a la biblioteca no vol dir que es pugui publicar.
- **Permís:** WP3 per pujar, moure i retirar; qui edita una pàgina o una activitat, només triar-ne. Les internes d'una activitat, amb el permís d'aquella activitat.
- **PR:** (a) carpetes, etiquetes i cercador; (b) selecció múltiple, arrossegar i «Fes-la servir a…».
- **Criteris d'acceptació:** (1) una foto diu on es fa servir, i no es pot retirar sense avisar-ho; (2) moure-la de carpeta no trenca cap pàgina; (3) canviar el consentiment a «no» la treu de la web al moment; (4) moure 50 fotos es pot desfer; (5) esborrar una carpeta no esborra les fotos; (6) tot es pot fer amb el teclat i, al mòbil, amb «Selecciona».
- **Correccions en construir-la (30/12/2026):** surt en cinc PR apilades, no dues, perquè no hi cabia. El cercador també mira les etiquetes, l'autor i la carpeta. Programar una publicació no comprovava les fotos fins a l'hora de publicar: ara també ho fa en programar-la. Una foto antiga que no diu si hi surten menors no es podia canviar: ara sí, i continua sense poder-se publicar. Les imatges dels comentaris d'una activitat surten a la seva carpeta, però mai no es publiquen. Als PDF i als vídeos no s'hi arriba des d'aquí. El criteri 6 (teclat i «Selecciona») és de DISSENY; la pantalla mínima ja funciona sense JavaScript.

## Com sabrem que és com WordPress

El propietari vol una edició idèntica a la de WordPress i plataformes semblants: fàcil, intuïtiva, professional i sense errors. El lot no es dona per acabat fins que es pot fer tot això, amb una prova de navegador per a cada fila.

| El que s'espera d'un editor així | Encàrrec |
|---|---|
| Clicar un text i escriure-hi, amb negreta, enllaç i llista | 159 |
| Enganxar des del Word sense embrutar la pàgina | 159 |
| Afegir un bloc allà on ets, amb «+» o «/» | 160 |
| Arrossegar blocs i fer columnes | 162 |
| Copiar i enganxar un bloc, també en una altra pàgina | 158 |
| Deixar anar una foto, retallar-la i canviar-la | 161 |
| Desfer i refer sense límit dins de la sessió (`Ctrl+Z`) | 158 |
| No perdre mai res: es desa sol i diu «Desat fa un moment», o que no s'ha pogut | 158 |
| Veure-ho al mòbil, a la tauleta i a l'ordinador abans de publicar | 177 |
| Versions, programar i tornar enrere | Ja hi és |
| Un avís clar del que falta abans de publicar, que porta al bloc | Ja hi és; el salt al bloc, al 158 |

## Validació amb una persona

Després de l'ENC-159 i de l'ENC-161, algú de la junta que no hagi vist mai l'editor fa una pàgina amb un títol, un text, dues fotos i un botó, i la publica al servidor de proves sense ajuda. Si s'encalla, s'apunta on i la part no es dona per feta. Al codi no se'n desa el nom.
