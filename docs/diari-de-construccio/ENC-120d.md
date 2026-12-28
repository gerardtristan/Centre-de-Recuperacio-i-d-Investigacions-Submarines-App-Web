# ENC-120 (d), ENC-123 i ENC-131 · Retocs de pantalla

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 09:25 | 2f639f49 | 89 i 21 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** als llistats, si es canvia un filtre mentre es carrega, ara s'avisa que no s'ha aplicat. A la fitxa del soci, el resum de cada secció cap en una línia. A la fitxa d'un pagament, l'hora de cada pas va en una columna a l'esquerra.

## Què s'ha fet
- Llistats: «Hi ha filtres sense aplicar: prem «Filtra».», llegit pel lector de pantalla.
- Fitxa del soci: el resum va sota el títol quan la secció és estreta, encara que la pantalla sigui ampla.
- Fitxa del pagament: columna de l'hora (el dia només si no és el de la capçalera) i línia verda entre passos.

## Què queda
El botó «Veure el rebut» de la proposta: l'administració no té cap pantalla de rebut i caldria una vista nova amb permís.

## Captures
![Pagament, 1280 px](captures/2026-12-28_0925_ENC-120d_pagament-1280.png)
![Pagament, 390 px](captures/2026-12-28_0925_ENC-120d_pagament-390.png)
![Fitxa del soci, 1280 px](captures/2026-12-28_0925_ENC-120d_fitxa-soci-1280.png)

*28/12/2026 09:25 (Europa/Madrid) · local, dades inventades · commit 2f639f49*
