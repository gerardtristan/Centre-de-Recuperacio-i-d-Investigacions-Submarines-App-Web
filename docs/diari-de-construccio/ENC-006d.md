# ENC-006d · Llista de lloguer per centre

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 00:02 | 01e75af3 | 4 unitàries noves, 1 e2e nova | [A comprovar] |

**En tres línies:** la llista de lloguer (T-M03-10) es generava pels serveis, però cap pantalla la mostrava. Ara, des del material dels participants d'una activitat, «Llista de lloguer» porta als centres amb lloguers: es genera la llista de cada un, s'imprimeix, se'n descarrega el CSV i es marca enviada.

## Què s'ha fet
- Vista `apps/equipment/views_rentals.py` i plantilla `templates/equipment/rental_list.html`: els centres amb lloguers vius, «Genera la llista: <centre>», la llista per tipus i talla, «Imprimeix», «Descarrega el CSV» i les llistes generades amb «Marca-la enviada».
- Enllaç «Llista de lloguer» a la pantalla del material dels participants (ENC-006 b), només amb MT9. Al menú, la pantalla marca «Material dels participants», d'on s'obre.
- Detall: [encàrrec ENC-006](../funcionalitats/encarrecs.md#enc-006), punt (d), i [M03](../planning.md#M03).

## Decisions i perquè
- **Veure no genera:** cada llista generada deixa una fila (empremta, qui i quan) i una entrada al registre; per això només «Genera la llista» i «Descarrega el CSV» (POST) en generen una, mai obrir la pàgina.
- **Cap nom ni cap preu:** les referències són el número d'inscripció i les inicials (RN-M03-18, S-M03-04 [A validar]); la llista és el que el centre ha de preparar.
- **CSV protegit contra fórmules:** el de `rentals.to_csv`, que ja ho feia; no té cap import.
- **Impressió del navegador:** el botó i `imprimeix.js` dels informes; les seccions que no són la llista porten `no-imprimeix`.
- **El càrrec del lloguer continua apagat (P-531):** aquesta pantalla no el toca.

## Problemes trobats
- Chromium avorta la navegació que acaba en una descàrrega (`net::ERR_ABORTED`): la prova al navegador declara la descàrrega amb `page_checks.expect_download`, com la de les remeses.

## Com se sap que funciona
- Primer la prova que falla: `test_rental_views.py` fallava (la ruta no existia).
- Proves de generar (sense noms), del CSV, de marcar-la enviada i de la segona vegada (ho diu), de l'instructor (només a les seves activitats) i de «no trobat» sense MT9 (secretaria i junta), també el CSV.
- E2e `test_the_keeper_prints_the_rental_list` a 1280, 390 i 320 px, amb la descàrrega del CSV.

## Evidències
- Captura: `captures/2026-12-21_0002_ENC-006d_llista-lloguer-1280.png` i `-390.png`
  *21/12/2026 00:02 (Europa/Madrid) · local, dades inventades · commit 01e75af3*
