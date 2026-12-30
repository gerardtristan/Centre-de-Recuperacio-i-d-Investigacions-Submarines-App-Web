# ENC-153 (a, 1) · La cerca global: els permisos, les pantalles i els ajustos

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 10:45 | d7eab80e | unes 7.400 unitàries i 79 de navegador en local (la capçalera, el menú, els permisos i els fitxers tocats) | [A comprovar] |

**En tres línies:** «Cerca-ho tot» ja funciona a tota l'administració. De moment troba pantalles i ajustos, i només els que cada compte pot obrir. Les persones, les activitats i els diners vindran a la part següent.

## Què s'ha fet
- Un registre de fonts: cada una diu quins permisos demana, i es comproven abans de consultar-la.
- La vista que cerca, només per `POST` i amb sessió d'administració.
- Dos ajustos: cerques per minut (30) i resultats de cada grup (5).

## Decisions i perquè
- **La prova primer.** Recorre cada font amb un compte sense permís i comprova que ni se li pregunta. Una font nova sense cas de prova la fa fallar.
- **El límit** aprofita el registre de peticions que ja hi havia: hi queda una empremta del compte i l'hora, mai el text, i s'esborra passat un dia. Obrir la finestra també compta.

## Seguretat i privacitat
El text buscat no queda a l'adreça, al registre d'activitat, a la sessió ni al seguiment d'errors. Si una font falla, el registre només diu quina i de quin tipus és l'error.

**Trobat pel camí:** per defecte, el PostgreSQL escriu al seu registre la consulta que falla, amb el que s'hi buscava. Al servidor de proves ja no ho fa, i la checklist (E1) ho demana a producció.

## Què queda
Persones, activitats i diners (b); llicències, material, web i sinònims (c). Els ajustos no tenen cap text d'ajuda propi: es busquen pel nom i per l'apartat.
