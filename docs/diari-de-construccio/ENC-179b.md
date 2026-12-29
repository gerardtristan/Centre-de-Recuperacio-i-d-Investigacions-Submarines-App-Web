# ENC-179 (b) · El rebut des de l'administració, el carnet físic sense el número, i tres casos de doble cobrament

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 01:02 | c00e9c2c | unes 9.900 unitàries i 60 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** el tresorer obre el rebut d'un pagament des de la seva fitxa. Qui no pot veure els socis llegeix «Carnet físic» i prou, sense el número de soci. I la plataforma ja no demana de pagar un càrrec que potser ja s'ha cobrat.

## Què s'ha fet
- **«Veure el rebut»** a la fitxa del pagament (B6): el mateix document que té qui paga, només per mirar-lo.
- **El concepte d'un carnet físic**, sense P4, diu «Carnet físic» a «Pagaments», «Devolucions», els enllaços de convidat, les factures fallides, les rectificatives i els càrrecs de «Conciliació». La cerca no el troba pel número i l'ordre no el delata. El càrrec desat no canvia, i els moviments de tresoreria el continuen portant (RNF-T4).
- **MAN-75:** el recordatori d'una quota amb un pagament «a revisar» espera. Quan es resol, surt si encara toca.
- **MAN-76:** un pagament a mà mira sempre si l'extracte porta una línia d'aquell càrrec per decidir, encara que ningú no hagués anunciat la transferència o ja hagués caducat. Compta la que en porta la referència, amb l'import que sigui, i la d'una conciliació desfeta.
- **MAN-80:** amb un pagament «a revisar» no es pot enviar cap enllaç de convidat, i la pantalla diu per què.

Regles: [M05b-4 i RN-M05b-19](../planning.md#M05b-4-rols). Respostes: [decisió 137](../decisions/137-respostes-del-propietari-del-28-12-2026.md), P-1294 i P-1295.

## Decisions i perquè
- **Una sola funció per al concepte** (`physical_cards.shown_concept`): si cada pantalla ho decidís, la propera se n'oblidaria.
- **Una transferència no anunciada només atura el pagament a mà si la línia és d'aquell càrrec.** Que n'hi hagi una del mateix import no és prou: aturaria pagaments en efectiu correctes.
- **Sense P4, la nota d'un rebut anul·lat tampoc no surt:** és text lliure i pot dir un nom (P-247).
- **Els enllaços que envia un mòdul tot sol no s'aturen** (per exemple, en canviar el representant d'un menor): si fallessin, es perdria el que s'estava desant.
- **Qui demana un enllaç nou des de la web rep la mateixa resposta de sempre:** no ha de saber si hi ha res per revisar.

## Problemes trobats
- Els tres errors eren reals: amb el codi d'abans, sis de les proves noves fallen.
- La primera versió del MAN-76 només mirava les línies proposades: una amb la referència i 0,50 € de més, o la d'una conciliació desfeta, encara deixava cobrar dues vegades. Ho va trobar la revisió.
- L'enllaç de convidat surt de la base comuna, que no coneix els pagaments. El mòdul de pagaments hi declara quins càrrecs esperen, com ja es feia amb els que no es poden pagar.
- En imprimir una pantalla de l'administració, hi surt la barra d'icones de l'esquerra. Ja passava als informes i ara també al rebut: és del full d'estil i queda per a disseny.

## Com se sap que funciona
`apps/payments/tests/test_respostes_enc179b.py` (36 proves) i, al navegador, `test_fitxa_pagament_enc131.py` i `test_enllacos_convidat.py`.

## Captures
![La fitxa amb el botó, 390 px](captures/2026-12-29_0051_ENC-179b_fitxa-390.png)
![El rebut des de l'administració, 1280 px](captures/2026-12-29_0051_ENC-179b_rebut-1280.png)
![Sense P4, el carnet físic no porta el número, 1280 px](captures/2026-12-29_0052_ENC-179b_carnet-fisic-1280.png)
![L'enllaç aturat i el perquè, 390 px](captures/2026-12-29_0052_ENC-179b_enllac-aturat-390.png)

*29/12/2026 00:51 (Europa/Madrid) · local, dades inventades · commit c00e9c2c*
