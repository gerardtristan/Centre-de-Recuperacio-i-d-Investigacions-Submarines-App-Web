# CAT-02 · Catàleg al detall: funció per funció, per àrees, amb les connexions

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 19/12/2026 21:13 | (aquest commit) | document | [A comprovar] |

**En tres línies:** el catàleg ja no és un resum per mòdul. Ara és una fitxa per a cadascuna de les 364 funcions, repartides en sis fitxers d'àrea, amb un índex per perfil, el recompte i un document de [connexions](../funcionalitats/connexions.md) que diu com passa la feina d'una funció a una altra i on es trenca la cadena.

## Què s'ha fet
- Sis fitxers d'àrea a [`docs/funcionalitats/arees/`](../funcionalitats/cataleg.md#recompte). Cada un l'ha llegit del codi un subagent que només podia llegir. Per a cada funció hi ha: qui la pot fer (rol i permís de la matriu), on és, què s'hi entra i què en surt, els estats, els ajustos i interruptors, els avisos, el registre d'activitat, l'estat i de què depèn i què alimenta.
- [Connexions](../funcionalitats/connexions.md): nou fluxos de cap a cap amb un diagrama cadascun, i la taula de connexions entre àrees.
- [Catàleg](../funcionalitats/cataleg.md) reescrit: resum d'una pàgina, llegenda, recompte (364 funcions: 274 funcionen, 40 apagades, 12 fictícies, 38 sense pantalla) i índex per perfil, generat del camp «Qui» de cada fitxa.
- [Mancances](../funcionalitats/mancances.md) MAN-29 a MAN-42 i [encàrrecs](../funcionalitats/encarrecs.md) ENC-011 a ENC-013. També s'han ampliat l'ENC-002, l'ENC-005, l'ENC-009 i l'ENC-010.
- Preguntes noves: P-1202 (quin permís governa els blocs compartits de la web) i P-1203 (inscripció presencial d'una persona que ja existeix).

## Decisions i perquè
- Les connexions d'un sol costat que eren errors del catàleg s'han arreglat als fitxers d'àrea (B-01, B-33 i C-55). Les que són mancances de l'app (per exemple, les llicències del 06 fora de l'RGPD) van a mancances.
- Una sola PR per a tot, com va demanar el propietari, encara que passa de les 800 línies de la D4: és només documentació.

## Problemes trobats
- **No es pot desar cap despesa en una instal·lació nova.** No hi ha proveïdors i no hi ha cap manera de crear-ne.
- **El pas de les llicències del 01 al 06 no té pantalla.** Mentre no es fa, els requisits de les activitats no veuen les llicències apuntades a la fitxa del soci.
- **Les llicències del 06 no entren a l'exportació ni a l'esborrat RGPD.**
- **Una plaça oferta no es pot acceptar**, tot i que el correu diu que sí.
- **La inscripció presencial duplica un soci que ja existeix.**

## Com se sap que funciona
- Les afirmacions greus dels subagents s'han tornat a comprovar al codi: proveïdors, `licences.current`, registre de privacitat, camps de la inscripció presencial i permisos dels blocs compartits. Se n'ha descartat una: no cal definir `CLUBER_FINAL_IMPORT_ALLOWED`, perquè el codi la llegeix amb un valor per defecte.
- Un script ha comprovat tres coses: cap número de funció repetit, el recompte per estats i que tots els enllaços i les àncores dels fitxers de `docs/funcionalitats/` existeixen.

## Evidències
- Document: `docs/funcionalitats/**/*.md · 19/12/2026`
