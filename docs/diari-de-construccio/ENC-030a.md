# ENC-030 (a) · El llistat de subscriptors del butlletí i la seva exportació

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 20:41 | f03a7915 | 11 unitàries noves + 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** el permís per veure i exportar els subscriptors (WP7) existia, però no hi havia cap pantalla. Ara l'administrador els veu des de «Butlletí» i en pot baixar un CSV.

## Què s'ha fet
- Pantalla «Subscriptors del butlletí»: el correu, la preferència i la data de confirmació de qui el rep ara. Dels que no han confirmat, només quants són.
- «Baixa el CSV»: el correu i la preferència. Cada descàrrega queda al registre d'activitat, amb quantes files hi havia i cap correu.

## Decisions i perquè
- **Només WP7, que d'inici és de l'administrador.** El President redacta i envia el butlletí (WP6), però no veu cap correu, com fins ara.
- **Al fitxer, només el que cal per al butlletí.** Ni la data, ni la base legal, ni l'enllaç de baixa, que donaria de baixa qui el tingués.
- **Les fórmules no s'executen:** un correu pot començar per «+», i el full de càlcul el llegiria com una fórmula. Es protegeix com a la llista de socis.
- **La pantalla demana baixar un fitxer nou cada vegada:** en un d'antic hi quedaria qui s'ha donat de baixa.
- **Amb el butlletí apagat (com ara), «no trobat»,** com la resta de pantalles del butlletí.

## Com se sap que funciona
- `test_subscriptors_enc030.py`: qui hi surt i qui no; el contingut exacte del fitxer; el registre; les fórmules; els rols sense WP7; l'interruptor apagat; les pàgines del llistat.
- e2e a `test_butlleti_admin.py`: l'administrador obre la llista des de «Butlletí» i baixa el fitxer.

## Evidències
- El llistat: ![1280](captures/2026-12-22_2041_ENC-030_subscriptors-1280.png) ![390](captures/2026-12-22_2041_ENC-030_subscriptors-390.png)
  *22/12/2026 (Europa/Madrid) · local, dades inventades · commit f03a7915*

## Termes nous
- Cap.
