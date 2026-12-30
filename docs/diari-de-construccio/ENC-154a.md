# ENC-154 (servidor) · Les dreceres de l'inici de l'administració

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 11:14 | c60a65b3e | 17 noves i les de comptes, permisos, ajustos i RGPD, en local | [A comprovar] |

**En tres línies:** cada compte d'administració es pot desar les seves dreceres: hi posa el nom, l'adreça i la icona, i les ordena. Només es desa el camí i els filtres; el text d'una cerca, mai.

## Què s'ha fet
- El model, l'ajust del màxim (24, de 4 a 60) amb el seu permís, i tres accions: afegir, treure i ordenar. Funcionen sense JavaScript.
- Un validador d'adreces de l'administració, que també faran servir les pestanyes (ENC-155 i ENC-156).
- La còpia de dades d'una persona porta les seves dreceres, i anonimitzar-la les esborra.

## Decisions i perquè
- La llista d'adreces és tancada: les pantalles del menú i les fitxes que ja diuen quin permís demanen. Així l'entrada, la sortida i les accions no hi són mai.
- També ho és la dels filtres: un paràmetre que no és d'un filtre conegut no es desa. Una prova avisa si un llistat nou en porta un que hi falta.
- Una drecera que el compte ara no pot obrir no surt, però compta per al màxim i conserva el lloc.

## Com se sap que funciona
Dues peticions alhora amb 23 dreceres n'hi deixen 24. Sense el bloqueig del compte, la mateixa prova en troba 25. La migració va enrere i torna.

*30/12/2026 11:14 (Europa/Madrid) · local, dades inventades*
