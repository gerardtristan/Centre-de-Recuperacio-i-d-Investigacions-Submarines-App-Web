# CAT-05 · Instruccions de l'actualitza: el D2 tal com és i la prova «fer-se soci»

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 07:10 | fe96ede8 | document | [A comprovar] |

**En tres línies:** el propietari va demanar (20/12/2026) que les instruccions del subagent «catàleg» seguissin el D2 tal com és. La primera passada ja s'havia fet ([CAT-04](CAT-04.md), PR #891) sense tocar `COM-ACTUALITZAR.md`, i no havia apuntat cap opció per defecte. Per això la correcció la fa la sessió CATÀLEG.

## Què s'ha fet
- [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md), apartat 9: un dubte reversible o configurable també s'apunta a `pendents.md` i al tauler, amb l'opció per defecte marcada com a aplicada i sense esperar resposta. Al retorn al PILOT, va a la línia «Opcions per defecte aplicades» i no surt com a pregunta al resum D4.
- Apartat 10: si la prova e2e «fer-se soci» torna a fallar al CI de la PR del catàleg, el subagent ho diu al PILOT. El subagent no hi pot tocar res, perquè és codi. El PILOT la reprodueix i l'arregla, amb tres intents com a màxim, o l'apunta a `pendents.md`.

## Problemes trobats
- La prova «fer-se soci» (`test_flux_fer_se_soci.py`) va fallar una vegada a la PR #883 per un temps d'espera esgotat (`Locator.check`), sense cap canvi de codi. A la següent execució va passar.

## Evidències
- Document: `docs/funcionalitats/COM-ACTUALITZAR.md · 20/12/2026`
