# Errors · La destrucció de dades antigues, revisada (23/12/2026)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 10:56 | 454b4b12 | 15 unitàries noves, 1 ampliada i 1 e2e ampliada; 757 dels fitxers afectats i 27 e2e, en verd | [A comprovar] |

**En tres línies:** la plataforma sap destruir noms, NIF i IBAN quan venç el termini legal, però encara ho té apagat. La revisió va trobar casos en què n'hauria destruït massa, o s'hauria aturat a mig fer. Estan arreglats i continua apagat.

## Què passava
- **Un ajut obert.** El nom d'un proveïdor es destruïa encara que la despesa fos d'un ajut per justificar. El paquet de justificació hauria sortit amb «PROV-0001».
- **Un proveïdor ja destruït** es podia tornar a corregir. El nom nou hauria sortit a totes les despeses antigues.
- **Una data impossible.** El formulari accepta una factura de l'any 9999, i una de sola aturava la tasca per a tothom, cada dia.
- **Els NIF que comencen per K, L o M** són de persones sense DNI ni NIE, i no es reconeixien.
- **La mateixa persona amb dues fitxes.** Es destruïa la fitxa antiga encara que l'altra tingués una despesa recent.
- **Dues execucions alhora** apuntaven dues vegades al registre la destrucció del mateix mandat.
- **Els mandats vençuts que no es poden tocar** només sortien als registres del servidor, que ningú del club no mira.

## Què s'ha fet
- El proveïdor s'espera mentre algun ajut amb una despesa seva no sigui tancat. L'app d'ajuts ho diu a la de despeses, que no en sap res.
- Una fitxa destruïda no es corregeix ni s'activa. La llista hi posa «Dades destruïdes» en lloc dels botons, i el missatge diu que se'n creï una de nova.
- Cada registre es tracta per separat. Si un falla, queda al registre d'errors amb el número intern i la tasca continua. També a les dades bloquejades de les persones esborrades.
- Els NIF K, L i M compten com a persones si la lletra de control és correcta.
- El termini d'un proveïdor compta amb les despeses de totes les fitxes amb el mateix NIF.
- El mandat es bloqueja i es torna a mirar abans de destruir res.
- Qui pot revocar mandats rep un avís a la safata amb quants n'hi ha de vençuts que no s'han tocat.

## Decisions i perquè
- **S'espera fins a «tancada», no fins a «justificada».** L'organisme encara pot demanar esmenes. Un ajut denegat que ningú no tanca també fa esperar.
- **La data de l'any 9999 es continua acceptant.** Cap altre formulari té un límit de dates per reutilitzar. Aquell proveïdor no es destruirà mai mentre la data sigui aquesta, i cada dia en quedarà l'error.
- **L'avís surt una vegada per recompte,** com el dels proveïdors. No porta cap nom.
- **Un error ja no fa fallar la tasca de la cua.** Cal mirar el registre d'errors, com amb els recordatoris dels ajuts.

## Com se sap que funciona
- Tretze proves fallaven abans de l'arreglo: dotze de noves i la que s'ha ampliat. Les altres tres vigilen que no es destrueixi ni s'esperi de més.
- La de les dues execucions fa servir dues connexions de debò a PostgreSQL.
- Al navegador, la fitxa destruïda no té cap botó.

## Evidències
- «Proveïdors i categories», amb una fitxa destruïda: ![1280](captures/2026-12-23_1056_errors-destruccions_proveidors-1280.png) ![390](captures/2026-12-23_1056_errors-destruccions_proveidors-390.png)
  *23/12/2026 10:56 (Europa/Madrid) · proves e2e en local, dades inventades · commit 454b4b12*
- Sortida de proves · commit 454b4b12 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (els sis fitxers de les destruccions, amb el codi d'abans)
  12 failed, 63 passed (la de la fitxa destruïda havia fallat a la primera passada)
  $ pytest -q (despeses, facturació, ajuts, mandats, dades bloquejades i avisos)
  756 passed · 7 passed (un fitxer repetit, amb la prova afegida després)
  $ pytest -q -m e2e (les sis que tria el mapa)
  27 passed
  ```
