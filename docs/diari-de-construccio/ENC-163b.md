# ENC-163 (b) · Els imports en euros a tresoreria, despeses, material, marges i remeses

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 11:23 | cefeae8c | 4.165 unitàries abans de la revisió, 143 després de la correcció i 64 de navegador | [A comprovar] |

**En tres línies:** els vuit formularis que quedaven fan servir el mateix camp d'import que la resta: el «€» a la vista, «1.234,50», i «45 €» o «45.5» també valen. Els «(€)» marxen de les etiquetes. Cap import no es llegeix amb un camp decimal solt: ho comprova una prova.

## Què s'ha fet
- Tresoreria (moviments i arqueig), despeses i ingressos, repartiments, factures (preu unitari), material (cost per dia, compra i revisions), marge previst, comissió del banc i comissió de retorn.
- Els límits de cada camp són els que hi havia.

## Decisions i perquè
- **El que es desa no canvia** (cèntims) i els CSV i els fitxers del banc tampoc.
- **Un error trobat a la revisió:** «45 50» i «45€50» es desaven com a 4.550,00 €, perquè es treien tots els espais. Ara només es treuen els de les puntes; al mig, un espai només separa milers. Corregit al servidor i al navegador, amb la prova que fallava abans.
- **Un altre, també de la revisió:** el límit de 14 caràcters tallava el que s'enganxava («1234,50» amb espais al davant quedava en 123,00). L'he tret: el límit d'import el posa el servidor.
- **La llista de pendents de la prova s'ha buidat:** a partir d'ara, un camp d'import nou amb `DecimalField` la fa fallar.

## Com se sap que funciona
- Proves unitàries de tots els mòduls tocats i proves al navegador dels formularis.

## Captures
![La despesa nova, 1280 px](captures/2026-12-27_1123_ENC-163b_despesa-nova-1280.png)
![La despesa nova, 390 px](captures/2026-12-27_1123_ENC-163b_despesa-nova-390.png)
![Els errors, amb l'import al seu camp, 390 px](captures/2026-12-27_1123_ENC-163b_despesa-errors-390.png)

*27/12/2026 11:23 (Europa/Madrid) · local, dades inventades · commit cefeae8c*
