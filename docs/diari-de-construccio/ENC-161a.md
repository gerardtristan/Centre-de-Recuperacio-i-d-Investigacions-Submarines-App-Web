# ENC-161 (a) · Fotos WebP a la web

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 16:55 | d32a8837 | 80 unitàries (pujades, fotos, vídeo i dades de demostració), en local | [A comprovar] |

**En tres línies:** la web ja accepta fotos WebP, que és el que baixen molts navegadors. Es guarden sense el lloc on s'han fet i en un format que s'obre a tot arreu. Les HEIC de l'iPhone encara no, i ara el missatge diu què cal fer.

## Què s'ha fet
- **Un WebP** es comprova pel contingut, es gira com toca i es desa com a JPEG o, si té transparència, com a PNG.
- **D'un fitxer amb diverses imatges** (una animació, una ràfega) només se'n desa la principal.
- **Una foto HEIC** es rebutja i es demana en JPG, amb el mateix text que als documents de llicència.

Encàrrec: [ENC-161](../plans/millores-2026-12/lot-j.md#enc-161). Regla: [RN-M07-19](../planning.md#M07-addenda-106).

## Decisions i perquè
- **Cap biblioteca nova per a HEIC** ([P-1374](../decisions/pendents.md)). La decisió [141](../decisions/141-respostes-del-propietari-del-30-12-2026-tarda.md) en permetia una amb tres condicions, i cap no les compleix totes: la de llicència clara (`pi-heif`) es va deixar de mantenir el juny i porta errors de seguretat ja arreglats en versions posteriors; la que és al dia (`pillow-heif`) porta un codificador amb llicència GPL.
- **L'auditoria automàtica no n'hi ha prou:** `pip-audit` dona per bona `pi-heif`, perquè no mira les biblioteques en C que hi ha dins del paquet.

## Com se sap que funciona
`test_uploads_106.py`: un WebP girat i amb ubicació es desa dret i sense; una animació d'uns 100 bytes que diu que fa 16.383 × 16.383 px es rebutja només amb la capçalera; una HEIC inventada amb ubicació no es desa.

## Termes nous
- **HEIC:** el format de foto de l'iPhone. Ocupa menys que un JPG, però els navegadors no l'obren.
