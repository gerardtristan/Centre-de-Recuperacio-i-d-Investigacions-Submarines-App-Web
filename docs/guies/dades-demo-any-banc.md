# Dades de demostració: caixa, banc i períodes

Part de la guia [Dades de demostració](dades-demo-any.md), que n'és l'índex i en diu les regles. Les taules les llegeix la càrrega (`apps/core/demo_year.py`): un número d'apartat és a un sol fitxer.

### 13.6 Caixa, banc i períodes
- **Targetes i Bizum:** el proveïdor els abona cada divendres, des del 06/09/2024. De les quotes se'n queda un 1 % (a «General / Quotes de socis»); dels altres cobraments, res, perquè el marge de cada activitat (16.4) es pugui comprovar a mà.
- **Conciliació bancària:** l'extracte de cada mes s'importa el dia 1 del mes següent i es casa tot, des del 09/2024 fins al 30/11/2026. El 08/12/2026 s'importen quatre moviments del mes i dos que no tenen cap parella (comissió bancària de 4,50 € i transferència de 38,00 € amb el concepte «sortida ullastres»), i encara no s'han casat.
- **Exercicis:** el 2024 i el 2025, **tancats** el 31/01 de l'any següent; el 2026, obert.

Arqueigs, al final del dia:

| Dia | Diferència | Motiu |
|---|---|---|
| 31/12/2024 | 0,00 € | — |
| 31/03/2025 | 0,00 € | — |
| 30/06/2025 | 0,00 € | — |
| 30/09/2025 | 0,00 € | — |
| 31/12/2025 | 0,00 € | — |
| 31/03/2026 | -10,00 € | Falta un bitllet |
| 30/06/2026 | 0,00 € | — |
| 30/09/2026 | 0,00 € | — |
| 30/11/2026 | -5,00 € | Canvi mal tornat |

Traspassos:

| Dia | De | A | Import | Concepte |
|---|---|---|---|---|
| 11/09/2026 | Banc | Caixa | 50,00 € | Canvi per a la trobada |
| 01/12/2026 | Caixa | Banc | 100,00 € | Ingrés de la caixa al banc |

Altres casos. Els tres casats a mà són carnets físics de 5,00 € pagats amb una transferència sense la referència:

| Dia | Cas | Línia o soci | Motiu |
|---|---|---|---|
| 03/02/2026 | Línies excloses | Abonament per error i retrocessió, de 25,00 € | Error del banc, que el mateix dia el corregeix |
| 05/03/2026 | Extracte desfet | Norma 43 | Era d'un altre compte |
| 02/04/2026 | Ajust d'arqueig anul·lat | 31/03/2026 | El bitllet era en un altre sobre |
| 12/05/2026 | Liquidació a revisar, tancada | LIQ-PROVA-1 | Era d'una prova del proveïdor: el banc no n'ha abonat res |
| 14/05/2026 | Casada a mà | 101 Teresa Roca Vidal | Hi posa el nom i l'import és el del carnet |
| 16/06/2026 | Exclosa, recuperada i casada a mà | 141 Roger Tomàs Vall | La va excloure per error: és el carnet d'en Roger |
| 07/07/2026 | Conciliació desfeta i tornada a casar | 148 Sara Jiménez Costa | S'havia casat amb el carnet de la Raquel (124) |
| D−1 | Proposada per la referència | 147 Eduard Pons Abella | La transferència que va anunciar |
| D−1 | Liquidació a revisar | LIQ-PROVA-2 | — |
