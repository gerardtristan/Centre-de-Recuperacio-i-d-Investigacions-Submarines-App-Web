# CAT-15 · Catàleg al dia fins a la PR #1131

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 24/12/2026 18:45 | 869ffa59 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1122 a #1131: el lot Y (respostes de la decisió 133) i l'eina del servidor de proves (#1123). El catàleg continua amb 384 funcions: cap de nova, i cap canvia d'estat.

## Què s'ha fet
- **Àrees:** canvien, entre altres, pagar i revisar un pagament (B-03, B-07 i B-13), registrar un pagament a mà (B-16), «Paga ara» a les pantalles de qui paga (A-34, A-59, A-76, C-21, C-34, C-61 i F-31), editar una sortida (C-10), les propostes de devolució (C-32), el material dels participants amb «Treu-la» (C-82 i C-83), la justificació d'un ajut (D-34, D-36 i D-37) i les destruccions passat el termini legal (D-53, apagada).
- **Interruptors:** cap de nou. Canvia què falta per encendre'n dos: el del lloguer espera la MAN-70 (H10 de la checklist) i el de les destruccions de tercers, només el sí escrit del propietari (H8).
- **Catàleg:** el recompte no canvia (384: 313 funcionen, 46 apagades, 16 fictícies, 9 sense pantalla), ni els 205 valors. Els textos editables passen de 68 a 70, amb «Ja pots tornar a pagar» (F-18). Connexions i historial, al dia.
- **Mancances:** resoltes les MAN-64, MAN-65, MAN-66, MAN-68, MAN-69, MAN-71, MAN-72 i MAN-74. La MAN-67 queda en part (assignar per sessió, P-1268) i passa a «Millora». La MAN-70 i la MAN-73 continuen obertes perquè ho ha dit el propietari. N'hi ha dotze de noves: quatre d'importants (MAN-75, MAN-76, MAN-77 i MAN-82) i vuit millores; surten de les revisions del lot, comprovades al codi.
- **Encàrrecs:** només s'ha posat al dia què falta per encendre l'ENC-052. Cap encàrrec nou i cap pregunta nova.

## Problemes trobats
- El recordatori de quota surt encara que hi hagi un pagament «a revisar» (MAN-75).
- Un pagament a mà només mira l'extracte si hi ha una transferència anunciada (MAN-76).
- Un paquet de justificació que ja no és vàlid encara es pot descarregar (MAN-77), i l'import d'una despesa es pot abaixar per sota del que té imputat a un ajut (MAN-82).
- Dues destruccions deixen fora el motiu de desfer una exclusió (MAN-83) i la resolució d'un ajut denegat o sense ingressos (MAN-84): ho ha de decidir el propietari abans d'encendre-les.
- La #1123 no porta la secció «Per al catàleg»; s'ha llegit del codi.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els canvis no afegeixen cap connexió d'un sol costat; els enllaços existeixen, i cada mancança enllaçada des d'una fitxa és a l'apartat que diu l'enllaç; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla ni s'ha reproduït cap mancança.

## Evidències
- Document: `docs/funcionalitats/ · 24/12/2026`

## Termes nous
- Cap.
