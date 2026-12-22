# ENC-022a · Centres de busseig i tarifes de lloguer

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 23:35 | 382e3045 | 8 unitàries noves, 1 e2e nova | [A comprovar] |

**En tres línies:** des de la #913 es podia assignar material «llogat», però el servei demana una tarifa vigent del centre i no hi havia cap pantalla per entrar-la: l'opció sempre fallava i la llista de lloguer sortia buida ([MAN-44](../funcionalitats/mancances.md)). Ara, a «Material → Centres i tarifes», es crea un centre, se n'entren les tarifes per tipus de material i es desactiva; amb una tarifa vigent, el lloguer s'assigna i surt a la llista.

## Què s'ha fet
- Vista `apps/equipment/views_centres.py` i plantilles `templates/equipment/centres.html` i `centre.html`: la llista de centres (tarifes vigents i estat) amb l'alta; la fitxa amb les tarifes vigents, «Una tarifa nova» (tipus, com en diu el centre, cost, preu de soci i de no soci, vigent des del, motiu), «Retirar una línia» (línia, des del, motiu), les dades del centre, «Desactiva el centre» o «Torna'l a activar» i l'historial de versions.
- Rutes `material/centres/` i `material/centres/<id>/`; entrada de menú «Centres i tarifes» al grup Material, just després de «Cost d'ús» (tots dos són preus), amb la fitxa com a filla. Text provisional per a DISSENY.
- Detall: [encàrrec ENC-022](../funcionalitats/encarrecs.md#enc-022), punt (a), i [M03](../planning.md#M03) (T-M03-05 i T-M03-25).

## Decisions i perquè
- **Una tarifa nova d'un tipus que ja en té és la versió nova de la vigent** (`replaces`): així la vella queda substituïda, no es toca i els lloguers ja assignats conserven els imports (RN-M03-06, CA-M03-05).
- **Tot pels serveis de `centres.py`:** la data no anterior a avui, el motiu obligatori, el registre i l'avís de canvi de diners al tresorer i la junta (`business_settings.notify_money_change`, RN-AJ-04) ja hi eren. Cap preu al codi.
- **Permisos:** MT8 d'edició per canviar; amb MT8 de consulta (el responsable de cursos i sortides) es veu sense formularis i el servidor torna 404 a qualsevol POST; sense MT8, «no trobat».
- **El càrrec del lloguer al participant continua apagat (P-531):** aquesta pantalla no el toca.

## Problemes trobats
- L'avís al tresorer només surt si hi ha un tresorer amb correu de notificacions: la prova en crea un.

## Com se sap que funciona
- Primer la prova que falla: `test_centre_views.py` fallava (les rutes no existien).
- Proves de crear, editar i desactivar; de la versió nova (la vella no es toca, registre i dos avisos al tresorer); dels errors (data passada, sense motiu); de retirar una línia; del responsable de cursos (només veu); i de «no trobat» sense MT8 (secretaria, junta i instructor).
- E2e `test_a_centre_tariff_makes_the_rental_work` a 1280, 390 i 320 px: crea el centre, entra la tarifa, assigna «Llogat» a «Material dels participants» i genera la llista de lloguer amb la línia.

## Evidències
- Captures: `captures/2026-12-21_2327_ENC-022a_centre-tarifes-1280.png` i `-390.png`; `captures/2026-12-21_2327_ENC-022a_llista-lloguer-1280.png` i `-390.png`
  *21/12/2026 23:27 (Europa/Madrid) · local, dades inventades · commit 382e3045*
