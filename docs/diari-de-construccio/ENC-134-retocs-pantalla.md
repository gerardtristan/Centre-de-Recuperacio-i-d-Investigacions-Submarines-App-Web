# ENC-162, 153, 157, 169 i 177 · Retocs de la revisió de PILOT

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 21:16 | a902fdbbe | web, vistes prèvies, finestres i editor al navegador (1604), en local | [A comprovar] |

**En tres línies:** la nansa per arrossegar ja no tapa el text, la cerca fa lliscar la marca de la fila activa, i la comparació enllaça els recursos ja fets. Les finestres ja demanen abans de perdre un desplegable o una casella.

## Què s'ha fet
- La nansa d'un bloc, a la cantonada de fora.
- Cerca global: la marca llisca fins a la fila triada (Teletipo).
- Comparació (ENC-157): al final, els recursos d'encàrrecs ja fets, amb la mostra o, des de l'administració, l'enllaç.
- Editor: «Desat fa un moment».
- Finestres (ENC-169): qualsevol canvi (també desplegables, caselles i el que el servidor torna a pintar) fa demanar abans de tancar.
- Prova: estirar la vora de la vista prèvia amb el ratolí i el moviment reduït (ENC-177).

## Decisions i perquè
El gest de Solapas (la pestanya oberta creix) xoca amb les pestanyes iguals de l'ENC-155: queda a la P-1420. Quatre gestos de la taula de recursos no estan fets (resum que s'omple, dreceres que s'aparten, vol i costura al calendari): la comparació diu el que les pantalles fan avui i la tria és a la P-1421.

## Seguretat i privacitat
Les adreces de l'administració només surten a la comparació oberta des de l'administració; hi ha una prova. Cap canvi a models, serveis ni permisos.

## Captures
Després: [els recursos ja fets, a la comparació](captures/2026-12-30_2116_ENC-134_comparacio-390.png), [la marca de la cerca](captures/2026-12-30_2116_ENC-134_cerca-390.png) i [la nansa fora del text](captures/2026-12-30_2116_ENC-134_nansa-390.png).

## Per al catàleg
- A les finestres de confirmació, Esc ja no tanca sense preguntar si s'ha marcat una casella o triat d'un desplegable.
