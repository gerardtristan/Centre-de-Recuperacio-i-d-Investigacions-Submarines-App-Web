# P1-5b de l'auditoria · La política de cancel·lació a la fitxa pública

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 07:08 | e33967df | 4 noves; 1 e2e ampliada | [A comprovar] |

**En tres línies:** l'auditoria ([T-DX-220](../plans/auditoria-disseny-2026-12.md), fila /activitats/5/ i punt 7) troba que la fitxa no diu la política de cancel·lació. El propietari va triar la P-988 A: un text per tipus d'activitat, editable. La P1-2a en va crear els ajustos (buits); ara la fitxa el mostra a «Detalls» quan n'hi ha.

## Què s'ha fet
- `apps/activities/public.py`: `PublicActivity.cancellation_text`, llegit de l'ajust `activities.cancellation_text.<tipus>` només a la fitxa (el llistat no el llegeix). Un tipus sense ajust no en té.
- `templates/activities/public_detail.html`: «Cancel·lació» a la llista de detalls, amb els salts de línia del text.

## Decisions i perquè
- **Buit, no surt res:** no s'inventa cap política; la junta l'escriu a «Ajustos» (el text no pot contradir les regles de devolució del pla).

## Com se sap que funciona
- `apps/activities/tests/test_cancellacio_p15b.py`: buit no surt; cada tipus el seu text; un tipus sense ajust no surt; el llistat no el mostra.
- E2E `test_activitats_public.py`: la fitxa d'una sortida mostra el text.

## Evidències
- Captura: `captures/2026-12-16_0708_P1-5b_detall-1280.png`
  ![Fitxa pública amb la cancel·lació, 1280 px](captures/2026-12-16_0708_P1-5b_detall-1280.png)
  *16/12/2026 07:08 (Europa/Madrid) · local, dades inventades (e2e) · commit e33967df*
- Captura: `captures/2026-12-16_0708_P1-5b_detall-390.png`
  ![Fitxa pública amb la cancel·lació, 390 px](captures/2026-12-16_0708_P1-5b_detall-390.png)
  *16/12/2026 07:08 (Europa/Madrid) · local, dades inventades (e2e) · commit e33967df*
- Sortida de proves · commit e33967df · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/activities/tests/test_cancellacio_p15b.py apps/activities/tests/test_publiques_p15a.py -q
  10 passed
  $ pytest -m e2e apps/core/tests/e2e/test_activitats_public.py -q
  1 passed
  ```
