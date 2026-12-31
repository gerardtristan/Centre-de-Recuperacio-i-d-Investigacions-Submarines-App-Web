# 142. Respostes del propietari del 31/12/2026: catorze preguntes i l'últim lot petit de la 134

- **Data:** 31/12/2026
- **Estat:** Acceptada (missatge escrit del propietari del 31/12/2026). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa:** la [134](134-millores-de-la-plataforma-lots-a-a-j.md) i la [141](141-respostes-del-propietari-del-30-12-2026-tarda.md). Cada regla del pla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md) (D1).

## Context

En construir l'onada 7 i el final de l'editor de la web van sortir catorze preguntes. Cada una es va construir amb una opció per defecte i una recomanació al tauler.

## Decisió

En dotze, el propietari accepta la recomanada; a la P-1420 i la P-1421 en tria una altra. «Confirma» diu qui més l'ha de respondre: fins que ho faci, és una **resposta provisional del propietari**. Si diu «—», és definitiva.

| Pregunta | Resposta | Tema | Què vol dir | Codi | Confirma |
|---|---|---|---|---|---|
| P-1353 | **A** | Qui veu els pagaments però no els socis, troba a la cerca global un càrrec que encara no té cap pagament? | No: només els que ja veu al llistat de pagaments o a «A revisar». | Ja construït (ENC-181) | tresorer |
| P-1354 | **B** | Es tanquen les inscripcions i no s'hi ha apuntat ningú: s'avisa del marge baix? | Sí, si l'activitat té algun cost previst: s'avisa el responsable i el tresorer, un sol cop per activitat. | ENC-182 (b) | tresorer |
| P-1374 | **A** | Les fotos HEIC de l'iPhone, a la web, als comentaris i als documents de llicència | Es rebutgen i es demanen en JPG. | Ja construït (ENC-161) | — |
| P-1375 | **A** | Una foto pujada des d'una pàgina que encara no es pot publicar | No es desa fins que ho té tot; amb menors, mai. | Ja construït (ENC-161) | responsable de comunicació |
| P-1378 | **B** | Pot corregir o retirar una foto qui l'ha pujat des d'una pàgina? | En pot corregir el text alternatiu, l'autor i el permís d'ús. Retirar-la, no. | ENC-182 (b) | responsable de comunicació |
| P-1379 | **A** | Es pot retallar una foto d'una activitat posada en una pàgina? | No: només se'n tria el punt central. | Ja construït (ENC-161) | — |
| P-1382 | **A** | Des de quin dia es compta que un càrrec és antic? | Des del dia que s'havia de pagar i, si no en té, des del dia que es va crear. | Ja construït (ENC-166) | tresorer |
| P-1383 | **B** | Una sessió pot necessitar més d'un instructor? | Sí: cada sessió diu quants en calen (d'inici, 1) i el quadrant busca els que falten. | ENC-182 (a) | responsable de cursos |
| P-1384 | **B** | El quadrant ha de mirar el nivell de l'instructor? | Sí: cada curs del catàleg diu quina titulació d'instructor demana. El camp neix buit, i buit vol dir que no es comprova. | ENC-182 (a); les titulacions les hi posa el responsable de cursos | responsable de cursos i junta |
| P-1385 | **B** | En confirmar el quadrant, s'avisa també els inscrits? | No: només s'avisa cada instructor. | ENC-182 (a) | responsable de cursos |
| P-1388 | **A** | Què veu del mapa de la web qui només edita algunes pàgines | El que ja és públic i, sencer, el de les seves pàgines. | Ja construït (ENC-176) | responsable de comunicació |
| P-1398 | **B** | L'adreça postal del club a les signatures de correu: s'escriu cada vegada o és un ajust? | És un ajust que neix buit; hi posa l'adreça la secretaria. | ENC-182 (b) | secretaria |
| P-1420 | **C** | La pestanya oberta de la barra ha de créixer (Solapas)? | Només quan el títol no s'hi llegeix. No és la recomanada. | ENC-182 (c) | — |
| P-1421 | **C** | Els gestos de la taula que no s'han fet (Camilla i Comanda, Parrilla, Reasigna i Solape): es fan? | Només el del resum de la inscripció, que s'omple mentre es tria. Els altres tres no es fan. No és la recomanada. | ENC-182 (c) | — |

## Límits

1. **Un sol lot petit**, l'encàrrec [ENC-182](../funcionalitats/encarrecs.md#enc-182), i cap altre. Una mancança nova va a [`mancances.md`](../funcionalitats/mancances.md); només s'arregla un error greu de diners, permisos o dades.
2. **P-1384:** cap titulació no s'inventa ni va escrita al codi.
3. **P-1354:** un sol avís per activitat.
4. **Navegadors:** les pestanyes, la cerca global i les dues pantalles de costat es proven amb Firefox i amb WebKit (el motor de Safari), i s'arregla el que falli.
5. **Regles del pla:** el propietari autoritza a fusionar les PR amb els canvis de regla que demanin aquestes respostes, si només contenen això i tenen el CI verd.

## Conseqüències

- [`pendents.md`](pendents.md): les catorze respostes passen a «Resolts». El [tauler](tauler-preguntes.yml) només conserva les obertes.
- L'ENC-157 (els gestos dels recursos) queda tancat: Parrilla, Reasigna i Solape no es fan.

## Font

Missatge escrit del propietari del 31/12/2026:

> Sóc el propietari. Respostes al teu resum de la decisió 134. Fes un últim lot petit i atura't.
>
> 1) Preguntes del tauler. Registra-les en una decisió nova i tanca-les. Les que també són del tresorer, la secretaria o els responsables són provisionals fins que ells ho confirmin.
> - A: P-1353, P-1374, P-1375, P-1379, P-1382 i P-1388.
> - B: P-1354, P-1378, P-1383, P-1384, P-1385 i P-1398.
> - P-1420 C, no la recomanada: la pestanya oberta creix només quan el títol no s'hi llegeix.
> - P-1421 C, no la recomanada: només el gest del resum de la inscripció, que s'omple mentre es tria. Els altres tres no es fan.
