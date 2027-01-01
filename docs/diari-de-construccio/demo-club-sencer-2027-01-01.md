# Un club sencer de demostració: dos anys de vida, una volta guiada i la càrrega al portàtil

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 01/01/2027 22:46 | 2a68e7768 | la càrrega sencera i totes les seves comprovacions, més les unitàries dels fitxers tocats, en local | [A comprovar] |

**En tres línies:** les dades inventades del portàtil passen d'un any a dues temporades i mitja i ara ensenyen gairebé tot el que fa el programa. Hi ha 101 socis, 130 activitats fetes i 26 de futures, sis centres de busseig, material, llicències, diners, ajuts i la web. Una guia diu, pas a pas i amb quin compte, on es veu cada cosa.

## Què s'ha fet
- **Dades:** del setembre de 2024 fins avui, creades amb els mateixos serveis que fa servir l'app i amb la data de cada fet. Hi ha almenys un exemple de cada estat: altes, baixes, impagats, remeses amb rebuts retornats, mandats, homologacions, material que no torna, ajuts justificats, mesos tancats.
- **Centres de busseig:** sis d'actius i un de tancat, tots inventats, amb preu de soci i de no soci, lloguer de material i canvis de tarifa. Les sortides i les factures es reparteixen entre ells. Els noms de centres reals que hi havia als punts de trobada s'han tret.
- **Imatges:** 156 il·lustracions pròpies i 40 documents de prova. Cap foto de ningú.
- **Guia:** les dades estan repartides en parts petites. Dues són noves: la [volta guiada](../guies/dades-demo-any-volta.md) i la [cobertura](../guies/dades-demo-any-cobertura.md), amb una fila per a cada funció del catàleg.
- **Portàtil:** la càrrega va en un pas a part. Ensenya el mes i els fets que porta, no té cap límit curt i, si falla, la web no s'obre buida i diu què cal fer.

## Decisions i perquè
- **Una sola càrrega per a totes les comprovacions.** La càrrega triga uns deu minuts. Cada mòdul hi té les seves comprovacions i una sola prova les executa totes.
- **Si una funció nova no té dades, la prova falla.** Cada funció del catàleg ha de tenir una fila a la cobertura, amb les dades o amb el motiu de no tenir-ne.
- **Els interruptors nous només s'encenen dins d'aquestes dades.** A tot arreu continuen apagats: cap migració no en canvia cap.
- **No s'ha fusionat l'intent de fer la càrrega més ràpida.** Feia un 17 % menys de consultes però trigava el mateix, i tocava els permisos i les validacions que fa servir tota l'app.

## Problemes trobats
- L'arrencada del portàtil es prenia qualsevol error de la càrrega per «ja hi ha dades» i obria la web buida.
- Les hores de voluntariat de disset activitats comptaven gent que no s'hi havia presentat, i una peça de material era preparada per a una sortida mentre era al taller. S'han corregit les dades.
- Les dades eren pensades per a una càrrega de desembre. Al gener, ningú no tenia la llicència de l'any nou, el curs en marxa xocava amb altres sortides i un dissabte aturava la càrrega. Ara la data de referència és el 04/01/2027.
- Dos errors de l'app, a [l'entrada anterior](errors-demostracio-2027-01-01.md).

## Com se sap que funciona
- **Càrrega sencera:** 7.221 fets en 17 minuts, amb una altra càrrega corrent alhora a la mateixa màquina, sense cap error.
- **Coherència:** 26 comprovacions que miren la base: ningú inscrit abans de l'alta ni després de la baixa, el nivell que demana cada activitat, cap persona en dos llocs alhora (tret d'un xoc posat expressament), cada càrrec amb el seu pagament i el seu moviment, el banc igual que els extractes, i els marges iguals que el càlcul.
- **Dies diferents:** la mateixa càrrega amb data de l'1, el 2, el 3, el 4 i el 8 de gener acaba sense cap error, i només en canvien els totals que depenen del dia.
- **Volta guiada:** 313 passos comprovats entrant amb cada compte; totes les pantalles s'obren i ensenyen el que diu la guia.
- **Talls:** matant la càrrega a mig fer, no queda cap fila, i es pot tornar a començar.
- **No comprovat:** l'arrencada amb Docker, perquè l'ordinador on s'ha fet no en té, el temps real en un portàtil de 4 GB i cap pantalla al navegador. Les mirarà el propietari.
