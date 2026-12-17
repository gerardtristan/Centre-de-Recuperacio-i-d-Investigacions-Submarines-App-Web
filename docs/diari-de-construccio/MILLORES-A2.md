# MILLORES-A2 · «Què has de fer ara» és un rectangle que es prem

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 23:20 | 2df37703 | 4 noves i 1 e2e ampliada | [A comprovar] |

**En tres línies:** a l'inici del soci, tota la fila de «Què has de fer ara» és un botó gran: toques on vulguis i vas al lloc on resoldre la cosa. A la dreta hi surt «Paga ara →» (un càrrec) o «Ves-hi →» (una sol·licitud). Pagar no canvia: s'arriba a la mateixa pantalla de pagament de sempre.

## Què s'ha fet
- Cada fila amb destí és un sol enllaç (àrea de clic completa, focus visible, un sol element per al teclat i el lector de pantalla). La part de la dreta és un `span` amb aspecte de botó, no un botó dins l'enllaç.
- Les files sense destí (quota domiciliada, retornat, targeta sense confirmar) continuen sent text.
- Peça nova petita `franja-fila` a `oleaje.css` (només amb tokens) i una línia a `docs/design-system.md` §6.5.

## Decisions i perquè
- Als càrrecs es queda «Paga ara» a la dreta: diu què passarà en prémer i els fluxos de pagament i les proves hi confien. «Ves-hi» és a les sol·licituds (abans «Mira-ho»). Pregunta oberta al propietari si vol «Ves-hi» a tot arreu.

## Problemes trobats
Una prova antiga mirava el text exacte de l'HTML del botó; s'ha adaptat a la nova estructura.

## Com se sap que funciona
4 proves noves (un sol enllaç per fila, destí correcte, fila sense destí, tota la fila dins l'enllaç; 3 fallaven abans). L'e2e de l'inici comprova que hi ha un sol enllaç a la franja i que un clic al text porta a la pantalla de pagament.

## Evidències
Captures a 1280 i 390 px fetes en local amb dades inventades (no s'adjunten al diari).

## Termes nous
- **Fila-enllac:** una fila de llista on tot el rectangle és un sol enllaç.
