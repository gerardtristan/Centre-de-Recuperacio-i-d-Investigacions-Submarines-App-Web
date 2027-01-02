# Proves que no caduquen

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 02/01/2027 19:56 | feca1b714 | tota la suite sense navegador amb el rellotge mogut, i els fitxers tocats amb el rellotge real, en local | [A comprovar] |

**En tres línies:** unes quantes proves tenien escrita una data que, en passar, les feia fallar sense que el programa tingués cap error. Ara les dates es calculen a partir d'avui. Per a qui fa servir la plataforma no canvia res.

## Què s'ha fet
- **Dates relatives a avui** a les proves de quotes, terminis, renovacions, Cluber, llicències i conservació de dades.
- **Rellotge fixat** al 2 de gener del 2027 (fixture `january_2027`) a les proves que fan servir un calendari escrit: activitats, material, marges i web, amb sortides i cursos del juny del 2027.
- **Una eina petita**, `tools/rellotge.py`, per passar la suite com si fos un altre dia. Si no es demana, no fa res.
- Cap prova treta i cap comprovació afluixada. Cap canvi a l'aplicació.

## Decisions i perquè
- **Per què no tot és relatiu:** en un calendari escrit, el dia de la setmana, el mes i l'ordre entre inscripció, tancament i sortida formen part del cas. Fixar el dia d'avui el conserva sencer.

## Problemes trobats
- Amb el rellotge un any endavant van fallar 363 proves sense navegador (i 30 no van arribar a començar) i 67 de navegador. Una part eren efecte de l'eina (codis de doble factor i dates de fitxers), que es va corregir.
- `test_exports` buscava «1954» a tot el fitxer exportat i fallava quan un càrrec tenia aquest número. Ara no mira el número de càrrec; la resta del text, sí.
- Al CI van fallar dues proves de navegador que en local passaven. Amb el rellotge fixat, el servidor de proves enviava una hora anterior a la data dels fitxers; el navegador no en desava cap script i el tornava a demanar a cada pantalla, i la prova clicava abans que arribés. Ara aquesta hora és sempre la real, i les dues proves esperen que la pantalla acabi de carregar.
- La revisió va demanar mirar també les dates llunyanes, que un any endavant no destapa. Passades 1.500 dies endavant, fallaven les d'una targeta que caducava el 2029 i les dels menors que es feien grans. També s'han arreglat.
- No s'ha trobat cap error de l'aplicació.

## Com se sap que funciona
```
RELLOTGE_DIES=60 python -m pytest      # 22.380 passades, sense la càrrega sencera de la demostració
```
Les passades a 35 i a 365 dies i les del rellotge real són a la descripció de la PR.
