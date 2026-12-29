# ENC-144 · Inscripció presencial: l'edat de qui ja té fitxa i AC5 per a «les seves activitats»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 07:00 | c1406b1b | 7.872 unitàries i 4 de navegador (les dels fitxers tocats) | [A comprovar] |
| 29/12/2026 08:15 | 5a1955d5 (segona revisió) | 6.346 unitàries i 4 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** al taulell es podia inscriure un no soci que ja tenia fitxa sense mirar-ne l'edat. Ara es comprova com des del web i, si no en sabem la data de naixement, es demana. A més, el permís d'inscriure presencialment es pot donar només per a les activitats de què un és responsable.

## Què s'ha fet
- **L'edat mínima val també per a qui ja té fitxa i no és soci.** Si no hi arriba, el taulell diu l'edat mínima i no l'inscriu.
- **Si no té data de naixement, es demana** al pas de persona. Es desa a la seva fitxa en confirmar, no abans. Si té menys de 14 anys, llavors demana el representant.
- **A un soci no se li demana res de nou**, i en una activitat només per a socis tampoc no es demana cap dada a qui no ho és.
- **El permís AC5 admet l'abast «les seves activitats».** Cap rol no canvia: tots el tenen com el tenien.
- **Cancel·lar una inscripció i respondre una plaça oferta** també miren de quina activitat és. Abans només miraven si es tenia el permís.

Regla: [RN-M02-35](../planning.md#M02-7-regles). Encàrrec: [ENC-144](../plans/millores-2026-12/lot-e.md#enc-144), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md). Continua l'[entrada anterior](ENC-144b.md).

## Decisions i perquè
- **La regla és al servei**, no a la pantalla: qualsevol via del taulell la compleix.
- **Sense migració.** L'abast és una opció nova del catàleg; les cel·les desades no canvien.

## Problemes trobats
- **L'error ja hi era abans dels passos.** Amb els requisits en mode «avís», l'activitat avisava de l'edat però deixava passar.
- **Obrir l'abast destapava un forat:** tres serveis no miraven l'activitat. S'han arreglat aquí, amb la prova abans.
- **Quatre proves de la invitació van fallar** perquè inscrivien al taulell algú sense data de naixement. Ara en porten una: és la regla nova.
- **Queda un avís massa ampli.** Quan s'anul·la un pagament a mà d'una inscripció, l'avís va a tothom que té AC5, també a qui només el té per a les seves activitats. Diu el títol de l'activitat i cap nom.

## Arreglos després de la segona revisió
De cada un, primer la prova que fallava.

- **El resum diu el que es desarà.** Surt de la inscripció assajada, no del que s'ha escrit. Si es corregeix la data i la persona ja no té menys de 14 anys, el representant desapareix de l'esborrany i del resum.
- **La data de la fitxa mana.** Si una altra petició n'ha desat una mentrestant, no es trepitja i el resum ensenya aquella.
- **L'activitat es bloqueja sempre abans que la persona**, també en la inscripció des del compte, que ho feia al revés. Així dues inscripcions alhora de la mateixa persona no s'encallen.
- **Un intent fora de l'abast queda al registre.** Quatre serveis el desfeien amb la seva pròpia transacció: inscriure, acceptar i refusar una plaça, i registrar el representant.
- **Queda pendent un enllaç.** Qui té AC5 només per a les seves activitats i no té AC7 no pot arribar al taulell: el botó és a la fitxa de l'activitat.

## Com se sap que funciona
A `test_inscripcio_per_passos_enc144.py`: la data obligatòria, l'edat mínima, el representant amb la data nova, el soci que no la necessita i l'abast d'AC5 a la pantalla i als serveis. Cada comportament nou té una prova que va fallar abans de l'arreglo.

## Evidències
![Data de naixement, 1280 px](captures/2026-12-29_0658_ENC-144c_persona-data-1280.png)
![Data de naixement, 390 px](captures/2026-12-29_0658_ENC-144c_persona-data-390.png)

*29/12/2026 06:58 (Europa/Madrid) · local, dades inventades · commit c1406b1b*

Sortida de proves · commit c1406b1b · executada el 29/12/2026 en local (PostgreSQL 16):
```
7868 passed, 4 failed   (activitats, permisos i les que hi tenen a veure)
62 passed     (les tres peces de la inscripció, ja amb les 4 arreglades)
4 passed      (navegador, inscripció)
```
Després de la segona revisió · commit 5a1955d5 · executada el 29/12/2026 en local:
```
5 failed, 29 passed   (les proves noves, abans dels arreglos)
6346 passed           (activitats i les que hi tenen a veure)
4 passed              (navegador, inscripció)
```
