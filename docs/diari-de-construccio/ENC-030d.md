# ENC-030 (d) · Un avís si falla una publicació programada

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 19:55 | 32245020 | 6 unitàries noves + 1 e2e nova; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** si una pàgina programada no es podia publicar o retirar a l'hora, només es veia entrant a «Versions». Ara qui la va programar en rep un avís a la safata, amb el motiu i un enllaç a la pàgina.

## Què s'ha fet
- `apps/website/schedule.py`: en fallar, un avís al compte que la va programar (`core.notices`).
- El text de «Programar» deia que es publica l'esborrany «tal com sigui en aquell moment». No era cert des de la revisió del lot 3: si canvia, no es publica. Ara ho diu bé.

## Decisions i perquè
- **Només a qui la va programar.** És qui pot tornar a decidir quan. Un compte desactivat no rep res.
- **Si ja no pot editar la pàgina, l'avís no porta enllaç:** no s'envia ningú a una pantalla que respon «no trobat».
- **Un avís que falla no perd el resultat:** l'acció queda igualment com a «No s'ha pogut fer», amb el motiu.

## Com se sap que funciona
- `test_avis_programada_enc030.py`: el motiu i la data; un sol avís encara que la cua torni a passar; retirada; cap avís si va bé o s'anul·la; sense permís; compte desactivat. Quatre de les sis fallaven abans.
- e2e a `test_safata_avisos_enc004.py`: l'avís porta a les versions de la pàgina.

## Evidències
- La safata: ![1280](captures/2026-12-22_1955_ENC-030d_safata-publicacio-fallida-1280.png) ![390](captures/2026-12-22_1955_ENC-030d_safata-publicacio-fallida-390.png)
  *22/12/2026 (Europa/Madrid) · local, dades inventades · commit 32245020*

## Termes nous
- Cap.
