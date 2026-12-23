# ENC-018 (c) · Els textos dels correus de pagaments, editables des de l'app

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 09:29 | 4c900774 | 34 unitàries noves i 1 e2e nova | [A comprovar] |

**En tres línies:** l'administrador ja pot canviar els correus de pagaments que reben el soci o el pagador, amb la mateixa pantalla que els dels altres mòduls ([ENC-018 (b)](ENC-018b.md)). El text no pot perdre cap dada obligatòria: l'import, la referència, l'enllaç ni les que demanen la llei i el banc. El propietari ha triat l'opció B de la P-383 (decisió 130).

## Què s'ha fet
- `apps/payments/email_texts.py`: 10 correus en 13 textos. L'avís previ de la domiciliació, els del mandat, els de la campanya de mandats, el pagament confirmat, el recordatori de la transferència i l'altra manera de pagar.
- `payments/0035`: l'àrea «Textos dels correus: pagaments», d'inici només de l'administrador, i els ajustos buits.
- Els textos per defecte són els que ja hi havia; les plantilles antigues s'han tret.
- El pla (M00, textos editables) diu ara quins correus porten el compte emmascarat i que els de compte i seguretat no s'editen.

## Decisions i perquè
- **Totes les variables són obligatòries:** cada una és una dada que el correu ha de dir. Un avís previ sense la data o sense la referència del mandat no compliria la norma SEPA.
- **Un text per cas:** «Una altra manera de pagar» deia coses diferents segons el motiu. Ara són quatre textos, sense condicions a dins.
- **L'àrea la crea una migració de pagaments,** no del nucli, com ja feia la `0023`.
- **Es queden al codi:** els correus de compte i de seguretat, l'enllaç de convidat i l'avís que ha canviat un mètode de pagament.

## Problemes trobats
- L'assumpte d'un correu amb un apòstrof al concepte sortia amb «&#x27;» (la plantilla l'escapava). Ara surt bé.
- Amb els avisos a la tresoreria, la PR passava de 400 línies de codi: van a la part següent.

## Com se sap que funciona
- Comparació de cada cas d'abans (plantilla) i d'ara (text): cap diferència, llevat de l'apòstrof.
- `test_email_texts_enc018.py`: cada cas té un sol text, sense una variable obligatòria no es desa, el text desat surt amb el compte emmascarat i només edita qui té l'àrea.

## Evidències
- L'avís previ, amb la vista prèvia: ![1280](captures/2026-12-23_0929_ENC-018c_avis-previ-1280.png) ![390](captures/2026-12-23_0929_ENC-018c_avis-previ-390.png)
  *23/12/2026 09:29 (Europa/Madrid) · local, dades inventades · commit 4c900774*

## Termes nous
- Cap.
