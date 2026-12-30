# ENC-154 (connexió) · Les dreceres, des de la pantalla fins al servidor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 11:28 | ff2ed41e0 | 1.991 unitàries i 48 de navegador, en local (una, la de la comparació, només en repetir-la) | [A comprovar] |

**En tres línies:** la pàgina d'inici ja desa les dreceres de debò. Des d'una pantalla del menú o de la fitxa d'un soci, «Fes-ne una drecera» la posa a l'inici.

## Què s'ha fet
- La peça de l'inici i el servidor, junts, amb una prova de navegador de tot el camí: afegir, ordenar i treure.
- «Fes-ne una drecera» només surt a les pantalles que el servidor accepta.

## Error trobat
En tornar a la pantalla després de desar, moltes no deien res: la plantilla no ensenya els missatges, i sortien més tard, en una altra. Ara la plantilla base ensenya els que queden, a dalt i una sola vegada, a tota l'administració.

## Què queda
Els títols de les altres fitxes: mentre no hi siguin, no poden ser dreceres. No s'ha provat amb un lector de pantalla ni amb un telèfon de debò.

## Captures
![L'inici amb dreceres desades, 1280 px](captures/2026-12-30_1127_ENC-154c_inici-1280.png)
![L'inici, 390 px](captures/2026-12-30_1127_ENC-154c_inici-390.png)
![De tornada al llistat, amb el missatge](captures/2026-12-30_1127_ENC-154c_desada-1280.png)

*30/12/2026 11:28 (Europa/Madrid) · local, dades inventades*
