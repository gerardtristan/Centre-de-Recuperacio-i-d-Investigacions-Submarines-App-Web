# P2 CF3d · Opció buida dels desplegables: «Tria…» o «Cap», mai «---------» (T-DX-220)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 04:41 | 8ec96d3a | 3 noves i 1 e2e nova | [A comprovar] |

**En tres línies:** molts desplegables de l'administració començaven amb «---------», l'opció buida que Django posa per defecte (auditoria de disseny, CF3d; traspàs, arqueig, activitats, catàleg, llocs, ajuda, menú, notícies i tutorials). Ara aquesta opció diu «Tria…» si el camp és obligatori i «Cap» si no ho és, en un sol lloc i no formulari per formulari. Els textos que ja havia triat cada formulari (`empty_label`) no canvien.

## Què s'ha fet
- `config/settings/base.py`: `FORM_RENDERER = "django.forms.renderers.TemplatesSetting"` i `"django.forms"` a `INSTALLED_APPS`. Els formularis es pinten amb el motor de plantilles del projecte, i les plantilles dels ginys de Django es continuen trobant.
- `templates/django/forms/widgets/select.html`: la de Django 5.2, igual, però passa a cada opció si el desplegable és obligatori (`required`).
- `templates/django/forms/widgets/select_option.html`: la de Django, però l'opció amb el text exacte «---------» diu «Tria…» (obligatori) o «Cap» (opcional), tots dos traduïbles.
- `apps/treasury/entry_views.py`: el traspàs diu «Tria un compte» i l'arqueig «Tria una caixa», com demana l'auditoria (un `empty_label` per camp).
- `.claude/hooks/e2e_map.py`: la prova e2e nova, al mapa.
- No s'ha tocat cap CSS, plantilla base, navegació ni `demo_data.py`.

## Decisions i perquè
- **Un sol lloc.** L'opció buida surt de tres llocs de Django (`ModelChoiceField`, claus foranes de `ModelForm` i camps amb opcions i `blank=True`, `BLANK_CHOICE_DASH`). Tots tres passen per la mateixa plantilla d'opció.
- **Obligatori o no, segons l'atribut `required` del desplegable.** Django el posa només quan el camp és obligatori i la primera opció és buida.
- **Canviar el renderer no canvia res més.** Cap plantilla del projecte ni de cap app substituïa abans cap plantilla de `django/forms/`, i els formularis es pinten sense el context de la petició, igual que abans. Els botons d'opció i les caselles fan servir les plantilles de Django sense canvis.

## Com se sap que funciona
- `apps/core/tests/test_opcio_buida_cf3d.py` (3 proves): un formulari amb un `ModelChoiceField` obligatori («Tria…»), un d'opcional («Cap»), un amb `empty_label` propi (no canvia) i un camp de text amb opcions i `blank=True` («Cap»); les altres opcions no canvien; la pantalla «Lloc nou» diu «Cap» al centre habitual i no té «---------».
- E2E nova `test_opcio_buida_cf3d.py`: traspàs amb «Tria un compte» i lloc nou amb «Cap», a 1280, 390 i 320 px.
- Les proves que ja comprovaven que no hi havia «---------» (despeses i marge) continuen passant.

## Evidències
- Captura: `captures/2026-12-16_0441_P2-cf3d_traspas-1280.png`
  ![Traspàs entre comptes amb «Tria un compte», 1280 px](captures/2026-12-16_0441_P2-cf3d_traspas-1280.png)
  *16/12/2026 04:41 (Europa/Madrid) · local, e2e, dades inventades · commit 8ec96d3a*
- Captura: `captures/2026-12-16_0441_P2-cf3d_traspas-390.png`
  ![Traspàs entre comptes amb «Tria un compte», 390 px](captures/2026-12-16_0441_P2-cf3d_traspas-390.png)
  *16/12/2026 04:41 (Europa/Madrid) · local, e2e, dades inventades · commit 8ec96d3a*
- Captura: `captures/2026-12-16_0441_P2-cf3d_lloc-nou-1280.png`
  ![Lloc nou amb el centre habitual «Cap», 1280 px](captures/2026-12-16_0441_P2-cf3d_lloc-nou-1280.png)
  *16/12/2026 04:41 (Europa/Madrid) · local, e2e, dades inventades · commit 8ec96d3a*
- Captura: `captures/2026-12-16_0441_P2-cf3d_lloc-nou-390.png`
  ![Lloc nou amb el centre habitual «Cap», 390 px](captures/2026-12-16_0441_P2-cf3d_lloc-nou-390.png)
  *16/12/2026 04:41 (Europa/Madrid) · local, e2e, dades inventades · commit 8ec96d3a*
- Sortida de proves · commit 8ec96d3a · executada el 16/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q
  15195 passed, 1 failed, 295 deselected, 1 xfailed   (la fallada: la e2e nova encara no era al mapa; arreglat)
  $ pytest apps/core/tests/test_verificacio_t_m00_07.py -q
  33 passed
  $ pytest -m e2e apps/core/tests/e2e/test_opcio_buida_cf3d.py apps/core/tests/e2e/test_tresoreria_entrades.py apps/core/tests/e2e/test_activitats_llocs.py apps/core/tests/e2e/test_accessibilitat_tresoreria.py -q
  5 passed   (en tres tandes; test_accessibilitat_tresoreria passa sola: amb la màquina carregada
              havia esgotat el temps d'espera a la pantalla de l'extracte, que aquesta tasca no toca)
  ```

## Fora d'abast
- La resta de la CF3d: «Choose File», les dates «dd/mm/yyyy» i els camps «Ordre».
- Els textos més concrets que l'auditoria proposa per a l'ajuda («Tria un tema»), el menú del web i el catàleg: ara diuen «Tria…».
