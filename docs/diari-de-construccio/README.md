# Diari de construcció

Un sol diari de com es construeix la plataforma, tasca a tasca, per preparar després explicacions, presentacions i un documental. Cada tasca acabada té una entrada d'una pàgina com a màxim (unes 50 línies), feta amb la [plantilla](_plantilla.md).

Una tasca no està acabada sense la seva entrada (definició de «fet» del `CLAUDE.md`). L'entrada va en un commit propi, just després del de la tasca, amb el missatge «Diari: T-XXX-NN». L'estat del CI l'afegeix el responsable quan el coneix; mentrestant, hi diu [A comprovar].

L'entrada no copia el pla: resumeix i enllaça la secció de [`docs/planning.md`](../planning.md) i les decisions de [`docs/decisions/`](../decisions/). Els termes tècnics en anglès s'expliquen a l'apartat «Termes nous» de l'entrada on surten per primera vegada.

## Regles de contingut
S'apliquen a tot: entrades, captures, fragments de codi i vídeos.

- Cap dada real de socis ni de cap persona. Només dades inventades.
- Cap secret: ni claus, ni contrasenyes, ni secrets o QR del doble factor, ni codis de recuperació.
- Cap captura amb persones reals, ni amb noms, correus o fotos reals.
- Cap detall que ajudi un atacant: ni la ruta de l'administració, ni els llindars i temps de bloqueig, ni noms d'usuari d'administració reals, ni claus.
- Cap captura de terminal que mostri contrasenyes generades.

## Captures
- **Només per a tasques amb pantalla.** Si la tasca no en té, l'evidència és la sortida de les proves i fragments de codi.
- **Què es captura:** només la finestra del navegador, amb un perfil net (sense extensions, marcadors ni historial a la vista), sense la barra de tasques ni notificacions.
- **Pantalles d'administració:** sense la barra d'adreces, perquè no se'n vegi la ruta.
- **No es capturen mai:** l'alta del doble factor (QR i clau) ni la pantalla dels codis de recuperació.
- **Dades:** les de l'ordre de dades inventades (vegeu el `README.md` del projecte), amb una base de dades local i separada.
- **Carpeta i nom:** `captures/AAAA-MM-DD_HHMM_tasca_pantalla.png`, per exemple `2026-11-02_1255_T-M01-09_llista-carrecs.png`. L'hora és la de la captura (Europa/Madrid).
- **Mida:** uns 300 KB i 1.600 px d'amplada com a màxim. El CI rebutja qualsevol fitxer de `captures/` de més de 500 KB.
- **Peu**, sota la imatge:
  `*02/11/2026 12:55 (Europa/X· local, dades inventades (llavor 1954) · commit 8cb6dc5*`

## Vídeos
Fora de Git (el `.gitignore` ja exclou `*.mp4`). A l'entrada hi va el nom del fitxer, on és guardat, la durada i el commit que mostra.

## Fragments de codi i sortida de proves
Com a text, mai com a imatge, amb una línia a sobre: `apps/core/charges.py · commit 8cb6dc5 · 02/11/2026`. Curts: només el que s'explica.

La sortida de proves porta el commit, la data d'execució i l'entorn: `Sortida de proves · commit 8cb6dc5 · executada el 02/11/2026 en local (PostgreSQL 16)`. Només la línia de resum (`692 passed`), sense temps ni rutes locals.

## Índex
«Proves» és el total de proves de la suite en aquell commit (comptades amb `pytest --collect-only`), no les proves noves.

| Tasca | Títol | Data i hora | Commit | Proves | CI |
|---|---|---|---|---|---|
| [T-M01-03](T-M01-03.md) | Esquelet del projecte | 01/11/2026 00:04 | ee78d4b, 82332bc | 10 | verd (#1) |
| [T-M01-04](T-M01-04.md) | Persona i model d'usuari | 01/11/2026 00:16 | a2babcd | 66 | vermell (#2) |
| [T-M01-05](T-M01-05.md) | Entrades separades i doble factor (en part) | 01/11/2026 00:31 | d5abc59 | 133 | vermell (#3) |
| [T-M01-06](T-M01-06.md) | Rols i permisos | 01/11/2026 07:28 | 3b9f947 | 561 | verd (#4) |
| [T-M01-07](T-M01-07.md) | Registre d'activitat immutable | 02/11/2026 00:33 | a8ff23d | 616 | vermell (#5) |
| [T-M01-08](T-M01-08.md) | Textos legals i consentiments | 02/11/2026 12:24 | f14ed71 | 636 | verd (#6) |
| [T-M01-09](T-M01-09.md) | Càrrec, pagament i departament | 02/11/2026 12:55 | 8cb6dc5 | 692 | verd (#7) |
| [T-M01-09b](T-M01-09b.md) | Preparada per traduir-se | 02/11/2026 13:46 | b7996f5, 18b8a73, b6cc76c, 4dc17e2 | 707 | verd (#8) |
| [T-M01-10](T-M01-10.md) | Correu mínim i fitxers privats | 03/11/2026 00:40 | ba27a1e, d70f300, d67ea3b, 93279ff | 795 | verd (a 4c8c143) |
| [T-M01-02](T-M01-02.md) | Wireframes que falten del mòdul 01 (revisió aprovada el 03/11/2026) | 03/11/2026 02:13 | 994c200, 28402de, 961117b, f37c182, 2d86a35, 2ab6390, a1c9adc, ac5aaf6, 6c0ba5b, 9b69ff9 | 795 | verd (PR #4, dues execucions; també a 47d9b84; tancament a aca95cc) |
| [T-M01-05](T-M01-05.md) | Comptes: correu, doble factor personal, restabliment i càrrega (segona tanda, en part) | 03/11/2026 17:05 | 3e4b1ae, be08bed, cd80f9e, c5dc59f, 5b75d08, 43673af | 880 | verd (PR #4, sis feines, dues execucions; confirmat pel responsable) |
| [T-M01-05](T-M01-05.md) | Comptes: demanar els enllaços i restablir un altre compte (tercera tanda; pendent de revisió) | 03/11/2026 18:14 | a8fe478, cf5e7f3, 0802245, 2b671cd | 926 | verd (0bfcee8; confirmat pel responsable) |
| [T-M01-05](T-M01-05.md) | Comptes: revisió al navegador i correcció dels formularis dels enllaços (E1; en part) | 03/11/2026 21:15 | ad5d53d | 946 | verd (942b80a; confirmat pel responsable) |
| [T-M01-05](T-M01-05.md) | Comptes: ajustos de la decisió 066 (reenviament i límit d'origen; en part) | 04/11/2026 01:40 | fc49620, b56dc5e | 951 | verd (e316e40; confirmat pel responsable) |
| [T-M01-05](T-M01-05.md) | Comptes: reenviament múltiple, proves i comprovació al navegador (en part) | 04/11/2026 02:11 | 4e62231 | 956 | verd (e316e40, dues execucions; confirmat pel responsable) |
| [T-M01-05](T-M01-05.md) | Comptes: tancament, **Feta** (aprovada pel responsable el 04/11/2026; no tanca la T-M01-38, la T-M00-06, la T-M01-39 ni les comprovacions de desplegament) | 04/11/2026 02:31 | e316e40 (referència) | 956 | verd (e316e40; confirmat pel responsable) |
| [T-M01-11](T-M01-11.md) | Models del mòdul 01 (en part: `avatar_seed` aturat; pendent de revisió) | 04/11/2026 03:03 | 19ba4c7, a501793 | 1014 | verd (d3d1064, dues execucions; confirmat pel responsable) |
| [T-M01-11](T-M01-11.md) | Models del mòdul 01: llavor de l'avatar, decisions pendents i neteja de les proves (segona tanda; pendent de revisió) | 04/11/2026 12:21 | a0e111e, ba89284 | 1017 | verd a 28cd481, que la inclou (confirmat pel responsable) |
| [T-M01-11](T-M01-11.md) | Models del mòdul 01: format de la llavor, prova de la quota i readmissió (tercera tanda; pendent de revisió) | 04/11/2026 12:35 | 0ca680a, a34f5a1 | 1025 | verd (28cd481, dues execucions; confirmat pel responsable) |
| [T-M01-11](T-M01-11.md) | Models del mòdul 01: readmissió i llavor de Cluber (quarta tanda, només documentació; pendent de revisió) | 04/11/2026 12:40 | 48d9ed6 | 1025 | verd (7b2c586, dues execucions; confirmat pel responsable) |
| [T-M01-11](T-M01-11.md) | Models del mòdul 01: decisió de la readmissió i pregunta de les quotes (cinquena tanda, només documentació; pendent de revisió) | 04/11/2026 12:48 | 1c87847 | 1025 | verd (b1b2ebc, dues execucions; confirmat pel responsable) |
| [T-M01-11](T-M01-11.md) | Models del mòdul 01: pregunta de les quotes per a la junta (sisena tanda, només documentació; pendent de revisió) | 04/11/2026 12:52 | 1e0b2f4 | 1025 | sense CI propi; inclòs a a446ece, verd (referència) |
| [T-M01-11](T-M01-11.md) | Models del mòdul 01: tancament, **Feta** (aprovada pel responsable el 04/11/2026 dins l'abast actual; no tanca la P-54, les garanties de la quota, les transicions, la llavor de la importació ni les excepcions d'anonimització) | 04/11/2026 13:15 | a446ece (referència) i el commit del tancament | 1025 | verd a a446ece (referència); el commit del tancament:X|
| [T-M01-12](T-M01-12.md) | Estats del soci i transicions (en part: sense la part del carnet de CA-M01-09; pendent de revisió) | 04/11/2026 13:45 | f4624d0, 8653602 | 1102 | verd a 1647d72 (proves, secrets i captures, dues execucions; confirmat pel responsable) |
| [T-M01-12](T-M01-12.md) | Estats del soci i transicions: revisió (data de la readmissió, compte no actiu, bloqueig; segona tanda, en part; pendent de revisió) | 04/11/2026 14:13 | 812517f, 5447517, 0b5fa5d, 289277d | 1113 | verd a 081868b (confirmat pel responsable) |
| [T-M01-12](T-M01-12.md) | Estats del soci i transicions: tancament, **Feta** (aprovada pel responsable el 04/11/2026 dins l'abast actual; no tanca la validesa del carnet, l'historial dels importats, les proves de l'intent als punts d'entrada, el canvi de tipus ni la P-54) | 04/11/2026 | 081868b (referència) i el commit del tancament | 1113 | verd a 081868b (referència); el commit del tancament:X|
| [T-M01-24](T-M01-24.md) | Importació de Cluber, fase de prova (en part: lector CSV i previsualització sense escriptures; sense `ImportBatch`, CA-20.8 ni pantalla; pendent de revisió) | 04/11/2026 17:50 | f7465a6, 5e078c7, 0389010, c710080 | 1188 |X|
| [T-M01-24](T-M01-24.md) | Importació de Cluber, fase de prova: revisió (dades mínimes en memòria, resum segur, números molt llargs; segona tanda, en part; pendent de revisió) | 04/11/2026 18:06 | f879b95, 3cd9662, 57560df | 1200 |X|
| [T-M01-24](T-M01-24.md) | Importació de Cluber, fase de prova: número d'un soci d'una persona anonimitzada (tercera tanda, en part; pendent de revisió) | 04/11/2026 18:14 | 66348b5, ce7bbaa | 1208 | verd a #89 (PR #4; comprovat visualment pel responsable); associació amb bf1eef6X|
| [T-M01-24](T-M01-24.md) | Importació de Cluber: nucli compartit del lot i de la línia, procedència i CA-20.8 (quarta tanda, en part; pendent de revisió) | 04/11/2026 18:49 | bbdfb96, 3d64cff | 1282 | vermell a #92 (5add66b) i #93 (PR #4): dates dels lots de prova |
| [T-M01-24](T-M01-24.md) | Importació de Cluber: correcció de la cronologia dels lots de prova (CI #92 i #93; en part) | 04/11/2026 | 366c1d4 | 1291 | verd a #94 (push de 26fae2f) i #95 (PR #4); comprovat visualment pel responsable |
| [T-M01-24](T-M01-24.md) | Importació de Cluber: autorevisió ampliada (NUL, restriccions exactes i restauració de migracions; autorevisió; en part) | 04/11/2026 19:42 | 18a393b, 7adbf6d, b3f1276 | 1292 | verd a #96 (push de 6a18a75) i #97 (PR #4); comprovat visualment pel responsable |
| [T-M01-24](T-M01-24.md) | Importació de Cluber: correccions de la segona revisió d'IA (capçaleres, llargades i conflicte; segona revisió d'IA; en part) | 04/11/2026 20:17 | 1874e4a, e878958 | 1310 | verd a #98 (push de e4c3620) i #99 (PR #4); comprovat visualment pel responsable |
| [T-M01-24](T-M01-24.md) | Importació de Cluber: pantalla de la prova (P18, CSRF, pujada en memòria i registre; en part; comprovació manual pendent) | 04/11/2026 21:37 | 9e7f1c7, df37c51 | 1339 |X|
| [T-M01-24](T-M01-24.md) | Importació de Cluber: validació funcional de la pantalla pel responsable (en part: falten el CI del codi actual i la porta de la checklist; Q-23 pendent) | 05/11/2026 | 29d8073 (referència) i el commit d'aquesta entrada | 1339 |X|
| [T-M01-24](T-M01-24.md) | Importació de Cluber, fase de prova: tancament, **Feta** (aprovada pel responsable el 05/11/2026; no tanca Q-23, les equivalències ni la T-M01-25) | 05/11/2026 | af5aaa5 (referència) i el commit del tancament | 1343 | verd a #104 i #105 sobre af5aaa5 (confirmat pel responsable); el commit del tancament:X|
| [T-M01-38](T-M01-38.md) | Plantilla base, fulls d'estil i pantalles de comptes (Feta el 05/11/2026; pantalles validades pel responsable) | 05/11/2026 01:54 | [sense commit] | 1382 |X|
| [T-M01-07b](T-M01-07b.md) | Consulta del registre d'activitat (Feta el 05/11/2026; pantalla validada pel responsable; pendents: lector de pantalla, altres navegadors i CI) | 05/11/2026 16:10 | [sense commit] | 1427 |X|
| [T-M01-13](T-M01-13.md) | Formulari «Fer-se soci» i alta presencial (**Feta**; P-61, P-33 i P-56 obertes; P-57 resolta el 09/11/2026, [072](../decisions/072-respostes-del-responsable-a-la-ronda-1-de-pendents.md)) | 09/11/2026 | 7fa8b97 | 1572 | verd: #112 i #113 (710b15f) |
| [T-M01-15](T-M01-15.md) | Llistat i fitxa de soci, estat de la quota i exportació en .xlsx i CSV (**Feta**, abast reduït; R2-13, P-61, Q-052 i R2-21 oberts; Q-079, P-57, P-54 i P-58 resolts el 09/11/2026, [072](../decisions/072-respostes-del-responsable-a-la-ronda-1-de-pendents.md)) | 09/11/2026 | 1dafae2 | 1657 | [A comprovar]: sense push; ha de validar XlsxWriter |
| [T-M01-33](T-M01-33.md) | Data de naixement a la persona, `persons.age_band` i visibilitat per rol (**Feta**, 11/11/2026, decisió 080; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | 331cfb2 i tasques de la nit | 3807 | verd a 9b44e2d (43003784504 i 43003792799) |
| [T-M01-24b](T-M01-24b.md) | Importació de Cluber adaptada al format real: UTF-8 o Windows-1252, IBAN descartat, equivalències i tipus per nom o preu (**Feta**, 10/11/2026, validada per l'usuari sense revisió visual de la previsualització; l'exportació només porta socis actius; P-62 a la T-M01-25) | 09/11/2026 | 3c6d0b5, fd11cc9 | 1767 | verd a 180bdf8 (42811548125) i dfa6517 (42849078087) |
| [T-M01-25](T-M01-25.md) | Importació de Cluber, fase final: tipus de document, empremta canònica, desfer i polítiques a la primera entrada (**implementada, pendent de validació**, 11/11/2026; bloquejada fins al 05a) | 11/11/2026 (nit) | c82f018 | 3515 | verd a 9b44e2d (PR #7; 43003784504 i 43003792799) |
| [T-AJ-01](T-AJ-01.md) | Peça comuna d'ajustos: `Setting`, `SettingVersion`, lectura, canvi amb permís del catàleg, data d'entrada en vigor i avís dels canvis de diners (**feta en part**, tall del 10/11/2026: S-AJ-02 resolt, cal canviar els destinataris de l'avís; S-AJ-01 oberta) | 09/11/2026 | b7bfc2e | 1738 | verd a 180bdf8 (42811548125) i dfa6517 (42849078087) |
| [T-M01-14](T-M01-14.md) | Altes pendents: aprovar amb número bloquejat i readmissió, rebutjar amb motiu, quota íntegra, exempts actius, acceptacions a la persona i, amb la 079, invitació del compte personal, menors sense document i readmissió amb un altre tipus (**Feta**, 12/11/2026, decisió 085; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 (nit) | e3e7b64 | 3227 | verd a f1a76f1 |
| [T-M01-18](T-M01-18.md) | Quotes i impagats: marca manual d'impagat, generació i renovació, recordatoris i, amb la 079, un sol càlcul de «vàlid fins al» i avís al tresorer per correu (**implementada, pendent de validació**, 11/11/2026; els terminis passen a la T-M01-49; no tanca: textos dels recordatoris, importats i regla d'impagat de la junta) | 11/11/2026 (nit) | c1095a7 | 3283 | verd a 9b44e2d (PR #7; 43003784504 i 43003792799) |
| [T-M01-15b](T-M01-15b.md) | Editar les dades d'un soci (P5) i corregir la data d'alta (P6) amb motiu obligatori (**Feta**, 11/11/2026, decisió 081: la concreció A-08 de la 079 no bloqueja; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | 1ee96b0 | 3807 | verd a acc257d (43021508276 i 43021516761) |
| [T-M01-23](T-M01-23.md) | Registre mínim de llicència a la fitxa: veure, afegir i corregir (**Feta**, 10/11/2026, validada per l'usuari sense revisió visual completa; caducitat obligatòria en un registre nou acceptada) | 09/11/2026 | 00c6de6 | 1869 | verd a 180bdf8 (42811548125) i dfa6517 (42849078087) |
| [T-M01-30](T-M01-30.md) | Servei de lectura de la llicència: `licence_record` i `licence_records`, sense cap escriptura (**Feta**, 10/11/2026, validada per l'usuari sense pantalla; supòsits 1 i 2 acceptats) | 09/11/2026 | f3ec865 | 1884 | verd a 180bdf8 (42811548125) i dfa6517 (42849078087) |
| [T-M01-34](T-M01-34.md) | Caducitat desconeguda a la fitxa, al carnet i a `members.licence_record` (**Feta**, 10/11/2026, validada per l'usuari sense revisió visual completa; «pendent de confirmar» al 02, [A validar: secretaria]) | 09/11/2026 | 930b743 | 1893 | verd a 180bdf8 (42811548125) i dfa6517 (42849078087) |
| [T-M01-36](T-M01-36.md) | Confirmació en bloc de les caducitats d'any natural pendents i declaració del soci (**Feta**, 10/11/2026, validada pel responsable; decisió 085: l'any només pot ser l'actual o el següent; RN-M01-50 passa al mòdul 02) | 10/11/2026 | 198f0f9 (codi de 180bdf8), 34a3550 | 3940; 39 e2e | verd a 6a034e6 (43126877504 i 43126882189) |
| [T-M01-16](T-M01-16.md) | Àrea del soci: perfil, quotes, sol·licituds, consentiments i canvi del correu d'entrada (**feta en part**, 10/11/2026; pantalles validades pel responsable; queda el rebut de CA-M01-12, T-M05b-07) | 10/11/2026 | 198f0f9 (codi de 180bdf8) | 3160 | verd a 180bdf8 (42811548125) |
| [T-M01-19](T-M01-19.md) | Carnet: emissió, validesa, revocació, pàgina i darrere i, amb la 079, QR calculat amb clau del servidor, PDF des del navegador, revocació amb P21 i carnet nou a petició del soci (**implementada, pendent de validació**, 11/11/2026; decisió 085: NIF al darrere; no tanca: importats) | 11/11/2026 (nit) | 59544be, dd74eab, f703598 | 3940; 39 e2e | verd a 6a034e6 (43126877504 i 43126882189) |
| [T-M01-26](T-M01-26.md) | Serveis oferts a altres mòduls i `on_fee_paid` segons la 079 (**Feta**, 11/11/2026, decisió 081: la A-17 no bloqueja i la P-61 és de la T-M01-49; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | ed787e5 | 3807 | verd a acc257d (43021508276 i 43021516761) |
| [T-M01-20](T-M01-20.md) | Verificació pública del carnet amb limitació de peticions (**Feta**, 10/11/2026, validada per l'usuari sense revisió visual completa; selector de tema a la T-M01-45) | 09/11/2026 | 553c24f | 1756 | verd a 180bdf8 (42811548125) i dfa6517 (42849078087) |
| [T-M01-21](T-M01-21.md) | Web instal·lable: manifest, service worker i carnet sense connexió, provat en un navegador amb la 079 (**feta en part**, 11/11/2026; falta: N, prova en un mòbil real, peces de la T-M01-45) | 11/11/2026 (nit) | d33161b | — | verd a 9b44e2d (PR #7; 43003784504 i 43003792799) |
| [T-M01-17](T-M01-17.md) | Canvi de tipus i baixa: sol·licitud i resolució, baixa programada, suplement a 7 dies, P7a, P4 i P10 (**Feta**, 10/11/2026, validada pel responsable; decisió 085: textos i termini aprovats; el que queda és de les T-M01-40, 42 i 43) | 10/11/2026 | 198f0f9 (codi de 180bdf8) | 3160 | verd a f1a76f1 |
| [T-M01-41](T-M01-41.md) | Canvis del formulari d'alta: butlletí i imatges, contacte del representant, destinatari de les comunicacions d'un menor i passaport només presencial (**Feta**, 10/11/2026, validada pel responsable; decisió 085: textos definitius de l'equip, sense revisió d'un assessor) | 10/11/2026 | 198f0f9 (codi de 180bdf8), 4857f94 | 3940; 39 e2e | verd a 6a034e6 (43126877504 i 43126882189) |
| [T-M00-05](T-M00-05.md) | Servei de reautenticació i sessions tancades quan un compte queda bloquejat per intents (**Feta**, 10/11/2026, aprovada pel responsable; RN-M01-80, CA-M01-79; no tanca: la finestra de 15 minuts del 05a, risc acceptat P-52) | 10/11/2026 | 42e243f | 3160 | verd a 180bdf8 (42811548125) |
| [T-M01-22](T-M01-22.md) | RGPD del M01: exportació, atenció de les sol·licituds d'esborrat i anonimització (**implementada, pendent de validació**, 11/11/2026; decisió 085: motiu al correu de rebuig; queden les notes a l'exportació i el canal presencial dels menors) | 11/11/2026 (nit) | ece153b, 8445921, 7766400 | 3940; 39 e2e | verd a 6a034e6 (43126877504 i 43126882189) |
| [T-M01-37](T-M01-37.md) | Permisos del 01 per cel·la: cada ruta i els serveis principals contra la matriu inicial, franja d'edat a les altes pendents (**Feta**, 10/11/2026, aprovada pel responsable; CA-RP-13, CA-M01-45; no tanca: la revisió de la matriu inicial amb el club, President sense P4, casella sense C2) | 10/11/2026 | 8c96168 | 3160 | verd a 180bdf8 (42811548125) |
| [T-M01-27](T-M01-27.md) | Dades de prova inventades per a la revisió: socis de cada cas, quotes, carnets, llicències, textos provisionals, fitxer de Cluber i comptes de rol amb TOTP de prova (**Feta**, 10/11/2026, aprovada pel responsable; 074, punt 21; 075, punt 8; no tanca: previsualització de Cluber al navegador, ordre en un altre ordinador) | 10/11/2026 | 6d871bd, 180bdf8 | 3160 | verd a 180bdf8 (42811548125) |
| [T-M00-07](T-M00-07.md) | Verificació al navegador i verificació en tres capes: hook de 90 s amb mapa d'e2e, verificació completa explícita i CI (**Feta**, 11/11/2026, decisió 081) | 11/11/2026 | 6e62023 | 3926; 39 e2e | verd a c441e9d (43084998593 i 43085015294) |

### Eines
Peces que no són tasques del pla però que fan servir les entrades (per exemple, per fer captures).

| Eina | Títol | Data i hora | Commit | Proves | CI |
|---|---|---|---|---|---|
| [seed_demo_data](eina-seed_demo_data.md) | Dades inventades per a captures | 02/11/2026 14:07 | e69793d, 942b752 | 722 | verd (#9) |
| [servidor de proves](eina-servidor-de-proves-portatil.md) | Servidor de proves al portàtil amb Docker i Cloudflare Tunnel (099) | 19/11/2026 01:35 | 2b17994 | 3 noves |X|
| [CI i gitleaks](eina-ci-i-gitleaks.md) | Cerca de secrets: excepció i permisos | 02/11/2026 23:43 | 383c0df, 2a381b5, d1dab31 | 722 | verd (#14 a la PR #4; el push de d7cd1c3 també en verd) |
| [CI i gitleaks](eina-ci-i-gitleaks.md) | Decisió 083: dues empremtes d'un fals positiu d'una prova; gitleaks en local abans del push | 11/11/2026 | c441e9d | 69 commits, cap troballa | verd a c441e9d (43084998593 i 43085015294) |
| [T-M01-42](T-M01-42.md) | Pas de ple dret a simpatitzant: sol·licitud, retirada mentre és pendent i resolució a «Sol·licituds», sense càrrec (**implementada, pendent de validació**, 11/11/2026; risc: sense la T-M01-43 la renovació surt a preu de ple dret) | 11/11/2026 (nit) | 30e1bf1 | — | verd a 9b44e2d (PR #7; 43003784504 i 43003792799) |
| [T-M01-48](T-M01-48.md) | Recorregut connectat dels wireframes, abast petit (**Feta**, 11/11/2026, decisió 080; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | 46ad293 | 3807 | verd a 9b44e2d (43003784504 i 43003792799) |
| [T-M00-06](T-M00-06.md) | Límit diari, reserva i prioritat dels correus; avís del 80 % a cris@cris.es a producció (**Feta**, 11/11/2026, decisions 081 i 084) | 11/11/2026 | eafd977, 8226d2c, 60ca23c | 3930; 39 e2e | verd a 6a034e6 (43126877504 i 43126882189) |
| [T-M01-39](T-M01-39.md) | Cua de «He oblidat la contrasenya»: mesura abans, part (a) (**feta en part**, 11/11/2026; cal repetir-la sense càrrega) | 11/11/2026 (nit) | bc4ceaa | 3476 | verd a 9b44e2d (PR #7; 43003784504 i 43003792799) |
| [T-M01-35](T-M01-35.md) | Data de naixement que falta: avís, camp al perfil, i data declarada i comprovada després per la secretaria (**Feta**, 11/11/2026, decisions 081 i 082; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | 95125ea, 6c73807, a909f8c | 3926; 39 e2e | verd a c441e9d (43084998593 i 43085015294) |
| [T-M00-02](T-M00-02.md) | Enllaços de convidat (**Feta**, 12/11/2026, decisió 085; CA-02.9 és del 05b; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 (nit) | 0a69365 | 3721 | verd a f1a76f1 |
| [T-M00-04](T-M00-04.md) | Dades bloquejades i consulta per obligació legal, M13 ; destrucció als 6 anys (**Feta**, 12/11/2026, decisió 085; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 (nit) | 8445921, efc41ed | 3940; 39 e2e | verd a 6a034e6 (43126877504 i 43126882189) |
| [T-M00-03](T-M00-03.md) | Comptes d'emergència (**Feta**, 12/11/2026, decisió 085: custòdia de l'administrador; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 (nit) | 774531a, 0ecef34 | 3807 | verd a f1a76f1 |
| [T-M01-46](T-M01-46.md) | Navegació comuna de l'administració i «Surt» (**Feta**, 11/11/2026, decisió 080; revisió visual i wireframe a la T-F1-01, no feta encara; diari conjunt amb la 45 i la 47) | 11/11/2026 | 4bb8fe0, 317f906 | 3807 | verd a 9b44e2d (43003784504 i 43003792799) |
| [T-M01-47](T-M01-47.md) | Pàgines 404 i 500 pròpies (**Feta**, 11/11/2026, decisió 080; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | 65289be | 3807 | verd a 9b44e2d (43003784504 i 43003792799) |
| [T-M01-45](T-M01-45.md) | Correccions de la revisió de pantalles (**feta en part**, 11/11/2026) | 11/11/2026 (nit) | bac4cd9 a a2d71a9 | 3807 | verd a 9b44e2d (PR #7; 43003784504 i 43003792799) |
| [T-M01-28](T-M01-28.md) | Revisió d'accessibilitat i de permisos del M01 (**feta en part**, 11/11/2026; axe sense errors greus; falta la revisió amb lector de pantalla) | 11/11/2026 | 19fe6a0, 9d4bb9c | 1157 de permisos; 3 e2e (axe i pròpies) | no comprovat (sense push) |
| [T-M01-29](T-M01-29.md) | Guies de la secretaria i del tresorer (**Feta**, 12/11/2026, decisió 085: aprovades pel responsable) | 11/11/2026 | branca night/2026-11-11-a11y | — (documentació) | no comprovat (sense push) |
| [T-M01-50](T-M01-50.md) | Importació de Cluber també en Excel (.xlsx), amb les mateixes regles, sense fórmules ni macros (**Feta**, 11/11/2026, decisió 081, punt 23; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | 29f0188 | 3926; 39 e2e | verd a c441e9d (43084998593 i 43085015294) |
| [T-M01-51](T-M01-51.md) | Restabliment presencial del doble factor del compte personal (M2; **Feta**, 11/11/2026, decisió 081, punt 24; revisió visual a la T-F1-01, no feta encara) | 11/11/2026 | 6c73807, a63cd70 | 3926; 39 e2e | verd a c441e9d (43084998593 i 43085015294) |
| [T-M01-40](T-M01-40.md) | Eximir o anul·lar una quota amb el permís P22, motiu i reautenticació (**Feta**, 12/11/2026) | 12/11/2026 | 571f5d0, 6d3e164 | 4030; 42 e2e | verd a ea5eb20 (43198409529 i 43198420245) |
| [T-M05a-03](T-M05a-03.md) | Adaptador del proveïdor de pagaments i proveïdor fals (**Feta**, 13/11/2026; aprovada pel propietari) | 13/11/2026 | PR #12 | 60 noves | verd (PR a `master`, protegida) |
| [T-M04-01](T-M04-01.md) | Comptes de tresoreria i comptes inicials (**Feta**, 13/11/2026; aprovada pel propietari) | 13/11/2026 | PR #15 | 23 noves | verd (PR a `master`, protegida) |
| [T-M05a-04](T-M05a-04.md) | Notificacions del proveïdor de pagaments: verificar, desar i respondre (**Feta**, 13/11/2026) | 13/11/2026 | PR #17 | 21 noves | verd (PR a `master`, protegida) |
| [Llesca 1](llesca-1-flux-fer-se-soci.md) | Prova al navegador del flux sencer «fer-se soci», de la sol·licitud al carnet verificat (**Feta**, 13/11/2026; el registre manual del pagament, P-12, amb `xfail`) | 13/11/2026 10:18 | PR #20 | 2 noves (e2e) | verd (PR a `master`, protegida) |
| [T-M04-03](T-M04-03.md) | Moviment de tresoreria immutable i «anul·lat» derivat (**Feta**, 13/11/2026; fusionada a `master`) | 13/11/2026 10:11 | PR #19 | 31 noves | verd (PR a `master`, protegida) |
| [T-M04-05](T-M04-05.md) | `record_income`: l'ingrés d'un cobrament confirmat, una sola vegada (**Feta**, 13/11/2026; fusionada a `master`) | 13/11/2026 10:39 | PR #22 | 34 noves | verd (PR a `master`, protegida) |
| [T-M05b-03](T-M05b-03.md) | Intent de pagament: model, transicions i un sol intent en curs per càrrec, tall de targeta (**Feta**, 13/11/2026; fusionada a `master`) | 13/11/2026 | PR #21 | 141 noves | verd (PR a `master`, protegida) |
| [T-M05b-04](T-M05b-04.md) | Començar un pagament amb targeta: el servei `start_payment` sobre l'adaptador (PR #23, fusionada a `master`) i la pantalla de pagament amb els seus estats (PR #33, fusionada a `master`); **Feta en part**, 13/11/2026: falta Bizum | 13/11/2026 | PR #23, PR #33 | 29 + 23 noves | verd (PR a `master`, protegida) |
| [T-M04-15](T-M04-15.md) | Comptes, saldos i moviments per al tresorer, primer tall de la llesca 2 (**Feta en part**, 13/11/2026: només lectura; aprovada pel propietari) | 13/11/2026 18:40 | PR #32 | 38 noves | verd (PR a `master`, protegida) |
| [T-M04-02](T-M04-02.md) | El centre de cost, del càrrec a l'ingrés: segona part de la tasca; substitueix la regla provisional de la P-81 (**Feta**, 13/11/2026; aprovada pel propietari) | 13/11/2026 | PR #36 | 7 noves, 1 canviada | verd (PR a `master`, protegida) |
| [T-M05b-07](T-M05b-07.md) | El rebut amb número i els correus en confirmar-se un pagament (correu al pagador i avís al tresorer, P-84) | 13/11/2026 | PR #40 | 14 noves i 1 al navegador |X|
| [T-M00-01](T-M00-01.md) | Importació de l'extracte bancari en CSV: previsualització, duplicats, confirmar i desfer, sense cap IBAN (perfil per defecte, P-89) | 13/11/2026 23:30 | PR #43, PR #44 | 45 + 27 noves i 1 al navegador | verd a #43; #44X|
| [T-M05b-04](T-M05b-04.md) | Pagar amb Bizum: «Esperant confirmació a l'app del teu banc» i «No s'ha confirmat a temps» als 15 minuts; tornar a provar pregunta l'estat de l'ordre al proveïdor (P-87); **Feta**, 13/11/2026, pendent de l'aprovació del propietari (PR #38, `risc:alt`) | 13/11/2026 | d161cdb, d41715a (PR #38) | 17 noves i 1 al navegador |X|
| [T-DX-01](T-DX-01.md) | Tokens de moviment i radis concèntrics (regles B i C) i logotips més grans; primera tasca del carril de disseny | 16/11/2026 11:27 | f569996 (PR #47) | 3 noves i la bateria al navegador |X|
| [T-AJ-02](T-AJ-02.md) | La pantalla d'ajustos: valors de negoci que es veuen i es canvien des de l'administració, amb historial i permís de dos nivells per apartat (RN-RP-22) | 16/11/2026 | PR #48 | 18 noves i 1 al navegador | verd a 7c4842b (execució 43852237712) |
| [T-DX-02](T-DX-02.md) | Paleta d'estats en OKLCH amb la mateixa lluminositat, vores amb transparència i superfície flotant (carril de disseny) | 16/11/2026 12:10 | dd22419 (PR #50) | 6 noves i la bateria al navegador |X|
| [T-M04-17](T-M04-17.md) | El compte de trànsit del proveïdor es crea sol en acabar `migrate`; servei `create_transit_account` i contractes de M04-8 (**Feta**, 13/11/2026) | 13/11/2026 20:56 | PR #39 | 15 noves |X|
| [T-M04-10](T-M04-10.md) | Referència de transferència amb caràcter de control, una per càrrec (**Feta**, 13/11/2026) | 13/11/2026 21:31 | PR #41 | 31 noves |X|
| [T-M05b-22](T-M05b-22.md) | Ajustos de pagaments: els minuts d'espera del Bizum i de la xarxa de seguretat, editables per l'administrador; un Bizum en curs conserva el seu termini (feta en part: VC-16 i VC-18 pendents) | 16/11/2026 | PR #49 | 8 noves |X|
| [T-DX-04](T-DX-04.md) | Duermevela: el tema passa a les altres pestanyes, la barra del navegador en pren el color i el canvi es revela amb una cortina (carril de disseny) | 16/11/2026 12:27 | a10c489 (PR #51) | 3 noves al navegador |X|
| [T-DX-06](T-DX-06.md) | Errata: «Hi ha N errors» a dalt del formulari «Fer-se soci», amb un enllaç a cada camp (carril de disseny) | 16/11/2026 12:40 | e6012ea (PR #52) | 2 noves al navegador |X|
| [T-DX-05](T-DX-05.md) | Eclipse: interruptor de dia i nit a les pàgines sense sessió, amb el tema del sistema per defecte i «Com el sistema» (carril de disseny; decisió del propietari) | 16/11/2026 13:26 | 6e3026a (PR #54) | 5 al navegador |X|
| [T-DX-05b](T-DX-05b.md) | El tema a la configuració del compte: «Aparença» a «Seguretat del compte» i a l'inici de l'administració; la capçalera ja no el porta (carril de disseny; decisió del propietari) | 16/11/2026 14:03 | 771b454 (PR #55) | 2 noves i 3 adaptades |X|
| [T-M04-11](T-M04-11.md) | Estats de les línies de l'extracte i propostes de conciliació per referència i import (no paga res; P-101) | 16/11/2026 12:50 | c66ec54, 2ca1522 | 18 noves |X|
| [T-DX-07](T-DX-07.md) | Solapas: les fitxes de soci i de sol·licitud obertes queden en pestanyes a l'administració, sense noms al navegador (carril de disseny; P-96) | 16/11/2026 14:29 | 2de4c7c, 9ff485d (PR #57) | 3 noves al navegador |X|
| [T-M05b-28](T-M05b-28.md) | Hores de la xarxa de seguretat abans de deixar un intent «a revisar», ara ajust de VC-17 (24; 24 a 168, P-102) que només edita l'administrador (decisió 093) | 16/11/2026 14:55 | bb5ede5 | 3 noves, 4 canviades |X|
| [T-DX-08](T-DX-08.md) | Ramillete: al mòbil, la barra de l'àrea del soci a baix amb el botó «Més» i el ventall de les opcions rares (carril de disseny) | 16/11/2026 15:17 | d2c88f8, 721f8bc (PR #58) | 2 noves al navegador i 3 adaptades |X|
| [T-DX-10](T-DX-10.md) | Tramite: els passos d'un pagament (tria, confirmació, completat) segons l'estat del servidor, amb el pas en avís si no es completa (carril de disseny) | 16/11/2026 15:45 | 5a0cca3 (PR #60) | 6 noves |X|
| [T-DX-11](T-DX-11.md) | El rebut surt per una ranura i porta el segell «Pagat»; en blanc i negre en imprimir (carril de disseny; Tramite i Emisor) | 16/11/2026 16:11 | 7a5d9d4, ab93d95 (PR #62) | e2e del rebut |X|
| [T-DX-13](T-DX-13.md) | Vigencia: els dies que queden de la quota i de la llicència a l'àrea del soci, calculats al servidor (carril de disseny) | 16/11/2026 16:36 | f2bdd5c (PR #63) | 15 noves i 1 al navegador |X|
| [T-M00-09](T-M00-09.md) | Lector de Norma 43 per a l'extracte bancari, a més del CSV: mateix flux, un sol compte en euros, fitxer sencer o res (P-103) | 16/11/2026 17:15 |X| 16 noves, 1 e2e nova | [A comprovar] |
| [T-DX-14](T-DX-14.md) | Vigencia a la llicència de la fitxa de l'administració, i la fitxa ja cap a 320 px amb una llicència declarada (carril de disseny) | 16/11/2026 17:23 | 4dfe26b (PR #64) | 1 nova al navegador |X|
| [T-DX-15](T-DX-15.md) | Autentico: el segell «Vàlid» o «No vàlid» a la verificació pública del carnet, amb contrast en clar i en fosc (carril de disseny) | 16/11/2026 18:00 | 53f4e06, e89b210 (PR #67) | 3 noves |X|
| [T-DX-03](T-DX-03.md) | Etiqueta «En construcció», l'ajust SHOW_UNDER_CONSTRUCTION i el permís de la P-90: pantalles només de lectura, invisibles a producció sense el permís (carril de disseny) | 16/11/2026 17:40 | 9fed955 (PR #66) | 13 noves |X|
| [T-DX-16](T-DX-16.md) | Deposito: el panell de revisió d'altes i sol·licituds, amb el comptador «per revisar» i les accions en una fila (carril de disseny) | 16/11/2026 18:21 | f7b09bf, fecff06 (PR #69) | 2 noves |X|
| [T-DX-17](T-DX-17.md) | Oleaje: la portada de l'àrea del soci, amb la capçalera en ona i el bloc de la quota i del carnet que puja en desplaçar (carril de disseny) | 16/11/2026 18:53 | f637972 (PR #71) | 6 noves |X|
| [T-DX-18](T-DX-18.md) | Monograma: l'avatar per defecte del soci, dibuixat a partir de la llavor i mai del nom, a la portada i al perfil (carril de disseny) | 16/11/2026 19:41 | ab848ba (PR #76) | 9 noves |X|
| [T-M04-12](T-M04-12.md) | Confirmar la conciliació d'una transferència amb un o més càrrecs (primer tall: sense desfer ni la 045, que esperen el nucli; falla tancat fins al permís T4; P-110, P-111) | 16/11/2026 19:30 | 1ab3cea | 11 noves |X|
| [T-M05a-07](T-M05a-07.md) | Xifratge de l'IBAN del mandat amb versions de clau, rotació i prova de restauració (CA-M05a-13; implementada, pendent de validació; biblioteca: P-120) | 16/11/2026 18:19 | 26ff189 | 15 noves |X|
| [T-M05a-02](T-M05a-02.md) | Wireframes del 05a: com pago la quota, mandat SEPA amb l'IBAN emmascarat, targeta guardada, campanya de mandats, mètodes per rol i configuració (P-130 a P-135) | 16/11/2026 19:19 | 293c285 (PR #74) | 66 al navegador |X|
| [T-DX-09](T-DX-09.md) | Baliza (novetats i avisos) i el patró de les pantalles «En construcció»: un fitxer per pantalla, que rutes i proves troben soles (carril de disseny) | 16/11/2026 19:50 | b717d12 (PR #77) | 2 noves |X|
| [T-M04-12b](T-M04-12b.md) | Permís «Conciliar» (T4) al catàleg i a la matriu inicial, només per al Tresorer (l'Administrador comença sense: P-112) | 16/11/2026 20:30 | 30e0712 | 4883 (11 cel·les i 1 prova nova) |X|
| [T-M05a-08](T-M05a-08.md) | Mandat SEPA i IBAN xifrat, primera part: referència, substitució, rotació amb una ordre i clau obligatòria a producció (CA-M05a-03, 05, 07 i 13; en curs: falta la segona part; màscara a la P-121) | 16/11/2026 19:11 | 848c0c5 | 18 noves |X|
| [T-M05b-06](T-M05b-06.md) | Pagar per transferència: IBAN del club, import i referència copiables, i rebut quan el tresorer en confirma la conciliació (P-136 a P-139) | 16/11/2026 20:05 | d40c65e (PR #85) | 4898; 1 e2e nova |X|
| [T-M05a-08](T-M05a-08.md) | Segona part: preferència de mètode de la quota, targeta guardada (condicional, P-45) i campanya de mandats; P-134 amb l'opció A sense canvi de dades (implementada, pendent de validació) | 16/11/2026 20:01 | 0fcf0c5 | 12 noves |X|
| [T-M04-12c](T-M04-12c.md) | Nucli de la 045: anul·lació de pagament (només INSERT) i «pagat → pendent» d'una transferència conciliada, amb T4 i motiu ; el 01 ja no compta els pagaments anul·lats (no toca el soci: P-110) | 16/11/2026 21:30 | e4c047e | 15 noves (1 xfail) |X|
| [T-M04-14](T-M04-14.md) | Excloure línies de l'extracte amb motiu i llista «a revisar» (CA-T13.1 en part: pagaments, P-191; permisos, P-190; P-192) | 16/11/2026 21:04 | 4a6afcb | 4963; 1 e2e nova |X|
| [T-DX-27](T-DX-27.md) | Vistazo: projectes del Departament d'Història, en construcció (índex que s'obre i finestra decorativa, sense fotos; carril de disseny) | 16/11/2026 19:58 | 9cb8795 (PR #79) | cap de nova |X|
| [T-M05b-29](T-M05b-29.md) | La 045 al 05b: l'intent de transferència es cancel·la i el rebut s'anul·la amb una nota; el càrrec es torna a pagar (P-122; implementada, pendent de validació) | 16/11/2026 20:39 | b122be3 | 4 noves |X|
| [T-DX-28](T-DX-28.md) | Recoveco: ajuda i preguntes freqüents de l'àrea del soci, en construcció (temes plegats amb `details name` i Ctrl+F, sense JavaScript; carril de disseny) | 16/11/2026 20:13 | 838a16a (PR #82) | cap de nova |X|
| [T-M05a-14](T-M05a-14.md) | Llistat de mètodes i mandats per al tresorer, amb l'IBAN emmascarat; permís A4 i la Secretaria sense (P-193) | 16/11/2026 21:41 | b84936d | 4994; 1 e2e nova |X|
| [T-DX-11b](T-DX-11b.md) | Ranura: el rebut anul·lat diu «Anul·lat» i la nota, mai el segell de pagat (carril de disseny) | 16/11/2026 22:06 | 4fa6e45 (PR #110) | 2 noves |X|
| [T-M04-12d](T-M04-12d.md) | Desfer una conciliació (045): desfeta només INSERT, contramoviment de l'ingrés, càrrec a pendent, avís sense tocar el soci (P-110) i extracte desbloquejat; la T-M04-12 queda sencera, sense pantalla (P-113) | 16/11/2026 23:00 | d401923 | 8 noves |X|
| [T-DX-43](T-DX-43.md) | «Pagaments: mètodes i mandats» al menú de l'administració, només amb A4 (carril de disseny) | 16/11/2026 22:20 | fcf2994 (PR #111) | 2 e2e ampliades |X|
| [T-M05a-15](T-M05a-15.md) | Caducitat dels mandats sense cobraments en 36 mesos: tasca diària, sense esborrar res; sense cobraments compta des de la signatura (P-194), la preferència no es toca (P-195); falta l'avís al soci | 16/11/2026 22:30 | 3b77142 | 5051; 6 noves |X|
| [T-M05a-11](T-M05a-11.md) | «Com pago la quota»: servei de la preferència amb registre i pantalla del soci; targeta guardada només amb tokenització (P-196), domiciliació només amb mandat (P-197), P-134 per defecte | 16/11/2026 23:30 | 52d5d2e | 5109; 19 noves, 1 e2e nova |X|
| [T-M05a-13](T-M05a-13.md) | Campanya de mandats, primera part: servei, invitacions i recordatoris per la cua, recompte i tancar; salvaguarda de la signatura apagada (P-198, P-199, P-210, P-211). Falta la pantalla (permís A5) | 17/11/2026 | 039da4b | 5185; 16 noves |X|
| [T-M05a-13b](T-M05a-13b.md) | Pantalla de la campanya de mandats: recompte amb A4; obrir, enviar per la cua i tancar amb el permís nou A5 (core/0037), amb confirmació (P-212) | 17/11/2026 | f1049b4 | 5249; 17 noves, 1 e2e nova |X|
| [T-M05a-17](T-M05a-17.md) | Cap sortida porta l'IBAN: recorregut per pantalles, CSV, RGPD, dades bloquejades, correus, registres i informe d'error; fuita a l'informe d'error tancada (`sensitive_variables`); P-213 | 17/11/2026 | 437dabc | 5322; 3 noves |X|
| [T-M05a-17b](T-M05a-17b.md) | L'esborrat RGPD bloqueja els mandats (L-M05a-06): mòdul RGPD dels pagaments registrat al nucli, restricció ajustada (payments/0009) i exportació emmascarada | 17/11/2026 | de5000f | 5327; 6 noves |X|
| [T-M05b-09](T-M05b-09.md) | Remesa: previsualització amb motius d'exclusió, confirmació amb el nivell 2 i el termini de l'avís previ, i l'avís previ per la cua amb l'IBAN emmascarat (payments/0010; P-230 a P-232). Falta la pantalla (B3) | 17/11/2026 | 0cf8c85, 028ad36, 2728c6a (PR #136) | 5426; 8 noves |X|
| [T-M05b-10](T-M05b-10.md) | Fitxer pain.008.001.02 de la remesa, en memòria i mai desat; empremta i registre (payments/0011); regles de l'esquema al codi, validat a mà contra l'XSD (P-233 a P-236) | 17/11/2026 | 43570a5 | 5438; 12 noves |X|
| [T-M05b-09b](T-M05b-09b.md) | Pantalla de remeses: previsualitzar i confirmar en dos passos, detall amb l'IBAN emmascarat, avisos que falten i descàrrega del pain.008 sense desar-lo (B3) | 17/11/2026 05:50 | 188691b | 5689; 16 noves, 1 e2e |X|
| [T-DX-23](T-DX-23.md) | Horario: calendari general de l'àrea del soci, en construcció (setmana en graella, agenda al mòbil, encavalcaments ratllats; carril de disseny) | 16/11/2026 20:01 | 70e89c9 (PR #80) | cap de nova |X|
| [T-M04-15b](T-M04-15b.md) | Pantalla de conciliació: línies amb estat, concepte i càrrecs; «Confirma», «Desfés» amb motiu i «Exclou» (T4), veure-la amb T1; sense wireframe propi ni entrada al menú (P-113: A) | 16/11/2026 23:30 | 1a5041d | 17 noves i 1 al navegador |X|
| [T-DX-19](T-DX-19.md) | Avisador: rols i permisos, en construcció (matriu permís × rol, resum dels afectats, nota i TOTP; funcional amb la T-RP-03; carril de disseny) | 16/11/2026 20:01 | 16d542e (PR #81) | Cap de nova |X|
| [T-M05a-09](T-M05a-09.md) | Signatura del mandat, primera part: IBAN validat que no torna mai, text versionat i reautenticació configurable (CA-M05a-02, 03 i 08); apagada a producció fins al text aprovat; falta el correu G3 (P-123 a P-126) | 16/11/2026 22:40 | c04ba9e | 5060; 1 e2e nova |X|
| [T-DX-44](T-DX-44.md) | «Tresoreria: conciliació» al menú de l'administració, només amb T1; la T-DX-20 no cal (carril de disseny) | 16/11/2026 23:13 | 1eccb15 (PR #116) | 2 e2e ampliades |X|
| [T-DX-24](T-DX-24.md) | Camilla i Comanda: inscripció a una activitat, en construcció (passos, opcions amb regles i el botó que espera; cap dada de salut; P-94; carril de disseny) | 16/11/2026 20:13 | f886431 (PR #83) | 1 nova |X|
| [T-M04-08](T-M04-08.md) | Anul·lació amb contramoviment: servei general `reverse`, `AlreadyReversed` i permís T5 (Tresorer i Administrador); no s'anul·len ingressos de cobrament, potes de traspàs (P-114) ni contramoviments (P-115); `reconciliation.undo` hi passa | 16/11/2026 22:32 | b7fc9c5 | 11 noves |X|
| [T-DX-45](T-DX-45.md) | «Com pago la quota» i «Mandat de domiciliació» al menú del soci (carril de disseny) | 16/11/2026 23:50 | f5a44de (PR #120) | 3 noves |X|
| [T-M05a-09](T-M05a-09b.md) | Segona part: correu G3 del mandat signat i avís de caducitat (CA-M05a-04, RN-M05a-08; textos provisionals); prova del CVV estable | 16/11/2026 23:42 | 9f8744f | 5113; e2e 1 |X|
| [T-DX-21](T-DX-21.md) | Cartola: pendents per antiguitat, en construcció (pantalla proposada, el pla no la té; socis × trams de dies; carril de disseny) | 16/11/2026 20:13 | ad3071a (PR #84) | Cap de nova |X|
| [T-M04-06](T-M04-06.md) | Comissions per tipus de càrrec: `record_fee` al compte i al centre de cost de l'ingrés (quota, inscripció i llicència), idempotent; una comissió vigent per pagament (P-116), sense marca de provisional (P-117) | 17/11/2026 00:12 | 125269d | 14 noves |X|
| [T-DX-35](T-DX-35.md) | Parrilla: dashboard de l'administració, en construcció (reixa de ginys amb xifres agregades d'exemple, cap dada personal; carril de disseny) | 16/11/2026 20:20 | fcc0614 (PR #86) | cap de nova |X|
| [T-DX-25](T-DX-25.md) | Marcador: activitats guardades, en construcció (la cinta que cau una sola vegada, sense física; carril de disseny) | 16/11/2026 20:20 | 248e34e (PR #87) | cap de nova |X|
| [T-DX-30](T-DX-30.md) | Reasigna: reassignar sessions, en construcció (agenda del dia, proposta per sessió, marge d'hora; mòdul 02 aparcat; carril de disseny) | 16/11/2026 21:20 | 146b4de (PR #88) | Cap de nova |X|
| [T-DX-36](T-DX-36.md) | Probador i Pregon: editor de la web a l'administració, en construcció (plantilles, dispositiu i color només entre tokens; vista en compartir; carril de disseny) | 16/11/2026 21:25 | 01ecbe9 (PR #89) | cap de nova |X|
| [T-M05a-10](T-M05a-10.md) | Canviar l'IBAN i revocar el mandat des del compte personal; revocar funciona amb la signatura apagada (P-127, P-128); falten el correu i la revocació des de l'administració | 17/11/2026 00:39 | 63a002e | 5180; 1 e2e nova |X|
| [T-DX-26](T-DX-26.md) | Desfile i Oleaje: portada de la web pública, en construcció (capçalera amb l'ona i carril sense avanç automàtic; carril de disseny) | 16/11/2026 21:26 | 9a17659 (PR #94) | cap de nova |X|
| [T-M04-07](T-M04-07.md) | Devolucions i retorns: `record_refund` i `record_return` (amb la comissió de retorn enllaçada), sortides noves al compte i al centre de cost de l'ingrés; mai més del cobrat (P-118); devolució repetida (P-119) | 17/11/2026 00:45 | bc4917d | 17 noves |X|
| [T-DX-32](T-DX-32.md) | Averia: comunicar una avaria del material, en construcció (pantalla proposada; preguntes per tipus, fotos i fitxa de la peça; carril de disseny) | 16/11/2026 21:25 | 0041fdf (PR #95) | Cap de nova |X|
| [T-DX-46](T-DX-46.md) | «Pagaments: campanya de mandats» al menú de l'administració, només amb A4 (carril de disseny) | 17/11/2026 01:31 | 3e83f99 (PR #128) | 2 e2e ampliades |X|
| [T-M05a-10](T-M05a-10b.md) | Segona part: correu al soci en revocar el mandat (text provisional, només referència i IBAN emmascarat) | 17/11/2026 01:54 | 20d01cd | 5252 |X|
| [T-DX-33](T-DX-33.md) | Gastos: finances per àmbit, en construcció (anell de despeses i taula de resultat per centre de cost, en format català; carril de disseny) | 16/11/2026 21:30 | 16317d6 (PR #96) | 2 noves |X|
| [T-M04-13](T-M04-13.md) | Liquidacions del proveïdor, primer tall: `record_settlement`, repartiment de VT-05 i `confirm` (comissions i traspàs del net); «a revisar» no apunta res (P-220, P-221) | 17/11/2026 02:08 | 004ad38 | 18 noves |X|
| [T-DX-37](T-DX-37.md) | Fototeca i Expositor: fotos de l'àrea del soci, en construcció (carpetes, selecció, detalls i graella de pujada; degradats en lloc de fotos; carril de disseny) | 16/11/2026 21:30 | 0ec0303 (PR #97) | cap de nova |X|
| [T-DX-29](T-DX-29.md) | Asueto: calendari d'un dia de l'administració, en construcció (excepció amb nanses, activitats fora ratllades i res no es mou fins a «Aplica»; carril de disseny) | 16/11/2026 21:31 | ca93730 (PR #98) | cap de nova |X|
| [T-M05a-10](T-M05a-10c.md) | Tercera part: revocar un mandat des de l'administració a petició escrita (A6, core/0038), amb motiu, sense TOTP extra (P-133) i mai el propi | 17/11/2026 02:40 | 07c677e | 5349; 1 e2e nova |X|
| [T-DX-39](T-DX-39.md) | Teletipo i Amanuense: xats de l'àrea del soci, en construcció (carcassa de Teletipo, P-97 A; caixó d'escriure sense veu, P-95; carril de disseny) | 16/11/2026 21:37 | 879705d (PR #99) | 1 nova |X|
| [T-DX-34](T-DX-34.md) | Emisor: factures, en construcció (formulari de la factura d'un càrrec i la fulla; facturació desactivada, P-02 i P-47; P-93 C; carril de disseny) | 16/11/2026 21:37 | f6a33bb (PR #100) | Cap de nova |X|
| [T-M05b-01](T-M05b-01.md) | Transicions del càrrec retornat a la 00: `mark_returned` i `reopen_returned` (048); el pagament retornat queda anul·lat (P-240) | 17/11/2026 03:11 | 8af55e9 | 20 noves |X|
| [T-DX-31](T-DX-31.md) | Averia i Pregon: publicar una activitat, en construcció (preguntes per tipus i imatge; vista prèvia en xat, xarxa i correu; carril de disseny) | 16/11/2026 21:37 | c96c3e4 (PR #101) | cap de nova |X|
| [T-M04-09](T-M04-09.md) | Traspassos i arqueig: `record_transfer` (T6), `record_cash_count` i `CashCount` (T7), ajust opcional a «General / Ajustos de caixa»; CA-T07.2 en part (P-222 a P-225) | 17/11/2026 03:00 | 5a2f06d | 5557 |X|
| [T-DX-38](T-DX-38.md) | Convite: capçalera de la fitxa d'una activitat, en construcció (full de calendari, places sense noms i «M'hi apunto»; P-99; carril de disseny) | 16/11/2026 21:43 | b570bc1 (PR #102) | cap de nova |X|
| [T-M04-04](T-M04-04.md) | Saldos: `balance(compte, data)` a `balances.py` i prova de volum de RNF-T7 (50.000 moviments inventats, menys d'un segon) | 17/11/2026 03:46 | 8eb3807 | 1 nova |X|
| [T-DX-41](T-DX-41.md) | Antefirma: signatures de correu de l'administració, en construcció (càrrec i contacte del club, cap nom; P-92; carril de disseny) | 16/11/2026 21:43 | b75ca76 (PR #103) | cap de nova |X|
| [T-M04-16](T-M04-16.md) | Exportació CSV dels moviments per a la gestoria (T9) i permisos de la fase 1 que faltaven (T2, T3, B3 a B7; B4 als retornats); P-241 a P-244 | 17/11/2026 04:35 | ee66bd4 | 5628 |X|
| [T-DX-22](T-DX-22.md) | Deposito: transferències i pagaments a revisar, en construcció (panell de §6.17; cap IBAN; funcional amb la T-M04-12 i la T-M05b-16; carril de disseny) | 16/11/2026 21:44 | d729d12 (PR #104) | Cap de nova |X|
| [T-DX-42](T-DX-42.md) | Apoderado: avisos de la junta i textos legals a l'àrea del soci, en construcció (confirmar la lectura i acceptar versions; P-91; carril de disseny) | 16/11/2026 21:47 | 0583cd3 (PR #106) | cap de nova |X|
| [T-M05b-14](T-M05b-14.md) | Liquidacions del proveïdor cap a la 04: `list_settlements` a l'adaptador, `settle` al fictici, `import_settlements` i tasca diària (P-226, P-227) | 17/11/2026 04:00 | 8979c55 | 5524 |X|
| [T-DX-40](T-DX-40.md) | Seguir i Monograma: social a l'àrea del soci, en construcció (perfil privat per defecte, avatars amb el Monograma de la T-DX-18, «Seguir»; carril de disseny) | 16/11/2026 21:52 | 3eb9df9 (PR #107) | cap de nova |X|
| [T-M05b-21](T-M05b-21.md) | Esdeveniment `charge.paid` (049): taula d'esdeveniments pendents, subscripcions, lliurament per la cua i un sol lliurament per subscriptor; cap subscriptor mogut (P-245, P-246) | 17/11/2026 05:18 | a306037 | 5652 |X|
| [T-M05b-11](T-M05b-11.md) | Remesa liquidada a la 04: enviar, línies candidates i liquidació en conciliar (càrrecs pagats per domiciliació, rebuts, trànsit «Remeses SEPA» al banc, línia conciliada); afegit mínim a `settlements.confirm` (P-237) | 17/11/2026 | ed97724 | 5715; 7 noves |X|
| [T-M05b-12](T-M05b-12.md) | Retornats: `register_return` (B4; càrrec retornat, sortida i comissió, intent cancel·lat i rebut anul·lat, mandat bloquejat amb AC04 o MD01) i `confirm` (reintent o alternativa, 048); exclusió per intents esgotats (P-290 a P-292) | 17/11/2026 | 0fdd31e | 5799; 7 noves |X|
| [T-M05b-27](T-M05b-27.md) | Intents esgotats: l'alternativa surt en registrar el retorn (P-292); proposta d'alternativa a la previsualització de la remesa (CA-M05b-32); pantalla `/gestio/pagaments/retornats` (B4) | 17/11/2026 | 48bf221 | 5862; 6 noves, 1 e2e |X|
| [T-M05b-22b](T-M05b-22b.md) | Permís d'edició de VC-16: AJ5b-4 i 5, inicialment el Tresorer (`core/0042`) | 17/11/2026 | 199fbab | 2 noves |X|
| [P-286](P-286.md) | Retorn d'un rebut d'una remesa liquidada: surt del banc, no del trànsit (opció C); `record_return` admet `account` | 17/11/2026 | dfcc47a | 1 nova |X|
| [T-DX-12](T-DX-12.md) | Deposito: «Copia-ho tot» a la transferència i el comprovant en construcció (carril de disseny) | 16/11/2026 22:48 | 734376c (PR #114) | 1 nova |X|
| [T-M05b-16](T-M05b-16.md) | Llistat de pagaments i «a revisar» per al tresorer (B6), només lectura; el nom del pagador amb P4 (P-247) | 17/11/2026 05:36 | 1965606 | 5676 |X|
| [T-M04-18](T-M04-18.md) | Dades de prova inventades de la tresoreria a `seed_demo_data` (moviments, liquidacions, extractes CSV i Norma 43, conciliació i remeses) | 17/11/2026 06:02 | 46904f1 | 5675 |X|
| [T-DX-47](T-DX-47.md) | «Pagaments: llistat» i «Pagaments: remeses» al menú de l'administració (carril de disseny) | 17/11/2026 06:43 | a28e1db (PR #146) | 3 e2e ampliades |X|
| [T-M05b-13](T-M05b-13.md) | Devolucions per l'adaptador i des del banc, idempotents per la clau (`RefundRequest`, `payments/0012`; B5); total → càrrec i rebut anul·lats (P-228, P-229, P-250, P-251) | 17/11/2026 05:00 | 8fb5d19 | 5829 |X|
| [T-M04-19](T-M04-19.md) | Guies: tresoreria (T-M04-19), remeses, retornats i devolucions, i ajuda per als socis per pagar la quota (T-M05b-20); esborranys [A validar: tresorer] | 17/11/2026 06:55 |X| cap de nova | [A comprovar] |
| [T-M04-20](T-M04-20.md) | Despeses, altres ingressos i període tancat: `record_expense`, `record_other_income`, `register_movement_guard`, un sol punt de creació de moviments i `original_value_date` (treasury/0015) | 17/11/2026 | 334fbc1 | 5811; 9 noves |X|
| [T-M05a-06](T-M05a-06.md) | Salvaguarda del nivell 1: `guards.py`, una sola lectura de l'autorització, negativa al registre abans de la transacció, `payments.E007` (P-281, P-282) | 17/11/2026 07:30 |X| 15 noves | [A comprovar] |
| [T-M05b-11b](T-M05b-11b.md) | Botons de la remesa: «Marca com a enviada al banc» amb la casella de l'esborrat i «Casa l'abonament del banc» amb línies candidates i confirmació (B3 i T4) | 17/11/2026 08:30 | f34b48a | 5800; 6 noves, e2e ampliada |X|
| [T-M05a-18](T-M05a-18.md) | Accessibilitat i dispositius del flux de mandat (B5 i B8 «N1»): axe, teclat i errors a 1280, 390 i 320 px; «Com pago la quota» amb `novalidate`; contrast de la barra inferior en fosc per a disseny (P-283) i mòbils reals (P-284) | 17/11/2026 08:20 |X| 2 e2e noves | [A comprovar] |
| [T-DX-48](T-DX-48.md) | Contrast de Ramillete (P-283), Errata als formularis del mandat i .codi que parteix (carril de disseny) | 17/11/2026 08:38 | d077e26 (PR #154) | 1 xfail convertida |X|
| [T-M04-15c](T-M04-15c.md) | Pantalles de tresoreria que mouen diners: traspàs, arqueig amb ajust, anul·lar amb motiu i liquidacions amb confirmació, tot en dos passos | 17/11/2026 09:30 | 052ed8c | 5811; 9 noves, 1 e2e |X|
| [T-DX-49](T-DX-49.md) | Les pantalles de tresoreria marquen l'entrada del menú d'on surten (carril de disseny) | 17/11/2026 09:26 | 14968b4 (PR #155) | 5 noves |X|
| [T-M04-15d](T-M04-15d.md) | Anul·lar despeses i altres ingressos des de la pantalla; error del període tancat al formulari | 17/11/2026 11:30 |X| 3 noves | [A comprovar] |
| [T-M05b-17](T-M05b-17.md) | Dades de prova inventades dels pagaments a `seed_demo_data`: intents en cada estat, notificacions, remesa liquidada amb dos retorns, devolució, convidats i mandats; retorn d'una remesa liquidada (P-286, arreglat) | 17/11/2026 09:10 |X| 1 nova | [A comprovar] |
| [T-M05b-18](T-M05b-18.md) | Proves de principi a fi dels diners amb el proveïdor i el banc ficticis: targeta, Bizum, transferència (CSV i Norma 43), desfer, devolucions, convidat, remesa, retorn i liquidació; saldos, registre i cap IBAN; P-286 trobat i arreglat pel carril A | 17/11/2026 10:00 |X| 11 noves | [A comprovar] |
| [T-M04-21](T-M04-21.md) | Permisos de tresoreria i pagaments comprovats a cada ruta i a cada servei; set serveis que només confiaven en la pantalla ara també es neguen (T-M04-21, T-M05a-25, T-M05b-25) | 17/11/2026 | 8203f6b8 | 7 noves |X|
| [T-M05a-22](T-M05a-22.md) | Dies dels recordatoris de la campanya de mandats com a ajust (VC-11), editable pel tresorer | 17/11/2026 | 57c9afbf | noves |X|
| [T-M05a-21](T-M05a-21.md) | Guia del tresorer per a la campanya, els mètodes i els mandats; ajuda per als socis sobre el correu de la campanya (P-305, P-306) | 17/11/2026 13:25 | 549fc075 | cap de nova |X|
| [T-DX-50](T-DX-50.md) | «Pantalles en construcció» al menú de l'administració, i arreglat el 401 (carril de disseny) | 17/11/2026 12:27 | 916bc079 (PR #174) | 7 noves |X|
| [T-M05b-19](T-M05b-19.md) | Portes del nivell 2: revisió de l'evidència dels 16 punts (8 parcials, 5 falten, 2 del servidor, 1 de la junta); no passa cap porta (092, punt 7); dubtes P-300 i P-301 | 17/11/2026 13:30 | 6f93a76b | cap nova |X|
| [T-M05b-12b](T-M05b-12b.md) | Lector del fitxer de retornats del banc (pain.002, banc fictici de la 092): previsualització i confirmació tot o res a la pantalla de retornats | 17/11/2026 | f33e9453 | 1669; 33 noves i 1 al navegador |X|
| [P-227](P-227.md) | Correu a qui té el permís de tresoreria quan es rebutja una liquidació del proveïdor que no quadra, una sola vegada (095) | 17/11/2026 | c9e6ab5b | 1 nova |X|
| [T-M05b-02](T-M05b-02.md) | Wireframes del 05b: pagar un càrrec amb els quatre estats, Bizum, transferència i rebut; pagaments i «a revisar» amb la devolució, remeses i retornats (P-310 i P-311) | 17/11/2026 12:48 | ecf3d20b (PR #176) | al navegador i axe |X|
| [P-125](P-125.md) | Signar el mandat passa la preferència a la domiciliació amb aquest mandat (095) | 17/11/2026 | d2c83b18 | 1 nova |X|
| [P-111](P-111.md) | L'ingrés d'una transferència conciliada porta la data de valor de la línia de l'extracte (`record_payment` accepta `paid_at`; 095) | 17/11/2026 | 43ca0fcd | 1 nova |X|
| [P-250](P-250.md) | Descartar amb motiu una devolució pendent (B5; migració payments/0015; 095) | 17/11/2026 | 77a66465 | 4 noves |X|
| [E4](E4-seguiment-errors.md) | Seguiment d'errors (GlitchTip o Sentry) sense dades personals i només cap a hosts permesos; implementat, pendent de validació; servei a la P-294 | 17/11/2026 15:00 | b8c3ee5c, a0757f78 | 6514 sense e2e; 30 noves |X|
| [T-DX-51](T-DX-51.md) | Logotips ajustats (192 px, AVIF o WebP) i només el del tema que es veu: de 845 KB a uns 14 KB per pàgina (carril de disseny) | 17/11/2026 14:01 | 7b19e24b (PR #181) | 6 noves |X|
| [T-B8](T-B8-axe-tresoreria-05b.md) | Auditoria d'accessibilitat (axe) de les 15 pantalles de la 04 i les 26 del 05b, a 1280 i 390 px: cap violació greu | 17/11/2026 | 7dea85d9 | 5 noves al navegador |X|
| [T-M05a-12](T-M05a-12.md) | Targeta guardada per a les quotes amb el proveïdor fictici (092): autenticació al proveïdor, targeta desada només amb la notificació; dubtes P-297 a P-299 | 17/11/2026 | 4a1fc647 (#189), cb2ad9bf | 6617; 27 noves i 1 al navegador |X|
| [P-134](P-134.md) | «Pagar cada vegada» amb un mandat actiu: la pantalla pregunta si es revoca; si no, queda actiu i fora de les remeses (095) | 17/11/2026 | 12ba0e0b | 1 canviada |X|
| [P-119](P-119.md) | Identificador de devolució al moviment: una devolució repetida torna la que ja existeix (migració treasury/0016; 095) | 17/11/2026 | 4e784086 | 1 nova |X|
| [T-DX-52](T-DX-52.md) | Contrast que axe pot calcular: Ramillete i Errata en sRGB; segell del rebut i text de la transferència, comprovats a mà (carril de disseny) | 17/11/2026 14:22 | fbe6f2df (PR #185) | 1 comprovació nova |X|
| [T-DX-53](T-DX-53.md) | Wireframes sense el diàleg antic «Paga ara»: «Paga ara» i «Rebut» porten a les pantalles de pagar i del rebut (carril de disseny) | 17/11/2026 14:35 | 03102fd9 | al navegador i axe |X|
| [T-DX-51](T-DX-51.md) | Logotips ajustats (192 px, AVIF o WebP) i només el del tema que es veu: de 845 KB a uns 14 KB per pàgina (carril de disseny) | 17/11/2026 14:01 | 774c10c9 (PR #181) | 6 noves |X|
| [T-DX-54](T-DX-54.md) | Proves dels logotips també a Firefox i WebKit (Safari): un sol logotip descarregat als tres motors (carril de disseny) | 17/11/2026 14:49 | 31bad555 (PR #194) | 4 casos nous |X|
| [P-294](P-294.md) | GlitchTip autoallotjat al VPS del club: `errors.cris1954.cat` a la llista autoritzada i guia d'instal·lació (sense encendre) | 17/11/2026 | bd2cc4b2 | 30; 1 nova |X|
| [P-127](P-127.md) | L'entrada «Mandat de domiciliació» surt a qui té un mandat actiu, també amb la signatura apagada, per poder-lo revocar sempre (095) | 17/11/2026 | 604dc478 | 1 nova |X|
| [T-RP-02](T-RP-02.md) | Assignar i retirar rols des de la pantalla: resum, nota, codi TOTP, registre i correu (pilot) | 17/11/2026 | 2cf591df, fa50b7e9 | 40 noves; 1 e2e |X|
| [T-M05b-15](T-M05b-15.md) | Cobrament de la quota amb la targeta guardada (proveïdor fictici, 092): tasca diària dins una finestra de 7 dies, apagada per defecte, taula d'estats finals i avisos al tresorer; dubtes P-302, P-303 i P-309 | 17/11/2026 | 71d6968b, 1ea87418, d45fd53a, b4c88233, 4ed215fd, 6d6f37c4, 4383e204, 5d74103c, 9646154a, 6ae5128f, 8eddced9 | 6644; 76 de la targeta guardada |X|
| [T-DX-55](T-DX-55.md) | La pantalla de rols d'un compte marca «Comptes d'administrador» al menú (carril de disseny) | 17/11/2026 21:46 | bb5b7e53 (PR #203) | 1 nova i 1 comprovació e2e |X|
| [Estat fase 1](estat-fase-1.md) | Estat del 00 al 05b sense «feta en part» (§2.5): la part feta, «feta»; el que queda, files noves per fer o bloquejades | 17/11/2026 | cd0b904e | cap prova nova |X|
| [T-M04-12e](T-M04-12e.md) | Casar a mà una línia de l'extracte amb un o més càrrecs pendents: cerca per referència o número de soci, revisió de la suma i confirmació (pilot) | 18/11/2026 | 58feee37, 3ea13757, f9fadc9a, bb6465f7, c34244fc, af924619 (PR #205) | 27 noves (38 casos); 1 e2e |X|
| [P-12](P-12.md) | Registrar un pagament a mà (efectiu o presencial) amb motiu: permís M14 del Tresorer, ingrés a la caixa o al banc, rebut i soci actiu, tot o res; dubtes P-331, P-332 i P-333 | 18/11/2026 00:05 | e375bb60 i correccions de dues revisions (PR #206) | 54 noves; 1 e2e sense `xfail` |X|
| [T-M01-43](T-M01-43.md) | Avís un mes abans de la renovació als socis de ple dret i pas a simpatitzant en renovar: quota de simpatitzant, canvi de tipus el dia que venç, carnet nou; dubte P-334 | 17/11/2026 | d4c622b0, 70e51966 | 6713 sense e2e (14 noves) |X|
| [T-M05a-10b](T-M05a-10b-avis-tresorer.md) | Avís al tresorer (T1) en revocar un mandat amb un rebut en una remesa que ja pot ser al banc, sense IBAN ni nom, una sola vegada; dubtes P-367 i P-368 | 18/11/2026 | cf56dba9 | 7 noves |X|
| [T-M05a-13c](T-M05a-13c.md) | Darrer recordatori de la campanya de mandats en confirmar una remesa, un sol cop per soci i campanya (payments/0020); dubte P-369; falta lavís a lapp | 18/11/2026 | 769ba742 | 6 noves |X|
| [T-M01-32](T-M01-32.md) | Ajustos del 01: preu de cada tipus amb data d'entrada en vigor, recordatoris com a llista, venciment del suplement, darrere del carnet i insígnia de soci clàssic; dubtes P-360 i P-361 | 18/11/2026 | a7f581c4 | 10 noves (50 casos); 1 e2e |X|
| [T-M04-13b](T-M04-13b.md) | La línia del banc pel net d'una liquidació del proveïdor: proposta a la conciliació, revisió amb les comissions per cobrament, confirmació i desfer-la; dubtes P-364, P-365 i P-366 | 18/11/2026 | 1692adf4, b2e6c8ef, 5b6e18cb, cef9ed2d (PR #212) | 23 noves; 1 e2e nou |X|
| [T-M04-13c](T-M04-13c.md) | Triar la liquidació d'una línia ambigua: «Revisa i tria…», candidates, revisió i confirmació (apilada sobre la T-M04-13b) | 18/11/2026 | PR #215 | 2 noves; 1 e2e nou |X|
| [T-M01-52a](T-M01-52a.md) | Tipus de soci com a dada, part a: les regles llegeixen «de ple dret» i «edat mínima» del tipus en lloc dels codis (members/0023); dubte P-373; falta la pantalla de tipus (part b) | 18/11/2026 | d43eb1e0 | 7061 sense e2e (7 noves) |X|
| [T-RP-02d](T-RP-02d.md) | Desactivar un compte d'administrador des de la pantalla, també el propi: resum, nota, codi TOTP, sessions tancades i correu als administradors (pilot) | 18/11/2026 | 94027878, ace703ae (PR #216) | 35 noves; 1 e2e |X|
| [P-291](P-291.md) | Codis de retorn i l'acció de cada un com a ajustos que edita el Tresorer (payments/0021; 095, provisional fins que ho confirmi el banc) | 18/11/2026 | 4898c0b8 | 9 noves (15 casos); 1 e2e |X|
| [T-M00-08a](T-M00-08a.md) | Textos dels correus editables des de l'app, part a: baixa i recordatoris de quota com a ajustos de text (core/0047), amb vista prèvia, historial i text per defecte; dubtes P-380 a P-382; revisió de la PR #222 | 18/11/2026 | PR #222 | 33 noves; 1 e2e |X|
| [T-M05b-16b](T-M05b-16b.md) | Tancar un pagament «a revisar» des de la pantalla amb una nota, sense moure diners (payments/0022; P-82, opció per defecte; dubtes P-377 i P-378) | 18/11/2026 | ea7a4335, 22c6fe18 | 14 noves (25 casos); 1 e2e |X|
| [T-M01-52b](T-M01-52b.md) | Tipus de soci, part b: pantalla per crear, editar i desactivar tipus, cada tipus nou amb el seu preu als ajustos i un sol permís per al preu de tots els tipus (core/0048); dubtes P-374 a P-376 | 18/11/2026 | 94e35ff9 | 16 noves; 1 e2e |X|
| [T-DX-56](T-DX-56.md) | «Tipus de soci» al menú de l'administració (carril de disseny) | 18/11/2026 11:57 | 60049f88 (PR #223) | 1 nova i 1 e2e pel menú |X|
| [T-M04-14b](T-M04-14b.md) | Liquidacions «a revisar» a la llista de la tresoreria, amb l'enllaç a «Liquidacions» i als pagaments del 05b; sense tancar ni moure res (P-191, opció per defecte; dubte P-390) | 18/11/2026 | cd0e5e96 | 1 nova (2 rols); 1 e2e |X|
| [T-DX-57](T-DX-57.md) | Escriptori, PR 1: base de la disposició (cos per trams, amplades, peces, taules, imports tabulars) (carril de disseny) | 18/11/2026 13:40 | dd7e41ad (PR #227) | 1 e2e nova |X|
| [T-M00-08b](T-M00-08b.md) | Textos legals des de l'app (M12): revisar i publicar versions amb nota (core/0049); avís de renovació, rebut de l'alta i alta rebutjada editables; dubtes P-383 a P-385; revisió de la PR #224 | 18/11/2026 | 004fc110, dcf7e5b1 (PR #224) |X; 1 e2e | [A comprovar] |
| [P-190 i P-193](P-190-P-193.md) | T8 i T10 amb permís propi i la Secretaria amb «Cons.» a A4 (payments/0023; 095) | 18/11/2026 | PR #226 | 11 noves; 8 adaptades |X|
| [T-M00-08c](T-M00-08c.md) | Variables obligatòries dels textos dels correus: un text sense l'import o la data que el correu necessita no es desa i el missatge diu quina falta (097, CA-M00-08.2) | 18/11/2026 | 1981f4a5 | 7 noves |X|
| [T-M05a-13d](T-M05a-13d.md) | El text sencer de la invitació a la confirmació de l'enviament de la campanya de mandats (097, P-306 opció B) | 18/11/2026 | e889f0f6 (PR #236) | 1 nova; 1 e2e ampliada |X|
| [T-DX-64](T-DX-64.md) | Proves e2e amb esperes amb condició, no amb temps fixos; P-313 (carril de disseny) | 18/11/2026 16:35 | c21cde67 (PR #242) | 2 proves canviades |X|
| [T-DX-60](T-DX-60.md) | Escriptori, PR 4: inici del soci (portada 7/5 amb la quota i el carnet en petit, franja de pendents, pagaments recents, història i llicència en 8/4) (carril de disseny) | 18/11/2026 15:04 | 8346eaaf i d2b1332f (PR #239) | 10 unitàries i 2 e2e noves |X|
| [T-DX-66](T-DX-66.md) | Escriptori, PR 7b: llistats de l'administració amb capçalera comuna, filtres en una fila (`barra-filtres`), fila sencera clicable i comptadors de Deposito on la vista ja els dona | 18/11/2026 | 9584e172 | 1 e2e nova |X|
| [P-123](P-123.md) | Països de l'IBAN admesos al mandat com a ajust que edita el Tresorer, de bon principi la zona SEPA (payments/0024; 095, provisional fins que ho confirmi el banc); dubte P-386 | 18/11/2026 | PR #230 | 12 noves (17 casos); 1 e2e |X|
| [T-M00-08d](T-M00-08d.md) | Àrees de textos amb «veure» i «veure i editar»: l'àrea de socis (core/0050), que editen l'administrador i la Secretaria (097, P-380) | 18/11/2026 | ce689f10 (PR #237) | 20 noves; 1 e2e | verd a `e14b0a27` (execució 44337139745) |
| [T-DX-65](T-DX-65.md) | Escriptori, PR 7a: perfil, mandat, pagament i rebut del soci; alta presencial i edició de les dades (carril de disseny) | 18/11/2026 19:17 | 5a7988d6 (PR #232) | 2 e2e noves |X|
| [T-DX-65](T-DX-65.md) | Escriptori, PR 7a: perfil, mandat, pagament i rebut del soci; alta presencial i edició de les dades (carril de disseny) | 18/11/2026 19:17 | 5a7988d6 (PR #246) | 2 e2e noves |X|
| [T-M05b-16c](T-M05b-16c.md) | Transicions de la P-82 (097, opció C): una confirmació tardana paga l'intent tancat si el càrrec és pendent; el tresorer decideix «a revisar» com a pagat o fallit (payments/0025) | 18/11/2026 | e92f5d63 | 12 noves o canviades; 1 e2e |X|
| [T-M04-14c](T-M04-14c.md) | Tancar una liquidació «a revisar» amb una nota, sense moure diners (treasury/0018; P-390, resposta B) | 18/11/2026 | 8354d692 | 10 noves (20 casos); 1 e2e |X|
| [T-DX-67](T-DX-67.md) | Escriptori, PR 9a: fitxa del soci en dues columnes (5/12 i 7/12), un sol botó principal i «Més», historial d'estats amb la línia de Tramite (carril de disseny) | 18/11/2026 20:10 | 4cead49e | 1 e2e nova |X|
| [T-M04-14d](T-M04-14d.md) | Excloure també una línia proposada i desfer una exclusió amb motiu, amb T8 (097, P-192 opció C; RN-T15) | 18/11/2026 | 0db948a1 (PR #244) | 9 noves; 2 adaptades; 1 e2e nova |X|
| [T-M00-08e](T-M00-08e.md) | Textos d'ajuda de les pantalles editables: els plafons «Ajuda» del perfil i de l'edició del soci (core/0051; 097, dubte P-393) | 19/11/2026 01:08 | 57bf02ea (PR #250) | 11 noves (14 casos); 1 e2e |X|
| [T-DX-59](T-DX-59.md) | Escriptori, PR 3: navegació de l'àrea del soci, Ramillete a totes les mides (barra a baix i panell lateral clar) (carril de disseny) | 18/11/2026 14:21 | fefa697e (PR #232) | 4 noves i 1 e2e nova |X|
| [T-DX-61](T-DX-61.md) | Escriptori, PR 5: el carnet de soci en 3D, que s'inclina i es gira per veure el QR (carril de disseny) | 18/11/2026 15:11 | 85b147e5 (PR #240) | 1 e2e nova (3 casos) |X|
| [T-DX-62](T-DX-62.md) | Escriptori, PR 6: menú de l'administració en 6 grups, carril a la tauleta i inici en targetes (carril de disseny) | 18/11/2026 15:55 | b26808da (PR #238) | 1 e2e nova |X|
| [T-DX-58](T-DX-58.md) | Escriptori, PR 2: joc d'icones Lucide allotjat al servidor (carril de disseny) | 18/11/2026 13:46 | e604468b (PR #231) | 4 noves |X|
| [T-DX-68](T-DX-68.md) | Escalfament de les e2e: una visita a `/entrar/` abans de la primera prova amb el servidor en viu; tanca la P-313 i la P-314 (carril de disseny) | 19/11/2026 02:14 | fe7018ff | 1 e2e nova |X|
| [T-DX-63](T-DX-63.md) | Escriptori, PR 8: pàgina «Activitats» del soci i bloc «Activitats per a tu», en construcció (carril de disseny; P-312) | 18/11/2026 16:54 | f58790e1 | 2 noves i 7 e2e |X|
| [T-M01-43d](T-M01-43d.md) | Avís de renovació: llista «a revisar» dels socis sense adreça a «Quotes i impagats»; el nombre de mesos editable passa a la T-M01-43e (dubte P-399) | 19/11/2026 04:15 | 2f7929cd (PR #261) | 8 noves; 1 e2e nova |X|
| [T-DX-69](T-DX-69.md) | Escriptori, PR 7c: pagaments i tresoreria amb capçalera comuna, filtres en una fila, la fitxa i el formulari a 40rem amb Errata al costat (tancar i revocar) i la campanya en 5/7 (carril de disseny) | 19/11/2026 03:10 | 85644341 | 2 e2e noves |X|
| [T-DX-70](T-DX-70.md) | Revisió de les captures de la PR 7c: «Confirma…» de les liquidacions a la seva columna i el nom separat del número de soci (carril de disseny) | 19/11/2026 12:41 | cd1c03a0 (PR #263) | 2 noves |X|
| [T-DX-71](T-DX-71.md) | La prova del carnet sense connexió que fallava de tant en tant (P-315): els errors esperats també es treuen de la consola (carril de disseny) | 19/11/2026 12:46 | 44691474 (PR #264) | 1 nova |X|
| [T-M04-12f](T-M04-12f.md) | Casar a mà una línia amb moviments del banc o amb una liquidació, sense moure diners (CA-T07.2; P-394, P-395) | 19/11/2026 02:20 | d3145531 (PR #256) | 21 noves; 1 e2e nova |X|
| [T-M01-18c](T-M01-18c.md) | Venciment de les quotes dels importats de Cluber: 12 mesos des de «Data alta/renovació», sense marques (097, punt 1) i prova de cap a cap | 19/11/2026 03:00 | b650a4f2 (PR #257) | 1 nova |X|
| [T-M01-49](T-M01-49.md) | Pagament a terminis de la quota de ple dret, construït apagat (ajustos, servei, validesa i pantalles; core/0052, members/0024; dubte P-396) | 19/11/2026 02:02 | e6503d86 (PR #252), 03e3cccc (PR #253) | 2 fitxers nous; 1 e2e |X|
| [T-F1-01-V25](T-F1-01-V25.md) | Terminis en ordre (1, 2, 3) i un sol «Edita els terminis…» a la fitxa del soci (revisió final, V25; pilot, carril d'auditoria) | 20/11/2026 09:06 | ec7f5a37 | 1 nova |X|
| [T-M01-19b](T-M01-19b.md) | Carnet dels importats de Cluber: la importació final l'emet amb el servei de carnets si hi ha «Data alta/renovació» (RN-M01-34; 097, punt 1) | 19/11/2026 03:05 | 186b1548 (PR #258) | 2 noves |X|
| [T-M01-25b](T-M01-25b.md) | Importació de Cluber: fila sense «Data alta/renovació» pendent fins que la secretaria la posa, soci sense document exclòs i P-397 (sense el punt d'entrada, T-M05a-20) | 19/11/2026 03:19 | b729efab (PR #260) | 9 noves |X|
| [T-DX-72](T-DX-72.md) | Escriptori, PR 9b: conciliació amb el títol del que queda, els comptadors de Deposito i el panell de la línia triada (8/4, HTMX, J/K, Esc i «Tanca») (carril de disseny) | 19/11/2026 12:58 | d339f424 | 10 unitàries i 1 e2e noves |X|
| [T-M01-18d](T-M01-18d.md) | Llista de candidats a «impagat» per a la quota anual i els terminis (dubte P-400) | 19/11/2026 05:00 | b9323476 (PR #262) | 1 fitxer nou; 1 e2e |X|
| [T-DX-73](T-DX-73.md) | Conciliació a 1280 px: el concepte i els càrrecs en una línia, i el focus després de cercar al panell (carril de disseny) | 19/11/2026 14:49 | 2aaf39b4 (PR #266) | e2e ampliada |X|
| [T-RP-03](T-RP-03.md) | Editor de permisos dels rols: matriu per mòdul i rol, resum dels afectats, nota, codi TOTP, versió, registre, correu i sessions tancades si s'amplia l'accés (pilot) | 19/11/2026 15:52 | PR #268 (servei) i PR següent (pantalla) | 52 noves; 1 e2e |X|
| [T-M05a-12c](T-M05a-12c.md) | Esborrar la targeta guardada com revocar el mandat: confirmació, contrasenya si la sessió és vella i quota a «pagar cada vegada» (P-132; dubte P-402; pilot) | 19/11/2026 16:06 | (vegeu la PR) | 8 noves; 1 e2e ampliada |X|
| [T-DX-74](T-DX-74.md) | Retirar la pantalla en construcció de rols i permisos: la real és a `/gestio/permisos/` (T-RP-03) (carril de disseny) | 19/11/2026 19:16 | 73322a58 | 1 nova; 1 e2e ampliada |X|
| [P-131](P-131.md) | Configuració del proveïdor editable des de l'app: targeta, Bizum i targeta guardada, amb codi TOTP, nota i avís al tresorer (095; dubte P-403; pilot) | 19/11/2026 18:18 | (vegeu la PR) | 13 noves; 2 ajustades; 1 e2e nova |X|
| [P-131b](P-131b.md) | Assumpte propi de l'avís dels mètodes de pagament: «Canvi en els mètodes de pagament» (encàrrec del propietari; P-403 resposta B; pilot) | 19/11/2026 18:52 | (vegeu la PR) | 1 ampliada |X|
| [T-M05b-31](T-M05b-31.md) | Referència de la transacció del proveïdor als pagaments: la liquidació troba el pagament encara que no porti la nostra ordre (abans del nivell 2; pilot) | 19/11/2026 18:53 | 5fe5d252 | 4 noves; 2 ajustades |X|
| [P-12b](P-12b.md) | Comprovant opcional del pagament a mà: PDF o foto, privat, només per a qui registra pagaments a mà (Q-038; dubte P-405; pilot) | 19/11/2026 19:14 | (vegeu la PR) | 4 noves; 1 e2e ampliada |X|
| [P-315b-xifrat](P-315b-xifrat.md) | L'escaneig de dades personals de les proves trobava un nom dins d'un text xifrat (proves inestables, com la P-315; pilot) | 20/11/2026 00:09 | 25e2faa8 | 1 nova |X|
| [P-315b-dates](P-315b-dates.md) | Proves amb una data calculada en carregar el fitxer: rebuts, principi a fi i importació de Cluber (proves inestables, com la P-315 i la #280; pilot) | 20/11/2026 00:37 | 1e08897c | 1 nova; 2 ajustades |X|
| [P-315b-carnet](P-315b-carnet.md) | Proves que confonien un número amb els microsegons d'una hora: carnet, altes i data de naixement (proves inestables, com la P-315; `test_rebut` no ho és; pilot) | 20/11/2026 00:03 | 56a54306, 02a1b2cd | 4 ajustades |X|
| [T-M01-25c](T-M01-25c.md) | Codi de línia «last_renewal» a la llista tancada de core: la línia d'importació desa la data de renovació que falta (core/0054; pilot) | 19/11/2026 23:47 | d76d9c75 | 2 ajustades |X|
| [P-403](P-403.md) | Aturar la targeta guardada atura també els cobraments de les ja guardades: el soci rep l'alternativa de pagament (resposta B; dubte P-406; pilot) | 19/11/2026 23:49 | (vegeu la PR) | 5 noves |X|
| [T-M01-49c](T-M01-49c.md) | La secretaria edita l'import i el venciment dels terminis d'una quota: permís propi P23, motiu, reautenticació i la mateixa suma (core/0055; dubtes P-413 i P-414; part 1, pilot) | 20/11/2026 02:46 | a376a78a | 19 noves; 1 e2e nova |X|
| [T-M01-49c](T-M01-49c.md) (part 2) | La secretaria tria els tres terminis a la quota d'una alta presencial, des de la fitxa del soci (P23; dubte P-415; pilot) | 20/11/2026 02:59 | a26c5048 | 10 noves; 1 e2e nova |X|
| [T-F1-01](T-F1-01.md) | Revisió final de la fase 1 (**feta**, part del pilot; queden la revisió visual a 320 px i en fosc, l'accessibilitat manual i els dispositius reals, del propietari), quatre voltes: verificació completa (verd), e2e senceres, captures mirades del 01, 00, 04, 05a i 05b, valors al codi i plantilles de pàgina (dubtes P-410 a P-412 i P-420; pilot, carril d'auditoria) | 20/11/2026 03:10 | (vegeu les PR #285, #286, #289, #291, #293, #295, #298, #299, #302, #306 i la de l'informe final) | 3 noves |X|
| [T-M01-22c](T-M01-22c.md) | Exportació RGPD amb les notes de l'administració revisades per qui atén la sol·licitud, darrere d'un interruptor apagat (085, A-1; dubte P-416; pilot) | 20/11/2026 03:33 | 0fba2cc4 | 15 noves; 1 e2e nova |X|
| [T-M01-22c](T-M01-22c.md) (A-2) | La secretaria registra l'esborrat que el representant d'un menor de 14 anys demana en persona (M11b, core/0056; dubtes P-417 i P-418; pilot) | 20/11/2026 03:42 | 82e8149d | 13 noves; 1 e2e nova |X|
| [T-M01-39b](T-M01-39b.md) | «He oblidat la contrasenya» amb una cua: la petició fa la mateixa feina per a qualsevol adreça; mesura d'abans (sense càrrega) i de després (dins del soroll) (accounts/0011; dubtes P-419 i P-423; pilot) | 20/11/2026 04:33 | 4e87d8ba | 21 noves; 2 fitxers ajustats; 1 e2e nova |X|
| [P-406](P-406.md) | La quota que la targeta guardada aturada no cobra va també «a revisar»: el tresorer la veu a la llista de Pagaments i la tanca amb «Revisada» i una nota (P-406 i P-408, respostes del propietari; pilot) | 20/11/2026 03:15 | (vegeu la PR) | 7 noves (17 casos); 2 ampliades; 1 e2e nova |X|
| [T-M01-43e](T-M01-43e.md) | Avís de renovació: els mesos passen de l'entorn a l'ajust de socis que edita el Tresorer, d'1 a 6, amb la comprovació de P-360 en desar (core/0057, members/0025; pilot) | 20/11/2026 05:15 | 02382e2e | 3 noves; 3 ajustades; 1 e2e nova |X|
| [T-M05b-30](T-M05b-30.md) | Origen propi del pagament: la decisió del tresorer des d'«a revisar» queda al pagament amb qui i el motiu (core/0058 i payments/0028; pilot) | 20/11/2026 06:17 | b4c15314 | 4 noves; 1 ajustada |X|
| [C6](C6.md) | Auditoria de dependències al CI (`pip-audit`); pytest a la 9.0.3 o més per la PYSEC-2026-1845; fila de la T-M05a-19 (pilot, carril d'auditoria) | 20/11/2026 07:30 | (vegeu la PR) | 0 noves |X|
| [T-M05b-22c](T-M05b-22c.md) | Recordatori de transferència: passats els dies de VC-16, l'intent es tanca i el pagador rep un sol recordatori (core/0059, payments/0029; dubte P-407; pilot) | 20/11/2026 07:26 | 68dba709 | 16 noves; 1 e2e nova |X|
| [T-F1-01b](T-F1-01b.md) | Revisió final, nucli: el codi TOTP no es torna a mostrar després d'un error (V23) i casella curta a l'exportació RGPD amb notes (V24) (pilot) | 20/11/2026 09:05 | 22eea8a6 | 9 noves; 1 e2e ajustada |X|
| [T-DX-75](T-DX-75.md) | V17: cap marca interna («A validar…», «A verificar…») a les pantalles del soci; P-424 (sessió de DISSENY) | 20/11/2026 18:51 | 8d8a04e6 | 1 nova; 1 unitària i 1 e2e ajustades |X|
| [T-DX-78](T-DX-78.md) | V13 i V14: a la taula apilada, la fila buida a l'esquerra i el formulari dins d'una cel·la a tota l'amplada (sessió de DISSENY) | 20/11/2026 19:13 | 323e9996 | 2 e2e ajustades |X|
| [T-DX-83](T-DX-83.md) | V11: l'índex de recorreguts diu que el venciment del suplement és l'ajust VC-53 (sessió de DISSENY) | 20/11/2026 19:09 | f547dc0f | 1 nova |X|
| [T-DX-79](T-DX-79.md) | V15: conciliació a 1280 px amb el panell obert, l'etiqueta d'estat i les accions en una línia i el motiu «A revisar» retallat (sessió de DISSENY) | 20/11/2026 19:18 | 3624c263 | 1 e2e ajustada |X|
| [T-DX-80](T-DX-80.md) | V18: ajustos a 1280 px, la clau d'un valor es parteix només després de «_» o «.» (sessió de DISSENY) | 20/11/2026 19:23 | 24001e03 | 1 e2e ajustada |X|
| [T-DX-77](T-DX-77.md) | V8 i V20: inici del soci amb la història i la llicència alineades amb el carnet, i la quota pendent amb «Paga ara» com a botó principal (sessió de DISSENY) | 20/11/2026 19:24 | 9089f6f0 | 1 nova; 2 e2e ampliades |X|
| [T-DX-81](T-DX-81.md) | V3: a «Altes pendents», «Rebutja…» al costat d'«Aprova l'alta» encara que hi hagi diverses caselles (sessió de DISSENY) | 20/11/2026 19:29 | a0271f3a | 1 e2e ampliada |X|
| [T-DX-82](T-DX-82.md) | V10: resum d'errors (Errata) a «Corregeix la data d'alta» i a «Accepta les polítiques» (sessió de DISSENY) | 20/11/2026 19:35 | 35ca96b8 | 2 e2e ampliades |X|
| [T-DX-84](T-DX-84.md) | «Revisa una quota no cobrada»: l'estat «Pendent» amb l'etiqueta d'estat, com a la resta de pantalles (sessió de DISSENY) | 20/11/2026 19:41 | 579acecb | 1 e2e ampliada |X|
| [T-DX-76](T-DX-76.md) | V5, V19 i V4: el menú marca l'entrada de cada subpàgina (administració i àrea del soci); cap menú a les polítiques; «Més» al centre sense soci (sessió de DISSENY) | 20/11/2026 19:44 | 2756b8c8 | 2 fitxers nous; 5 e2e ampliades |X|
| [Fase 2](fase2-pla-llesques.md) | Pla de llesques F2-1 a F2-5, condició de la D6 complerta i decisions 086 a 088 de la branca del 02 renumerades (101 a 103) (pilot) | 20/11/2026 18:45 | (vegeu la PR) | 0 noves |X|
| [T-M06-03](T-M06-03.md) | Llicències: tipus, preus, llicència amb estats derivats i càlcul de dates (amb els models de la T-M06-02; carril A) | 20/11/2026 21:28 | ab994c99 | 8208 |X|
| [T-M06-02b](T-M06-02b.md) | Llicències: servei de preus amb trams, versions, nota i avís (carril A) | 20/11/2026 21:58 | 1d2c4c89 | 8229 |X|
| [T-M06-16](T-M06-16.md) | Llicències: permisos del 06 al catàleg i a la matriu inicial (carril A, torn del nucli) | 20/11/2026 21:59 | 2c28c0bd | 8422 |X|
| [T-DX-85](T-DX-85.md) | Conciliació a l'escriptori: cada acció en una línia a partir de 1024 px i el formulari obert amb prou amplada (seguiment de la V15; sessió de DISSENY) | 20/11/2026 21:26 | f931f12a | 2 comprovacions noves |X|
| [T-DX-86](T-DX-86.md) | Inici del soci sense carnet i amb la quota pendent: «El teu carnet» diu quan arribarà (seguiment de la V20; sessió de DISSENY) | 20/11/2026 21:44 | 10d99897 | 1 nova |X|
| [T-DX-87](T-DX-87.md) | P-283 tancada a `pendents.md` i fila B8 del tancament de la fase 1 al dia (sessió de DISSENY) | 20/11/2026 21:55 | bcd846b2 | — |X|
| [T-M09-10](T-M09-10.md) | Càlcul del marge d'una activitat com a funció pura: previst i real, percentatge, per participant, lloguer sense duplicar i cost de material previst (apps/margins nova; dubte P-470; carril C) | 20/11/2026 18:52 | bcb64667 | 31 noves |X|
| [T-M09-02](T-M09-02.md) | Període tancat del 09 registrat a la tresoreria (margins/0001) i categories de despesa i proveïdors de la T-M09-03 (expenses/0001; dubte P-471; carril C) | 20/11/2026 21:38 | a7206b06, aba7ad0c | 13 noves |X|
| [T-M09-04](T-M09-04.md) | Despesa per pagar: model, estats, número únic per proveïdor, departament validat amb la 04 i registre de canvis (expenses/0002; dubte P-472; avís i fitxer de la factura bloquejats pel nucli; carril C) | 20/11/2026 22:10 | 8e066482 | 20 noves; 1 xfail |X|
| [T-M02-02](T-M02-02.md) | Catàleg del 02: cursos i especialitats amb preus per data, tipus de sortida, subtipus i projectes, portats de la branca aparcada (activities/0001; carril B) | 20/11/2026 21:25 | (vegeu la PR) | 26 noves |X|
| [T-M02-37](T-M02-37.md) | Llocs i preu estàndard de la sortida amb versions, primera part: models i serveis, sense el lloc a les activitats (activities/0002; carril B) | 20/11/2026 21:33 | (vegeu la PR) | 10 noves (17 casos) |X|
| [T-M02-03a](T-M02-03a.md) | Activitat, sessió i bloc del programa amb el lloc, les còpies estàndard i el cost de material previst; sense estats ni serveis (activities/0003; dubte P-455; carril B) | 20/11/2026 22:02 | (vegeu la PR) | 9 noves (17 casos) |X|
| [T-M02-09](T-M02-09.md) | Punts d'extensió i senyals del 02, provats amb un mòdul fals (carril B) | 20/11/2026 22:12 | (vegeu la PR) | 12 noves (15 casos) |X|
| [T-M02-33](T-M02-33.md) | Permisos del 02 Activitats al catàleg i a la matriu inicial, amb AC21 a AC23 i C7 de la T-M02-38 (core/0061; carril B) | 20/11/2026 22:31 | (vegeu la PR) | 5 noves (203 casos); 1 ajustada |X|
| [T-M06-13](T-M06-13.md) | Llicències: servei `licences.current` i el que en veuen l'instructor i el responsable (carril A) | 20/11/2026 22:25 | afdfb0a0 | 8440 |X|
| [T-M06-04](T-M06-04.md) | Llicències: demanar-ne una amb el seu càrrec, i la de l'any vinent (carril A) | 20/11/2026 22:33 | f72aa299 | 8456 |X|
| [T-M06-05](T-M06-05.md) | Llicències: pagada quan arriba `charge.paid`, una sola vegada (carril A; l'avís a la secretaria, pendent del nucli) | 20/11/2026 23:04 | e3aa00d8 | 8494 |X|
| [T-M06-08](T-M06-08.md) | Llicències: «Ja en tinc una», llicència externa sense càrrec (carril A) | 20/11/2026 23:14 | 8ec7bde1 | 8510 |X|
| [T-M09-30](T-M09-30.md) | Permisos del 09 i de l'apartat d'ajuts al catàleg i a la matriu inicial (core/0062); plantilla de l'avís d'una despesa sense factura (carril C) | 20/11/2026 22:58 | 4efe8138, 4ea94fef | 1 fitxer nou |X|
| [T-M09-05](T-M09-05.md) | Pagar i anul·lar una despesa amb moviments de la 04 (expenses/0003), MG1 i MG2 de veritat als serveis i avís d'una despesa sense factura de la T-M09-04b (dubte P-473; carril C) | 20/11/2026 23:00 | 46f6a7c0, 0818ea12, de863a40 | 20 noves |X|
| [T-M09-08](T-M09-08.md) | Altres ingressos (ajut, patrocini, donatiu) amb el moviment de la 04 (expenses/0004; CA-M09-09 espera el 02; carril C) | 20/11/2026 23:13 | bf004f0b | 14 noves |X|
| [T-M09-17](T-M09-17.md) | Hores de voluntariat per funció, mai per persona (expenses/0005; carril C) | 20/11/2026 23:19 | de294f18 | 18 noves |X|
| [T-M09A-02](T-M09A-02.md) | Ajuts: convocatòria, documents i sol·licitud (grants/0001 i 0002), elegibilitat revisada per una persona (T-M09A-03) i transicions amb el desfer de l'administrador (T-M09A-04) (carril C) | 20/11/2026 23:35 | 6095ccce, 04acb259, 847cb514, f66940b3 | 59 noves |X|
| [T-M09A-07](T-M09A-07.md) | Ajuts: resolució concedida i denegada (grants/0003), còpia de sol·licitud i convocatòria (T-M09A-11), ingrés de l'ajut (T-M09A-08, expenses/0006) i despeses lligades amb els límits (T-M09A-09, grants/0004) (carril C) | 20/11/2026 23:56 | e803051c, fce0159f, 454fbdd4, 72ace980 | 38 noves |X|
| [T-M02-03b](T-M02-03b.md) | Estats i transicions d'una activitat amb el permís AC7, el rellotge a la cua i el senyal activity_done (carril B) | 20/11/2026 23:00 | (vegeu la PR) | 27 noves (91 casos) |X|
| [T-M02-03c](T-M02-03c.md) | Crear i editar activitats amb el lloc, la còpia del preu estàndard i el centre de cost; VC-21 i VC-24 com a ajustos (activities/0004; carril B) | 20/11/2026 23:20 | (vegeu la PR) | 31 noves (112 casos) |X|
| [T-M02-03d](T-M02-03d.md) | Sessions d'un curs i programa del dia amb el lloc; T-M02-03 feta (carril B) | 20/11/2026 23:35 | (vegeu la PR) | 18 noves (43 casos) |X|
| [T-M02-05a](T-M02-05a.md) | Serveis d'edició del catàleg, avís del canvi de preu i permisos AC6 i AC22 als serveis (carril B) | 20/11/2026 23:44 | (vegeu la PR) | 5 noves (8 casos) |X|
| [T-M02-07](T-M02-07.md) | Duplicar una activitat amb els llocs; publicar demana llocs actius; error de la descripció llarga (carril B) | 20/11/2026 23:56 | (vegeu la PR) | 14 noves (24 casos); 1 d'error |X|
| [T-M02-08](T-M02-08.md) | Dades públiques de les activitats i calendari descarregable, només amb el nom del lloc (serveis; carril B) | 21/11/2026 00:00 | (vegeu la PR) | 10 noves (16 casos) |X|
| [T-M02-23](T-M02-23.md) | Nivells i titulacions de la persona i el RGPD del 02 (activities/0005; carril B) | 21/11/2026 00:12 | (vegeu la PR) | 8 noves (10 casos) |X|
| [T-M09-09](T-M09-09.md) | Costos previstos per activitat (margins/0002) i marge previst d'una activitat, part prevista de la T-M09-11 (carril C) | 21/11/2026 00:39 | 3ff2dffc, e50e13e8 | 16 noves |X|
| [T-M09-18](T-M09-18.md) | Facturació amb un servei fictici: adaptador (T-M09-18), factura d'un cobrament i manual amb control de salts (T-M09-19, invoicing/0001, apagada per defecte) i rectificatives (T-M09-20) (carril C) | 21/11/2026 00:57 | 0efe28e5, 4ed18a77, a32ddd86 | 28 noves |X|
| [T-M06-20a](T-M06-20a.md) | Llicències: nucli del 06 (lot «licences», esdeveniments, plantilles i permisos dels ajustos; carril A) | 21/11/2026 00:48 | bb1a7345 | 9825 |X|
| [T-M06-12](T-M06-12.md) | Llicències: cancel·lar-ne una i proposta de devolució que fa el tresorer amb el 05b (carril A) | 20/11/2026 23:45 | 24f8177c | 8527 |X|
| [T-M06-09](T-M06-09.md) | Llicències: servei del llistat de la secretaria amb filtres i venciments (carril A) | 21/11/2026 00:06 | 030e2908 | 8543 |X|
| [T-M06-10](T-M06-10.md) | Llicències: tramitar a la federació (marcar tramitada o vigent) i fitxer provisional (carril A) | 21/11/2026 00:23 | aed8a609 | 8563 |X|
| [T-M03-18](T-M03-18.md) | Permisos del 03 Material al catàleg i a la matriu inicial (core/0064) (carril C, torn del nucli) | 21/11/2026 02:01 | d99a2d61 | 1 fitxer nou |X|
| [T-M02-29](T-M02-29.md) | Nivell mínim, especialitats i llicència vigent: càlcul dels requisits i mode per defecte (activities/0006; carril B) | 21/11/2026 00:36 | (vegeu la PR) | 16 noves (22 casos); 1 ajustada |X|
| [T-M02-32](T-M02-32.md) | Edat mínima per fitxa i activitat, sense revelar la data (activities/0007; carril B) | 21/11/2026 00:40 | (vegeu la PR) | 4 noves (10 casos) |X|
| [T-M02-10](T-M02-10.md) | Model d'inscripció i confirmació quan es paga el càrrec, idempotent (activities/0008; carril B) | 21/11/2026 00:44 | (vegeu la PR) | 5 noves (6 casos) |X|
| [T-M02-16a](T-M02-16a.md) | Passar llista i incidències, part de servei (activities/0011; carril C2) | 21/11/2026 03:43 | (vegeu la PR) | 10 noves |X|
| [T-M02-22a](T-M02-22a.md) | Comprovacions de tancament, `mark_closed` per al 09, `attendance_for` i participants (carril C2) | 21/11/2026 03:51 | (vegeu la PR) | 6 noves |X|
| [T-M09-07](T-M09-07.md) | Repartiment d'una despesa entre activitats amb arrodoniment (expenses/0007) i marge previst amb inscripcions i repartiments (part de la T-M09-11; carril C2) | 21/11/2026 03:54 | (vegeu la PR) | 9 noves (28 casos) |X|
| [T-M09-12](T-M09-12.md) | Tancament econòmic i marge congelat (margins/0003) amb el marge real de la 04 (part de la T-M09-11; carril C2) | 21/11/2026 03:57 | (vegeu la PR) | 5 noves; 1 ajustada |X|
| [T-M09-14b](T-M09-14b.md) | Marges congelats a l'informe per departament, per activitat, subtipus o projecte (carril C2) | 21/11/2026 04:46 | (vegeu la PR) | 2 noves |X|
| [F2-3](F2-3-flux-marge.md) | Cost de material previst copiat del 03 (T-M02-40b) i prova de flux sencer de la llesca F2-3, del preu del lloc al marge congelat (carril C2) | 21/11/2026 05:04 | (vegeu la PR) | 4 noves |X|
| [T-M09-16](T-M09-16.md) | Períodes: llista de control, tancament amb excepcions documentades, reobertura i marge recalculat (margins/0004; carril C2) | 21/11/2026 05:50 | (vegeu la PR) | 7 noves |X|
| [T-M02-04a](T-M02-04a.md) | Permisos per objecte del 02: «les seves sessions» i «les seves activitats» al motor comú (carril B) | 21/11/2026 01:10 | (vegeu la PR) | 6 noves; 1 que s'activa amb els permisos del 09 |X|
| [T-M02-40a](T-M02-40a.md) | Punts d'extensió del formulari del lloc i del calculador del cost de material estàndard (part de la T-M02-40; carril C) | 21/11/2026 02:13 | 805f696c | 9 noves |X|
| [T-M09-14](T-M09-14.md) | Informe per departament i CSV (T-M09-14), requeriments d'esmena i pròrroga (T-M09A-15, grants/0005) i termini d'esmena (T-M09A-16, grants/0006) (carril C) | 21/11/2026 01:26 | c99a5342, f35ae441, bca20bc0 | 21 noves |X|
| [T-M06-19](T-M06-19.md) | Llicències: la llicència d'un dia darrere de l'opció apagada, «no tramitada a temps» i proposta de devolució (carril A) | 21/11/2026 00:51 | bcfd22d1 | 9179 |X|
| [T-M06-11](T-M06-11.md) | Llicències: a qui toca avisar del venciment i el resum de la secretaria, sense enviar res encara (carril A) | 21/11/2026 01:14 | 0b92a03e | 9189 |X|
| [T-M06-15](T-M06-15.md) | Llicències: esdeveniments amb versió i avisos de pagada i de devolució (carril A) | 21/11/2026 02:10 | 68aefbaf | 10376 |X|
| [T-M03-02](T-M03-02.md) | Tipus de material i dades inicials (apps/equipment, equipment/0001) i la mida segons el tipus (carril C) | 21/11/2026 01:36 | 65556cde | 15 noves |X|
| [T-M03-05](T-M03-05.md) | Centres de busseig i tarifes amb versions, en qualsevol moment (T-M03-05 i T-M03-25, equipment/0002) (carril C) | 21/11/2026 01:45 | 99262a65 | 15 noves |X|
| [T-M03-26](T-M03-26.md) | Centre habitual del lloc (T-M03-26, equipment/0003) i cost de material estàndard (T-M03-27, equipment/0004) (carril C) | 21/11/2026 01:58 | af9d51cb, f67298c8 | 13 noves |X|
| [T-M03-06](T-M03-06.md) | Material típic amb còpia en crear i en duplicar (T-M03-06, equipment/0005), inventari de peces (T-M03-03, equipment/0006) i revisions (T-M03-14, equipment/0007) (carril C) | 21/11/2026 02:45 | eee1ed78, 2719964f, 8c3f2f4c | 40 noves |X|
| [T-M06-v1](T-M06-v1.md) | Llicències: pantalla de la secretaria (llistat, tramitar, vigent i fitxer per a la federació; carril A) | 21/11/2026 03:14 | 39633f0c | 10441 |X|
| [T-M03-22a](T-M03-22a.md) | Nucli del 03: apartat «Material» dels ajustos (core/0065) i plantilla de l'avís de revisions (carril C) | 21/11/2026 03:23 | c70df8f7 | 2 noves |X|
| [T-M02-11a](T-M02-11a.md) | Inscriure's: preu, requisits i càrrec pendent amb el departament de l'activitat; pagament pel 05b fins a la inscripció confirmada (carril B2) | 21/11/2026 01:35 | (vegeu la PR) | 23 noves (34 casos) |X|
| [T-M02-12](T-M02-12.md) | Places amb la fila bloquejada i llista d'espera; plena, l'activitat continua oberta (carril B2) | 21/11/2026 02:08 | (vegeu la PR) | 7 noves (2 de concurrència) |X|
| [T-M02-13](T-M02-13.md) | Terminis de pagament, ofertes de plaça i caducitat a la cua (activities/0009; carril B2) | 21/11/2026 02:13 | (vegeu la PR) | 11 noves |X|
| [T-M02-14](T-M02-14.md) | Inscripció de convidat amb l'enllaç de la 00 i presencial amb AC5 (carril B2) | 21/11/2026 02:49 | (vegeu la PR) | 12 noves (17 casos) |X|
| [T-M02-34](T-M02-34.md) | Casella «Soc major d'edat» per a convidats i presencials, com a consentiment de la 00 (carril B2) | 21/11/2026 03:23 | (vegeu la PR) | 5 noves |X|
| [T-M02-15](T-M02-15.md) | Cancel·lacions i propostes de devolució amb el 05b (activities/0010; carril B2) | 21/11/2026 04:00 | (vegeu la PR) | 9 noves |X|
| [T-DX-88](T-DX-88.md) | Llicències (fase 2): cel·la d'accions sense etiqueta buida, accions a la dreta i un sol botó principal | 21/11/2026 04:34 | 353ed89f | 1 nova |X|
| [T-M09-26a](T-M09-26a.md) | Nucli del 09: apartat «Facturació» dels ajustos (core/0066) i plantilla de l'avís de salt de sèrie (carril C) | 21/11/2026 03:32 | 20652144 | 2 noves |X|
| [T-M06-v2](T-M06-v2.md) | Llicències: tipus i preus des de l'app (LC8; carril A) | 21/11/2026 04:01 | dae89350 | 10804 |X|
| [T-M06-v3](T-M06-v3.md) | Llicències: «La meva llicència» a l'àrea de socis (demanar, pagar i «Ja en tinc una»; carril A) | 21/11/2026 04:45 | 1402f154 | 10906 |X|
| [T-M01-31a](T-M01-31a.md) | Socis: còpia de lectura de la llicència del 06 (camps i subscriptor; carril A) | 21/11/2026 06:02 | d379ec94 | 10936 |X|
| [T-M06-14](T-M06-14.md) | Llicències: pas únic dels registres del 01 al 06 amb prova, confirmació i desfer (carril A) | 21/11/2026 06:02 | 993ec0f0 | 10946 |X|
| [T-M06-17](T-M06-17.md) | Llicències: prova de flux sencer de la F2-1 (de demanar-la a renovar-la; carril A) | 21/11/2026 06:03 | 9087f621 | 10947 |X|
| [T-M01-31b](T-M01-31b.md) | Socis: comprovació diària de la còpia de la llicència contra el 06 (carril A) | 21/11/2026 06:30 | dea46c13 | 10955 |X|
| [T-M06-23](T-M06-23.md) | Llicències: les «pendents de confirmar» del pas únic, a `licences.current` i al llistat (carril A) | 21/11/2026 07:15 | 66be7961 | 10960 |X|
| [T-M06-07](T-M06-07.md) | Llicències: pàgina pública per a no socis amb comparació de preus, desactivada per defecte (carril A) | 21/11/2026 08:01 | c6953154 | 10967 |X|
| [T-M06-18](T-M06-18.md) | Llicències: guia de la secretaria, tramitació i venciments (esborrany; carril A) | 21/11/2026 08:02 | 3e0ece87 | — |X|
| [T-M06-24](T-M06-24.md) | Llicències: confirmació en bloc de les pendents i declaració del titular, serveis (carril A) | 21/11/2026 09:05 | 9f2ddce7 | 11188 |X|
| [T-M06-07b](T-M06-07b.md) | Llicències: demanar-la com a convidat des de la pàgina pública, apagat per defecte (carril A) | 21/11/2026 09:53 | 4497f9aa | 11197 |X|
| [T-M02-nucli](T-M02-nucli.md) | Nucli del 02: «Soc major d'edat» editable amb proposta (P-458), esdeveniments de cancel·lació, RN-RP-12 i permisos d'ajustos (core/0067; carril B2) | 21/11/2026 05:23 | (vegeu la PR) | 11 noves |X|
| [T-M02-35](T-M02-35.md) | Cancel·lacions com a esdeveniments enrolment.cancelled i activity.cancelled (carril B2) | 21/11/2026 06:02 | (vegeu la PR) | 3 noves |X|
| [T-DX-89](T-DX-89.md) | Llicències v2 i v3 (fase 2): «El meu perfil» marcat a «La meva llicència», preus com a dades i un sol botó principal a «Tipus i preus» | 21/11/2026 08:02 | daa1461b | 4 noves |X|
| [T-M02-48](T-M02-48.md) | AC24, AC25 i AC26 i els permisos dels ajustos VC-55 a VC-59 (core/0068; carril B2) | 21/11/2026 07:16 | (vegeu la PR) | 13 noves |X|
| [T-M03-07](T-M03-07.md) | Necessitats de material a la inscripció (equipment/0008) (carril C2) | 21/11/2026 06:21 | (vegeu la PR) | 4 noves |X|
| [T-M03-08](T-M03-08.md) | Assignació de material amb la restricció d'exclusió (equipment/0009, btree_gist) (carril C2) | 21/11/2026 06:27 | (vegeu la PR) | 7 noves |X|
| [T-M03-09](T-M03-09.md) | Lliurar, retornar, pas a revisió, quantitats reals i used_by (T-M03-09 i T-M03-12) (carril C2) | 21/11/2026 06:30 | (vegeu la PR) | 5 noves |X|
| [T-M03-13](T-M03-13.md) | Cost de material per participant i per activitat per al 09 (carril C2) | 21/11/2026 06:31 | (vegeu la PR) | 2 noves |X|
| [T-M09-11b](T-M09-11b.md) | Marge real amb el material del 03 i la factura de lloguer sense duplicar (expenses/0008) (carril C2) | 21/11/2026 06:36 | (vegeu la PR) | 2 noves |X|
| [T-M03-10](T-M03-10.md) | Llista de lloguer per centre sense desar el contingut (equipment/0010) (carril C2) | 21/11/2026 06:42 | (vegeu la PR) | 3 noves |X|
| [T-M03-15](T-M03-15.md) | Material pendent al tancament i peces alliberades en cancel·lar (T-M03-15 i T-M03-16) (carril C2) | 21/11/2026 06:47 | (vegeu la PR) | 4 noves |X|
| [F2-4](F2-4-flux-material.md) | Prova de flux sencer de la llesca F2-4, de les necessitats al marge congelat (carril C2) | 21/11/2026 06:50 | (vegeu la PR) | 1 nova |X|
| [T-M03-04](T-M03-04.md) | Stock de material en una data (carril C2) | 21/11/2026 07:26 | (vegeu la PR) | 3 noves |X|
| [T-M03-19](T-M03-19.md) | Informes del 03, part de servei (carril C2) | 21/11/2026 07:27 | (vegeu la PR) | 3 noves |X|
| [T-M03-20b](T-M03-20b.md) | Dades inventades del 03 per a seed_demo_data (carril C2) | 21/11/2026 07:33 | (vegeu la PR) | 1 nova |X|
| [T-M03-21](T-M03-21.md) | Guia del responsable de material (esborrany) (carril C2) | 21/11/2026 07:33 | (vegeu la PR) | cap (document) |X|
| [T-M09-23](T-M09-23.md) | Prova de principi a fi del 09 (carril C2) | 21/11/2026 08:10 | (vegeu la PR) | 1 nova |X|
| [T-M09A-13](T-M09A-13.md) | Prova de principi a fi dels ajuts (carril C2) | 21/11/2026 08:12 | (vegeu la PR) | 1 nova |X|
| [T-M09-24](T-M09-24.md) | Guies del tresorer (09) i d'ajuts, esborrany (T-M09-24 i T-M09A-14) (carril C2) | 21/11/2026 08:13 | (vegeu la PR) | cap (document) |X|
| [T-M03-22a](T-M03-22a.md) | Ajust dels dies de peça no retornada i lectura des del 03 (carril C2) | 21/11/2026 08:19 | (vegeu la PR) | 2 noves |X|
| [T-M02-36](T-M02-36.md) | Cancel·lar amb un pagament en curs: anul·lació pendent i proposta si s'acaba pagant (activities/0012; carril B2) | 21/11/2026 04:34 | (vegeu la PR) | 3 noves |X|
| [T-M02-12b](T-M02-12b.md) | La llista d'espera a mà (AC16): ordre amb motiu i oferir una plaça (carril B2) | 21/11/2026 04:38 | (vegeu la PR) | 6 noves (11 casos) |X|
| [T-M02-41](T-M02-41.md) | Agències com a dada, source federation, official_level i ajustos VC-55 a VC-59 (activities/0013; carril B2) | 21/11/2026 06:40 | (vegeu la PR) | 7 noves (11 casos) |X|
| [T-M02-17](T-M02-17.md) | Avaluació per pràctica i «El meu progrés» (activities/0014; carril B2) | 21/11/2026 07:59 | (vegeu la PR) | 8 noves |X|
| [T-M02-19](T-M02-19.md) | Resultat, certificat C-AAAA-NNNN i titulació del club (activities/0015; carril B2) | 21/11/2026 09:09 | (vegeu la PR) | 6 noves |X|
| [T-M02-04b](T-M02-04b.md) | Qui perd el rol d'instructor surt de les sessions futures (decisió 101; carril B2) | 21/11/2026 06:15 | (vegeu la PR) | 6 noves |X|
| [proves-migracions-reversibles](proves-migracions-reversibles.md) | Les dades de les migracions sobreviuen a la neteja de les proves de concurrència (carril B2) | 21/11/2026 09:00 | (vegeu la PR) | 1 nova |X|
| [T-M09-06](T-M09-06.md) | Pantalles de despesa nova i despeses sense factura (sense obrir) (carril C2) | 21/11/2026 08:59 | (vegeu la PR) | 5 noves; 1 e2e |X|
| [T-M09-marge-pantalla](T-M09-marge-pantalla.md) | Pantalla del marge d'una activitat (sense obrir) (carril C2) | 21/11/2026 09:03 | (vegeu la PR) | 3 noves; 1 e2e |X|
| [T-M09-21](T-M09-21.md) | «Les meves factures» a l'àrea personal (sense obrir) (carril C2) | 21/11/2026 09:05 | (vegeu la PR) | 2 noves; 1 e2e |X|
| [T-M02-44](T-M02-44.md) | Homologacions a la federació i llistat CSV (T-M02-44 i 46; activities/0016; carril B2) | 21/11/2026 07:23 | (vegeu la PR) | 13 noves (16 casos) |X|
| [T-M02-24](T-M02-24.md) | Informes operatius del 02, servei (sense migració; carril B3) | 21/11/2026 09:18 | (vegeu la PR) | 6 noves |X|
| [T-M02-25](T-M02-25.md) | Dades inventades del 02 i l'ordre seed_activities_demo_data (sense migració; carril B3) | 21/11/2026 09:39 | (vegeu la PR) | 6 noves |X|
| [T-M02-26](T-M02-26.md) | Proves de flux sencer de la llesca F2-2 amb el proveïdor fictici: sortida, curs i llista d'espera (carril B3) | 21/11/2026 10:04 | (vegeu la PR) | 1 nova |X|
| [T-M02-30](T-M02-30.md) | Requisits per fer classe en assignar instructors (activities/0017; carril B3) | 21/11/2026 10:22 | (vegeu la PR) | 4 noves |X|
| [T-M02-20](T-M02-20.md) | Resultats ambientals i fitxa de projecte, servei (activities/0018; carril B3) | 21/11/2026 10:36 | (vegeu la PR) | 11 noves (29 casos) |X|
| [T-M02-18](T-M02-18.md) | Classes de reforç, servei (activities/0019; carril B3) | 21/11/2026 10:44 | (vegeu la PR) | 9 noves |X|
| [T-M02-31a](T-M02-31a.md) | Titulacions: CA-M02-33 en mode bloqueig i P-459, el permís per carregar-les i verificar-les (carril B3) | 21/11/2026 10:49 | (vegeu la PR) | 1 ampliada |X|
| [T-M02-27](T-M02-27.md) | Guia del responsable i de l'instructor i ajuda per inscriure's, esborrany (carril B3) | 21/11/2026 10:49 | (vegeu la PR) | Cap (document) |X|
| [T-M02-30-nucli](T-M02-30-nucli.md) | Nucli del 02: permís de VC-46 i instructor de prova amb requisits al seed (core/0069; carril B3) | 21/11/2026 11:01 | (vegeu la PR) | 8 noves (7 casos + 1) |X|
| [T-M03-17a](T-M03-17a.md) | Material (nucli): tipus de lot «equipment» i dades inventades del 03 a seed_demo_data (core/0070) | 21/11/2026 10:36 | e6ffc474 | 31 |X|
| [T-M03-22-nucli](T-M03-22-nucli.md) | Material i marge (nucli): permisos dels ajustos del 03 (VC-28, VC-29) i plantilles d'avís del 09 (core/0071) | 23/11/2026 11:38 | a38cce77 | 3 noves |X|
| [T-DX-90](T-DX-90.md) | Despeses, marge i factures (09): «Tria…» als desplegables, imports a la dreta, vora d'error als desplegables i «Les meves factures» al menú del soci | 23/11/2026 11:05 | 82f0e774 | 6 noves |X|
| [T-M02-06a](T-M02-06a.md) | Pantalles d'administració del 02: llistat i fitxa d'una activitat (carril C3) | 21/11/2026 10:45 | (vegeu la PR) | 9 noves i 1 e2e |X|
| [T-M03-15b](T-M03-15b.md) | Bloc de material a «Les meves activitats» i a la fitxa de l'activitat (carril C7) | 23/11/2026 11:20 | (vegeu la PR) | 6 noves |X|
| [proves-migracions-pagaments](proves-migracions-pagaments.md) | Desfer migracions dels pagaments sense perdre la matriu ni els ajustos a la neteja de les proves (carril B3) | 21/11/2026 09:57 | (vegeu la PR) | 1 nova |X|
| [Guarda 01 / 06](T-M01-guarda-06.md) | Socis: la fitxa no corregeix les llicències que ja són al 06 (carril A) | 21/11/2026 10:23 | f8411d52 | 11199 |X|
| [T-M06-05](T-M06-05.md) | Llicències: subscriptor de `charge.paid`, tancament (feta; carril A5) | 23/11/2026 11:20 | 36097f74 | — |X|
| [T-M06-15](T-M06-15.md) | Llicències: esdeveniments, tancament i prova de CA-M06-19 (feta; carril A5) | 23/11/2026 11:20 | 36097f74 | 1 nova |X|
| [T-M06-20](T-M06-20.md) | Llicències: pantalla d'ajustos, proves per valor i filtre de venciment (feta; carril A5) | 23/11/2026 12:07 | 0f18080f | 11560 |X|
| [T-M06-25](T-M06-25.md) | Llicències: revisió final dels permisos i LC8 al servei de preus (feta; carril A5) | 23/11/2026 12:46 | 20db8f88 | 3298 (06 i 01) |X|
| [T-M02-06b](T-M02-06b.md) | Crear i editar un curs o una sortida amb el lloc i el preu estàndard (apilada sobre la T-M02-06a; carril B4) | 23/11/2026 11:32 | (vegeu la PR) | 11 noves i 1 e2e |X|
| [T-M02-40c](T-M02-40c.md) | Cost de material previst a la fitxa de l'activitat (C7 i AC23; apilada sobre la T-M02-06b; carril B4) | 23/11/2026 12:58 | (vegeu la PR) | 3 noves i 1 e2e |X|
| [T-DX-91](T-DX-91.md) | Les proves no depenen del SHOW_UNDER_CONSTRUCTION del .env local | 23/11/2026 13:10 | 02a9082f | 1 nova |X|
| [T-M03-20c](T-M03-20c.md) | Assignacions inventades del material (carril C7) | 23/11/2026 13:17 | (vegeu la PR) | 1 nova |X|
| [T-M03-22b](T-M03-22b.md) | Cost d'ús del material del club per tipus (carril C7) | 23/11/2026 13:36 | (vegeu la PR) | 5 noves |X|
| [T-M09-16b](T-M09-16b.md) | Correu al tresorer i a la junta en reobrir un període (S-M09-13; carril A6) | 23/11/2026 13:49 | (vegeu la PR) | 1 nova |X|
| [T-M09-24b](T-M09-24b.md) | Guia del tresorer amb les pantalles del 09 i els avisos (carril A6) | 23/11/2026 14:49 | (vegeu la PR) | Cap (document) |X|
| [T-M06-11-nucli](T-M06-11-nucli.md) | Llicències (nucli): plantilles dels avisos de venciment i del resum, VC-43 a l'entorn (carril A5) | 23/11/2026 13:09 | 43e3360b | 1 nova |X|
| [T-M09-26b](T-M09-26b.md) | Ajustos (nucli): apartats «Marges i períodes» i «Ajuts» (core/0072, número per fixar; carril A6) | 23/11/2026 15:14 | (vegeu la PR) | 12 casos nous per cel·la |X|
| [T-M03-26b](T-M03-26b.md) | El centre habitual del lloc es fa servir en llogar material (carril C7) | 23/11/2026 12:11 | (vegeu la PR) | 2 noves |X|
| [T-M03-14b](T-M03-14b.md) | Avís diari de les revisions de material que vencen (carril C7) | 23/11/2026 12:19 | (vegeu la PR) | 3 noves |X|
| [T-M09-19b](T-M09-19b.md) | Avís per correu al tresorer d'un salt a la sèrie de factures (CA-M09-17; carril A6) | 23/11/2026 13:02 | (vegeu la PR) | 1 ampliada, 1 nova |X|
| [T-M09-13](T-M09-13.md) | Avís de marge baix en desar la previsió (CA-M09-12; margins/0005; carril A6) | 23/11/2026 13:25 | (vegeu la PR) | 6 noves |X|
| [T-M09A-14b](T-M09A-14b.md) | Guia d'ajuts amb el calendari i els avisos per correu (carril A6) | 23/11/2026 15:07 | (vegeu la PR) | Cap (document) |X|
| [T-M09A-05](T-M09A-05.md) | Calendari d'ajuts per mesos i amb les properes dates, amb la ruta i el menú en un commit «(nucli)» (carril A6) | 23/11/2026 14:57 | (vegeu la PR) | 4 noves; 1 e2e |X|
| [T-DX-92](T-DX-92.md) | «Cursos i sortides»: tota la fila porta a la fitxa de l'activitat (B14) | 23/11/2026 15:34 | c3e7d430 | 1 nova |X|
| [T-M09-16c](T-M09-16c.md) | Pantalla dels períodes i creació del període següent (margins/0006; apilada sobre la T-M09-13; carril A6) | 23/11/2026 14:45 | (vegeu la PR) | 11 noves; 1 e2e |X|
| [T-M09A-06-nucli](T-M09A-06-nucli.md) | Ajuts (nucli): plantilles dels avisos de tancament, resposta, justificació i requeriment (carril A6) | 23/11/2026 13:56 | (vegeu la PR) | 5 noves |X|
| [T-M02-50-nucli](T-M02-50-nucli.md) | Activitats (nucli): AC27, AC28 i permisos dels ajustos VC-60 i VC-61 (core/0073; carril B4) | 23/11/2026 16:40 | ff3c2273 | — |X|
| [T-M02-14](T-M02-14.md) | Inscripció de convidat des del web i presencial, amb «Soc major d'edat» (i T-M02-34; carril B4) | 23/11/2026 16:14 | (vegeu la PR) | 6 noves i 1 e2e |X|
| [T-M02-11](T-M02-11.md) | Inscripció del soci des de l'àrea personal (apilada sobre la T-M02-14; carril B4) | 23/11/2026 16:27 | (vegeu la PR) | 4 noves i 1 e2e |X|
| [T-DX-93](T-DX-93.md) | «Tancament de períodes»: el títol de la pàgina diu el mateix que el menú | 23/11/2026 17:56 | 39a94839 | 1 nova |X|
| [T-M02-45](T-M02-45.md) | Primera estrella: tramitació course en emetre el certificat i «Cal llicència» (activities/0020; carril B4) | 23/11/2026 15:04 | (vegeu la PR) | 3 noves |X|
| [T-M06-26](T-M06-26.md) | Primera llicència d'un alumne nou, lligada a l'entrada de la llista (T-M06-26 i T-M06-27; licences/0008; carril C7) | 23/11/2026 15:41 | (vegeu la PR) | 4 noves |X|
| [T-M03-11](T-M03-11.md) | Càrrec del lloguer al participant, apagat (T-M03-11 i T-M03-16; equipment/0012; carril C7) | 23/11/2026 16:26 | (vegeu la PR) | 5 noves |X|
| [T-DX-94](T-DX-94.md) | Pantalla de pagament: el missatge d'èxit de la inscripció ja no surt com a error | 23/11/2026 19:00 | 5c8e8acb | 1 nova |X|
| [T-M02-08b](T-M02-08b.md) | Llistat i detall públics de les activitats (apilada sobre la T-M02-11; carril B4) | 23/11/2026 17:19 | (vegeu la PR) | 4 noves i 1 e2e |X|
| [T-M02-22b](T-M02-22b.md) | «Les meves activitats», calendari d'una inscripció i «Què falta per tancar» (apilada sobre la T-M02-08b; carril B4) | 23/11/2026 17:24 | (vegeu la PR) | 4 noves i 1 e2e |X|
| [T-M02-39](T-M02-39.md) | Apartat «Llocs» dels ajustos del 02: llista, lloc nou, fitxa amb preu estàndard, historial i activar o desactivar (apilada sobre la T-M02-06b; carril B4) | 23/11/2026 12:06 | (vegeu la PR) | 9 noves i 1 e2e |X|
| [T-M02-05b](T-M02-05b.md) | Catàleg de cursos i d'especialitats a l'administració: llista, fitxa nova, preus nous amb data, dades i historial (apilada sobre la T-M02-39; carril B4) | 23/11/2026 13:15 | (vegeu la PR) | 7 noves i 1 e2e |X|
| [T-M02-05c](T-M02-05c.md) | Tipus de sortida, subtipus i projectes a la pàgina del catàleg (apilada sobre la T-M02-05b; carril B4) | 23/11/2026 14:59 | (vegeu la PR) | 2 noves i 1 e2e ampliada |X|
| [T-M03-19b](T-M03-19b.md) | Pantalles del material: informes i cost d'ús, amb la guia (T-M03-19, 21 i 22; carril C7) | 23/11/2026 15:08 | (vegeu la PR) | 5 noves; 2 e2e |X|
| [T-DX-95](T-DX-95.md) | «Les meves activitats» al menú del soci i retirada de les pantalles en construcció del 02 | 23/11/2026 20:00 | c7b10aea | 4 noves |X|
| [T-M02-44b](T-M02-44b.md) | Pantalles de les homologacions: pendents, fitxa, CSV i demanar-la en nom d'una persona, amb el menú (nucli) (carril A6) | 23/11/2026 19:18 | (vegeu la PR) | 9 noves; 1 e2e |X|
| [T-M02-16b](T-M02-16b.md) | Passar llista des del mòbil i incidències (pantalles; carril C7) | 23/11/2026 19:18 | (vegeu la PR) | 5 noves; 1 e2e |X|
| [T-M02-51a-nucli](T-M02-51a-nucli.md) | Activitats i llicències (nucli): permís de l'ajust del tipus de la primera llicència (P-530; core/0074; carril B4) | 23/11/2026 20:04 | b38c3b46 | — |X|
| [T-M02-50a](T-M02-50a.md) | «Inclou la primera llicència» al catàleg i a l'activitat, i ajustos VC-60 i VC-61 (activities/0021; amb el nucli a part; carril B4) | 23/11/2026 15:28 | (vegeu la PR) | 4 noves |X|
| [T-M09A-06](T-M09A-06.md) | Avisos dels ajuts per la cua: tancament, resposta i justificació (grants/0007; sobre la branca del nucli; carril A6) | 23/11/2026 14:17 | (vegeu la PR) | 11 noves |X|
| [T-M09A-15b](T-M09A-15b.md) | Avisos dels requeriments d'esmena dels ajuts: immediat, 7 i 2 dies (sobre la T-M09A-06; carril A6) | 23/11/2026 14:23 | (vegeu la PR) | 6 noves |X|
| [T-M09-16d](T-M09-16d.md) | Errors del tancament d'un període amb Errata (correcció de DISSENY; carril A6) | 23/11/2026 19:05 | (vegeu la PR) | 1 ampliada; 1 e2e |X|
| [T-M02-44c](T-M02-44c.md) | «Les meves titulacions» a l'àrea personal i demanar l'homologació (carril A6) | 23/11/2026 19:37 | (vegeu la PR) | 5 noves; 1 e2e |X|
| [T-M02-16c](T-M02-16c.md) | Inscripcions i assistència a l'RGPD del 02 (carril C7) | 23/11/2026 20:02 | (vegeu la PR) | 2 noves |X|
| [T-M02-17b](T-M02-17b.md) | Full d'avaluació d'una pràctica (pantalla; carril C7) | 23/11/2026 20:36 | (vegeu la PR) | 3 noves; 1 e2e |X|
| [T-M02-19b](T-M02-19b.md) | Resultats del curs i certificat (pantalles; carril C7) | 23/11/2026 21:37 | (vegeu la PR) | 4 noves; 1 e2e |X|
| [T-DX-96](T-DX-96.md) | «Les meves titulacions» al menú del soci | 23/11/2026 22:50 | 3c058bd5 | 3 noves |X|
| [T-M02-50b](T-M02-50b.md) | «Inclou la primera llicència» al formulari de preus del catàleg (sobre la T-M02-05b i la 50a; carril B4) | 23/11/2026 15:46 | (vegeu la PR) | 2 noves |X|
| [T-M02-51a](T-M02-51a.md) | Primera llicència inclosa en quedar apte i mai dos cobraments (P-530; licences/0009; amb el nucli a part; carril B4) | 23/11/2026 20:03 | (vegeu la PR) | 4 noves |X|
| [T-M02-51b](T-M02-51b.md) | Cost previst de la primera llicència inclosa al marge del curs (servei nou del 09; carril B4) | 23/11/2026 20:06 | (vegeu la PR) | 2 noves |X|
| [T-M02-28b](T-M02-28b.md) | Enllaç per defecte a la previsió marítima (VC-25) i l'apartat «Activitats» a la pantalla d'ajustos (carril A6) | 23/11/2026 21:20 | (vegeu la PR) | 5 noves, 1 ampliada |X|
| [T-M02-18b](T-M02-18b.md) | Pantalles de les classes de reforç (carril C7) | 23/11/2026 22:24 | (vegeu la PR) | 4 noves; 1 e2e |X|
| [T-M02-06c1](T-M02-06c1.md) | Estat d'una activitat des de la fitxa: publicar, tancar, reobrir, marcar feta i cancel·lar (carril B4) | 23/11/2026 23:15 | (vegeu la PR) | 6 noves i 1 e2e |X|
| [T-M02-21a](T-M02-21a.md) | Avisos per correu a l'alumne: recordatori, resultat, certificat i reforç (activities/0022, core/0075; carril C7) | 23/11/2026 23:41 | (vegeu la PR) | 7 noves (+1 al nucli) |X|
| [T-M02-21a](T-M02-21a.md) | Avisos per correu a l'alumne: recordatori, resultat, certificat i reforç (activities/0023, core/0076; carril C7) | 23/11/2026 23:41 | (vegeu la PR) | 8 noves (+1 al nucli) |X|
| [T-DX-97](T-DX-97.md) | Avaluació amb el botó principal i homologacions amb l'avantítol en text | 24/11/2026 01:34 | f423a5dd | 2 noves |X|
| [T-M02-16d](T-M02-16d.md) | El comptador de «Passar llista» segueix les marques (carril C7) | 24/11/2026 01:27 | (vegeu la PR) | 1 e2e nova |X|
| [T-M06-24b](T-M06-24b.md) | Llicències: pantalla de la secretaria per a les pendents de confirmar (carril A; demana el torn del nucli) | 21/11/2026 09:15 | 8e8acb00 | 858 |X|
| [T-M06-11](T-M06-11.md) | Llicències: enviament dels avisos de venciment en lots i resum diari (T-M06-11b, feta; depèn de la branca del nucli; carril A5) | 23/11/2026 11:27 | 23e65d7c, 100c525b | 8 noves |X|
| [T-M02-06c2](T-M02-06c2.md) | Sessions i programa del dia des de la fitxa (apilada sobre la T-M02-06c1; carril B4) | 23/11/2026 23:32 | (vegeu la PR) | 4 noves i 1 e2e |X|
| [T-M02-06c3](T-M02-06c3.md) | Duplicar una activitat des de la fitxa (apilada sobre la T-M02-06c2; carril B4) | 24/11/2026 00:07 | (vegeu la PR) | 3 noves i 1 e2e |X|
| [T-DX-98](T-DX-98.md) | «Llicències per confirmar»: «Confirma…» a la cel·la d'accions | 24/11/2026 03:05 | aa350611 | 1 nova |X|
| [T-M02-21b](T-M02-21b.md) | Avisos de la inscripció, del canvi de programa i del missatge de l'organitzador (activities/0024; carril C7) | 24/11/2026 02:19 | (vegeu la PR) | 6 noves |X|
| [T-M02-22c](T-M02-22c.md) | El certificat de l'alumne a «Les meves activitats», per imprimir o desar com a PDF (carril B4) | 24/11/2026 00:53 | (vegeu la PR) | 1 nova i 1 e2e |X|
| [T-M02-24b](T-M02-24b.md) | Informes d'activitats: ocupació, participants i horari per imprimir, i descàrregues en CSV (amb l'entrada de menú, nucli; carril B4) | 24/11/2026 02:03 | (vegeu la PR) | 6 noves i 1 e2e |X|
| [T-M02-20b](T-M02-20b.md) | Resultats ambientals d'una sortida i fitxa de projecte, sense fotos (amb les filles de menú, nucli; apilada sobre la T-M02-24b; carril B4) | 24/11/2026 02:34 | (vegeu la PR) | 5 noves i 1 e2e |X|
| [T-M02-21c](T-M02-21c.md) | Pantalla del missatge de l'organitzador als inscrits (carril C7) | 24/11/2026 03:13 | (vegeu la PR) | 2 noves; 1 e2e |X|
| [T-DX-99](T-DX-99.md) | Fitxa d'una activitat: «Cancel·la l'activitat…» plegat i els canvis d'estat en una fila | 24/11/2026 04:06 | ab300d66 | 1 nova |X|
| [T-DX-100](T-DX-100.md) | «Llicències de la fitxa per confirmar»: nom propi per a la confirmació en bloc del 01 | 24/11/2026 05:26 | 2e55fa6e | 1 nova |X|
| [T-M02-06c4](T-M02-06c4.md) | Canviar l'horari, el lloc i els instructors d'una sessió existent des de la fitxa (carril B4) | 24/11/2026 03:53 | (vegeu la PR) | 2 noves i 1 e2e ampliada |X|
| [T-DX-101](T-DX-101.md) | Sessions de la fitxa: «Cancel·la…» plegat, amb l'etiqueta del motiu visible | 24/11/2026 07:09 | b0ae37b0 | 1 nova |X|
| [T-DX-102](T-DX-102.md) | Revisió del 02 (informes, resultats, reforç, certificat) i del 03 i el calendari d'ajuts | 24/11/2026 10:27 | 74b45d07 | 3 noves |X|
| [T-DX-104](T-DX-104.md) | Inventari dels 38 recursos externs i tasques T-DX-105 a T-DX-115 | 24/11/2026 14:42 | cb274d4c | cap |X|
| [T-DX-103](T-DX-103.md) | Ajustos a 390 px: sense les cel·les buides i amb «Canvia» curt | 24/11/2026 15:33 | 8cb2c6b4 | 1 e2e nova |X|
| [T-DX-105](T-DX-105.md) | Vigencia al llistat de llicències de l'administració (06) | 24/11/2026 15:45 | 7d26d6ef | 1 nova |X|
| [T-DX-106](T-DX-106.md) | Gastos al marge d'una activitat (09) | 24/11/2026 15:42 | f877d4cd | 2 noves |X|
| [T-DX-109](T-DX-109.md) | Convite a la fitxa pública i a les inscripcions d'una activitat (02) | 24/11/2026 16:33 | 754fda85 | 1 nova |X|
| [T-DX-112](T-DX-112.md) | Horario a «Les meves activitats» (02) i el calendari d'una inscripció sense reforços d'altres | 24/11/2026 16:49 | 91a4c1c0 | 1 nova, 1 e2e |X|
| [T-DX-110](T-DX-110.md) | Camilla: els passos d'apuntar-se a una activitat (02) | 24/11/2026 17:33 | b31b7914 | 1 nova |X|
| [T-DX-117](T-DX-117.md) | Expositor a la foto del carnet: la zona per arrossegar-hi la foto, i «Foto del carnet» al menú del soci | 24/11/2026 18:00 | 2c4a74cd | 1 + 1 e2e |X|
| [T-DX-107](T-DX-107.md) | Gastos a «Despeses sense factura»: l'anell per departament, el filtre i el total | 24/11/2026 20:10 | c59b5991 | 1 + e2e |X|
| [T-DX-116](T-DX-116.md) | Vista prèvia dels documents d'una despesa, només al navegador | 24/11/2026 20:34 | a53fc77e | e2e |X|
| [T-DX-118](T-DX-118.md) | «Departaments, centres de cost i comptes» al menú, i revisió de l'estructura | 24/11/2026 21:01 | 716b5fbe | 1 + e2e |X|
| [T-DX-120](T-DX-120.md) | Revisió de la T-M02-49: fotos del carnet, homologació i primera estrella | 24/11/2026 23:05 | 14af7085 | e2e |X|
| [T-DX-121](T-DX-121.md) | Es retira la pantalla en construcció «Transferències i pagaments a revisar» | 24/11/2026 21:13 | 9fe31d74 | 1 |X|
| [T-DX-119](T-DX-119.md) | Contacte (07): sense recurs de moment | 24/11/2026 23:33 | a447c953 | — |X|
| [T-DX-140](T-DX-140.md) | Menú del 07 i el 08 (T-DX-140 a 146), i es retira la pantalla en construcció del dashboard | 25/11/2026 01:20 | 5995eb6b | 3 + e2e |X|
| [T-DX-122](T-DX-122.md) | Revisió B, C i D del 07 i el 08: dashboard, safata, fitxa i motius de contacte, i butlletí | 25/11/2026 01:30 | 1fcca690 | e2e |X|
| [T-DX-147](T-DX-147.md) | Butlletí al menú del soci (T-DX-148); notícies i ajuda públiques sense menú escrit a la plantilla, i a l'administració (T-DX-149 i 150) | 25/11/2026 03:15 | 9713b9e8 | 1 + e2e |X|
| [T-DX-151](T-DX-151.md) | Tutorials: la pàgina d'un tutorial i on va «Mira com es fa» | 25/11/2026 05:18 | 0b0b0faf | e2e |X|
| [T-M07-03](T-M07-03.md) | App `website` i ajustos del 07, amb el butlletí i el contacte apagats | 24/11/2026 10:57 | 90f1821e | 25 noves |X|
| [T-M07-04](T-M07-04.md) | Pàgines, versions i blocs; publicar i tornar a una versió | 24/11/2026 11:42 | 6cbb8859 | 17 noves |X|
| [T-M07-07](T-M07-07.md) | Fotos de la web: models i servei, sense rutes | 24/11/2026 12:39 | 66704ddb | 15 noves |X|
| [spec-07-08](spec-07-08.md) | Especificació d'una pàgina del 07 (web pública i ajuda) i del 08 (dashboard) (carril C3) | 21/11/2026 10:18 | (vegeu la PR) | cap (document) |X|
| [T-M09-25a](T-M09-25a.md) | Fitxers privats xifrats a l'aplicació: clau pròpia, sis tipus nous (core/0077) i vista que desxifra amb permís i registre (carril X, nucli) | 24/11/2026 10:27 | (vegeu la PR) | 21 noves |X|
| [T-M02-42a](T-M02-42a.md) | Fotos dels carnets de titulació: pujada xifrada i sense metadades, sense reduir (activities/0025; carril X) | 24/11/2026 12:07 | (vegeu la PR) | 9 noves |X|
| [T-M06-28](T-M06-28.md) | Llicències: una sol·licitud nova renova la vigent de qualsevol tipus (P-442, decisió 105; carril Y) | 24/11/2026 10:28 | ec75cd03 | 2 noves |X|
| [T-M08-02](T-M08-02.md) | Dashboard: l'app i el catàleg d'indicadors, amb un text d'ajuda editable per indicador (carril Y) | 24/11/2026 11:15 | d0e01d60 | 21 noves |X|
| [T-M09-25b](T-M09-25b.md) | Documents de justificació d'una despesa xifrats, còpia emmascarada a mà i marca «il·legible» amb activador (expenses/0009; carril X) | 24/11/2026 11:15 | (vegeu la PR) | 15 noves |X|
| [T-M08-03](T-M08-03.md) | Dashboard: supressió de grups petits i ajust de la mida mínima (carril Y) | 24/11/2026 12:04 | cbc9f950 | 12 noves |X|
| [T-M02-42b](T-M02-42b.md) | Pantalles per pujar la foto del carnet (àrea personal i fitxa de l'homologació), només amb VC-56 encès (carril X) | 24/11/2026 13:04 | (vegeu la PR) | 5 noves i 1 e2e |X|
| [T-M02-43](T-M02-43.md) | Veure i esborrar les fotos dels carnets; amb VC-56 apagat no s'obren ni per l'adreça directa (2 funcions al nucli; carril X) | 24/11/2026 14:07 | (vegeu la PR) | 7 noves, 2 del nucli i 1 e2e ampliada |X|
| [T-M02-47](T-M02-47.md) | Esborrat automàtic de les fotos dels carnets per la cua (VC-57; carril X) | 24/11/2026 14:20 | (vegeu la PR) | 4 noves |X|
| [T-M07-02](T-M07-02.md) | Permisos WP1 a WP8, DB1 i DB2 i els dels ajustos del 07 i del 08 (torn del nucli; core/0078; carril Y) | 24/11/2026 13:07 | 2e74c587, c2ca8445 | 200 noves i 1 e2e |X|
| [T-M09-04b](T-M09-04b.md) | Documents d'una despesa: factura, comprovant i il·legible (amb la T-M09-05 i la T-M09-15) | 24/11/2026 14:25 | 2a145c44 | 9 noves i 1 e2e |X|
| [T-M02-52](T-M02-52.md) | Titulacions: permís AC29 i serveis per carregar-les i verificar-les (torn del nucli; core/0079; carril Y) | 24/11/2026 14:09 | 80d9633c | 9 cel·les i 14 noves |X|
| [T-M00-10-13](T-M00-10-13.md) | Quatre arranjaments del nucli de la 105: marques de pendent als textos legals, `mark_undone`, límit propi de la llicència de convidat i docstring del termini (torn del nucli; accounts/0012; carril Y) | 24/11/2026 15:17 | de50b634, 8cebe6ed, a6a80da3, 346d0d6c | 10 noves |X|
| [T-M09-19c](T-M09-19c.md) | El PDF de la factura emesa, desat xifrat | 24/11/2026 15:36 | d2cf8482 | 5 noves |X|
| [T-M09-21b](T-M09-21b.md) | Descarregar el PDF a «Les meves factures» | 24/11/2026 16:00 | ecdde67d | 1 nova i 1 e2e ampliada |X|
| [T-M09-19c](T-M09-19c.md) | El PDF de la factura emesa, desat xifrat | 24/11/2026 15:36 | d8fd8cc3 | 5 noves |X|
| [T-M09-21b](T-M09-21b.md) | Descarregar el PDF a «Les meves factures» | 24/11/2026 16:00 | 1fa10d6a | 1 nova i 1 e2e ampliada |X|
| [T-M02-08c](T-M02-08c.md) | Places lliures a les dades públiques d'una activitat, sense cap nom (carril X) | 24/11/2026 17:19 | (vegeu la PR) | 1 nova |X|
| [T-M09A-10a](T-M09A-10a.md) | Paquet de justificació d'un ajut: ZIP xifrat, excloses amb el motiu i còpies emmascarades | 24/11/2026 17:20 | 850c30f1 | 10 noves |X|
| [T-M09A-10b](T-M09A-10b.md) | Enviar el paquet de justificació, versions amb requeriment i avisos | 24/11/2026 17:32 | aa38f4dd | 11 noves |X|
| [T-M04-22](T-M04-22.md) | Departaments, centres de cost i comptes de tresoreria, amb les entrades del sistema protegides (torn del nucli; carril Y) | 24/11/2026 17:26 | 4df839ec | 39 noves i 1 e2e |X|
| [T-M09-26c](T-M09-26c.md) | La durada dels períodes (CA-M09-35), provada des de la pantalla d'ajustos i «Períodes» (carril X) | 24/11/2026 16:20 | (vegeu la PR) | 1 nova |X|
| [T-M09-26c](T-M09-26c.md) | La durada dels períodes (CA-M09-35), provada des de la pantalla d'ajustos i «Períodes» (carril X) | 24/11/2026 16:09 | (vegeu la PR) | 1 nova |X|
| [T-M09A-10c](T-M09A-10c.md) | Pantalla «Justificació de l'ajut»: generar, descarregar i enviar el paquet | 24/11/2026 17:54 | 97427b29 | 8 noves i 1 e2e |X|
| [T-M02-52b](T-M02-52b.md) | Titulacions: carregar-les i verificar-les des de la fitxa del soci (AC29; P-572; carril Y) | 24/11/2026 17:46 | 81ed8984 | 8 noves i 1 e2e |X|
| [T-M02-45b](T-M02-45b.md) | «Titulacions i llicències per tramitar»: primera estrella, «Cal llicència» i «Demana la primera llicència» (carril X) | 24/11/2026 17:32 | (vegeu la PR) | 3 noves i 1 e2e |X|
| [T-M02-17b](T-M02-17b.md) | «El meu progrés» a l'àrea personal, des de «Les meves activitats» (carril X) | 24/11/2026 17:55 | (vegeu la PR) | 2 noves i 1 e2e |X|
| [T-M02-17b](T-M02-17b.md) | «El meu progrés» a l'àrea personal, des de «Les meves activitats» (carril X) | 24/11/2026 18:01 | (vegeu la PR) | 2 noves i 1 e2e |X|
| [T-M02-17c](T-M02-17c.md) | «El meu progrés» a l'àrea personal, des de «Les meves activitats» (carril X) | 24/11/2026 18:01 | (vegeu la PR) | 2 noves i 1 e2e |X|
| [T-M07-11](T-M07-11.md) | Contacte amb motius, protecció contra robots i abast per motiu, i conservació dels missatges (T-M07-12; en part: avisos, resposta i safata, torn del nucli; carril A) | 24/11/2026 20:34 | (vegeu la PR) | 15 noves i 1 e2e |X|
| [T-M07-13](T-M07-13.md) | Butlletí: subscripció amb doble confirmació, consentiment i baixa (en part: el correu de confirmació, torn del nucli; carril A) | 24/11/2026 20:45 | (vegeu la PR) | 11 noves, 1 xfail i 1 e2e |X|
| [T-M08-04-05-07](T-M08-04-05-07.md) | Dashboard: recomptes d'activitat del 02 i dades dels panells general, de socis i d'activitat (carril B) | 24/11/2026 20:35 | de706669 | 21 noves |X|
| [T-M08-06](T-M08-06.md) | Dashboard: dades del panell econòmic (carril B) | 24/11/2026 20:40 | (vegeu la PR) | 9 noves |X|
| [T-M02-49](T-M02-49.md) | E2e amb captures de fotos, homologació i primera estrella (carril C) | 24/11/2026 20:55 | (vegeu la PR) | 4 e2e i 1 comprovació |X|
| [T-M07-15](T-M07-15.md) | RGPD del 07: exportació i esborrat dels missatges de contacte i del butlletí, i baixa amb només la traça (carril A) | 24/11/2026 21:09 | (vegeu la PR) | 5 noves |X|
| [T-M08-08-10-12](T-M08-08-10-12.md) | Dashboard: panell de comunicació, ajustos del 08 i ordre per compte (carril B) | 24/11/2026 21:20 | 78a07245 | 13 noves |X|
| [T-M07-14](T-M07-14.md) | Butlletí: redactar, enviar per la cua i recomptes (en part: plantilla del correu i pantalles, torn del nucli; carril A) | 24/11/2026 23:03 | (vegeu la PR) | 12 noves i 1 xfail |X|
| [T-M07-13b](T-M07-13b.md) | Correus del 07 (confirmació del butlletí, avís de contacte i resposta), permisos dels ajustos del dashboard (P-645) i adreces a l'RGPD (torn del nucli) | 24/11/2026 21:45 | (vegeu la PR) | 10 noves i 2 permisos a la matriu |X|
| [T-M07-11b](T-M07-11b.md) | Safata del contacte i motius (WP5 i WP8; torn del nucli) | 24/11/2026 22:15 | (vegeu la PR) | 8 noves i 2 e2e |X|
| [T-M08-09](T-M08-09.md) | Vista del dashboard: DB1, enllaços amb el permís del mòdul, període i memòria cau (torn del nucli) | 24/11/2026 22:20 | (vegeu la PR) | 22 noves i 1 e2e |X|
| [T-M07-14c](T-M07-14c.md) | Pantalles del butlletí: redactar, vista prèvia, enviar amb confirmació i recomptes (WP6; torn del nucli) | 24/11/2026 23:20 | (vegeu la PR) | 4 noves i 1 e2e |X|
| [T-M08-14](T-M08-14.md) | Dashboard: prova de principi a fi amb la llavor (carril B; la T-M08-13 passa a DISSENY, T-DX-146) | 24/11/2026 23:40 | 15ed7df3 | 3 noves i 2 e2e |X|
| [T-M07-17](T-M07-17.md) | Proves de principi a fi del contacte i del butlletí (en part: «publicar → veure» espera l'editor; carril A) | 24/11/2026 23:31 | (vegeu la PR) | 2 e2e |X|
| [T-M08-03b](T-M08-03b.md) | Dashboard: grups petits que sumen menys de N i zeros (revisió del pilot; carril B) | 24/11/2026 23:53 | 5d84a677 | 3 noves i 1 canviada |X|
| [torn-nucli-25-11](torn-nucli-25-11.md) | Torn del nucli: «Llocs» als ajustos (T-M02-39), avís del càrrec del lloguer i permís de l'interruptor (T-M03-11) i dades inventades del 07 (T-M07-17) | 25/11/2026 01:20 | (vegeu la PR) | 7 noves i 1 fila de la matriu |X|
| [T-M09-06](T-M09-06.md) | Despesa des del mòbil: e2e de CA-M09-27 i la despesa nova sense MG2 va als seus documents (carril B) | 25/11/2026 01:21 | a1adf045 | 2 noves i 1 e2e |X|
| [T-M02-27, T-M09-24 i T-M09A-14](guies-T-M02-27-T-M09-24-T-M09A-14.md) | Guies de cursos i sortides, del tresorer i d'ajuts al dia amb les pantalles (carril B; feta en part) | 25/11/2026 01:14 | 45566d8d | — |X|
| [T-M07-08](T-M07-08.md) | Notícies: model, servei, llista i detall públics i vista pública de les fotos (en part: pantalles de WP2, torn del nucli; carril A) | 25/11/2026 01:26 | (vegeu la PR) | 11 noves i 1 e2e |X|
| [T-M07-09](T-M07-09.md) | Preguntes freqüents amb cercador a `/ajuda/` (Recoveco) (en part: pantalles de WP4, torn del nucli; carril A) | 25/11/2026 01:30 | (vegeu la PR) | 8 noves i 1 e2e |X|
| [T-M07-13c](T-M07-13c.md) | Butlletí des de l'àrea del soci, amb el consentiment de la 00 (P-492; carril A) | 25/11/2026 01:38 | (vegeu la PR) | 5 noves i 1 e2e |X|
| [torn-nucli-25-11-b](torn-nucli-25-11-b.md) | Torn del nucli: notícies (WP2) i preguntes freqüents (WP4) a l'administració, i permís de les imatges públiques (P-663) | 25/11/2026 02:43 | (vegeu la PR) | 5 noves, 1 fila de la matriu i 2 e2e |X|
| [T-M07-10](T-M07-10.md) | Tutorials i «Mira com es fa» (en part: sense vídeo, decisió 106; pantalles de WP4, torn del nucli; carril A) | 25/11/2026 02:44 | (vegeu la PR) | 6 noves i 1 e2e |X|
| [T-M07-10b](T-M07-10b.md) | Tutorials: pantalles d'administració (WP4; carril A) | 25/11/2026 03:48 | (vegeu la PR) | 5 noves i 1 e2e |X|
| [T-M02-20-fotos](T-M02-20-fotos.md) | Fotos d'una sortida de medi ambient, apagades fins a la P-41 (torn del nucli i 02) | 25/11/2026 04:47 | (vegeu la PR) | 11 noves i 1 e2e |X|
| [T-M07-31a](T-M07-31a.md) | Fotos reals del club, lot 1: 33 d'immersions i fauna, `fotos.yml` i la comprovació de metadades | 27/11/2026 23:37 | 0533cbdb | 3 noves |X|
| [T-M01-53](T-M01-53.md) | Compte personal ràpid (torn del nucli; part a) | 27/11/2026 23:28 | (vegeu la PR) | 17 noves i 1 e2e |X|
| [T-M01-53](T-M01-53.md) | «Fer-se soci» darrere de la sessió (torn del nucli; part b) | 27/11/2026 23:51 | (vegeu la PR) | 5 noves i 1 e2e |X|
| [T-M07-32](T-M07-32.md) | Casella del butlletí en crear el compte i a «Fer-se soci» (torn del nucli) | 27/11/2026 23:57 | (vegeu la PR) | 5 noves |X|
| [T-M01-56](T-M01-56.md) | Entrar amb un enllaç pel correu, sense contrasenya (torn del nucli; apagat) | 28/11/2026 00:22 | (vegeu la PR) | 10 noves i 1 e2e |X|
| [T-M01-54](T-M01-54.md) | Entrar i crear compte amb Google (torn del nucli; apagat; 54a servei i 54b pantalles) | 05/12/2026 23:48 | (vegeu la PR) | 27 noves i 2 e2e |X|
| [T-M01-55](T-M01-55.md) | Entrar amb clau d'accés (torn del nucli; apagat; apilada sobre la 54; 55a servei i 55b pantalles) | 06/12/2026 00:18 | (vegeu la PR) | 39 noves i 1 e2e |X|
| [T-M00-15](T-M00-15.md) | El nom dels registres amb data i hora, en hora local (torn del nucli; 11 models) | 06/12/2026 01:26 | (vegeu la PR) | 2 noves |X|
| [T-M07-13d](T-M07-13d.md) | Butlletí des de l'àrea del soci: subscripció immediata (108, C.2) | 28/11/2026 00:28 | (vegeu la PR) | 2 noves i 1 e2e |X|
| [T-M01-53c](T-M01-53c.md) | Correccions de seguretat de la pila del compte ràpid (torn del nucli) | 28/11/2026 01:32 | (vegeu la PR) | 15 noves |X|
| [T-M07-31b](T-M07-31b.md) | Fotos reals del club, lot 2: 60 de piscina, cursos, sortides, projectes i vida del club | 27/11/2026 23:45 | 34e86f52 | les del lot 1 |X|
| [T-M07-33](T-M07-33.md) | Wireframe de la baixa del butlletí d'un clic amb alternatives opcionals | 28/11/2026 00:26 | 289cc143 | 2 noves i 1 e2e |X|
| [decisio-106](decisio-106.md) | Decisions 106 i 107: editor visual de la web pública i fotos reals del club; addenda del M07 (carril Y) | 24/11/2026 18:06 | 48268706 | cap (document) |X|
| [decisio-108](decisio-108.md) | Respostes del propietari del 27/11/2026: tauler, contingut de la web, butlletí i compte ràpid | 27/11/2026 22:37 | (vegeu la PR) | cap (document) |X|
| [T-M07-19c](T-M07-19c.md) | Blocs de la web pública: Mitjans (imatge, galeria, imatge amb text, vídeo amb clic per carregar i fitxer) | 06/12/2026 00:33 | d0eb2c04 | 3 noves |X|
| [T-M07-19d](T-M07-19d.md) | Blocs de la web pública: Dades del club (activitats amb Desfile, notícies, preguntes, xifres, projectes i sortida destacada amb Convite) | 28/11/2026 00:17 | de830132 | 1 nova |X|
| [T-M07-19d](T-M07-19d.md) | Blocs de la web pública: Dades del club, represa (fetes sense enllaç i preguntes a `questions`) | 06/12/2026 01:15 | 50b3a1e0 | 1 nova |X|
| [dep-markdown-it-py](dep-markdown-it-py.md) | markdown-it-py per al Markdown restringit (decisió 106) | 27/11/2026 22:14 | (vegeu la PR) | 1 nova |X|
| [dep-sortablejs](dep-sortablejs.md) | SortableJS per arrossegar blocs (decisió 106) | 27/11/2026 22:14 | (vegeu la PR) | 1 nova |X|
| [dep-pillow](dep-pillow.md) | Pillow per a les pujades de la web (decisió 106) | 27/11/2026 22:14 | (vegeu la PR) | 1 nova |X|
| [T-M02-53b](T-M02-53b.md) | Preu en cèntims i foto a les dades públiques de les activitats (P-683; carril B) | 27/11/2026 23:42 | (vegeu la PR) | 7 noves |X|
| [T-M07-29](T-M07-29.md) | Activitats destacades i fetes a la web, amb el selector de destacades (carril B) | 27/11/2026 23:59 | (vegeu la PR) | 7 noves i 1 e2e |X|
| [T-M07-34](T-M07-34.md) | Avís del butlletí a l'inici de l'àrea del soci (decisió 108, C.6; carril B) | 28/11/2026 00:23 | (vegeu la PR) | 8 noves i 1 e2e |X|
| [T-M07-36](T-M07-36.md) | Excepció de client de l'art. 21.2 LSSI, apagada fins a la P-710 (decisió 108, C.3; carril B) | 28/11/2026 00:35 | (vegeu la PR) | 11 noves |X|
| [T-M07-36b](T-M07-36b.md) | Casella per dir que no a la informació d'activitats, al 02 i al 06 (carril B) | 28/11/2026 00:52 | (vegeu la PR) | 4 noves i 3 e2e |X|
| [T-M07-36c](T-M07-36c.md) | Revisió de l'excepció de client: tots els correus de la persona, un «no» posterior, exportació RGPD i clau anterior | 05/12/2026 23:33 | (vegeu la PR) | 5 noves |X|
| [T-M07-36d](T-M07-36d.md) | Casella per dir que no a la informació d'activitats a «Fer-se soci», web i presencial (01; carril J) | 06/12/2026 02:50 | (vegeu la PR) | 6 noves i 1 e2e ampliada |X|
| [T-M07-17-e2e](T-M07-17-e2e.md) | Proves de principi a fi del butlletí i del contacte, comprovades (carril B) | 27/11/2026 23:37 | (vegeu la PR) | 2 e2e tornades a passar |X|
| [T-M09-33](T-M09-33.md) | Còpia emmascarada només amb dades bancàries d'una persona (P-550, decisió 108; carril B) | 28/11/2026 01:06 | (vegeu la PR) | 5 noves i 2 e2e |X|
| [T-M07-21](T-M07-21.md) | Menús, capçalera i peu: etiqueta `{% chrome_public %}` i la capçalera vigent al menú, per a DISSENY (part c) | 30/11/2026 12:56 | (vegeu la PR) | 1 nova |X|
| [T-M07-33-codi](T-M07-33-codi.md) | Baixa d'un clic del butlletí (RFC 8058) i pàgina de baixa amb alternatives (decisió 108, C.5; carril C2) | 30/11/2026 13:40 | (vegeu la PR) | 20 noves i 2 e2e adaptades |X|
| [T-M07-35](T-M07-35.md) | Benvinguda i seguiment per fer-se soci, apagats fins a la P-770 (decisió 108, C.4; carril C2) | 30/11/2026 13:40 | (vegeu la PR) | 6 noves |X|
| [T-M07-38](T-M07-38.md) | El Responsable de comunicació manté la web a la matriu inicial (P-43 B, provisional; carril C2) | 30/11/2026 13:41 | (vegeu la PR) | 28 noves |X|
| [T-M07-26](T-M07-26.md) | WP1 partit en WP1a, WP1b i WP10 i flux de revisió apagat d'inici (part a; carril C2) | 30/11/2026 13:47 | (vegeu la PR) | 6 noves |X|
| [T-M07-24](T-M07-24.md) | SEO de la web pública: mapa del lloc, robots, adreça canònica i 301 en canviar l'adreça d'una pàgina (carril B) | 30/11/2026 13:18 | (vegeu la branca) | 7 noves |X|
| [T-M07-27](T-M07-27.md) | CSP de la web pública (tot del mateix origen; YouTube només amb l'ajust) i recursos del mateix origen (carril B) | 30/11/2026 13:30 | (vegeu la branca) | 10 noves i 6 e2e |X|
| [T-M07-08c](T-M07-08c.md) | Notícies per pàgines de `website.news_page_size` (carril B) | 30/11/2026 13:34 | (vegeu la branca) | 8 noves i 1 e2e |X|
| [T-M07-30](T-M07-30.md) | Selector de fotos amb dues pestanyes: biblioteca i fotos d'activitats publicables (en part: pintar-les a la web és del nucli; carril E) | 30/11/2026 13:33 | af759058 | 15 noves i 1 e2e |X|
| [T-M07-28](T-M07-28.md) | E2E de l'editor de principi a fi: plantilla, editar, arrossegar, vista prèvia, programar, publicar i restaurar (carril E) | 30/11/2026 13:36 | 90e887a0 | 1 e2e nova |X|
| [T-M07-37](T-M07-37.md) | Pàgines inicials de l'editor amb el contingut de cris1954.cat i el mateix menú (segona part, feta; carril E) | 30/11/2026 13:49 | 25668757 | 7 noves i 1 e2e |X|
| [T-M07-05](T-M07-05.md) | Pàgines publicades a `/<slug>/` i portada `/` darrere de `website.public_home_enabled`, apagat (P-772; torn del nucli, carril C2) | 30/11/2026 14:09 | b65e8b4e | 10 noves i l'e2e de l'editor ampliada |X|
| [T-M07-30b](T-M07-30b.md) | Fotos d'activitat a la web pública: vista declarada que el 02 torna a comprovar a cada petició (torn del nucli, carril C2) | 30/11/2026 14:25 | e13bf938 | 5 noves |X|
| [T-M07-30c](T-M07-30c.md) | Fotos de l'editor amb sessió: miniatures del selector i fotos noves a la vista prèvia (T-DX-180; torn del nucli, carril C2) | 30/11/2026 14:30 | 0e66865e | 5 noves i 1 adaptada |X|
| [T-M07-26b-1](T-M07-26b-1.md) | Abast «per pàgina» de WP1a i WP1b amb les pàgines assignades (CA-M07-29; torn del nucli, carril C2) | 30/11/2026 14:47 | c2dd01ac | 6 noves |X|
| [T-M07-26b-2](T-M07-26b-2.md) | Pantalla «Qui edita aquesta pàgina»: l'administrador assigna les pàgines de l'abast «per pàgina» (torn del nucli, carril C2) | 30/11/2026 14:53 | 93a137db | 4 noves |X|
| [T-M07-26b-e2e](T-M07-26b-e2e.md) | Proves al navegador de «Qui edita aquesta pàgina» i de l'abast «per pàgina» (carril C2) | 30/11/2026 15:26 | 9ddb868a | 2 e2e noves |X|
| [T-M07-10c](T-M07-10c.md) | Vídeo dels tutorials des del nostre servidor, amb la pujada darrere de `website.video_upload_enabled` (P-687; carril C2) | 30/11/2026 15:08 | 9f31ca59 | 3 noves |X|
| [T-DX-160](T-DX-160.md) | Editor de la web en pantalla partida i la llista de blocs amb la nansa (part 1) | 28/11/2026 01:10 | b60ff3d9 | les de l'editor |X|
| [dep-authlib](dep-authlib.md) | authlib i requests per entrar amb Google (decisió 108) | 27/11/2026 22:46 | (vegeu la PR) | 1 nova |X|
| [dep-webauthn](dep-webauthn.md) | webauthn per entrar amb clau d'accés (decisió 108) | 27/11/2026 22:46 | (vegeu la PR) | 1 nova |X|
| [T-DX-170](T-DX-170.md) | Menú de la web pública a la capçalera, amb la pastilla de 034 (part 1) | 28/11/2026 01:33 | fe50eab2 | 3 noves i 1 e2e |X|
| [T-DX-114](T-DX-114.md) | Probador a l'editor de la web: la vista prèvia a la dreta amb els botons de dispositiu (amb la T-DX-160 part 2) | 30/11/2026 15:47 | 28b729af | 1 e2e nova |X|
| [pausa-2026-11-30-pilot](pausa-2026-11-30-pilot.md) | Pausa del projecte: nota del PILOT (què queda, qui ho espera, com reprendre-ho) | 30/11/2026 17:25 | (vegeu la PR) | Cap |X|
| [pausa-2026-11-30-disseny](pausa-2026-11-30-disseny.md) | Pausa del projecte: nota de DISSENY (què s'ha fusionat, què queda i com reprendre-ho) | 30/11/2026 17:30 | (vegeu la PR) | cap (document) |X|
| [T-M09-32](T-M09-32.md) | El PDF d'una factura a una empresa és del club, sense persona propietària, i només l'obre MG9 (108, P-592 C; torn del nucli, carril C2) | 30/11/2026 17:03 | e7836c75 | 2 noves i 3 adaptades |X|
| [T-DX-170b](T-DX-170b.md) | Capçalera i peu desats de la web pública (T-DX-170 part 2) | 30/11/2026 16:25 | 8a03b61e | 3 noves i 1 e2e ampliada |X|
| [T-RP-02b](T-RP-02b.md) | Responsables orfes: la llista «Sense responsable», calculada, d'activitats, sessions i sol·licituds d'ajut (pilot, carril R) | 05/12/2026 23:47 | 3e9d2121, 65ec3ea9 | 22 noves i 1 e2e |X|
| [T-M09A-17](T-M09A-17.md) | Canviar el responsable d'una sol·licitud d'ajut, enllaçat des de «Sense responsable» (P-800; pilot, carril R) | 06/12/2026 00:40 | 2101b63e | 8 noves i 1 e2e |X|
| [T-M02-56](T-M02-56.md) | L'hora d'una sessió en hora local, no en UTC (pilot, carril R) | 06/12/2026 00:19 | d981a831 | 3 noves |X|
| [T-M00-07d](T-M00-07d.md) | El hook de fi de torn falla amb `--reuse-db`: base de proves pròpia per a la verificació | 06/12/2026 01:02 | a7cf02d3 | 5 noves i 1 de canviada |X|
| [T-M00-14](T-M00-14.md) | La llavor fallava si la mitjanit de Barcelona passava mentre corria (`PrenotificationTooLate` al CI de la #641; pilot) | 06/12/2026 01:09 | f9e9959a, ad340ddc, 2393f5da | 1 nova (4 casos); 7 ajustades |X|
| [T-DX-172](T-DX-172.md) | Revisió del lot 2: un sol botó principal (avís del butlletí i editor) i la cel·la d'accions de les destacades | 05/12/2026 23:46 | 811ef017 | 3 noves |X|
| [T-DX-190](T-DX-190.md) | El plegable d'alternatives de la baixa del butlletí (`details.alternatives`, amb «+» i «−») | 06/12/2026 08:02 | 47d2631f | 1 ampliada (e2e), 2 ajustades |X|
| [T-DX-165 i T-DX-171](T-DX-165-171.md) | «Activitats destacades» i «Menú, capçalera i peu» al grup «Web pública» del menú de l'administració | 06/12/2026 07:07 | d8cd16ca | 2 noves |X|
| [T-DX-175](T-DX-175.md) | Wireframe del dashboard (T-M08-01): cinc panells, definició, grup petit, estat buit, error i accés denegat | 06/12/2026 07:12 | 8dd9fe2e | — |X|
| [T-DX-185](T-DX-185.md) | La CSP de la web pública, sense cap estil en línia (la base apaga l'estil dels indicadors de l'HTMX) | 06/12/2026 08:09 | 6912b4e1 | 1 nova, 1 ampliada |X|
| [estat-fase2-represa](estat-fase2-represa.md) | Estat de la fase 2 a la represa: files al dia, què queda i qui ho fa (PILOT) | 06/12/2026 02:22 | 30986adf | Cap (document) |X|
| [T-DX-176](T-DX-176.md) | El menú del peu a la web pública (enllaços del menú «peu» a sobre del text desat) | 06/12/2026 03:26 | 0c745529 | 2 noves, 1 ampliada |X|
| [T-DX-173](T-DX-173.md) | La pàgina publicada i la vista prèvia amb la columna dels blocs (blocs-pagina, accent, fulls dels blocs; el bloc de la prèvia en subgrid) | 06/12/2026 02:44 | 18094ee7 | 2 noves |X|
| [T-DX-177](T-DX-177.md) | Fora les pantalles en construcció de la portada, l'editor de la web i l'ajuda (T-M07-16) | 06/12/2026 08:27 | a8b0f81b | 1 ampliada |X|
| [T-DX-174](T-DX-174.md) | Revisió del lot 3: menú de l'administració (un principal, cel·la d'accions), pestanyes del selector de fotos i llista pública de notícies | 06/12/2026 03:07 | 510835b6 | 3 noves |X|
| [T-DX-198 i T-DX-199](T-DX-198-199.md) | «Sense responsable» al menú de l'administració i el responsable d'un ajut sota «Calendari d'ajuts» | 06/12/2026 10:04 | ce480e3e | 2 noves, 1 ajustada |X|
| [T-DX-180](T-DX-180.md) | La foto real al selector de fotos de l'editor (miniatura de 480 px retallada al centre) | 06/12/2026 08:17 | ad0484f3 | 1 ampliada (e2e) |X|
| [T-DX-179](T-DX-179.md) | Gràfic de barres amb taula alternativa per al dashboard (T-M08-11) | 06/12/2026 10:51 | c5a4370c | 4 noves |X|
| [T-DX-178](T-DX-178.md) | La capçalera «Accions», només per al lector de pantalla (quatre taules) | 06/12/2026 09:32 | 9a714406 | 1 nova |X|
| [T-DX-202](T-DX-202.md) | Treure la pantalla en construcció «Gràfics»: el dashboard ja fa servir el gràfic de barres | 06/12/2026 17:23 | 7779a706 | 1 moguda (e2e), 1 ampliada |X|
| [T-DX-203](T-DX-203.md) | L'avís del vídeo, en una placa arrodonida i a --t-s al mòbil | 07/12/2026 00:38 | ac996909 | cap de nova (canvi d'estil) |X|
| [T-DX-204](T-DX-204.md) | La columna «Xifra» de la taula del gràfic, a la dreta (`cel-import`) | 07/12/2026 17:50 | 83288d7f | 1 nova (e2e), 2 ajustades |X|
| [T-DX-206](T-DX-206.md) | L'ajuda d'una casella, com la d'un camp (`casella-ajuda`) | 07/12/2026 21:51 | d7c11cfe | 1 nova (e2e, a 1280 i 320 px) |X|
| [T-DX-207](T-DX-207.md) | El mateix aire entre caselles, tinguin una línia o més | 07/12/2026 23:06 | 008cf13b | 1 nova (e2e) |X|
| [T-DX-205](T-DX-205.md) | Selector de persones amb cerca (P-880 = B, decisió 112) | 08/12/2026 02:15 | 81a38de8 | 7 noves (e2e) |X|
| [T-DX-208](T-DX-208.md) | L'etiqueta «En construcció», a la seva línia al mòbil (no tapa el títol) | 08/12/2026 08:40 | 38c92330 | 1 ampliada (e2e, a 320 px) |X|
| [T-DX-209](T-DX-209.md) | El selector de persones, de l'amplada dels camps d'un formulari | 08/12/2026 11:24 | fdcc2125 | 2 noves (e2e) |X|
| [T-DX-115](T-DX-115.md) | El dashboard amb Parrilla: `targeta-ampla` per als gràfics, la pestanya actual a la vista a 320 px; revisió de la #663 | 06/12/2026 16:50 | 4ca1059d | 2 noves (e2e) |X|
| [T-DX-200](T-DX-200.md) | El menú públic a 1024 i 320 px: etiquetes en una línia i «Més» dins de la pantalla; revisió de la #660 | 06/12/2026 14:16 | 36d7f753 | 1 nova (e2e) |X|
| [T-DX-201](T-DX-201.md) | El gràfic de barres: total visible, títol amagable (`amaga_titol`) i el total de la taula apilada a 320 px | 06/12/2026 16:15 | 465e1102 | 3 noves, 1 nova (e2e) |X|
| [T-DX-195 i T-DX-196](T-DX-195-196.md) | «Continua amb Google» amb la «G» oficial i els colors de Google, el separador «o», la icona de la clau d'accés i les accions de cada clau | 06/12/2026 13:38 | 5dfd347c | 4 noves, 1 ampliada (e2e) |X|
| [decisio-109](decisio-109.md) | Respostes del propietari del 06/12/2026: Google i claus d'accés, sessions en assignar un rol, menú de la web i opcions per defecte | 06/12/2026 11:38 | (vegeu la PR) | cap (document) |X|
| [T-M01-55c](T-M01-55c.md) | La clau d'accés amb verificació de la persona compta com a doble factor (P-792 B; torn del nucli) | 06/12/2026 11:55 | 1ee2a8cf, d16daa4c | 6 noves, 1 e2e ampliada |X|
| [T-RP-02c](T-RP-02c.md) | Assignar un rol tanca les sessions d'administració del compte (P-330 C; torn del nucli) | 06/12/2026 11:55 | dae36366, 0ebe8e3b | 3 noves, 1 e2e ampliada |X|
| [T-M07-36e](T-M07-36e.md) | La casella «No vull rebre informació d'activitats» a «Crea el compte» i al compte nou amb Google (torn del nucli) | 06/12/2026 11:55 | 540e5ee4 | 6 noves, 2 e2e ampliades |X|
| [T-M07-39](T-M07-39.md) | «Activitats» del menú cap a la llista del 02 i àncora al bloc de títol (decisió 109; carril W) | 06/12/2026 10:40 | 32ed1d8a, b7fc0b77 | 15 noves i 1 e2e |X|
| [T-M08-11](T-M08-11.md) | Gràfics accessibles amb taula alternativa al dashboard (CA-M08-11; carril G) | 06/12/2026 14:34 | 71d7ae5f | 10 noves i 2 e2e ampliades |X|
| [T-M08-11b](T-M08-11b.md) | «Inscripcions per setmana» per mes en els períodes llargs (P-833; carril G) | 06/12/2026 16:58 | 7b2f44ec, ba01d0bb | 8 noves i 1 e2e ampliada |X|
| [decisio-110](decisio-110.md) | Respostes provisionals del propietari del 06/12/2026: fotos, YouTube, excepció de client, benvinguda, lloguer pagat i termini legal | 06/12/2026 18:54 | 51a0bd32 | cap (document) |X|
| [T-M07-23b](T-M07-23b.md) | Vídeo propi per trossos (`Range`, 206 i 416) a `website:media` per a Safari de l'iPhone (P-774; carril V) | 06/12/2026 18:54 | 62c5494c, 3105c88d | 21 noves |X|
| [T-M07-40](T-M07-40.md) | Crèdit de les fotos: «Foto: C.R.I.S.» quan l'autor no se sap i crèdit als blocs d'imatge i de galeria (decisió 110, P-41; carril W) | 06/12/2026 19:24 | 82a26bb3 | 7 noves, 2 adaptades i 2 e2e |X|
| [T-M07-40b](T-M07-40b.md) | Peu de la galeria amb un sol «Fotos: A, B i C» (petició de DISSENY a la revisió de la #670) | 07/12/2026 00:39 | 99e8653c | 2 noves, 1 adaptada i 1 e2e adaptada |X|
| [T-M07-41](T-M07-41.md) | Text per defecte de l'avís de YouTube (decisió 110, P-574; carril W) | 06/12/2026 19:24 | 82a26bb3 | 3 noves i 4 adaptades |X|
| [T-M02-57](T-M07-40.md) | Fotos d'activitats: autor «C.R.I.S.» quan no se sap i l'autor a `PublicPhoto` (decisió 110, P-41; carril W; a l'entrada de la T-M07-40) | 06/12/2026 19:24 | 82a26bb3 | 1 nova, 2 adaptades i 1 e2e |X|
| [T-M07-42](T-M07-42.md) | Excepció de client: només socis actius i qui ha pagat una activitat, un curs o una llicència dins un termini configurable (110, P-710; carril N) | 06/12/2026 19:21 | 6d0e9146 | 15 noves, 1 canviada |X|
| [T-M07-43](T-M07-43.md) | Benvinguda informativa del compte, sense ofertes ni preus (110, P-770; carril N) | 06/12/2026 19:21 | 9dbefeb5 | 5 noves |X|
| [T-M08-15](T-M08-15.md) | Totals aproximats quan un desglossament té grups amagats (P-847, decisió 111; carril D) | 07/12/2026 16:19 | 1c8f6bab, 2dc6313c | 21 noves, 9 canviades i 1 e2e nova |X|
| [T-M02-58](T-M02-58.md) | Fotos de la sortida: el permís de l'autor és per a la web del club i les fotos amb el text antic no es publiquen fins que l'autor ho torna a autoritzar (decisió 111, P-845; carril E) | 07/12/2026 15:24 | 41148bb3 | 7 noves i 1 e2e adaptada |X|
| [T-M02-59](T-M02-59.md) | Fotos: l'autor lligat a una persona de la plataforma (amb la T-M07-45, la part del web) i el crèdit «Foto: C.R.I.S.» en un esborrat RGPD (decisió 111, P-849; carril E) | 07/12/2026 15:32 | 9be26bd8 | 9 noves, 1 adaptada i 1 e2e adaptada |X|
| [T-M02-60](T-M02-60.md) | Fotos de la sortida: «Cal tornar-ho a autoritzar» en lloc de «Falta: text antic» (revisió de DESIGN de la PR #679) | 07/12/2026 21:34 | 1d4688d4 | 1 adaptada i 1 e2e adaptada |X|
| [T-M01-57](T-M01-57.md) | Entrada amb Google al servidor de proves del portàtil (client posat pel propietari; només `deploy/proves` i la guia) | 08/12/2026 01:02 | c40d3a50 | cap de nova |X|
| [T-M08-16](T-M08-16.md) | Un total d'1 a 4 amb un grup amagat surt «menys de 5», mai «≈ 0» (P-870 B, decisió 112; carril A) | 08/12/2026 01:48 | 716cebf5, 4658e3fa | 13 noves, 4 adaptades i 1 e2e nova |X|
| [T-M02-61](T-M02-61.md) | Cercar la persona autora d'una foto: el selector de la T-DX-205 a «Fotos de la sortida», amb «Soc jo» com a drecera, i la cerca de la web (T-M07-47, en part; decisió 112, P-880 B; carril B) | 08/12/2026 03:30 | 9708335b, 726d8a90, a4dfbba1 | 23 noves, 3 adaptades, 1 e2e nova i 2 adaptades |X|
| [T-M07-46](T-M07-46.md) | Portada sense activitats: «Ara no hi ha cap activitat oberta» i l'enllaç al butlletí (CA-M07-04; DISSENY) | 08/12/2026 12:33 | 33dbeb2a | 2 noves i 1 e2e nova |X|
| [P-12c](P-12c.md) | Netejar els comprovants que queden sense pagament: carpeta `comprovants/` i neteja diària dels que no tenen fila i fan més de 24 h (carril C) | 08/12/2026 12:40 | c7abaa64 | 7 noves |X|
| [T-DX-210](T-DX-210.md) | La carpeta `tmp/` de l'arrel, fora de git (galeria de pantalles en local) | 08/12/2026 18:42 | 98e7d940 | cap (configuració de git) |X|
| [T-DX-211](T-DX-211.md) | La P-843 ja és resposta: la ruta web del selector de persones espera només la pantalla de pujada de fotos | 09/12/2026 00:54 | 85e948ae | cap (documentació) |X|
| [T-DX-212](T-DX-212.md) | Edat del convidat: fora la casella «Soc major d'edat», data de naixement obligatòria i estat «massa jove» (P-458) | 14/12/2026 23:24 | 5c390a8d | verifica en verd (9641dfce) |X|
| [T-DX-213](T-DX-213.md) | «Resultats ambientals», la consulta de la junta (P-545): parcial, pàgina, entrada del menú (AC14) i wireframe | 15/12/2026 00:07 | 246759c7 | 91 i `verifica` (1 e2e intermitent) |X|
| [T-DX-214](T-DX-214.md) | Menú: els missatges de contacte bloquejats, només per a qui té WP11 | 15/12/2026 04:40 | a48b204b | menú (55) i `verifica` en verd (bb8f8f2e) |X|
| [T-DX-230](T-DX-230.md) | Botons d'opció dins d'un camp: al costat del text, no pous (P0-7) | 15/12/2026 16:05 | a503212a | e2e nova |X|
| [T-DX-231](T-DX-231.md) | Color dels avisos: fons neutre i barra ambre (P0-8, P-981 A) | 15/12/2026 16:19 | 6def480c | e2e nova |X|
| [T-M02-62](T-M02-62.md) | Cerca de la persona autora: límit per compte i hora (ajust, 30), registre de cerques sense el text i POST amb CSRF (P-895, decisió 113; carril B) | 08/12/2026 12:36 | 1550da38 | 6 noves, 13 adaptades, 1 e2e nova i 1 adaptada |X|
| [T-M00-16](T-M00-16.md) | Una carpeta privada per a cada tipus que es desa dins d'una transacció (despeses, titulacions, fotos de l'entorn, factures emeses), neteja dels orfes a cada carpeta i migració dels de l'arrel (P-900 B, decisió 114; carril B) | 09/12/2026 00:05 | d5049a5c | 8 noves (14 casos) i 7 adaptades |X|
| [decisio-115](decisio-115.md) | Respostes del propietari del 14/12/2026: el club no té gestoria, conservació de dades, «qui pot…» i opcions per defecte confirmades | 14/12/2026 23:40 | 1bf91be2 | cap (document) |X|
| [decisio-117](decisio-117.md) | Respostes del propietari del 15/12/2026 a l'auditoria del disseny: P-980 a P-993 (A), «aplica» al pla P0-P2 i repartiment entre sessions | 15/12/2026 15:25 | 5fcaba12 | cap (document) |X|
| [T-DX-220](T-DX-220.md) | Auditoria completa del disseny: 786 pantalles, 6 causes de fons, 18 errors de funcionament i el pla P0-P2 (P-980 a P-993) | 15/12/2026 00:14 | 69ffef14 | cap (documentació) |X|
| [T-M02-31](T-M02-31.md) | Importació de titulacions des de Cluber: previsualització, a revisar, sense duplicats i apagada per configuració (P-945) | 15/12/2026 04:08 | 3d05968e | (vegeu la PR) |X|
| [T-M07-48](T-M07-48.md) | Conservació dels missatges de contacte (actius, bloquejats i anonimitzats) i termini dels registres econòmics com a ajust (decisió 115; carril B) | 14/12/2026 23:56 | 135ce2ee | 10 noves i 1 e2e nova |X|
| [T-M02-63](T-M02-63.md) | Data de naixement obligatòria a la inscripció del no soci i a la presencial, i edat contra l'edat mínima de l'activitat; fora «Soc major d'edat» (P-458, decisió 115; carril C) | 14/12/2026 23:59 | 271e0127 | 15231 |X|
| [T-M01-16b](T-M01-16b.md) | Textos legals: versió de la junta revisada contra l'RGPD (art. 13 i 14) i la LSSI (art. 21 i 22), publicada com a versió nova (decisió 115; carril D) | 15/12/2026 07:53 | 8fa80e8d | 19 noves i 1 e2e nova |X|
| [T-M02-64](T-M02-64.md) | Resultats ambientals per consultar a l'administració, amb AC14 «Cons.»; els documents de recerca, pendents del nucli (P-545, decisió 115; carril C) | 15/12/2026 00:08 | 1a95c581 | 15228 |X|
| [T-M01-58](T-M01-58.md) | Canviar el ple dret i l'edat mínima d'un tipus amb socis: resum dels afectats, nota i registre; cap soci reescrit (P-375, decisió 115; P-950 nova; carril F) | 15/12/2026 00:06 | 8ed61d2b | 8 noves, 2 adaptades, 1 e2e nova |X|
| [T-M00-17](T-M00-17.md) | Domini del correu: cris@cris1954.cat (decisió 116; P-955 i P-956 noves; carril G) | 15/12/2026 09:46 | 2e85b24a | 5 noves i 4 adaptades |X|
| [T-M09-27-e2e](T-M09-27-e2e.md) | Prova e2e intermitent de la foto xifrada d'una despesa: «PNG» podia sortir per atzar al xifrat | 15/12/2026 10:10 | (vegeu la PR) | — |X|
| [T-DX-223](T-DX-223.md) | Falsa «sessió caducada» quan un soci obre l'administració (auditoria P0-3, F4) | 15/12/2026 15:50 | cad02bc1 | 1 nova; 2 e2e |X|
| [T-DX-221](T-DX-221.md) | Canvi de tipus sense bucle: amb el canvi aprovat, el suplement amb el venciment i un sol «Paga ara» (auditoria P0-1, F1) | 15/12/2026 16:04 | 96a9f31b | 88 unitàries (5 noves) i 2 e2e (1 nova) |X|
| [T-DX-222](T-DX-222.md) | Inici del soci: un sol estat i un sol «Paga ara» (auditoria P0-2, F2 i F11) | 15/12/2026 16:04 | 675d9a22 | 6 noves, 2 adaptades; 1 e2e adaptada |X|
| [T-DX-225](T-DX-225.md) | Les pàgines de compte i de convidat porten a l'inici qui ja ha entrat (auditoria P1-7, F13) | 15/12/2026 16:13 | a3be67f4 | 17 noves; 3 e2e |X|
| [T-DX-224a](T-DX-224a.md) | Estats del soci, primera part: el pas a simpatitzant amb la baixa demanada, les quotes retornades (sense «Paga ara»), «La teva baixa» i el canvi pendent (auditoria P1-6; F6, F10) | 15/12/2026 16:15 | a9e04091 | 263 unitàries (7 noves) i 22 e2e |X|
| [T-M02-64-nucli](T-M02-64-nucli.md) | Documents de recerca a «Resultats ambientals» (P-545) i l'Administrador per defecte a la P-386 i la P-504 (decisió 115; P-922 nova; carril H) | 15/12/2026 15:50 | 802ab97e, 7d800063 | 15 noves, 3 adaptades, 1 e2e nova |X|
| [T-M02-31-nucli](T-M02-31-nucli.md) | Lot i «desfer» de la importació de titulacions de Cluber (P-445; P-923 nova; carril H) | 15/12/2026 16:18 | cb12f1c0, b70f3b60 | 6 noves, 1 e2e ampliada |X|
| [T-DX-220-P1-2a](T-DX-220-P1-2a.md) | Ajustos sense codis: els 11 ajustos sense nom al catàleg sense cel·les noves, la clau dins de «Detalls tècnics», opcions en català com a dada, els dos ajustos de la P0-5 i els textos de cancel·lació (auditoria P1-2a, F14; P-992, P-982 i P-988) | 15/12/2026 21:55 | f2c0322c | 5 noves; 1 e2e |X|
| [T-DX-220-P0-5](T-DX-220-P0-5.md) | Pagament amb targeta que no es confirma: «a revisar» passats els minuts de l'ajust, avís al tresorer i «No tornis a pagar», darrere de l'interruptor apagat (auditoria P0-5, F3; P-982 A, decisió 117) | 15/12/2026 23:59 | 1d662c93 | 18 noves; 1 e2e |X|
| [T-DX-224b](T-DX-224b.md) | Estats del soci, segona part: «La meva llicència» llegeix el registre mínim, com l'inici, i sense oferta no té la targeta buida; «Titulacions» amb una acció a l'estat buit (auditoria P1-6; F9) | 15/12/2026 17:00 | 46cab780 | 557 unitàries (3 noves) i 13 e2e |X|
| [T-DX-228](T-DX-228.md) | Terminis: el total és la quota més el recàrrec i l'ajust de l'import total deixa de comptar; l'interruptor continua apagat (auditoria F15; P-991, opció A) | 15/12/2026 17:27 | 1e41b26e | 2857 unitàries (4 noves) i 16 e2e |X|
| [T-DX-260](T-DX-260.md) | Recàrrec dels terminis a 6 € (90 + 6 = 96 €), només si no s'ha editat; els terminis continuen apagats (P-998, opció A, provisional) | 15/12/2026 21:35 | 11b9f7b4 | 2981 unitàries i 8 e2e |X|
| [T-DX-226](T-DX-226.md) | Avís legal i política de galetes d'aquesta plataforma, en esborrany (auditoria P1-11; P-996 nova) | 15/12/2026 16:20 | c8377b85 | 7 noves |X|
| [T-DX-226b](T-DX-226b.md) | Formació sense cartells ni índex repetits i galeria sense text alternatiu com a títol ni desbordament (auditoria P1-11) | 15/12/2026 16:45 | 0b149f5c | 5 noves, 1 adaptada |X|
| [T-DX-232](T-DX-232.md) | Paleta del tema clar: targetes més clares que el fons i planes (P1-1, P-980 A, decisió 118) | 15/12/2026 16:50 | 9162c55b | e2e nova |X|
| [T-DX-233](T-DX-233.md) | Carnet: enllaços, secció «Desa'l o imprimeix-lo» i un sol «Mostra el QR» (P1-4) | 15/12/2026 16:40 | 41ef04b7 | e2e nova |X|
| [T-DX-234](T-DX-234.md) | Taula apilada al mòbil: un interval de dates es llegeix junt (P1-8) | 15/12/2026 17:05 | 0cce50bb | e2e nova |X|
| [T-DX-235](T-DX-235.md) | Zona de la capçalera a la web pública i 404 «No existeix o no hi tens accés» (P1-9, P-990 A) | 15/12/2026 17:05 | 42a4a28a | unitària i e2e |X|
| [T-DX-236](T-DX-236.md) | Menú d'administració: l'entrada d'on s'obre cada pantalla, «Textos legals» i «Configuració» (P1-10) | 15/12/2026 17:20 | 15436178 | unitàries i e2e |X|
| [T-DX-237](T-DX-237.md) | Botó de perill per a la baixa i per esborrar el compte (P1-13) | 15/12/2026 17:30 | cb1968b4 | e2e nova |X|
| [T-DX-238](T-DX-238.md) | Navegació del soci: una sola llista, «Més» en cinc grups i l'ajuda al menú (P1-3) | 15/12/2026 18:30 | cf0044a0 | 4 unitàries noves, e2e nova |X|
| [T-DX-239](T-DX-239.md) | El meu perfil sense la columna d'ajuda (P1-3, P-985 A) | 15/12/2026 19:05 | e7e7d654 | e2e nova |X|
| [T-DX-240](T-DX-240.md) | Sense relleu: botons, camps i selectors plans (CF1b, decisió 118) | 15/12/2026 19:40 | d2470ad1 | e2e nova |X|
| [T-DX-241](T-DX-241.md) | Pestanyes del dashboard al mòbil, en files (auditoria P2) | 15/12/2026 20:10 | 93b88668 | e2e adaptada |X|
| [T-DX-242](T-DX-242.md) | Dashboard: «Què vol dir?» plegat (auditoria P2) | 15/12/2026 20:30 | d14a0a24 | e2e adaptada |X|
| [T-DX-243](T-DX-243.md) | Web pública: paraules llargues que no desborden (auditoria P2) | 15/12/2026 21:00 | a026fc3a | e2e nova |X|
| [T-DX-244](T-DX-244.md) | Capçalera pública: «Fes-te soci» i «Entra» (auditoria P2) | 15/12/2026 21:40 | b75ce84c | 5 unitàries, e2e nova |X|
| [T-DX-227a](T-DX-227a.md) | Carnet nou amb avís i doble confirmació (decisió 119, punts 1 i 2; auditoria P1-12) | 15/12/2026 16:56 | dae784d9 | 4 noves, 2 adaptades; 1 e2e adaptada |X|
| [P0-4](P0-4.md) | Requisits a la fitxa abans d'inscriure's i cap entrada a una activitat tancada (auditoria de disseny F12 i 5f; P-987 A; T-DX-220; carril B1) | 15/12/2026 16:04 | 4079f61a | 5 noves, 1 e2e nova |X|
| [P0-6a (T-DX-220)](T-DX-220-P0-6a.md) | Safata «Per revisar» a l'inici de l'administració: comptadors dels pagaments, les notificacions, les transferències sense rebut i els retornats, cadascun amb el seu permís (auditoria F5; P-983 = A) | 15/12/2026 22:06 | 54caf55a | 15147 unitàries (3 noves) i 2 e2e |X|
| [P0-6b (T-DX-220)](T-DX-220-P0-6b.md) | Revisar un pagament: esperat i notificat, «Marca com a pagat» (M14) o «Marca com a fallit»; sense M14, «Això ho fa el tresorer» (auditoria F5; P-935 nova) | 15/12/2026 22:40 | 29b7f7ae | 5 unitàries noves i 1 e2e nova |X|
| [T-DX-220-F8](T-DX-220-F8.md) | «Com pago la quota» amb un mandat que no és actiu diu el mètode del servei, no «Ara pagues per domiciliació» (auditoria P1-6; F8) | 15/12/2026 23:40 | 2140976b | 62 unitàries (3 noves) i 1 e2e |X|
| [P2 llegenda](P2-llegenda-consentiment.md) | La casella del consentiment sense «(versió N)» i les llegendes públiques en text pla (auditoria T-DX-220, P2) | 16/12/2026 00:15 | 19af3fca | 1 nova, 1 e2e adaptada |X|
| [P1-5a activitats públiques](P1-5a-activitats-publiques.md) | /activitats/ amb el filtre «Tipus» igual que la xip i «Places lliures»; la fitxa amb «Queden N de M places», sense «Curs · Curs» i un sol nom per al programa (auditoria T-DX-220, P1-5; P-988 A) | 16/12/2026 00:33 | e17f1eed | 6 unitàries noves, 1 e2e adaptada |X|
| [P1-2b codis fora](P1-2b-codis-fora.md) | Dashboard, pagaments, remeses i registre sense codis interns ni valors tècnics: accions en paraules, Sí/No, proveïdor en català (auditoria T-DX-220, P1-2b, 1a part) | 16/12/2026 01:01 | 7d479927 | 6 unitàries i 2 e2e noves, 3 adaptades |X|
| [P2 dashboard](P2-dashboard.md) | Dashboard: /gestio/dashboard/general/ porta a /gestio/dashboard/, «Què vol dir?» plegat, «Inscripcions per mes» amb una sola línia si tot és amagat (F16), missatges de contacte enllaçats a la safata i saldos negatius en text (auditoria T-DX-220, P2) | 16/12/2026 01:42 | c348096c | 8 unitàries i 1 e2e noves, 5 adaptades |X|
| [P2 carril B](P2-carril-b.md) | Conciliació amb fitxes que filtren, línia de permís i proveïdors amb nom; moviments amb «Acció» pròpia; estat del projecte en insígnia (auditoria T-DX-220, P2) | 16/12/2026 01:59 | 0737557e | 10 unitàries i 2 e2e noves, 3 adaptades |X|
| [T-DX-262](T-DX-262.md) | Llavor: cada escenari dels diners (remesa, retorns, mandat caducat i revocat) amb un soci inventat propi; els socis de la revisió es queden en el seu estat (auditoria F18, P2 «Llavor») | 16/12/2026 01:58 | 8bf59392 | 141 (1 nova, 1 adaptada) i 1 e2e |X|
| [P2-cf3d-opcio-buida](P2-cf3d-opcio-buida.md) | Opció buida dels desplegables: «Tria…» o «Cap», mai «---------», en un sol lloc (auditoria CF3d, T-DX-220) | 16/12/2026 04:41 | 8ec96d3a | 3 noves i 1 e2e nova |X|
| [T-DX-245](T-DX-245.md) | «Tria un fitxer» en català a la importació de Cluber, a tres pantalles de tresoreria i pagaments i a dues en construcció (auditoria P2, CF3d) | 15/12/2026 20:20 | 4a7d8a5b | e2e nova |X|
| [T-DX-246](T-DX-246.md) | Mostrari: els blocs de la web i el selector de persones, a part de les pantalles en construcció (auditoria P2) | 15/12/2026 20:45 | 24b924d4 | 6 unitàries i e2e nova |X|
| [T-DX-247](T-DX-247.md) | Projectes en una taula amb estat, responsable i darrera actualització; Vistazo retirat (auditoria P2) | 15/12/2026 20:55 | 1bc4a042 | e2e nova |X|
| [T-DX-248](T-DX-248.md) | Pantalles en construcció: el principal es veu principal; avaries sense metatext i publicar amb les comprovacions al costat del botó (auditoria P2) | 15/12/2026 21:00 | b292991d | e2e nova |X|
| [T-DX-249](T-DX-249.md) | Solapas: la tira de les fitxes obertes, només a les fitxes (auditoria P2) | 15/12/2026 21:15 | 7fde4a9d | e2e nova |X|
| [T-DX-250](T-DX-250.md) | Matriu de permisos a tota l'amplada, sense targeta i, al mòbil, en graella (auditoria P2) | 15/12/2026 21:35 | 394eee91 | e2e nova |X|
| [T-DX-251](T-DX-251.md) | Fer-se soci, contacte i butlletí a l'amplada de l'entrada (auditoria P2) | 15/12/2026 22:00 | 936c9bd2 | e2e nova |X|
| [T-DX-252](T-DX-252.md) | Activitats guardades sense la cinta daurada ni el fons gris (auditoria P2) | 15/12/2026 22:24 | 9044ab8e | e2e nova |X|
| [T-DX-253](T-DX-253.md) | Signatures de correu sense «Veure el codi» (auditoria P2) | 15/12/2026 22:43 | a0a96836 | e2e nova |X|
| [T-DX-254](T-DX-254.md) | Social: l'avatar sense «llavor a l'atzar» i el triat dit amb text (auditoria P2) | 15/12/2026 22:35 | 0e102b29 | e2e nova |X|
| [T-DX-255](T-DX-255.md) | Xats a la superfície estàndard, sense la drecera al mòbil i amb el comptador quadrat (auditoria P2) | 15/12/2026 22:40 | 5914d9da | e2e nova |X|
| [T-DX-256](T-DX-256.md) | Reassignar sessions a dos terços i un terç, sense hores partides (auditoria P2) | 15/12/2026 22:46 | 7392fdf7 | e2e nova |X|
| [T-DX-257](T-DX-257.md) | Fotos, una pantalla d'administració amb el detall plegat (auditoria P2) | 15/12/2026 23:33 | dd6812ab | e2e nova |X|
| [T-DX-258](T-DX-258.md) | Calendari d'un dia amb un títol concret i els noms sota la franja al mòbil (auditoria P2) | 15/12/2026 23:00 | e2d508d8 | e2e nova |X|
| [T-DX-259](T-DX-259.md) | Factures sense formulari mentre la facturació és desactivada (auditoria P2) | 15/12/2026 23:00 | d3ccc722 | e2e nova |X|
| [T-DX-300](T-DX-300.md) | Finances per àmbit, la taula primer i l'anell plegat (auditoria P2) | 15/12/2026 23:33 | 5ebf8c4f | e2e nova |X|
| [T-DX-301](T-DX-301.md) | Pendents per antiguitat, una fila per càrrec i els trams com a filtre (auditoria P2) | 15/12/2026 23:03 | 6fd80a16 | e2e nova |X|
| [T-DX-302](T-DX-302.md) | Una sola safata d'avisos i novetats, amb un sol botó principal (auditoria P2) | 15/12/2026 23:34 | a02476bf | e2e nova |X|
| [T-DX-303](T-DX-303.md) | Índex de les pantalles en construcció amb la capçalera comuna (auditoria P2) | 15/12/2026 23:11 | 69b29f9a | e2e nova |X|
| [T-DX-304](T-DX-304.md) | El calendari, una agenda per dies també a l'escriptori (auditoria P2) | 15/12/2026 23:13 | 7944e08a | e2e nova |X|
| [T-DX-305](T-DX-305.md) | Famílies de pantalla al sistema de disseny (auditoria CF6) | 15/12/2026 22:37 | d6140816 | prova nova |X|
| [T-DX-229](T-DX-229.md) | Un soci exempt de quota per edat no passa a ple dret, darrere d'un interruptor apagat, i «Les meves factures» diu on és el rebut amb un text editable; catàleg AJ01-13 i 14 i `core/0102` (auditoria F7; P-993 i P-989, opció A) | 15/12/2026 17:57 | 7cc661e0 | 7121 unitàries (6 noves) i 15 e2e |X|
| [P1-5b cancel·lació](P1-5b-cancellacio.md) | La fitxa pública diu la política de cancel·lació del tipus (P-988 A) | 16/12/2026 07:08 | e33967df | 4 noves; 1 e2e ampliada |X|
| [P2 mandat](P2-mandat-sense-configuracio.md) | El mandat no explica al soci la configuració del club que falta | 16/12/2026 07:15 | cc8142c2 | 1 adaptada; 1 e2e adaptada |X|
| [P1-2b permisos](P1-2b-codis-permisos.md) | La matriu de permisos i «Qui edita» sense codis interns | 16/12/2026 07:27 | 556a2698 | 2 noves; 1 e2e adaptada |X|
| [T-DX-306](T-DX-306.md) | «Documents de recerca» al menú d'administració, només amb AC14 d'edició (P-545) | 16/12/2026 03:51 | ed59be26 | e2e nova |X|
| [T-DX-307](T-DX-307.md) | «Tria un fitxer» a la importació de titulacions i al document de recerca; desfer, botó de perill (CF3d) | 16/12/2026 04:25 | 54d3b0e1 | e2e nova |X|
| [T-DX-227b](T-DX-227b.md) | Número de carnet i carnet físic darrere d'un interruptor apagat (decisió 119, punts 3 a 7) | 15/12/2026 17:10 | 0393b648 | 16 noves |X|
| [T-DX-261](T-DX-261.md) | L'inici del soci no posa «Paga ara» a un càrrec amb una targeta sense confirmar i diu «No tornis a pagar», darrere de l'interruptor apagat de la P-982 (auditoria F3, P0-5) | 16/12/2026 07:06 | 81c381aa | 39 unitàries (3 noves) i 3 e2e |X|
| [decisio-120](decisio-120.md) | Respostes del propietari del 16/12/2026: tauler (17 preguntes), PR de regles #808, creditor com a ajust (121), 108.1 es manté (P-995), P-997 nova i tasques T-DX-264 a 267 | 16/12/2026 15:46 | d51e2fc5 | cap (document) |X|
| [T-DX-264](T-DX-264.md) | El butlletí acceptat a l'alta demana la doble confirmació en aprovar-la, darrere de `website.newsletter_enabled` (apagat; P-994 A, decisió 120, auditoria F17) | 16/12/2026 15:55 | 4fc9a55a | 9 unitàries (8 noves) |X|
| [T-DX-263](T-DX-263.md) | L'identificador de creditor és un ajust d'«Ajustos»; buit, la variable d'entorn (decisió 121, RN-M05a-04) | 16/12/2026 15:47 | 9dd81927 | 15 noves |X|
| [T-DX-265](T-DX-265.md) | L'avís de l'RGPD, art. 14 (responsable i enllaç a la política, text editable), al primer correu d'una persona donada d'alta o inscrita per una altra, i la política de privacitat pública (P-944 B, decisió 120) | 16/12/2026 16:20 | 6f99187d | 14 unitàries noves |X|
| [T-DX-269](T-DX-269.md) | La carpeta temporal dels fitxers de les proves s'esborra en acabar (n'havien quedat 33 GB i el disc es va omplir) | 16/12/2026 17:52 | 6f0e9e29 | 1 nova |X|
| [T-DX-268](T-DX-268.md) | La remesa no surt si un mandat té un altre identificador de creditor (D2, P-1000; decisió 121) | 16/12/2026 18:06 | 0ee3f164 | 2 noves |X|
| [T-MIL-B1](T-MIL-B1.md) | La safata «Per revisar» amaga els comptadors a 0 i els intents «a revisar» de «Tots els intents» porten el botó «Revisa» | 16/12/2026 22:30 |X| 3 noves | [A comprovar] |
| [MILLORES-A1](MILLORES-A1.md) | Les pantalles d'entrada no pinten cap menú i qui ja ha entrat a la mateixa àrea va al seu inici | 16/12/2026 22:35 | bf9d63a2 | 10 noves |X|
| [MIL-C1](MIL-C1.md) | Catàleg: la pàgina diu quin és «l'ajust general» dels requisits i enllaça la seva fitxa | 16/12/2026 22:40 | 389f1cc6 | 2 noves |X|
| [MIL-C2](MIL-C2.md) | Participants: el nom enllaça la fitxa del soci, només amb el permís de la llista de socis | 16/12/2026 22:40 | e79d4b59 | 1 nova |X|
| [MIL-C3](MIL-C3.md) | Activitat: el títol, si queda buit, es fa amb el nivell i el lloc | 16/12/2026 22:40 | a05603f2 | 3 noves |X|
| [MILLORES-A2](MILLORES-A2.md) | «Què has de fer ara» a l'inici del soci: cada fila és un sol enllaç amb «Paga ara →» o «Ves-hi →» a la dreta | 16/12/2026 23:20 | 2df37703 | 4 noves |X|
| [MIL-C4a](MIL-C4a.md) | Dades de demostració riques (1/2): més socis en cada estat, persones que no són sòcies, catàleg, llocs i titulacions | 16/12/2026 22:40 | 44d1c1ab | 1 nova (i les 35 del seed, en verd) |X|
| [MILLORES-E](MILLORES-E.md) | Cap menú a les pantalles d'entrada per correu, de recuperació, d'invitació i de crear el compte | 17/12/2026 |X| 24 noves | [A comprovar] |
