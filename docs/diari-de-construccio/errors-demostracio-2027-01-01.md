# Dos errors trobats omplint la demostració: llicències repetides i cites que no es llegien

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 01/01/2027 16:40 | e1429a9de | les d'importació de llicències i la dels blocs de text al navegador (Chromium), en local | [A comprovar] |

**En tres línies:** el pas dels registres de llicència de la fitxa al mòdul de llicències ja no torna a passar les que ja hi són. I a la web pública, l'autor d'una cita i els textos secundaris es llegeixen també sobre els fons de color.

## Què s'ha fet
- **Llicències:** cada llicència tramitada al mòdul en deixa una còpia a la fitxa del soci. El pas de registres les agafava totes, també aquestes còpies, i hauria creat la mateixa llicència dues vegades. Ara les còpies no hi entren.
- **Web pública:** els textos secundaris eren grisos. Sobre el fons marí o el d'accent quedaven fosc sobre fosc; ara agafen el color de text d'aquell fons.

## Decisions i perquè
- **L'arreglo és a la consulta i no a la importació:** així ningú que llegeixi aquests registres per passar-los no els pot comptar dues vegades.
- **Un sol color per fons:** no s'hi afegeix cap color nou; es fan servir els del sistema de disseny.

## Problemes trobats
Cap dels dos no sortia amb dades curtes: el primer necessita una llicència feta al mòdul i, després, el pas de registres; el segon, una cita amb autor sobre un fons fosc.

## Com se sap que funciona
- `apps/licences/tests/test_imports.py`: la prova nova fallava abans de l'arreglo.
- `apps/core/tests/e2e/test_bloc_prosa_dx243.py`: mira el color que es veu de debò al navegador; també fallava abans.
