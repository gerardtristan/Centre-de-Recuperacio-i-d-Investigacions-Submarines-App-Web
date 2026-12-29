# ENC-065 (segona part) · Una segona foto amagada no es queda en un PDF públic

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 10:32 | 22fce064; segona passada (10:58), b0635510 | 4.468 unitàries i, a la segona passada, 396 (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** alguns mòbils enganxen una segona foto al final d'un JPG, i pot dir on s'ha fet. Quan una foto així era dins d'un PDF de la web, la neteja no hi arribava. Ara talla la foto on s'acaba la primera imatge.

## Què s'ha fet
- **La mateixa neteja per a tot:** les fotos dels carnets, de les sortides, dels comentaris i de dins d'un PDF passen per `apps/core/jpeg.py`. Abans n'hi havia dues versions, i només una s'havia corregit.

Encàrrec: [ENC-065](../funcionalitats/encarrecs.md#enc-065) (decisió 131). Trobat a la revisió de l'[ENC-146 (b)](ENC-146c.md).

- **Una foto escrita dins del contingut de la pàgina** no es pot netejar amb seguretat. El PDF es rebutja i es diu què cal fer: obrir-lo, imprimir-lo a PDF i pujar la còpia.
- **Una foto amb el tipus apuntat en un altre lloc del PDF** ara també es neteja.
- **Als comentaris de l'[ENC-146 (b)](ENC-146c.md):** si la connexió cau just després de desar, els fitxers ja no s'esborren. Si un fitxer sobrant no es pot esborrar, la persona veu igualment l'error de debò. I si el compte es desactiva mentre es pugen els fitxers, no es publica res.

## Decisions i perquè
- **Al nucli i sense Django:** el PDF es neteja en un procés a part que no carrega la plataforma. Aquell fitxer només fa servir la biblioteca estàndard, i així cap mòdul no depèn d'un altre.

## Problemes trobats
- Pujar PDF a la web continua apagat (`website.pdf_uploads_enabled`): el problema no ha arribat a cap PDF publicat.

## Com se sap que funciona
- Una prova neteja, amb el procés de debò, un PDF amb una foto i una altra d'enganxada amb nom i GPS. Fallava abans de l'arreglament. La imatge que es veu és idèntica.

## Evidències
- Sense captures: no canvia cap pantalla.
- Sortida de proves · commits 22fce064 i b0635510 · executada el 29/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (activitats, llicències, web, plantilles, RGPD i fitxers)
  4468 passed
  $ pytest -q (comentaris, fitxers, carnets i PDF, a la segona passada)
  396 passed
  ```

## Termes nous
Cap.
