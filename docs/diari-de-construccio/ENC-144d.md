# ENC-144 · Retocs de menú i de pantalla (inscripció presencial, comentaris i medi ambient)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 09:57 | 95290ebf | 1.468 unitàries i de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** la inscripció presencial i la fitxa d'un projecte ambiental marquen l'entrada del menú que toca. L'error de la talla surt com un error i a sota del camp. A la finestra de retirar un comentari, els dos botons van junts.

## Què s'ha fet
- Menú: la inscripció presencial marca «Cursos» o «Activitats»; la fitxa d'un projecte, «Medi ambient».
- `core/inscripcio/_material.html`: l'error de la mida va al camp (vora vermella i text d'error); el de la tria, a la tria.
- `core/_fil_comentaris.html`: «Deixa'l» al costat de «Retira'l».
- `docs/design-system.md` §6.33: les tres pestanyes de «Medi ambient».

## Decisions i perquè
- La classe `camp-error` no existia al full d'estils: per això l'error sortia com un text qualsevol. Ara fa servir `errorlist`, com la resta d'errors.

## Seguretat i privacitat
Cap canvi a models, serveis, vistes ni permisos.

## Què queda
L'entrada cap a la inscripció presencial per a qui té AC5 només de les seves activitats i no té AC7: proposta enviada, sense construir.

## Captures
![L'error de la talla, 390 px](captures/2026-12-29_0957_ENC-144d_talla-390.png)
![L'error de la talla, 1280 px](captures/2026-12-29_0957_ENC-144d_talla-1280.png)
![La finestra de retirar un comentari, 1280 px](captures/2026-12-29_0957_ENC-144d_retirar-1280.png)

*29/12/2026 09:57 (Europa/Madrid) · local, dades inventades · commit 95290ebf*
