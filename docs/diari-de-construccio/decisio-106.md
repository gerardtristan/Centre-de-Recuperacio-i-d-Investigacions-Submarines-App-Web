# Decisions 106 i 107 · Editor visual de la web pública i fotos reals del club

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 24/11/2026 18:06 | 48268706 | cap (document) | [A comprovar] |

**En tres línies:** el pas 1 de l'encàrrec del propietari per a l'editor visual de la web: la norma, sense codi. La decisió 106 i una addenda al mòdul 07 diuen com serà l'editor: blocs tancats, vista prèvia, YouTube amb clic, versions i publicació programada, activitats i fotos de l'app. La 107 permet fer servir les fotos reals del club per a les plantilles i les captures.

## Què s'ha fet
- [`docs/decisions/106-editor-visual-de-la-web-publica.md`](../decisions/106-editor-visual-de-la-web-publica.md) i [`107-fotos-reals-del-club-per-a-plantilles-mostres-i-captures.md`](../decisions/107-fotos-reals-del-club-per-a-plantilles-mostres-i-captures.md).
- [Addenda de la 106 a M07](../planning.md#M07-addenda-106): les regles noves o concretades (RN-M07-09, 10 i 15 a 24), el catàleg de 26 blocs amb els camps i les variants (el contracte amb la sessió de disseny), les entitats noves, WP1a, WP1b, WP9 i WP10, quatre ajustos nous, el requisit RP-M07-02 al 02, els criteris CA-M07-23 a 32, les tasques que canvien i les noves (T-M07-19 a 31 i T-M02-53), i qui fa cadascuna.
- P-574 (text de l'avís de YouTube) i P-575 (qui revisa abans de publicar), a `pendents.md` i al tauler.
- Estat: files noves a `docs/estat/M07.md` i `docs/estat/M02.md`.

## Decisions i perquè
- Els noms de camp dels blocs són en anglès, com els tipus que ja hi ha al codi (`text`, `image`, `gallery`…), i els tipus antics de M07-6 passen al catàleg nou amb una migració de dades a la T-M07-04.
- Els permisos nous (WP1a, WP1b, WP9, WP10 i l'abast per pàgina) són del catàleg del nucli: s'afegeixen a la T-M07-02, abans de l'editor.

## Problemes trobats
- L'encàrrec es remet a un «Estudi: editor visual de la web pública (M07)» que no és al repositori. El catàleg i les taules de tasques surten de la llista de blocs de l'encàrrec de disseny i de l'ordre del pas 2. Si l'estudi diu una altra cosa, s'ha de corregir abans de fusionar.

## Com se sap que funciona
És un document: el propietari el revisa abans de fusionar-lo («fusiona la #N»).

## Evidències
- Diferència de la PR: 6 documents i 2 decisions noves, cap fitxer de codi.
