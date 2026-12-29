# ENC-172 · Retocs del «Com va»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 03:52 | ab8a1d21 | 272 unitàries i de navegador (les dels fitxers tocats i `apps/previews`) | [A comprovar] |

**En tres línies:** a l'escriptori, quan no s'espera res de la persona, «Com va» ocupa tota l'amplada i no deixa mitja pantalla buida. A «Ajustos», la vista prèvia del text d'una etapa es veu com l'etapa i no com el plafó «Ajuda». El sistema de disseny ja diu que el recorregut surt a l'inici.

## Què s'ha fet
- `static/css/tramite.css`: si al costat del recorregut no hi ha res, la targeta agafa les dues columnes.
- `templates/core/setting_detail.html`: els textos `recorregut-…` es previsualitzen com una etapa.
- `docs/design-system.md` §5.1, §6.18 i §6.42.

## Decisions i perquè
- Tota l'amplada, com els avisos de la mateixa pàgina, i no una targeta estreta amb un forat al costat.
- La distinció es fa a la plantilla, per la clau del text: ni la vista ni els serveis canvien.

## Seguretat i privacitat
Cap permís ni dada nova: la vista prèvia demana el mateix permís que desar, escapa el text i no desa res.

## Què queda
Cap mòbil de debò ni lector de pantalla.

## Captures
![La fitxa d'un no soci, 1280 px](captures/2026-12-29_0352_ENC-172b_fitxa-1280.png)
![Vista prèvia d'una etapa a Ajustos, 1280 px](captures/2026-12-29_0352_ENC-172b_ajustos-1280.png)
![Vista prèvia d'una etapa a Ajustos, 390 px](captures/2026-12-29_0352_ENC-172b_ajustos-390.png)

*29/12/2026 03:52 (Europa/Madrid) · local, dades inventades · commit ab8a1d21*
