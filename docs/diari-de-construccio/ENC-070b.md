# ENC-070b · L'alternativa des de la fitxa, i el correu d'una devolució

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 17:25 | fd42fac3 | 11 unitàries noves i 2 de navegador | [A comprovar] |

**En tres línies:** dues respostes més del propietari (decisió 131). Des de la fitxa d'un soci es pot tornar a enviar el correu per pagar d'una altra manera una quota que no s'ha cobrat. I qui rep una devolució ara ho sap per correu i ho veu al rebut.

## Què s'ha fet
- **P-310:** «Reenvia l'alternativa» a «Quotes» de la fitxa. Fa servir el mateix servei que la pantalla de pagaments (ENC-032) i torna a la fitxa.
- **P-229:** correu al pagador en fer una devolució, amb text editable. El rebut porta una línia per a cada devolució feta.

## Decisions i perquè
- **Només «reenvia».** Si el soci no havia rebut cap alternativa, el botó no surt: enviar-la per primer cop ho decideix el tresorer a «Retornats».
- **La Secretaria continua sense el permís** (095, P-244). La resposta era sobre on és el botó, no sobre qui el té: la matriu no es toca.
- **El motiu no surt al correu.** L'escriu el tresorer per al registre i pot parlar de coses internes.
- **El rebut no s'edita.** La devolució es llegeix de la taula de devolucions en dibuixar-lo.

## Problemes trobats
- Al mòbil, el botó quedava a l'esquerra i els enllaços a la dreta. Amb el grup d'accions que ja fan servir les altres taules, s'alinea.

## Com se sap que funciona
- Sense el permís no hi ha botó i la ruta respon «no trobat»; amb el permís, la Secretaria reenvia i torna a la fitxa.
- Enviar dues vegades la mateixa devolució dona un sol correu. Si el proveïdor falla, ni correu ni línia al rebut.
- La devolució que completa l'import anul·la el rebut, i el correu ho diu.

## Evidències
- La fitxa del soci: ![1280](captures/2026-12-23_1725_ENC-070b_fitxa-1280.png) ![390](captures/2026-12-23_1725_ENC-070b_fitxa-390.png)
- El rebut amb la devolució: ![1280](captures/2026-12-23_1725_ENC-070b_rebut-1280.png) ![390](captures/2026-12-23_1725_ENC-070b_rebut-390.png)
  *23/12/2026 17:25 (Europa/Madrid) · local, dades inventades · commit fd42fac3*
- Sortida de proves · commit fd42fac3 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (devolucions, rebuts, reenviaments, fitxa del soci, cancel·lacions i textos)
  932 passed
  $ pytest -m e2e (fitxa, quotes, devolucions, rebut, ajustos i accessibilitat)
  65 passed
  ```

## Termes nous
- Cap.
