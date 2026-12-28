# ENC-134 (a) · Els documents d'una llicència i la còpia del DNI, al servidor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 16:11 | 2d268b90, 81b84b68 | 4.621 i 1.581 unitàries, en dues tandes, i 43 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** el servidor ja sap guardar, xifrats, els documents d'una llicència, i esborrar-los sols quan ja no calen. La còpia del DNI només s'accepta si un tràmit la demana, i ara no la demana cap. Encara no hi ha cap pantalla: són la part (b).

## Què s'ha fet
- **Dues taules**, la casella «Demana còpia del DNI» a cada tipus de llicència (sense marcar), el **permís LC12** i **tres ajustos**.
- **Una sola porta per obrir-los**, amb registre de cada obertura. Per a la còpia del DNI cal, a més de l'LC12, el C2.
- **La tasca diària** que esborra els fitxers vençuts, i l'esborrat immediat de la còpia del DNI quan el tràmit s'acaba. La fila es queda, amb qui, quan i per què.

Regla: [RN-M06-29](../planning.md#M06-7-regles). Encàrrec: [ENC-134](../plans/millores-2026-12/lot-d.md#enc-134).

## Decisions i perquè
- **Un HEIC es rebutja, amb un missatge clar**, i **el DNI només s'accepta en foto**: sense obrir la imatge no se li pot treure la ubicació, i en un PDF la marca d'aigua es podria treure.
- **Aquests esborrats neixen encesos.** Els que són darrere d'un interruptor apagat ([132](../decisions/132-respostes-del-propietari-del-24-12-2026.md) i [133](../decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)) toquen registres econòmics que la llei obliga a conservar. Aquí és al revés: el que no es pot fer és guardar una còpia del DNI més temps del necessari.

## Problemes trobats
- **Una prova del navegador del llistat de llicències ha fallat una vegada de tres:** el filtre d'estat no havia refrescat el llistat. No n'hem trobat la causa.
- **Si l'emmagatzematge falla just en acabar un tràmit**, la fila continua viva i la tasca de l'endemà ho torna a provar.

## Evidències
- Sense captures: no hi ha cap pantalla.
- Sortida de proves · commit 81b84b68 · executada el 28/12/2026 en local (PostgreSQL 16), els documents, el menú i el «Mode consulta»: `89 passed`
