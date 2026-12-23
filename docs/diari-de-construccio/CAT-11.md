# CAT-11 · Catàleg al dia fins a la PR #1052

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 11:52 | 3e377ad9 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1021 a #1051 i la #1052, que agrupa les tres últimes (llegida a la seva branca, abans de fusionar-la). El catàleg passa de 377 a 381 funcions.

## Què s'ha fet
- **Àrees:** quatre funcions noves: destruir l'IBAN i el titular d'un mandat que ja no val (B-58, apagada), l'autorització del representant de la resta de menors (C-97), tancar una factura fallida que no s'emetrà (D-52) i canviar per una referència el nom i el NIF d'un proveïdor o client que és una persona (D-53, apagada). Canvien, entre altres, la baixa que revoca el mandat (B-20), la llista de participants sense la junta (C-57), el cost de material que es pot recalcular (C-15), la preferència del butlletí (E-40), la casella «No vull rebre informació d'activitats» (E-41), els 62 textos de correus que s'editen (F-18) i «Marca-ho tot com a llegit» (A-89).
- **Catàleg:** recompte (381: 309 funcionen, 47 apagades, 15 fictícies, 10 sense pantalla), connexions, historial i índex per perfil. Els ajustos passen de 163 a 195 valors, en 18 apartats.
- **Mancances:** resoltes MAN-32 i MAN-50; en part, MAN-18, MAN-20, MAN-36, MAN-55 i MAN-58. Cap de nova.
- **Encàrrecs:** fets ENC-051 a ENC-061; nou, l'ENC-062 (DISSENY, millora). Les notes dels que esperaven una resposta diuen la que ha donat la decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md).

## Problemes trobats
- `arees/e-web.md` deia que les fotos del club no surten a la demo. Des de la #1027 hi surten, i també al servidor de proves; a producció, l'interruptor continua apagat. Corregit.
- El sistema de disseny (§6.36) encara diu que falta el botó per marcar tots els avisos com a llegits, i la #1028 ja el va fer. És l'ENC-062.
- La casella «No vull rebre informació d'activitats» no sortia connectada amb cap dels sis formularis que la porten. Corregit.
- S'han tancat, a les fitxes que es tocaven, les connexions d'un sol costat que ja hi havia abans. A les altres encara n'hi ha.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els enllaços i les àncores existeixen; les connexions de les fitxes canviades són a tots dos costats; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Evidències
- Document: `docs/funcionalitats/ · 23/12/2026`

## Termes nous
- Cap.
