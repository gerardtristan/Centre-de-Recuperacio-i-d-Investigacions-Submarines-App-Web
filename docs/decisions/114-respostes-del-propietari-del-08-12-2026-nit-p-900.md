# 114. Resposta del propietari del 08/12/2026 (nit) a la P-900: una carpeta per tipus a l'emmagatzematge privat i la neteja dels fitxers sense fila

- **Data:** 08/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 08/12/2026, a la nit). La resposta a la P-900 és **definitiva**. La lectura de «es mouen … que no esborra res» és la P-890, oberta (reversible).
- **Completa:** la P-12c (comprovants a `comprovants/`, #693), [`pendents.md`](pendents.md) (la P-900 passa a «Resolts» i s'hi obre la P-890) i el [tauler](tauler-preguntes.yml) (se'n treu la P-900 i s'hi afegeix la P-890). Corregeix la [113](113-respostes-del-propietari-del-08-12-2026-p-895.md) en un punt: la T-M07-47 no espera la P-843 (vegeu «Conseqüències»).

## Context

La P-12c (#693) va posar els comprovants d'un pagament a mà en una carpeta pròpia (`comprovants/`) i una tasca diària que n'esborra els fitxers sense fila (`PrivateFile`) de més de 24 h: si la transacció que els havia de registrar es desfà, el fitxer no queda perdut. Els altres tipus que es desen dins d'una transacció van a l'arrel de l'emmagatzematge privat, i allà no es poden netejar perquè l'arrel també té les imatges de la web (`MediaAsset`), que no tenen `PrivateFile`. Un fitxer sense fila pot tenir dades personals (una foto d'una titulació, un document de despesa) i ni l'esborrat ni l'exportació d'una persona (RGPD) el troben. Es va obrir la P-900, irreversible (RGPD), amb l'opció A (res de moment) per defecte. El 08/12/2026, a la nit, el propietari la va respondre per escrit.

## Decisió

### Una carpeta per tipus i la mateixa neteja que els comprovants (P-900, B, definitiva)

1. **Una carpeta pròpia a l'emmagatzematge privat per a cada tipus que es desa dins d'una transacció.** Els tipus de `PrivateFile.Kind` que hi entren:

   | Grup | Tipus (`PrivateFile.Kind`) |
   |---|---|
   | Despeses | `expense_invoice`, `expense_bank_proof`, `expense_masked_copy` |
   | Titulacions | `certification_photo` |
   | Fotos de l'entorn | `environment_photo` |
   | Factures emeses | `issued_invoice` |

   Els noms de les carpetes són un format (es queden al codi, com `comprovants/`) i els fixa la tasca.
2. **La mateixa neteja que la P-12c fa amb els comprovants:** tasca diària, marge de 24 h (`ORPHAN_MIN_AGE`), **només dins de cada carpeta i mai a l'arrel**, on hi ha les imatges de la web. Si no es pot llistar una carpeta, no s'esborra res d'aquella carpeta.
3. **Els fitxers nous van a la seva carpeta.**
4. **Els que ja hi ha a l'arrel** (ara només de proves) **es mouen amb una migració de dades que no esborra res** i que deixa al registre d'activitat quants n'ha mogut.
5. **Amb les seves proves**, també la que comprova que **una imatge de la web (`MediaAsset`) no es toca mai**: ni la neteja ni la migració.

### Fora d'abast: es queden on són

- `gdpr_export` (exportació RGPD) i `grant_package` (paquet de justificació d'un ajut): no són a la llista del propietari. Es queden a l'arrel; l'exportació continua caducant amb `purge_expired`.
- `payment_proof`: ja té `comprovants/` i la seva neteja (P-12c); no canvia.

### Com s'entén «es mouen … que no esborra res» (P-890, reversible)

La migració **copia** cada fitxer a la seva carpeta, **comprova que la còpia és idèntica byte a byte**, **apunta la fila `PrivateFile` a la clau nova** i **només llavors treu l'original de l'arrel**. No es perd cap contingut: si la còpia falla o no és idèntica, l'original es queda a l'arrel i la fila no es toca. El xifratge no depèn de la clau (`crypto.encrypt_bytes`), de manera que un fitxer xifrat copiat igual es continua obrint.

És una lectura de l'equip, no del propietari: va a la **P-890** (D2, **tipus: reversible**, perquè abans de producció només hi ha dades de proves i no es perd res), amb aquesta lectura per defecte. **Bloqueja:** res. **Respon:** propietari. **Tasca:** T-M00-16.

## Regles del pla

- **Cap regla del pla no canvia.** Cap regla de [`planning.md`](../planning.md) no descriu l'organització de l'emmagatzematge privat, `comprovants/`, l'arrel ni la neteja dels fitxers sense fila (comprovat el 08/12/2026); el detall és al docstring d'`apps/core/files.py`. No cal cap PR `risc:alt` a part.
- **Cap regla congelada (D1) no canvia** (etiqueta `spec-fase1-v1`).

## Conseqüències

- Tasca nova (estat, D1): **T-M00-16**, del PILOT (carril B): les carpetes, `files.store` a la carpeta del tipus, la neteja estesa a cada carpeta dins la tasca diària (`core.tasks`), la migració de dades amb el recompte al registre d'activitat i les proves (també la del `MediaAsset` intacte). Toca el nucli (`apps/core`) i porta una migració: no va en paral·lel amb cap altra PR que toqui `apps/core` o en tingui.
- La P-900 deixava el nivell 1 pendent d'aquesta resposta: amb la T-M00-16 feta, aquest punt queda resolt.
- **Correcció a la [113](113-respostes-del-propietari-del-08-12-2026-p-895.md)** (Conseqüències, segon punt): la T-M07-47 **no espera la P-843**. El propietari la va respondre el 07/12/2026 ([111](111-respostes-del-propietari-del-07-12-2026.md), A, cap pantalla nova) i no espera ningú de fora. La T-M07-47 es queda **pendent fins que es faci la pantalla de pujada de fotos de la web**; no es comença ara.

## Font

Missatge escrit del propietari del 08/12/2026 (nit):

> «P-900: B. Una carpeta pròpia a l'emmagatzematge privat per a cada tipus que es desa dins d'una transacció (despeses, titulacions, fotos de l'entorn i factures emeses), i la mateixa neteja que la P-12c fa amb els comprovants: tasca diària, marge de 24 h, només dins de cada carpeta, mai a l'arrel on hi ha les imatges de la web. Els fitxers nous van a la seva carpeta; els que ja hi ha a l'arrel (ara només de proves) es mouen amb una migració de dades que no esborra res i que deixa al registre quants n'ha mogut. Amb les seves proves, també la que comprova que una imatge de la web (MediaAsset) no es toca mai. Registra-ho en una decisió numerada nova (114), i pendents.md i el tauler al dia. Si cal canviar una regla del pla, en una PR a part que esperarà el meu «fusiona».
> P-843 no espera ningú de fora: la vaig respondre el 07/12 (A, cap pantalla nova). La T-M07-47 es queda pendent fins que es faci la pantalla de pujada de fotos de la web; no la comencis ara.»
