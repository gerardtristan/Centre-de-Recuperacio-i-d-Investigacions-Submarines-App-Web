# CAT-16 · Catàleg al dia fins a la PR #1159

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 12:24 | d4b2cffe | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1132 a #1159, tota l'onada 1 de la decisió 134, fins a `32449345`. El catàleg passa de 384 a 383 funcions: el dashboard ja no amaga els grups petits (F-07, retirada).

## Què s'ha fet
- **Permisos:** l'administrador té d'inici els permisos editables (#1139). Entra a 22 funcions més de l'índex, gairebé totes de diners, i passa de 218 a 240. Les remeses (B3) continuen sent només del tresorer.
- **Devolucions (B-33, B-60, C-32 i C-73):** el codi TOTP a cada devolució, i ningú no toca un càrrec seu (#1151).
- **Socis:** «Altes pendents» i la fitxa d'una alta resolta (A-44 a A-46), «Afegeix una llicència» des de la fitxa (A-55 i C-62), «Usuaris» (A-86) i treure avisos (A-89 i A-36).
- **Activitats:** homologacions pas a pas (C-46 i C-47), «Duplica» des del llistat (C-08 i C-14), i «preu general» i «Oberta a usuaris» a les pantalles.
- **Web i dashboard:** l'editor sense recarregar, amb copiar i enganxar (E-09), i les xifres exactes (F-01 a F-06).
- **Ajustos:** en surten dos i n'entren dos (`core.notices_keep_read_days` i `activities.filing_waiting_days`): el total continua en 205.
- **Mancances:** cap de resolta. La MAN-40 queda en part (l'extracte ja no depèn només del tresorer), la MAN-21 es posa al dia i n'hi ha una de nova, la MAN-87.
- **Encàrrecs:** ENC-141, fet; ENC-137 i ENC-157, en part; ENC-169, amb la segona PR. Cap pregunta nova.

## Problemes trobats
- Una alta ja resolta es pot obrir, però cap llista no hi porta (MAN-87).
- La cua de l'Inici de l'administrador no ensenya els recomptes de diners que ara pot atendre (MAN-21).
- El «Mode consulta» de la #1136 només és al mostrari: encara no surt a cap pantalla real.
- El cos de la #1159 diu que les pantalles parlen d'un «usuari que no és soci»; el codi diu «Usuaris», «Preu general», «Recàrrec general» i «Oberta a usuaris».
- El cos de la #1147 diu que «Treu» no demana confirmació; la #1156, del mateix dia, la hi va posar.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; cap connexió nova d'un sol costat; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Evidències
- Document: `docs/funcionalitats/ · 27/12/2026`

## Termes nous
- Cap.
