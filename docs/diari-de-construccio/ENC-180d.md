# ENC-180 (d) · Medi ambient, dades d'una persona i ajuts

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 10:00 | d43e1b73 | 1.152 unitàries i 54 de navegador | [A comprovar] |

**En tres línies:** un document de recerca es pot lligar a un projecte. Si dues persones corregeixen alhora els resultats d'una activitat, la segona veu què ha canviat i no tapa res. Dues regles de dades personals queden fetes, però apagades.

## Què s'ha fet
- **Documents i projectes:** en pujar un document es pot triar un projecte. Surt a «Documents» i a la fitxa del projecte.
- **Dues persones alhora:** si algú ha desat mentrestant, no es desa res. La pantalla ensenya el que hi ha ara i conserva el que s'havia escrit. Val per als resultats i per a les dades pròpies de la fitxa d'una activitat.
- **Còpia de les dades d'una persona:** el text dels seus comentaris va amb les notes que s'han de revisar. Sense revisió, la còpia diu que hi ha un text per revisar.
- **Ajuts:** passat el termini legal, també es destrueix la resolució que una altra va substituir, si l'ajut té algun ingrés. La vigent no es toca.

Encàrrec: [ENC-180](../funcionalitats/encarrecs.md#enc-180), regles RN-M02-60, RN-M02-68 i RN-M09-31 del [pla](../planning.md), [decisió 140](../decisions/140-respostes-del-propietari-del-30-12-2026.md).

## Decisions i perquè
- **Un projecte acabat no es pot triar, però conserva els documents que té.** És el que ja fan les activitats.
- **El formulari porta una empremta del que ha ensenyat,** com el canvi d'instructor. Es compara amb l'activitat bloquejada. Un doble clic no és cap conflicte.
- **Un comentari retirat no surt a la còpia** (P-1372) i **el projecte d'un document ja pujat no es canvia** (P-1373): són les opcions prudents fins que hi hagi resposta.
- **Una resolució que és el document d'un ingrés** la continua decidint el servei dels ingressos.

## Seguretat i privacitat
Cap permís nou. La revisió dels comentaris és la que ja hi havia, darrere del seu interruptor. Tots dos interruptors, el de la revisió i el de les destruccions, continuen apagats.

## Com se sap que funciona
`test_medi_ambient_enc180d.py` (amb dos desats alhora de debò i l'exportació sencera), `test_grants_enc179.py` i, al navegador, `test_dades_propies_enc164.py` i `test_medi_ambient_pestanyes_enc147.py`.

## Captures
![Els resultats han canviat mentrestant, 1280 px](captures/2026-12-30_1000_ENC-180d_resultats-canviats-1280.png)
![Els resultats han canviat mentrestant, 390 px](captures/2026-12-30_1000_ENC-180d_resultats-canviats-390.png)
![La fitxa del projecte amb un document seu, 1280 px](captures/2026-12-30_1000_ENC-180d_projecte-documents-1280.png)
![La fitxa del projecte amb un document seu, 390 px](captures/2026-12-30_1000_ENC-180d_projecte-documents-390.png)

*30/12/2026 10:00 (Europa/Madrid) · local, dades inventades · commit d43e1b73*
