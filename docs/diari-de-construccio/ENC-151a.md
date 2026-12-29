# ENC-151 (a) · Un preu d'ús per al material del club

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 20:02 | ec68b795, 48b37365 | 196 unitàries i 1 de navegador (les dels fitxers tocats i les de la demostració) | [A comprovar] |

**En tres línies:** a cada tipus de material, a més del que costa al club, ara s'hi pot posar el que en pagaria el participant cada dia, de soci i de no soci. De moment no es cobra res i cap participant no ho veu. Els preus els ha d'aprovar la junta.

## Què s'ha fet
- **Els preus, a la mateixa pantalla que el cost d'ús.** Es canvien junts o per separat, amb data d'entrada en vigor i motiu. El canvi va al registre i avisa el tresorer i la junta.
- **«Sense preu» no és «Gratuït».** El primer vol dir que encara no s'ha decidit; el segon, que s'ha decidit que són 0 €. Es veu a la taula, i «Treu-li el preu» torna a deixar un tipus sense preu.
- **Una sola funció diu el preu d'una peça** (`assignments.club_price`): els dies de l'assignació pel preu de soci o de no soci, com el de la inscripció, amb la versió vigent el primer dia de l'activitat.
- **Les dades de demostració** tenen un cost inventat a cada tipus i un preu a onze dels catorze.

Encàrrec: [ENC-151](../plans/millores-2026-12/lot-f.md#enc-151), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md).

## Decisions i perquè
- **El preu és per dia,** com el cost d'ús ([P-1370](../decisions/pendents.md)): l'encàrrec no ho diu.
- **Cap permís nou:** veu els preus qui ja veia el cost, i els canvia qui ja el canviava.
- **O tots dos preus o cap:** així no hi ha cap cas a mitges per interpretar.

## Problemes trobats
**El marge real de la demostració baixa.** Fins ara el material del club hi costava zero. Ara resta 374,00 € a la C01, 365,50 € a la C04, 17,00 € a cada una de la S11, la S20, la S24 i la S28, i 5,00 € a la S29. Només és la demostració, i va en un commit a part.

## Seguretat i privacitat
Cap dada personal. Sense el permís d'editar, el formulari no surt i el servidor respon «no trobat».

## Com se sap que funciona
`test_preu_us_enc151.py`: les versions, el dia exacte en què canvia el preu, de soci i de no soci, un, dos o cap preu, i que un canvi amb un error no desa res. `test_demo_year.py` comprova els costos de la demostració.

## Què queda
El càrrec al participant (segona part), canviar costos i preus en bloc, i que el participant accepti un preu que puja.

## Captures
![Cost i preu d'ús, 1280 px](captures/2026-12-29_2002_ENC-151a_preu-us-1280.png)
![Cost i preu d'ús, 390 px](captures/2026-12-29_2002_ENC-151a_preu-us-390.png)

*29/12/2026 20:02 (Europa/Madrid) · local, dades inventades · commit ec68b795*
