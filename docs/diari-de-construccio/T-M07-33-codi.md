# T-M07-33 · Baixa d'un clic del butlletí i pàgina de baixa amb alternatives (decisió 108, C.5)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/11/2026 13:40 | (vegeu la PR) | 20 noves i 2 e2e adaptades | [A comprovar] |

**En tres línies:** cada butlletí porta les capçaleres de la baixa d'un clic (RFC 8058): el programa de correu ensenya «Cancel·la la subscripció» i la baixa es fa a l'acte. L'enllaç del correu obre una pàgina amb un sol botó principal, «Dona'm de baixa», i, plegades a sota, alternatives per rebre'n menys. Obrir l'enllaç ja no dona de baixa ningú: ho feien els antivirus que obren els enllaços sols.

L'entrada del wireframe (DISSENY, #631) és `T-M07-33.md`; aquesta és la del codi.

## Què s'ha fet
- **Nucli (`core.mail`):** `queue_email(headers=…)` i el camp `OutgoingEmail.headers` (`core/0085`). Només s'admeten `List-Unsubscribe` i `List-Unsubscribe-Post`, sense salts de línia; es buiden amb el cos quan el correu surt.
- **Web:** `newsletter.unsubscribe_headers` a cada correu del butlletí; la vista de baixa accepta el POST `List-Unsubscribe=One-Click` sense CSRF (i és idempotent) i, per a la resta, mostra la pàgina; la baixa és el botó (POST amb CSRF).
- Alternatives (P-428 A) a l'ajust `website.newsletter_alternatives` (una per línia; permís AJ07-9), a la pàgina de baixa i a «Butlletí» de l'àrea del soci; «Rep-ne menys» al peu del correu les obre.
- Enllaç no vàlid: formulari d'adreça que respon sempre igual i envia l'enllaç només si l'adreça rep el butlletí, amb els límits del formulari del butlletí.

## Decisions i perquè
- **Sense `mailto:` a `List-Unsubscribe`:** cap bústia del club no processa baixes per correu, i l'RFC 8058 demana HTTPS.
- **La baixa total no depèn de les alternatives:** primer botó i únic principal (108, C.5: «no es pot fer difícil»).
- **Missatge igual per a una subscripció activa o ja de baixa** i cap adreça a la pàgina (RN-M07-08).

## Com se sap que funciona
- Les capçaleres arriben al missatge i es buiden en enviar-lo; una altra capçalera o un salt de línia es rebutgen.
- POST d'un clic: baixa sense CSRF, dues vegades no canvia res; sense aquest cos, sense CSRF, 403; amb el butlletí apagat, «no trobat».
- GET: només la pàgina. El botó dona de baixa. Una alternativa fora de l'ajust no es desa; sense alternatives, només el botó.
- e2e: el visitant i el flux del butlletí premen «Dona'm de baixa».

## Evidències
- `pytest -q apps/website/tests/test_newsletter_unsubscribe_33.py apps/website/tests/test_newsletter_member_07.py apps/core/tests/test_mail_headers_33.py …` (resultat a l'informe del carril).
- Captures: les fa el PILOT en plegar el lot (aquest carril no passa e2e per la memòria de la màquina).

## Revisió del lot 3 (30/11/2026)
- La baixa del butlletí (la pàgina i el POST d'un clic) funciona sempre, també amb `website.newsletter_enabled` apagat: els correus de seguiment de la T-M07-35 porten l'enllaç i `List-Unsubscribe` (LSSI). La resta de rutes del butlletí continuen «no trobat» apagades (CA-M07-10, ara sense la baixa). Prova: `test_newsletter_unsubscribe_33.py`.
