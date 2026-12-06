# decisio-109 · Respostes del propietari del 06/12/2026

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 06/12/2026 11:38 | 78591e95, 2999e06d | cap (document) | [A comprovar] |

**En tres línies:** el propietari va respondre per escrit les preguntes obertes de Google i les claus d'accés, la de les sessions en assignar un rol, les del menú de la web i les que ja es van construir amb l'opció per defecte, i va donar el «fusiona» de la #644. Tot queda escrit a la [109](../decisions/109-respostes-del-propietari-del-06-12-2026.md). Dues respostes canvien el que hi ha construït: la clau d'accés compta com a doble factor (P-792 B) i assignar un rol tanca les sessions (P-330 C).

## Què s'ha fet
- Decisió 109, amb la taula de respostes, la tasca de cadascuna i què canvia; fila a l'índex de les decisions.
- `pendents.md`: P-330, P-693, P-707, P-720, P-751, P-772, P-773, P-775, P-800, P-801 i P-810 passen a «Resolts» (P-720, P-751, P-772 i P-773, com a resposta provisional del propietari fins que la junta ho vegi) i surten del tauler.
- Les P-790 a P-794 encara no són a `master`: arriben amb la #644, que era oberta quan es va fer aquesta branca. Es passen a «Resolts» quan la #644 sigui a `master`.
- Estat: T-RP-02c passa a «per fer»; files noves T-M07-36e (casella del compte, P-693) i T-M07-39 (menú «Activitats» i àncora del bloc de títol). La T-M01-55c (P-792 B) s'afegeix a l'estat del 01 quan la #644 sigui a `master`.
- `fase2-pendents-externs.md` posat al dia: què queda, qui respon i les respostes provisionals que ha de veure la junta.

## Decisions i perquè
- **Cap regla congelada (D1) no canvia.** Les que sí que canvien (CA-05.1 de la spec 00; CA-M07-10, `MenuItem` i el bloc `heading` del 07) van en branques a part, amb una edició al lloc de cada regla.
- **P-330:** el propietari va escriure la lletra C amb una frase que descriu el cas de la B. S'aplica la C (la lletra, la recomanada, la més conservadora), i la decisió ho diu perquè ho pugui corregir.
- El número T-M07-38 que es va proposar per al menú ja era d'una altra tasca feta (permisos del Resp. comunicació): el menú és la T-M07-39.

## Problemes trobats
- Cap.

## Termes nous
- **Àncora**: la part `#nom` d'una adreça, que porta a una secció concreta dins d'una pàgina.
