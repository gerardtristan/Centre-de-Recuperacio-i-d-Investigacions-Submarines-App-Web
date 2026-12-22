# ENC-025 (b) · Menors de 14 anys inscrits abans, sense representant

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 19:43 | a3d69660 | 5 unitàries noves i l'e2e de la part (a), ampliada; `tools/verifica.py` [A comprovar] | [A comprovar] |

**En tres línies:** una inscripció d'un convidat de menys de 14 anys feta abans de la [part (a)](ENC-025a.md) no té representant. Mentre no en té, no rep cap correu ni cap plaça de la llista d'espera. El taulell la veu a «Participants» i hi registra el representant a «Gestiona».

## Què s'ha fet
- «Participants» diu «Falta el representant» a la fila.
- «Gestiona» deixa registrar-lo o corregir-lo (AC5). Si encara s'ha de pagar i l'adreça és nova, l'enllaç per pagar surt cap al representant i l'anterior deixa de funcionar.
- La llista d'espera salta el menor sense representant, que conserva la posició. Una plaça ja oferta no s'accepta fins que hi és.

## Decisions i perquè
- **La plaça passa al següent:** oferir-la a qui no pot rebre el correu la deixaria aturada fins al final del termini.
- **Una correcció queda al registre amb el valor anterior.** En esborrar el menor, aquests valors passen a la referència.
- **Només surt l'enllaç per pagar.** Els altres correus que no es van poder enviar abans no es tornen a enviar.

## Com se sap que funciona
- `test_convidats_menors_abans_enc025.py`: cap correu fins que es registra; correcció amb registre; només AC5; la llista d'espera i una oferta feta abans.
- e2e a `test_activitats_inscripcio.py`: es corregeix el telèfon a «Gestiona».

## Evidències
- «Gestiona»: ![1280](captures/2026-12-22_1943_ENC-025_menor-gestiona-1280.png) ![390](captures/2026-12-22_1943_ENC-025_menor-gestiona-390.png)
  *22/12/2026 (Europa/Madrid) · local, dades inventades · commit a3d69660*

## Termes nous
- Cap.
