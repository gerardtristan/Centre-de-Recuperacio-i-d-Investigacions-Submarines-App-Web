# CAT-07 · Catàleg al dia fins a la PR #918

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 17:11 | 21e8c2ff | document | [A comprovar] |

**En tres línies:** tercera passada del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #905 a #918 que s'han fusionat després de la #901 (la #905 va entrar just abans de la passada CAT-06). Dotze funcions passen a tenir pantalla (llista d'espera, material, cancel·lar una llicència i pagar, anul·lar i corregir una despesa), n'hi ha una de nova (D-50) i el recompte passa de 365 a 366 funcions, amb 21 sense pantalla en lloc de 33.

## Què s'ha fet
- **Fitxers d'àrea:**
  - **A:** A-39 (el selector, ara també a la inscripció presencial).
  - **B:** B-33 («Torna els diners» sense l'import omplert i amb el resum per confirmar, #905).
  - **C:** C-28, C-29 i C-31 tenen pantalla (#918); C-30, C-34 i C-57 hi enllacen; C-23 busca primer la persona (#914); C-72 té pantalla i C-73 ja en rep les propostes (#912); C-65 i C-71 (els sis tipus inicials de llicència, #911); C-78, C-82, C-83, C-84 i C-86 tenen pantalla (#910, #913, #915 i #916); C-92 (P-1041, #906); les notes.
  - **D:** fitxa nova [D-50](../funcionalitats/arees/d-despeses-marge-ajuts.md#d-50) (la llista i la fitxa de les despeses); D-06, D-07 i D-08 tenen pantalla; D-01 (número de factura únic només entre les vives); les notes (#908).
  - **F:** F-30 (les entrades noves del menú: «Despeses», «Inventari», «Material dels participants» i «Revisions»).
- **Connexions:** fluxos 3, 4 i 5 (la plaça oferta, cancel·lar una llicència i pagar una despesa ja no fallen); files A-39 i C-07 (nova) de la taula; la revisió (366 funcions, la troballa de C-23 resolta).
- **Catàleg:** base, recompte (366: 290 funcionen, 40 apagades, 15 fictícies, 21 sense pantalla), resum i índex per perfil (C-28 passa del públic al soci, el no soci amb compte i els responsables d'activitats; D-50 al tresorer, el president i l'administrador).
- **Mancances:** resoltes MAN-10 (#918), MAN-11 (#910, #913, #915 i #916), MAN-12 (#912), MAN-13 (#911) i MAN-42 (#914). En part: MAN-14 (#908). Nova: MAN-44 (les tarifes de lloguer dels centres i el material típic sense pantalla).
- **Encàrrecs:** l'ENC-006 és fet; l'ENC-009 continua en part; l'ENC-020 ja no espera l'ENC-006; n'hi ha un de nou, l'ENC-022 (tarifes de lloguer i material típic).
- **Historial:** les línies del 21/12 de les #908, #910 a #916 i #918, i la de la #905 al 20/12. Les #906, #907, #909 i #917 (només documentació) van a la línia «No s'hi apunten».

## Decisions i perquè
- La llista de les despeses és una fitxa nova (D-50): la PR la presenta com a funció nova i és la porta de D-06, D-07 i D-08, que conserven cadascuna la seva fitxa.
- C-28 ja no és al perfil públic: un convidat no respon la plaça ell mateix; ho fa per ell qui té AC5 a Participants.
- MAN-44 surt de comprovar el codi: assignar material «llogat a un centre» demana una tarifa vigent del centre, i les tarifes no tenen pantalla; per això l'opció sempre falla i la llista de lloguer surt buida.
- No hi ha cap pregunta nova. Les quatre del període (P-1041, P-1042, P-1126 i P-1127) ja les van obrir les mateixes PR.
- S'han tancat, a les fitxes que es tocaven, les connexions d'un sol costat que ja hi havia abans.

## Com se sap que funciona
- Cap número repetit; el recompte quadra amb les línies «Estat» de cada fitxer d'àrea i les marques de l'índex amb l'estat de cada fitxa; l'script d'enllaços no troba cap enllaç trencat; les connexions de les fitxes tocades tenen els dos costats.

## Evidències
- Document: `docs/funcionalitats/ · 21/12/2026`
