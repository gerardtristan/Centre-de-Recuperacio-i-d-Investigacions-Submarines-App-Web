# 118. Paleta del tema clar: targetes més clares que el fons, sense relleu

- **Data:** 15/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 15/12/2026: P-980, opció A, «definitiva»).
- **Completa:** l'[auditoria de disseny](../plans/auditoria-disseny-2026-12.md) (T-DX-220, CF1a i CF1b; P1-1) i el sistema de disseny, [§2.1](../design-system.md#21-superfícies-text-i-accions).

## Context

Al tema clar, el fons de la pàgina era `#CCD0CF` i el de les targetes `#9BA8AB`, més fosc. La targeta no destacava, s'enfonsava, i les ombres de relleu de les targetes, els botons i el segmentat feien que tot tingués el mateix pes. El §2.1 del sistema de disseny encara documentava una paleta anterior (`#f2f5f8` i blanc), i la paleta vigent no s'havia registrat mai com a decisió.

## Decisió

1. **Al tema clar, la targeta (`--c-superficie`) és més clara que el fons:** `#E4E8E7` (primitiu nou `--escuma`) sobre `#CCD0CF` (`--boira`), que es manté.
2. **La targeta és plana:** sense ombra de relleu, amb una vora fina (el text barrejat al 14 %).
3. La resta de la paleta es queda com és: pou `#BCC3C4`, flotant `#DCE0DF`, text `#11212D` i `#253745`, i el daurat `#f5c43a` per a l'acció principal i l'entrada activa (avisos sense daurat: P-981 A, T-DX-231). El tema fosc no canvia.
4. Contrastos al clar, sobre la targeta: text 13,3:1, text secundari 9,9:1, vora forta 7,3:1 i vora del daurat 5,0:1, tots per sobre de WCAG AA.

## Conseqüències

- `static/css/tokens.css`: `--escuma`, `--c-superficie` i les ombres internes de la targeta (`--neu-sup-*`) per al to nou. `.targeta` sense `box-shadow`.
- `docs/design-system.md` §2.1: la taula amb els valors reals i els contrastos.
- El relleu que quedava als botons, al segmentat i als camps es treu a la T-DX-240 (P2 de l'auditoria, «Relleu i previsualitzacions»).

## Font

Missatge escrit del propietari del 15/12/2026, punt 2:

> «P-980 A (targetes més clares que el fons, sense relleu; registra la paleta en una decisió numerada nova)»
