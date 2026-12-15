# P2 de l'auditoria · La llegenda del consentiment sense «Textos legals (versió N)»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 00:15 | 19af3fca | 1 nova, 1 e2e adaptada | [A comprovar] |

**En tres línies:** a cada formulari amb consentiment, la casella deia «Accepto la Política de privacitat (versió 2) obligatori», i a /contacte/ i /butlleti/ la llegenda era «Textos legals». L'auditoria ([T-DX-220](../plans/auditoria-disseny-2026-12.md), P2, files de /contacte/ i /butlleti/) ho troba vocabulari intern. Ara la casella no porta la versió, que queda al títol de la finestra que obre el text, i les dues llegendes públiques són «Privacitat» i «Condicions del butlletí».

## Què s'ha fet
- `templates/members/_acceptacio.html` (partial comú de totes les caselles d'acceptació): fora el `(versió N)`.
- `templates/website/contact.html` i `newsletter.html`: la llegenda del `fieldset`.
- No canvia què es desa: el consentiment continua lligat a la versió que la persona ha vist (camp ocult i finestra).
- Sense migracions, ajustos ni CSS.

## Decisions i perquè
- **La versió no desapareix:** és al títol de la finestra del text, on la persona el llegeix, i al registre del consentiment.
- **Els formularis amb compte** (alta, Google, verificar el correu, llicència d'un dia, fer-se soci) mantenen la llegenda «Textos legals»: l'auditoria només en parla a les pàgines públiques.
- La línia sobre el contingut i la freqüència del butlletí (fila /butlleti/) és del DISSENY.

## Com se sap que funciona
- `apps/website/tests/test_contact_07.py`: la casella no diu «versió», la llegenda és «Privacitat» i el títol de la finestra porta «(versió 1)».
- E2E `test_textos_legals_junta.py`: la casella de «Fer-se soci» no porta la versió i la finestra sí («(versió 2)»).

## Evidències
- Captura: `captures/2026-12-16_0015_P2-llegenda_contacte-1280.png`
  ![Escriu al club, 1280 px](captures/2026-12-16_0015_P2-llegenda_contacte-1280.png)
  *16/12/2026 00:15 (Europa/Madrid) · local, dades inventades (e2e) · commit 19af3fca*
- Captura: `captures/2026-12-16_0015_P2-llegenda_contacte-390.png`
  ![Escriu al club, 390 px](captures/2026-12-16_0015_P2-llegenda_contacte-390.png)
  *16/12/2026 00:15 (Europa/Madrid) · local, dades inventades (e2e) · commit 19af3fca*
- Captura: `captures/2026-12-16_0015_P2-llegenda_butlleti-1280.png`
  ![Rep el butlletí del club, 1280 px](captures/2026-12-16_0015_P2-llegenda_butlleti-1280.png)
  *16/12/2026 00:15 (Europa/Madrid) · local, dades inventades (e2e) · commit 19af3fca*
- Captura: `captures/2026-12-16_0015_P2-llegenda_butlleti-390.png`
  ![Rep el butlletí del club, 390 px](captures/2026-12-16_0015_P2-llegenda_butlleti-390.png)
  *16/12/2026 00:15 (Europa/Madrid) · local, dades inventades (e2e) · commit 19af3fca*
- Sortida de proves · commit 19af3fca · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/website/tests apps/members/tests/test_join.py apps/accounts/tests/test_signup_108.py -q
  822 passed
  $ pytest -m e2e apps/core/tests/e2e/test_textos_legals_junta.py apps/core/tests/e2e/test_flux_fer_se_soci.py -q
  2 passed
  $ pytest -m e2e apps/core/tests/e2e/test_web_contacte.py apps/core/tests/e2e/test_web_butlleti.py -q
  2 passed
  ```
