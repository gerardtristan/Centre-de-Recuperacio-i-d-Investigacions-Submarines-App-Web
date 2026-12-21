# CAT-06 · Catàleg al dia fins a la PR #901 (revisades fins a la #904)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 20/12/2026 22:27 | 5bed3667 | document | [A comprovar] |

**En tres línies:** segona passada del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #882 a #904 que s'han fusionat després de la #891. Hi ha una funció nova (C-92, les llicències a l'RGPD), sis que passen a tenir pantalla (devolucions, proveïdors i lligar despeses a un ajut) i el recompte passa de 364 a 365 funcions.

## Què s'ha fet
- **Fitxers d'àrea:**
  - **A:** A-40 (l'inici d'un no soci, P-1123), A-70 i les notes (un impagat ja no compta com a soci per als preus, decisió 125), A-88 (la importació final de Cluber té pantalla, però continua apagada), A-23, A-25 i A-26 (les llicències del 06 a l'RGPD), A-47 (xifra «socis impagats»).
  - **B:** B-33 passa de «sense pantalla» a «fictícia» («Torna els diners» i la llista «Devolucions»); B-12, B-15, B-27 i B-47 (les xifres noves de la cua de feina).
  - **C:** C-32 i C-73 es decideixen a «Devolucions»; fitxa nova [C-92](../funcionalitats/arees/c-activitats-llicencies-material.md#c-92); C-11, C-21 i C-61 (el preu de l'impagat); C-46 (xifra de la secretaria); C-65 (P-1201 = A); C-89 («Motiu del canvi»).
  - **D:** D-09 funciona (proveïdors i categories); D-35 ja l'havia posat al dia la #901.
  - **E:** E-42 i E-43 (el servei nou «té fitxa de soci»), E-11 (P-1202 = A).
  - **F:** F-29 (les xifres noves de la secretaria i del tresorer), F-30 (dues entrades noves del menú), notes i la variable `CLUBER_FINAL_IMPORT_ALLOWED` a la llista d'interruptors.
- **Connexions:** fluxos 2, 3, 4, 5, 8 i 9; files de la taula (A-23, A-25, A-70, A-88, B-33, C-32 i C-73, C-92 nova, F-29); la revisió.
- **Catàleg:** base, recompte (365: 277 funcionen, 40 apagades, 15 fictícies, 33 sense pantalla), resum i índex per perfil.
- **Mancances:** resoltes MAN-16 (#882), MAN-29 (#898) i MAN-31 (#904). En part: MAN-04 (#894), MAN-05 (#895 i #897), MAN-14 (#889 i #901) i MAN-21 (#890 i #892). Nova: MAN-43 (el 03, el 09 i la facturació, fora de l'RGPD).
- **Encàrrecs:** l'ENC-016 es fa a la #904; l'ENC-008 i l'ENC-013 ja no esperen cap pregunta (decisió 123); n'hi ha un de nou, l'ENC-021 (el 03, el 09 i la facturació a l'RGPD).
- **Historial:** les línies del 20/12 de les #882, #887, #889, #890, #892, #894, #895, #897, #898, #900, #901 i #904.

## Decisions i perquè
- Els comptadors nous de les remeses i de la conciliació van a la fitxa B-15, la dels comptadors de cobraments. Així no es fan dues fitxes de la mateixa feina.
- Una devolució funciona de cap a cap, però només amb el proveïdor de proves. Per això B-33, C-32 i C-73 consten com a «fictícia» i no com a «funciona».
- No hi ha cap pregunta nova. La #901 diu que la Junta no pot lligar despeses als ajuts dels quals és responsable, però la matriu ja ho diu així: només li dona l'abast «les que en sigui responsable» a AJ4, AJ5 i AJ13. Ho apunten les notes de l'àrea D.
- S'han tancat, a les fitxes que es tocaven, les connexions d'un sol costat que ja hi havia abans.

## Com se sap que funciona
- Cap número repetit; el recompte quadra amb les línies «Estat» de cada fitxer d'àrea; l'script d'enllaços no troba cap enllaç trencat; les connexions de les fitxes tocades tenen els dos costats.

## Evidències
- Document: `docs/funcionalitats/ · 20/12/2026`
