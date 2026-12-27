# ENC-137 (b) · Qui no és soci es diu «no soci»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 21:00 | 0019f154 | 248 unitàries i 104 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** la plataforma torna a dir clarament qui no és soci: «Preu no soci», «Oberta a no socis», «Recàrrec de no soci» i el llistat «No socis». «Usuari» és qualsevol que té compte, socis inclosos.

## Què s'ha fet
- Desfets els textos de l'ENC-137 a plantilles, formularis, menú, vistes i serveis.
- El llistat de «Persones sense fitxa de soci» es diu «No socis».
- Regla del [lot C](../plans/millores-2026-12/lot-c.md) canviada, també per a l'ENC-138.

## Decisions i perquè
[Decisió 136](../decisions/136-qui-no-es-soci-es-diu-no-soci.md): del preu i del que es pot fer depèn si s'és soci, i la persona ho ha de saber.

## Com se sap que funciona
- Una prova falla si torna «Preu general», «Recàrrec general» o «Oberta a usuaris».

## Captures
![«No socis», 1280 px](captures/2026-12-27_2100_ENC-137b_nosocis-1280.png)
![«No socis», 390 px](captures/2026-12-27_2100_ENC-137b_nosocis-390.png)
![Preus de llicència, 1280 px](captures/2026-12-27_2100_ENC-137b_preus-1280.png)
![Preus de llicència, 390 px](captures/2026-12-27_2100_ENC-137b_preus-390.png)

*27/12/2026 21:00 (Europa/Madrid) · local, dades inventades · commit 0019f154*
