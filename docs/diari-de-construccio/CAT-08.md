# CAT-08 · Catàleg al dia fins a la PR #940

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 19:15 | e4bfe239 | document | verd a la #946 |

**En tres línies:** quarta passada del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #920 a #938; la #939 i la #940 només n'agrupen d'altres. El recompte passa de 366 a 369 funcions, amb 12 sense pantalla en lloc de 21.

## Què s'ha fet
- **Àrees:** tres funcions noves: A-89 (safata d'avisos), i C-93 i D-51 (dades del material i del mòdul 09 per a l'RGPD). Ja tenen pantalla D-16, D-21, D-22, D-23, C-07, C-76 i C-80. D-46 i D-47 també en tenen, però són apagades amb la facturació.
- **Catàleg:** recompte (369: 300 funcionen, 42 apagades, 15 fictícies, 12 sense pantalla), connexions, historial i índex per perfil.
- **Mancances:** resoltes MAN-09, 14, 28, 30, 35, 43 i 44; en part, MAN-20. Noves: MAN-45 a MAN-49.
- **Encàrrecs:** fets ENC-004, 009, 010, 012, 015, 019, 021 i 022. Nous, amb la cua del propietari del 22/12/2026: ENC-023 a ENC-032.

## Problemes trobats
- L'historial deia de la #897 més del que va fer: només va canviar una pantalla. Corregit.
- La MAN-45: la pantalla de les factures prometia tornar a provar les que fallen, i res no ho feia. És l'encàrrec següent de facturació.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els enllaços i les àncores existeixen; gitleaks no troba res.

## Evidències
- Document: `docs/funcionalitats/ · 22/12/2026`
