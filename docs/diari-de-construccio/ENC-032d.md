# ENC-032 (d) · Reenviar un enllaç de pagament

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 21:24 | 672debda | 18 unitàries noves i 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** quan algú diu que ha perdut el correu per pagar, el tresorer l'hi pot tornar a enviar amb un botó. Només surt a l'adreça que la plataforma ja té, i només si el càrrec encara és pendent. Abans, el permís per fer-ho era a la matriu, però no hi havia cap pantalla.

## Què s'ha fet
- **Una llista nova, «Reenvia un enllaç de pagament»,** que s'obre des de «Pagaments» amb el permís B7 (tresorer i administrador).
- Hi surten els càrrecs pendents dels quals ja s'havia enviat un enllaç: el d'un convidat, o l'alternativa quan el banc ha retornat un rebut o la targeta guardada no ha cobrat la quota.
- En reenviar un enllaç de convidat, l'anterior deixa de funcionar.
- Cada reenviament queda al registre d'activitat, amb qui l'ha fet.

## Decisions i perquè
- **Ningú no escriu cap adreça.** El correu surt cap on sempre, i si la persona és menor de 14 anys, cap al seu representant. La pantalla tampoc no ensenya l'adreça.
- **Només es torna a enviar el que ja s'havia enviat.** Per fer un primer enllaç hi ha la pantalla d'enllaços de convidat, que té un altre permís (M5).
- **Un enllaç revocat no es reobre des d'aquí:** algú el va anul·lar a posta.
- **Dos clics seguits envien un sol correu.** Durant un minut, un segon clic respon que ja s'ha reenviat. També val si arriben dues peticions alhora.
- **Si hi ha un pagament en curs, l'alternativa no surt,** perquè la persona no pagui dues vegades.

## Problemes trobats
- El tresorer no té el permís M5, que és el que demana crear un enllaç de convidat. L'enllaç nou el crea el sistema, i una segona entrada del registre diu qui l'ha reenviat.
- **Falta una línia al menú:** a la pantalla nova, el grup «Cobraments» no queda marcat. El fitxer del menú el toca ara un altre carril.
- **No tocat:** el botó a la fitxa del soci per a la secretaria (P-310). Avui la secretaria comença sense B7 (095).

## Com se sap que funciona
- 18 proves noves. Abans no hi havia ni la pantalla ni el servei: no podien passar.
- Una prova fa dues peticions de debò alhora i només surt un correu.
- Un càrrec pagat, retornat o anul·lat, un enllaç revocat o una persona sense correu no envien res.

## Evidències
- La llista: ![1280](captures/2026-12-22_2120_ENC-032d_reenvia-1280.png) ![390](captures/2026-12-22_2120_ENC-032d_reenvia-390.png)
- «Pagaments» amb el botó: ![1280](captures/2026-12-22_2120_ENC-032d_pagaments-1280.png) ![390](captures/2026-12-22_2120_ENC-032d_pagaments-390.png)
- Sortida de proves · commit 672debda · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (reenviar, permisos de cada ruta i servei, llistat, retornats, convidats, menú i accés)
  1387 passed
  $ pytest -q -m e2e (reenviar i llistat de pagaments)
  5 passed
  ```

## Termes nous
- **Alternativa de pagament:** el correu amb un enllaç per pagar d'una altra manera quan falla la domiciliació o la targeta guardada.
