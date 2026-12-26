# Lot J. Editor de pàgines

**Què s'hi guanya:** s'edita la pàgina, no un formulari al costat d'una fotografia de la pàgina.
**Petició:** J1 · **Respostes:** 16 = A i 17 = A · **Depèn de:** res. Són fitxers d'`apps/website`: pot anar en paral·lel amb qualsevol lot.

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
- **Criteris d'acceptació:** (1) triar un bloc no fa cap càrrega de pàgina ni mou la posició; (2) desfer i refer funcionen amb cada acció; (3) si dues persones editen la mateixa pàgina, la segona rep l'avís d'ara i no trepitja res; (4) els noms no passen de 40 caràcters i no porten emojis ni Markdown.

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
- **Permís:** qui pot editar la pàgina hi pot pujar fotos, amb les mateixes comprovacions que la biblioteca: contingut real, mida, metadades tretes, text alternatiu i consentiment si hi surten persones.
- **Criteris d'acceptació:** (1) sense text alternatiu no es publica, i es demana al moment; (2) una HEIC amb ubicació es desa sense; (3) el retall no perd l'original; (4) la foto queda a la biblioteca; (5) qui només edita una pàgina no pot esborrar fotos d'altres.

<a id="enc-162"></a>
## ENC-162 · J-5. Arrossegar a la pàgina i columnes · PILOT i DISSENY · M · `risc:mitja` · després de l'ENC-160

- **Què cal fer:** arrossegar els blocs sobre la pàgina mateixa, i columnes d'1 a 3 amb blocs a dins. Es retira la P-682, que no deixava afegir «Secció».
- **Criteris d'acceptació:** (1) al mòbil, les columnes s'apilen en l'ordre de lectura; (2) no es pot posar una columna dins d'una altra; (3) la línia d'on caurà el bloc es veu, i el lector de pantalla diu on ha quedat.

## Validació amb una persona

Després de l'ENC-159 i de l'ENC-161, algú de la junta que no hagi vist mai l'editor fa una pàgina amb un títol, un text, dues fotos i un botó, i la publica al servidor de proves sense ajuda. Si s'encalla, s'apunta on i la part no es dona per feta. Al codi no se'n desa el nom.
