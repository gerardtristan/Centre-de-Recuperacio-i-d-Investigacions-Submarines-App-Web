# ENC-121 (a) · Moviments i conciliació amb el servei comú de llistats

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 19:23 | e8802c03 | 1.792 unitàries i 30 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** els moviments de tresoreria i les línies de l'extracte es busquen, es filtren per dates i s'ordenen com els socis i els pagaments. «1.234,50» troba aquell import, i «garcia», la línia del banc amb la quota d'en García. El que s'escriu no queda a cap adreça i cap cerca no troba un IBAN.

## Què s'ha fet
- **Moviments:** es busca pel concepte, l'import i les referències ([encàrrec](../plans/millores-2026-12/lot-a.md#enc-121), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)). Els filtres per compte, departament i centre de cost són els mateixos.
- **Exportar moviments** baixa el que s'ha buscat. Amb les dates girades torna al llistat amb l'error.
- **Conciliació:** es busca al concepte del banc, l'import, la referència i, amb el permís de veure els socis (P4), la persona del càrrec proposat. Els comptadors continuen filtrant per estat.
- **La cerca dels diners és una sola peça**, `apps/payments/listings.py`: l'import i la referència de transferència.

## Decisions i perquè
- **La barra de la conciliació recarrega la pàgina.** El panell de la línia i les tecles J i K lliguen amb la taula que hi ha en obrir-la; així no s'han hagut de tocar.
- **L'identificador del proveïdor de pagaments** només es busca amb el permís d'exportar (T9): és l'únic lloc on es veu.
- **Al registre d'una exportació** hi consta que hi havia cerca, mai què s'hi va escriure.

## Problemes trobats
- **Una línia amb dos càrrecs sortia dues vegades** si el text era a tots dos. Ara els textos dels càrrecs es busquen junts.
- **Divuit comprovacions de navegador buscaven «l'avís» i ara n'hi ha dos**, perquè el recompte de files també s'anuncia al lector de pantalla. Ara busquen l'avís d'haver fet l'acció.

## Com se sap que funciona
- `apps/treasury/tests/test_llistats_enc121.py`: per a cada llistat, una prova de cerca, una de dates i una d'ordre; els filtres i els enllaços d'abans; l'IBAN, sencer o a trossos, no troba res.
- Al navegador, `test_llistats_enc121.py`: buscar, ordenar i, després d'una cerca, el panell i les tecles de la conciliació.

## Evidències
- Moviments després d'una cerca, [1280 px](captures/2026-12-27_1923_ENC-121a_moviments-cerca-1280.png); conciliació, [1280 px amb el panell](captures/2026-12-27_1923_ENC-121a_conciliacio-panell-1280.png) i [390 px](captures/2026-12-27_1923_ENC-121a_conciliacio-390.png).
  *27/12/2026 19:23 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit e8802c03*
- Sortida de proves · commit e8802c03 · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  1634 passed in 396.82s (0:06:36)               (tresoreria i permisos de les rutes)
  158 passed in 116.92s (0:01:56)                (previsualitzacions i regles de textos)
  2 passed · 14 passed · 14 passed               (navegador)
  ```
