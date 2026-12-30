# ENC-166 (a) · Finances per àmbit

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 17:02 | 1a9b474bf | 398 unitàries i 1 de navegador, en local | [A comprovar] |

**En tres línies:** el tresorer tria un període i veu què ha entrat, què ha sortit i què queda de cada projecte, curs, tipus d'activitat o departament. Encén i apaga els que vol sumar: només les sortides de Minka, per exemple.

## Què s'ha fet
- La pantalla «Finances per àmbit», amb la taula, la suma dels àmbits marcats i l'anell dels costos.
- Els imports són els de l'informe per departament, agafats abans de sumar-los: cap càlcul nou.

## Decisions i perquè
- **El que no és de cap activitat té el seu àmbit.** Un ajut surt a «Ajuts» i la resta a «Sense activitat»: així la suma de tots és sempre el total.
- **Els ajustos posteriors, en una columna a part.** Com a l'informe, no canvien els ingressos ni els costos d'un període tancat.

## Com se sap que funciona
- Amb la demo d'un any, cada mes del 2025 i del 2026, cada departament i cada repartiment: 1.080 comprovacions i cap diferència. El 2026: 13.259,00 € d'ingressos, 9.385,50 € de costos i 3.873,50 € de benefici, els mateixos que sumen els set informes.
- La demo no té cap ajust posterior; el conjunt de la prova automàtica sí: comissió, devolució, patrocini i factura després de tancar el període.

## Evidències
- `captures/2026-12-30_1702_ENC-166a_finances-1280.png` i `captures/2026-12-30_1702_ENC-166a_finances-390.png`
  *30/12/2026 17:02 · proves de navegador en local, dades inventades · commit 1a9b474bf*

## Què queda
L'entrada del menú i el retoc de la pantalla (disseny).
