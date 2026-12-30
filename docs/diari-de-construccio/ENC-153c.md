# ENC-153 (c) · La cerca global: la resta i els sinònims

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 12:30 | 561c07bf | unes 5.200 unitàries i 79 de navegador en local (la cerca, els ajustos, els permisos, les llicències, el material i els mostraris) | [A comprovar] |

**En tres línies:** la cerca global ja troba llicències, material, centres, llocs de sortida, pàgines i ajuda de la web. També entén paraules que no són al menú: «cobrar» porta a «Pagaments», i «neoprè», a l'inventari. La llista s'edita a «Ajustos».

## Què s'ha fet
- **Llicències (LC4):** pel número, amb C6, i pel nom, amb P4. Porten a la fitxa de la persona si el compte hi veu les llicències; si no, al llistat, amb el tipus triat.
- **Material:** peces (MT3), tipus i centres (MT8) i llocs (AC21), cada cosa amb el permís de la seva pantalla.
- **Web:** les pàgines que el compte pot editar (WP1) i les preguntes i els tutorials (WP4).
- **Sinònims (VC-91, AJ00-6):** una línia per paraula, «cobrar = Pagaments». En desar, es diu quina línia està malament.

## Decisions i perquè
- **Un sinònim no obre res:** només afegeix paraules a una pantalla que el compte ja veu.
- **El nom d'una llicència demana P4,** encara que el llistat l'ensenyi amb LC4. És l'opció més conservadora (P-1377).

## Seguretat i privacitat
Cada font nova té el seu cas a la prova que mana. Sense C6, el número d'una llicència ni s'hi busca ni surt; sense P4, el nom tampoc. La llicència d'una persona anonimitzada no surt.
