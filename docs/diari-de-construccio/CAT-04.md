# CAT-04 · Catàleg al dia fins a la PR #886

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 04:18 | 379f2473 | document | [A comprovar] |

**En tres línies:** primera passada del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #878 a #886 (les pestanyes del menú, la cua de feina de l'Inici, el disseny de la safata d'avisos i dos permisos nous de la matriu). No hi ha cap funció nova ni retirada: el recompte continua sent de 364 funcions.

## Què s'ha fet
- **Fitxers d'àrea:** el camp «On» de les fitxes que ara són pestanyes (altes i sol·licituds, llicències, remeses i retornats, mandats i campanya, pàgines i destacades, ajuda de la web i contacte). La [F-29](../funcionalitats/arees/f-dashboard-configuracio.md#f-29) passa a ser la cua de feina «Per fer ara» (abans safata «Per revisar»), amb les connexions a les llistes que compta. La Junta té el dashboard (F-01 a F-06 i F-08) i la Secretaria, els enllaços de convidat ([A-33](../funcionalitats/arees/a-base-socis.md#a-33)). La [F-34](../funcionalitats/arees/f-dashboard-configuracio.md#f-34) té les dues pantalles en construcció de la safata d'avisos.
- **Connexions:** el flux 7 ja no té la connexió que faltava entre els missatges de contacte i l'Inici; fila nova de la F-29 a la taula.
- **Catàleg:** base, i índex per perfil (Secretaria 60, Junta 42, President 92).
- **Mancances:** MAN-17 i MAN-22 resoltes a la #886; MAN-09, MAN-21 i MAN-33, en part.
- **Encàrrecs:** l'ENC-004 ja no espera cap pregunta (P-1200 = A i l'ENC-003, fet a la #885).
- **Historial:** el 20/12 i les línies del 19/12 de les #878 a #881.

## Decisions i perquè
- La cua de feina no té fitxa nova: la safata «Per revisar» n'ha passat a ser una part, i la fitxa F-29 es manté amb el nom nou perquè altres fitxers l'enllacen («Dues funcions alhora», a les instruccions).
- Les #878 i #880 no surten a la llista de fusions de `master`: els seus commits hi van arribar dins de les #879 i #881. S'han revisat igualment.
- Cap pregunta nova: res del que han canviat aquestes PR no deixa cap dubte irreversible.

## Com se sap que funciona
- Cap número repetit; el recompte quadra amb les línies «Estat» de cada fitxer d'àrea; l'script d'enllaços no troba cap enllaç trencat; les connexions de les fitxes tocades tenen els dos costats.

## Evidències
- Document: `docs/funcionalitats/ · 20/12/2026`
