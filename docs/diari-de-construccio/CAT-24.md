# CAT-24 · Catàleg al dia fins a la PR #1370

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 02/01/2027 06:36 | c3071345 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1365 a #1370: les respostes del propietari de l'01/01/2027 (decisió 143), dos errors arreglats i la demostració d'un club sencer. El catàleg continua amb 419 funcions: no n'hi ha cap de nova ni canvia l'estat de cap.

## Què s'ha fet
- **Tancar les inscripcions (C-12, C-18 i D-12):** es tanquen encara que l'avís no es pugui enviar, i l'avís es torna a provar.
- **Quadrant (C-112) i avís sense inscrits (D-12):** la P-1422 i la P-1425 ja surten com a respostes.
- **Pas de la fitxa a llicències (C-76 i A-58):** les còpies que deixa el mòdul de llicències ja no s'hi tornen a passar.
- **Web (E-02) i fotos (E-22):** els textos que ara es llegeixen sobre un fons de color, i Maj + Espai a Firefox.
- **Dades de demostració (F-35):** van del setembre de 2024 al dia de la càrrega, amb la volta guiada i la cobertura. La llista d'interruptors diu quins dotze més hi són encesos; fora d'aquestes dades continuen apagats.
- **Mancances:** la MAN-89 i la MAN-90, resoltes. Una de nova, la MAN-93. Encàrrecs i preguntes, cap de nou.

## Problemes trobats
- **MAN-93:** a la web, sobre un fons marí o d'accent, quatre detalls encara no es llegeixen bé en algun dels dos temes: el número del dia d'una sortida destacada, «Places exhaurides» en llista, «Obre el mapa» i la ✓ d'una llista.
- **Límit de la MAN-89:** si l'avís tampoc no surt en unes 24 hores, es perd i ningú no en rep cap notícia.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els enllaços existeixen; gitleaks no troba res. Cap connexió nova entre funcions. Llegit del codi: no s'ha obert cap pantalla.

## Què queda
- La MAN-91 («Per fer ara» per a tots els perfils) ja no espera la demostració: és per al proper lot.
- La MAN-92: si falla el càlcul del marge d'una activitat, les altres d'aquella passada tampoc no es tanquen.
- El responsable de cursos ha de confirmar la P-1422, i el tresorer, la P-1425.
- La [taula del pla](../planning.md#M01) encara diu que el servei que passa les llicències torna les de tots els socis, sense dir que ja no hi entren les còpies. El catàleg ja ho diu.

## Evidències
- Document: `docs/funcionalitats/ · 02/01/2027`

## Termes nous
- Cap.
