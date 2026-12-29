# CAT-19 · Catàleg al dia fins a la PR #1263

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 11:42; amb l'ENC-164, 11:47 | 97462945; amb l'ENC-164, 8964efc6 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat la PR #1218 i les #1219 a #1263 (l'onada 4 de la decisió 134, amb l'ENC-164, i l'ENC-179), fins a `5caa979b`. El catàleg passa de 393 a 399 funcions i es tanquen deu mancances.

## Què s'ha fet
- **Sis fitxes noves:** «Com va» (A-96), el calendari de l'administració (C-102), canviar qui dona les sessions (C-103), canviar una activitat de data (C-104), els comentaris amb fitxers (C-105) i les dades pròpies (C-106).
- **Activitats:** els tipus amb característiques (C-03), els llistats i el menú separats en «Cursos» i «Activitats» (C-08, F-30), la inscripció presencial per passos (C-23) i «Medi ambient» amb tres pestanyes (C-51, C-54, C-55). Tots els camins de menú que han canviat, al dia.
- **Dades pròpies (ENC-164):** on es creen (C-106), on s'omplen (C-09, C-10 i C-51), què en copia un duplicat (C-14), les sumes i el fitxer (C-54), el punt de milers dels quilos (C-51) i com surten al registre d'activitat (A-22).
- **PDF d'abans:** la fitxa C-53 es queda, però ja no se'n pugen de nous per aquell camí: són fitxers d'un comentari.
- **Ajustos:** 22 valors nous, 233 en total: els 20 textos de «Com va», el màxim d'anys d'una caducitat i els formats dels comentaris.
- **Mancances:** tancades MAN-75, 76, 77, 80, 82, 83, 84, 85, 86 i 88, cadascuna comprovada al codi. MAN-78, 79 i 81 continuen obertes. Cap de nova i cap pregunta nova.

## Problemes trobats
- Alguns cossos de PR descriuen un pas intermedi que una PR posterior va canviar: el calendari sense entrada al menú (#1238; hi és des de la #1253), l'ajust dels formats sense efecte (#1234; en té des de la #1258), la inscripció presencial sense marcar el menú (#1242; #1256), el botó «Resultats ambientals» (#1248; tret a la #1258) i l'avís d'un pagament anul·lat a tothom (#1250; #1255). La fitxa diu el que fa el codi ara.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; cap connexió nova d'un sol costat; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla. L'ENC-164 es va llegir de la seva branca (`88aaa7b9`), abans de fusionar-la.

## Què queda
- Els resultats de medi ambient desats abans de la #1262 amb un punt de milers («1.250») es van desar mil vegades més petits i no es corregeixen sols. Avui només hi ha dades inventades.

## Evidències
- Document: `docs/funcionalitats/ · 29/12/2026`

## Termes nous
- Cap.
