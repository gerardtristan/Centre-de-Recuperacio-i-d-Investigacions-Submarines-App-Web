# T-DX-227a · Carnet nou: avís que l'actual deixa de valer i doble confirmació

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 16:56 | dae784d9 | 4 noves, 2 adaptades; 1 e2e adaptada | [A comprovar] |

**En tres línies:** «Demana un carnet nou» revocava el carnet al moment, sense dir-ho i sense demanar confirmació. Ara, amb un carnet vigent, la pàgina avisa que l'actual deixa de valer al moment, el digital i el físic o imprès, i demana una casella i el botó «Sí, demana el carnet nou». El servidor rebutja la petició sense la casella. Són els punts 1 i 2 de la [decisió 119](../decisions/119-carnet-nou-amb-numero-nou-i-carnet-fisic.md).

## Què s'ha fet
- `templates/members/_card_renew.html`:
  - amb un carnet vigent, un `avis avis-avis` amb l'avís;
  - la `casella` «Entenc que el carnet actual deixarà de valer», obligatòria i lligada a l'avís amb `aria-describedby`;
  - el botó «Sí, demana el carnet nou».
  - Sense carnet vigent (revocat per la secretaria o encara sense carnet), el formulari és el d'abans.
- `apps/members/views/personal_card.py`: si el soci té un carnet vigent i la petició no porta la casella, `card_renew_view` no fa res i torna a la pàgina amb un missatge d'error.
- No s'ha tocat `personal_card.html` (les línies del DISSENY), cap ajust, el core ni cap migració.

## Decisions i perquè
- **La casella només es demana amb un carnet vigent.** Sense carnet no hi ha res que deixi de valer.
- **El navegador també demana la casella** (`required`), però el control és el del servidor.

## Com se sap que funciona
- `test_carnet_nou_confirmacio_dx227a.py` (4 proves): l'avís i les dues confirmacions; el servidor rebutja la petició sense la casella i el carnet continua valent; amb la casella, el carnet és nou i l'anterior ja no val; sense carnet vigent, no cal. Abans de l'arreglo, 2 fallaven.
- `test_cards_079.py`: les dues peticions amb un carnet vigent porten la casella.
- E2E `test_carnet_079.py`: el carnet nou es demana amb el teclat (espai a la casella, tabulador i Retorn).

## Evidències
- Captura: `captures/2026-12-15_1656_T-DX-227a_carnet-1280.png`
  ![El meu carnet amb l'avís, 1280 px](captures/2026-12-15_1656_T-DX-227a_carnet-1280.png)
  *15/12/2026 16:56 (Europa/Madrid) · local, dades inventades (seed_demo_data, soci 504) · commit dae784d9*
- Captura: `captures/2026-12-15_1656_T-DX-227a_carnet-390.png`
  ![El meu carnet amb l'avís, 390 px](captures/2026-12-15_1656_T-DX-227a_carnet-390.png)
  *15/12/2026 16:56 (Europa/Madrid) · local, dades inventades (seed_demo_data, soci 504) · commit dae784d9*
- Sortida de proves · commit dae784d9 · executada el 15/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/members/tests apps/core/tests/test_personal_nav_subpages.py -q
  2892 passed
  $ pytest -m e2e apps/core/tests/e2e/test_carnet_079.py apps/core/tests/e2e/test_carnet_3d.py -q
  5 passed
  ```
