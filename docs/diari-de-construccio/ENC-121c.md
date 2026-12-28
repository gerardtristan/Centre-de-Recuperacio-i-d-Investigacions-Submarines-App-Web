# ENC-121 (c) · Inventari, revisions, missatges de contacte i subscriptors, amb el servei comú de llistats

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 20:46 | 92a02aa6 i 1716c1e0 | 677 unitàries i 23 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** quatre llistats més es busquen, es filtren per dates i s'ordenen com el de socis i el de pagaments: l'inventari, les revisions del material, els missatges de contacte i els subscriptors del butlletí. Cap nom ni correu buscat no queda a l'adreça. Ningú no veu res que no veiés abans.

## Què s'ha fet
- **Inventari:** es busca per codi i tipus. La data d'alta hi surt com a columna, i és la que filtra i ordena ([especificació](../plans/millores-2026-12/lot-a.md#enc-121), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)).
- **Revisions:** una sola barra filtra les dues taules, «Peces que vencen» i «Revisions obertes». «Només les vençudes» ara és un filtre de la barra; l'enllaç de l'Inici continua funcionant.
- **Missatges de contacte:** motiu, nom i correu, només dels motius que arriben al compte. El filtre per motiu continua.
- **Subscriptors:** el correu, només dels que han confirmat. El fitxer CSV els porta tots, com abans, i ara ho diu.

## Decisions i perquè
- **El més recent, primer**, com diu l'especificació. A l'inventari, les peces de baixa ja no van al final: s'ordena per estat clicant la capçalera. L'excepció són les revisions obertes: la que toca abans, primer, com fins ara, perquè són una llista de feina.
- **El text d'un missatge no s'hi busca.** Es busca pel correu perquè qui veu la safata ja el pot obrir a la fitxa.
- **Dos formularis a la mateixa pantalla.** La barra sempre envia l'ordre, i els altres (alta d'una peça, programar una revisió, baixar el fitxer), no. Una cerca no es pot confondre amb una exportació.

## Problemes trobats
- **Una alta amb errors** hauria perdut els missatges si la pàgina la pintés el servei de llistats, que torna a l'adreça quan no hi ha text. Hi ha una prova.
- **Una prova al navegador s'ha quedat parada dues vegades**, amb l'ordinador molt carregat i sense cap error; a la tercera ha passat. No se n'ha trobat la causa.

## Com se sap que funciona
- `apps/equipment/tests/test_llistats_enc121.py` i `apps/website/tests/test_llistats_enc121.py`: el número de cada prova és el del criteri. La resposta a un correu de baixa, a un de sense confirmar i a un d'inventat és la mateixa, lletra per lletra; i igual amb un missatge d'un altre motiu.
- Al navegador, `test_llistats_enc121c.py`: cerca, ordre i l'altre formulari de cada pantalla, i l'inventari sense JavaScript.

## Evidències
- Després d'una cerca: inventari, [1280 px](captures/2026-12-27_2019_ENC-121c_inventari-cerca-1280.png) i [390 px](captures/2026-12-27_2019_ENC-121c_inventari-cerca-390.png); revisions, [1280 px](captures/2026-12-27_2019_ENC-121c_revisions-cerca-1280.png); missatges, [1280 px](captures/2026-12-27_2019_ENC-121c_missatges-cerca-1280.png); subscriptors, [390 px](captures/2026-12-27_2019_ENC-121c_subscriptors-cerca-390.png).
  *27/12/2026 20:19 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 1716c1e0*
- Sortida de proves · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  677 passed in 450.14s (0:07:30)                (material, web, previsualitzacions i cues de feina)
  3 passed, 1 warning in 73.00s (0:01:13)        (navegador, test_llistats_enc121c.py)
  1 failed, 19 passed, 1 warning in 396.21s      (navegador, pantalles veïnes; la que falla buscava el títol antic de la taula)
  1 passed, 11 deselected in 66.01s (0:01:06)    (la mateixa, corregida)
  ```
