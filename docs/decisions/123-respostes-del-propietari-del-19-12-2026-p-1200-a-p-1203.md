# 123. Respostes del propietari del 19/12/2026 a les preguntes P-1200 a P-1203 (catàleg de funcionalitats)

- **Data:** 19/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 19/12/2026).
- **Completa:** la [126](126-respostes-del-propietari-del-18-12-2026-p-1100-a-p-1115.md) (respostes del 18/12) i la [058](058-respostes-fecdas-gestoria-i-cursos.md) (llicència d'un dia, punt de les dades inicials). No canvia cap regla del pla: la P-1202 fa que el codi compleixi la matriu. La P-1201 matisa la 058 i la fila de la T-M06-21 del pla («llicència d'un dia activada»), que aquesta PR no edita: l'ENC-008 la deixa apagada.

## Context

La sessió CATÀLEG va fer el catàleg de funcionalitats (`docs/funcionalitats/`) i, en comparar-lo amb el codi, va deixar quatre preguntes A a D al tauler (P-1200 a P-1203), cadascuna lligada a un encàrrec de [`encarrecs.md`](../funcionalitats/encarrecs.md). El propietari les ha respost el 19/12/2026 i ha demanat registrar-les a `pendents.md` i al tauler, amb una decisió numerada nova. La P-1200 ja era a «Resolts» (sessió DISSENY, #885); aquí se li afegeix la decisió.

## Decisió

1. **P-1200 = A (avisos dins l'app).** «Safata d'avisos mínima al 00 (avisos per compte, llegit o no, sense notificacions al mòbil), amb els quatre avisos que l'esperen; el mòdul 10 hi creixerà al damunt.» Els quatre avisos són la renovació de la quota, la campanya de mandats, els avisos d'activitats i les revisions de material.
2. **P-1201 = A (llicència d'un dia).** «La llicència d'un dia, apagada a les dades inicials; l'encén qui tingui el permís des d'«Ajustos» quan el club ho decideixi.» L'interruptor és `licences.day_enabled`. Matisa la 058 en aquest punt: les dades inicials del 06 (T-M06-21) no l'encenen.
3. **P-1202 = A (blocs compartits de la web).** «Els blocs compartits de la web demanen WP9, com diu la matriu. Canvia el codi, no la matriu.» Avui no canvia res per a ningú, perquè els rols inicials de WP1a i WP9 són els mateixos.
4. **P-1203 = A (inscripció presencial d'una persona que ja existeix).** «A la inscripció presencial, primer es busca la persona amb el selector del 00; si hi és, s'inscriu amb el seu preu; si no, formulari de convidat.» Evita persones duplicades i que un soci pagui el preu de no soci.

## Conseqüències

- **Encàrrecs que es desbloquegen** ([`encarrecs.md`](../funcionalitats/encarrecs.md)):
  - P-1200: l'ENC-003 (la peça i el wireframe, ja fets a la #885) i l'ENC-004 (el servei i els quatre avisos; toca `apps/core`, amb el torn del nucli).
  - P-1201: l'ENC-008 (dades inicials de les llicències, T-M06-21), amb la llicència d'un dia apagada.
  - P-1202: un arreglo del codi (T-M07-20a): els blocs compartits demanen WP9 en lloc de WP1a; primer la prova que falla. Sense canvi a la matriu.
  - P-1203: l'ENC-013 (inscripció presencial amb el selector de persones del 00).
- **No s'encén res a producció.** La llicència d'un dia queda apagada i cap de les quatre respostes no encén cap interruptor.
- `pendents.md`: P-1201, P-1202 i P-1203 passen a «Resolts»; la fila de la P-1200 hi afegeix aquesta decisió. El tauler en perd les opcions.
- Cada encàrrec es construeix en una PR pròpia, amb proves i, si té pantalla, captures a 1280 i 390 px.

## Font

Missatge escrit del propietari del 19/12/2026 (literal):

> «P-1200 = A: safata d'avisos mínima al 00 (avisos per compte, llegit o no, sense notificacions al mòbil), amb els quatre avisos que l'esperen; el mòdul 10 hi creixerà al damunt.
> P-1201 = A: la llicència d'un dia, apagada a les dades inicials; l'encén qui tingui el permís des d'«Ajustos» quan el club ho decideixi.
> P-1202 = A: els blocs compartits de la web demanen WP9, com diu la matriu. Canvia el codi, no la matriu.
> P-1203 = A: a la inscripció presencial, primer es busca la persona amb el selector del 00; si hi és, s'inscriu amb el seu preu; si no, formulari de convidat.»
>
> «[Registra-les] a pendents.md i al tauler, amb una decisió numerada nova.»
