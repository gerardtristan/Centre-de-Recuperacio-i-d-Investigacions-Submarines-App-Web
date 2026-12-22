# ENC-018 (d) · Els textos dels correus de la web pública, editables des de l'app

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 17:00 | 38afc368 | 6 unitàries noves + 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** l'administrador ja pot canviar el text de la resposta a un missatge de contacte, el peu i l'encapçalament del butlletí i el correu amb l'enllaç de baixa. Un text del butlletí que no digui qui l'envia o que no porti l'enllaç de baixa no es pot desar.

## Què s'ha fet
- `apps/website/email_texts.py` (`website/0037`): els tres correus, amb el text que ja hi havia. Les plantilles antigues s'han tret.
- El butlletí: l'assumpte i el contingut els escriu qui el redacta, i ara el que hi ha al voltant també s'edita.

## Decisions i perquè
- **Qui envia el butlletí i la baixa són variables obligatòries.** Fins ara el nom del club era una frase del peu: si s'hagués pogut editar sense més, algú l'hauria pogut esborrar. Ara és `{club}`, i el text no es desa sense ella ni sense `{baixa}`.
- **«Rep-ne menys» no és obligatori:** és una alternativa a la baixa ([108](../decisions/108-respostes-del-propietari-del-27-11-2026-web-butlleti-i-compte-rapid.md)), que continua a la pàgina de baixa.
- **La confirmació del butlletí i l'avís intern d'un missatge nou queden fixos** ([P-383](../decisions/pendents.md), opció A mentre és oberta).

## Com se sap que funciona
- Comparació de 3 casos d'abans (plantilles) i d'ara (textos): cap diferència.
- `test_newsletter_sending_07.py`: sense cap de les quatre variables obligatòries no es desa; el butlletí surt amb el text desat, l'enllaç de baixa de cada persona i la capçalera de baixa d'un clic.
- `test_contact_07.py`: la resposta surt amb el text desat, i sense `{resposta}` no es desa.
- e2e a `test_ajustos.py`: la vista prèvia del butlletí amb dades inventades.

## Evidències
- El butlletí: ![1280](captures/2026-12-22_1658_ENC-018d_butlleti-previa-1280.png) ![390](captures/2026-12-22_1658_ENC-018d_butlleti-previa-390.png)
  *22/12/2026 16:58 (Europa/Madrid) · local, dades inventades · commit 38afc368*
