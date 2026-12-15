# decisio-115 · Respostes del propietari del 14/12/2026

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 14/12/2026 23:40 | 1bf91be2 | cap (document) | [A comprovar] |

**En tres línies:** el club no té gestoria ni assessor de protecció de dades: les preguntes que hi anaven les respon el propietari, amb una proposta de l'equip basada en la llei. Les dades es guarden actives, després bloquejades i després anonimitzades, cada termini un ajust; «qui pot…» és sempre un permís editable amb l'Administrador per defecte. Gairebé totes les preguntes que esperaven la junta, la gestoria o l'assessor passen a «Resolts» a la [115](../decisions/115-respostes-del-propietari-del-14-12-2026.md).

## Què s'ha fet
- Decisió 115 i la fila a l'índex de les decisions.
- `pendents.md`: 38 preguntes a «Resolts» (P-890, P-412 amb la Q-14, la conservació, l'RGPD, P-458, P-375, P-376, P-545, P-575, les provisionals confirmades i les opcions per defecte); P-720, P-751, P-772 i P-773, ja resoltes per la 109, ara definitives. La gestoria i l'assessor deixen de ser destinataris de les obertes. Anotada l'autorització de la junta per als mandats de Cluber (P-21) i el domini nou (P-25, 116).
- Tauler: se'n treuen les 35 entrades respostes. YAML comprovat amb `yaml.safe_load`.
- Checklist: punt D6 (porta 2, abans del nivell 1) amb el text literal del propietari sobre la P-890.
- Protocol de protecció de menors: aprovat tal com és.
- `fase1-pendents-externs.md` i `fase2-pendents-externs.md`: només el que encara espera algú.
- Estat: T-M01-16b passa a «per fer»; T-M01-18b i T-M01-22b, fetes; notes a les files que la 115 confirma o que demanen codi nou.

## Decisions i perquè
- Les regles del pla que canvien (RN-M02-35, P-375, P-376, P-545, la conservació i el domini) van en una altra PR `risc:alt`; aquí no es toca `planning.md`.
- La regla «qui pot…» s'ha llegit com «l'Administrador el té per defecte, i qui ja el tenia el conserva»: la P-386 i la P-504 demanen, doncs, un canvi a la matriu inicial.
- La T-M01-22b només esperava una validació professional que el club no té: es tanca.

## Problemes trobats
- La pregunta dels textos dels recordatoris de quota no tenia fila pròpia a `pendents.md` ni al tauler: era la pregunta 1 de la junta a `fase1-pendents-externs.md`.
