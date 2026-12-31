# ENC-182 (b) · Tancada sense inscrits, l'adreça del club i corregir la foto pròpia

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 31/12/2026 08:30 | 4c1a91262 | 1.277 i 125 unitàries (dues tandes), la matriu de permisos i 56 de navegador, en local | [A comprovar] |

**En tres línies:** si les inscripcions d'una activitat es tanquen sense cap inscrit i l'activitat té costos, el responsable i el tresorer reben un avís que ho diu. L'adreça postal del club es posa una vegada a «Ajustos» i surt a totes les signatures de correu. I qui ha pujat una foto des d'una pàgina en pot corregir el text.

## Què s'ha fet
- **Tancada sense inscrits (P-1354 B):** un sol avís per activitat, per correu i a la safata, amb els costos que té. Tancar, reobrir i tornar a tancar no el repeteix, i no surt mai alhora que el de marge baix. El text del correu es pot editar.
- **Adreça postal del club (P-1398 B):** un ajust que neix buit, a «Ajustos de socis». El posen la secretaria o l'administrador.
- **La foto pròpia (P-1378 B):** qui la va pujar i encara edita alguna pàgina en corregeix el text alternatiu, l'autor i el permís d'ús, a «Fotos». Res més, i queda al registre d'activitat.

Regles RN-M09-14, RN-M07-28 i RN-M07-29 del [pla](../planning.md), [decisió 142](../decisions/142-respostes-del-propietari-del-31-12-2026.md).

## Decisions i perquè
- **El material «si s'omple» no compta com a cost:** sense inscrits no es gasta. Compten els costos previstos escrits a mà, les despeses ja imputades, les comissions, la factura de lloguer i el material ja assignat (P-1425).
- **L'adreça és a «Ajustos de socis»,** com el text del carnet: la secretaria ja veu aquest apartat. Els ajustos de la base comuna no els veu, i obrir-los-hi li n'ensenyaria d'altres.
- **De qui és la foto** ho diu el compte que la va pujar, que ja es desava. Per això també compten les d'abans. No es desa si va ser des d'una pàgina o des de la biblioteca.

## Problemes trobats
Una adreça escrita en dues línies hauria sortit enganxada al camp de la signatura, que és d'una sola línia. Ara les línies s'ajunten amb un espai.

## Com se sap que funciona
`test_alerts.py` (marges), `test_cost_previst_enc180.py`, `test_signatures_enc168.py`, `test_biblioteca_fitxa_enc178.py` i, al navegador, `test_signatures_enc168.py`, `test_biblioteca_fotos_enc178.py` i `test_fotos_pantalla_enc161.py`.

## Captures
![Corregir la foto pròpia, 1280 px](captures/2026-12-31_0830_ENC-182b_foto-propia-1280.png)
![Corregir la foto pròpia, 390 px](captures/2026-12-31_0830_ENC-182b_foto-propia-390.png)
![L'ajust de l'adreça, 1280 px](captures/2026-12-31_0830_ENC-182b_ajust-1280.png)
![L'ajust de l'adreça, 390 px](captures/2026-12-31_0830_ENC-182b_ajust-390.png)
![La signatura amb l'adreça, 1280 px](captures/2026-12-31_0830_ENC-182b_signatures-1280.png)
![La signatura amb l'adreça, 390 px](captures/2026-12-31_0830_ENC-182b_signatures-390.png)

*31/12/2026 08:30 (Europa/Madrid) · local, dades inventades · commit 4c1a91262*
