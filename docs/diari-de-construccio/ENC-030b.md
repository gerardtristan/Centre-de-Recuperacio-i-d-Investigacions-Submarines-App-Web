# ENC-030 (b) · Canviar el títol i l'adreça d'una pàgina ja creada

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 20:11 | 08e4d3b3 | 14 unitàries noves + 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** una pàgina de la web ja creada no podia canviar ni de títol ni d'adreça. Ara es fa a l'editor, a l'apartat «Títol i adreça». Si la pàgina ha estat publicada, l'adreça antiga porta a la nova.

## Què s'ha fet
- L'editor té l'apartat «Títol i adreça», amb el motiu al costat del camp si l'adreça no es pot fer servir.
- `pages.save_page`: canviar el títol o l'adreça queda al registre d'activitat, amb el valor anterior.
- El revisor de qualitat ja no diu que un enllaç a l'adreça antiga no porta enlloc.
- Tornar a carregar les pàgines inicials no crea una còpia d'una pàgina que ha canviat d'adreça.

## Decisions i perquè
- **Si la pàgina és publicada, només ho canvia qui la pot publicar (WP1b).** El canvi es veu a la web de seguida, sense passar per l'esborrany. Un esborrany el canvia qui l'edita (WP1a).
- **Un esborrany nou no trenca l'adreça antiga d'una altra pàgina.** Abans, crear-lo amb aquella adreça n'esborrava la redirecció i l'enllaç deixava de funcionar. Ara funciona fins que la pàgina nova es publica.
- **També es guarda l'adreça antiga si el canvi es fa mentre la pàgina és retirada:** quan es torna a publicar, els enllaços que ja circulaven funcionen.
- **La plantilla i l'ordre no es canvien aquí:** l'encàrrec demana el títol i l'adreça.

## Com se sap que funciona
- `test_adreca_i_titol_enc030.py`: redirecció, adreça repetida o reservada, permisos per pàgina i per rol, registre, revisor i pàgines inicials. Totes fallaven abans.
- e2e a `test_editor_web.py`: una adreça repetida es rebutja i, amb una de nova, l'antiga hi porta.

## Evidències
- L'adreça repetida: ![1280](captures/2026-12-22_2011_ENC-030_editor-adreca-repetida-1280.png) ![390](captures/2026-12-22_2011_ENC-030_editor-adreca-repetida-390.png)
  *22/12/2026 (Europa/Madrid) · local, dades inventades · commit 08e4d3b3*

## Termes nous
- **Redirecció:** l'adreça antiga porta sola a la nova.
