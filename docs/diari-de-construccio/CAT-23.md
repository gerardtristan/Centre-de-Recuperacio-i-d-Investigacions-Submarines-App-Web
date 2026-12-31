# CAT-23 · Catàleg al dia fins a la PR #1364

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 31/12/2026 09:55 | 257e4abf | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1359 a #1364: les respostes del propietari del 31/12/2026 (decisió 142) i l'[ENC-182](../funcionalitats/encarrecs.md#enc-182), l'últim lot de la decisió 134. El catàleg continua amb 419 funcions: no n'hi ha cap de nova ni canvia l'estat de cap.

## Què s'ha fet
- **Quadrant (C-112):** busca els instructors que falten a cada sessió, mira la titulació que demana el curs i només avisa els instructors. També canvien la sessió (C-11), les sèries (C-99), duplicar (C-14), la fitxa del curs (C-01) i treure qui ja no és instructor (C-19).
- **Avís de marge baix (D-12):** ara també avisa quan les inscripcions es tanquen sense cap inscrit i l'activitat té costos.
- **Signatures de correu (F-43):** l'adreça postal surt d'un ajust nou. Els ajustos passen de 245 a 247, i els textos de correu que es poden editar, de 72 a 73. Cap interruptor nou.
- **Fotos (E-22 i E-48):** qui ha pujat una foto en corregeix tres dades.
- **Pantalles (C-23 i F-40):** el resum del material s'omple mentre es tria, i la pestanya oberta creix si el títol no s'hi llegeix.
- **Preguntes:** les que el catàleg donava per obertes i ha respost la decisió 142 hi surten amb la resposta.
- **Mancances:** una de nova, la MAN-89. Cap de tancada.

## Problemes trobats
- **MAN-89:** si l'avís de marge baix o el de tancada sense inscrits no es pot posar a la cua, les inscripcions no es tanquen. Quan tanca el rellotge, les activitats que venen darrere esperen la passada següent. Ningú no s'hi pot apuntar després de la data límit. No s'obre cap encàrrec: el propietari no vol cap altre lot.
- La #1363 diu que la pantalla de la inscripció presencial avisa que els imports es posen al dia en continuar. Aquella frase ja no hi surt: allà el material no porta preu. El catàleg diu el que fa el codi.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; les connexions noves són als dos costats; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Què queda
- Continuen obertes, amb una opció aplicada, la P-1422 (si la titulació de l'instructor ha de ser verificada) i la P-1425 (si el material que només es gastaria amb gent compta com a cost).
- L'adreça postal l'ha d'escriure la secretaria, i la titulació de cada curs, el responsable de cursos i sortides.

## Evidències
- Document: `docs/funcionalitats/ · 31/12/2026`

## Termes nous
- Cap.
