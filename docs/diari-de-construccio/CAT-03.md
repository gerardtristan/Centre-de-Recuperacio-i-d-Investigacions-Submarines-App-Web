# CAT-03 · Instruccions perquè el catàleg s'actualitzi sol

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 19/12/2026 23:45 | 5aefa0fa | document | [A comprovar] |

**En tres línies:** a partir d'ara, el PILOT llança un subagent «catàleg» quan acaba cada lot, i aquest subagent fa l'«actualitza». Les seves instruccions, completes i sense dependre de cap altra sessió, són a [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). De passada, s'ha tret la Junta d'una funció de l'índex per perfil on no hi havia de ser.

## Què s'ha fet
- [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md) explica, pas per pas:
  - d'on parteix: la línia «Revisat fins a la PR #N» de l'historial i les PR fusionades des d'aquí, de totes les sessions, amb la secció «Per al catàleg» i el diff;
  - quina àrea toca cada fitxer del codi;
  - el format de cada fitxa;
  - com es posen al dia les connexions, el recompte, l'índex per perfil, l'historial, les mancances i els encàrrecs;
  - les preguntes noves, des de la sèrie P-1200 i amb la regla D2;
  - les comprovacions, la PR `risc:baix` i què torna al PILOT.
- Índex per perfil: la Junta ja no hi surt a l'[E-24](../funcionalitats/arees/e-web.md#e-24), perquè pujar un vídeo demana el WP4 i el WP3, i la Junta només té el WP4. Ara en té 35. Les altres 35 funcions de la Junta li donen un permís de la matriu; cap no hi és només perquè s'esmenta una decisió de la junta.
- El [catàleg](../funcionalitats/cataleg.md) enllaça el fitxer nou.

## Decisions i perquè
- L'índex per perfil es posa al dia a mà, amb la taula de regles que hi ha al fitxer nou. L'script que el va generar era fora del repositori, i aquesta sessió no hi pot posar codi.
- Les instruccions inclouen un script curt de comprovació d'enllaços, dins del document. Aquest script no és cap fitxer de codi.

## Com se sap que funciona
- L'script de comprovació d'enllaços s'ha passat tal com és al document, sobre `docs/funcionalitats/`, i no ha trobat cap enllaç trencat.

## Evidències
- Document: `docs/funcionalitats/COM-ACTUALITZAR.md · 19/12/2026`
