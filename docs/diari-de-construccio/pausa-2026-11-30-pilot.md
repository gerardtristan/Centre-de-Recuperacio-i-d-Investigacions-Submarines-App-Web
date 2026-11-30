# Pausa del projecte (PILOT, 30/11/2026)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/11/2026 17:25 | (vegeu la PR) | Cap (només documentació) | [A comprovar] |

**En tres línies:** el propietari ha posat el projecte en pausa. S'han fusionat les PR que tenien el CI verd (#619 i el lot 2, #634), el lot 3 i unes proves de revisió han quedat com a PR en esborrany «[EN PAUSA]» (#637 i #638), i tot el que hi havia als arbres de treball i al stash és a GitHub amb el prefix `arxiu/pausa-2026-11-30/`. La nota diu què queda de la fase 2, què espera cadascú i com reprendre-ho.

## Què s'ha fet
- Nota de pausa: [`docs/estat/pausa-2026-11-30-pilot.md`](../estat/pausa-2026-11-30-pilot.md), enllaçada des de `docs/estat/README.md`.
- Cap carril ni agent en marxa. Cap interruptor D1 a D6 ni la decisió 100 tocats.

## Decisions i perquè
- **Arxiu amb prefix:** les 482 branques i caps locals que no eren a GitHub (la majoria, branques velles ja plegades en lots) es pugen amb el prefix `arxiu/pausa-2026-11-30/` per no barrejar-les amb les branques de feina; abans, gitleaks sense troballes.
- **El lot 3 no es fusiona:** no ha passat el CI i porta canvis del nucli; queda en esborrany amb el que li falta.

## Problemes trobats
- Cap.

## Com se sap que funciona
- `git rev-list --branches --not --remotes` no torna cap commit: no queda cap branca només a l'ordinador.
