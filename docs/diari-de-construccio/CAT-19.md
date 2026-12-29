# CAT-19 · Catàleg al dia fins a la PR #1259

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 11:42 | 97462945 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat la PR #1218 i les #1219 a #1259 (l'onada 4 de la decisió 134 i l'ENC-179), fins a `f45ad6c0`. El catàleg passa de 393 a 398 funcions i es tanquen deu mancances.

## Què s'ha fet
- **Cinc fitxes noves:** «Com va» (A-96), el calendari de l'administració (C-102), canviar qui dona les sessions (C-103), canviar una activitat de data (C-104) i els comentaris amb fitxers (C-105).
- **Activitats:** els tipus amb característiques (C-03), els llistats i el menú separats en «Cursos» i «Activitats» (C-08, F-30), la inscripció presencial per passos (C-23) i «Medi ambient» amb tres pestanyes (C-51, C-54, C-55). Tots els camins de menú que han canviat, al dia.
- **PDF d'abans:** la fitxa C-53 es queda, però ja no se'n pugen de nous per aquell camí: són fitxers d'un comentari.
- **Ajustos:** 22 valors nous, 233 en total: els 20 textos de «Com va», el màxim d'anys d'una caducitat i els formats dels comentaris.
- **Mancances:** tancades MAN-75, 76, 77, 80, 82, 83, 84, 85, 86 i 88, cadascuna comprovada al codi. MAN-78, 79 i 81 continuen obertes. Cap de nova i cap pregunta nova.

## Problemes trobats
- Alguns cossos de PR descriuen un pas intermedi que una PR posterior va canviar: el calendari sense entrada al menú (#1238; hi és des de la #1253), l'ajust dels formats sense efecte (#1234; en té des de la #1258), la inscripció presencial sense marcar el menú (#1242; #1256), el botó «Resultats ambientals» (#1248; tret a la #1258) i l'avís d'un pagament anul·lat a tothom (#1250; #1255). La fitxa diu el que fa el codi ara.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; cap connexió nova d'un sol costat; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Què queda
- L'ENC-164 (dades pròpies de les activitats), quan sigui a `master`.

## Evidències
- Document: `docs/funcionalitats/ · 29/12/2026`

## Termes nous
- Cap.
