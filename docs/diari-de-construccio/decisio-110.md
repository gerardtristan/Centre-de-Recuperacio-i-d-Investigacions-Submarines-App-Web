# decisio-110 · Respostes provisionals del propietari del 06/12/2026

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 06/12/2026 18:54 | 51a0bd32 | cap (document) | [A comprovar] |

**En tres línies:** el propietari va donar una resposta provisional a les preguntes que esperaven la junta, el tresorer i la gestoria (fotos, avís de YouTube, adreces de l'RGPD, factura a una empresa, lloguer pagat, excepció de client, benvinguda i termini legal). Totes queden obertes fins que les confirmi qui toca, i cap interruptor no s'encén abans. Tot és a la [110](../decisions/110-respostes-provisionals-del-propietari-del-06-12-2026.md), amb les que no es poden respondre des d'aquí (P-774, Q-23, P-44 i P-45).

## Què s'ha fet
- Decisió 110: la taula de respostes provisionals, qui confirma cadascuna, quin interruptor queda apagat i què canvia al que hi ha construït; fila a l'índex de les decisions.
- `pendents.md`: P-41, P-574, P-624, P-592, P-531, P-710, P-770 i P-412 (Q-14) es queden a «Oberts», marcades «Resposta provisional del propietari (06/12/2026, 110)» amb qui confirma. P-44, P-45 i P-774 porten què es fa mentrestant.
- Tauler: cap pregunta no en surt; la resposta provisional s'afegeix al «perquè», com les de la 104. YAML comprovat amb `yaml.safe_load`.
- `fase2-pendents-externs.md`: qui ha de confirmar què, les respostes provisionals noves i la llista de les cinc guies en esborrany, amb l'enllaç i qui les ha de llegir.
- Estat: tasques noves «per fer» T-M07-40 a T-M07-44 i T-M02-57 (els canvis de codi que demanen les respostes; els fan altres carrils).

## Decisions i perquè
- **Cap regla congelada (D1) no canvia:** les seccions del 01, el 04, el 05a i el 05b només hi toquen el termini legal, i els 6 anys ja hi són.
- **Dues regles no congelades del 07 sí:** el text literal de l'avís de YouTube (excepció de la RN-M07-09) i el termini de 12 mesos de l'excepció de client (RN-M07-06). Van en una branca a part, perquè el «fusiona» del propietari només cobria les congelades.
- La P-41 no canvia cap regla: quan l'autor no se sap, l'autor registrat és «C.R.I.S.», i el crèdit surt «Foto: C.R.I.S.».

## Problemes trobats
- La P-531 era a «Resolts» amb el format i l'estat d'«Oberts» (una fila posada al lloc equivocat). Ha tornat a «Oberts».

## Termes nous
- **Petició per trossos (`Range`)**: el navegador demana només una part d'un fitxer (per exemple, el principi d'un vídeo) i el servidor respon amb «206 Partial Content». El Safari de l'iPhone ho fa servir per reproduir vídeos.
