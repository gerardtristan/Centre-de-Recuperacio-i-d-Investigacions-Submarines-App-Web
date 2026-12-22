# ENC-028 (b) · Les caducitats declarades pel soci, a la llista per confirmar

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 21:11 | 6f71a6be | 4 unitàries noves i 5 proves ampliades (3 e2e) | [A comprovar] |

**En tres línies:** quan un soci deia quan caduca la seva llicència i el registre encara era a la fitxa, la secretaria no en rebia cap senyal: calia obrir la fitxa per veure-ho. Ara surt a «Per confirmar» i compta a la xifra. A més, «Ja en tinc una» ja no deixa registrar una altra vegada la llicència que encara espera la data.

## Què s'ha fet
- `unconfirmed.html`: una taula amb els registres que el soci ha declarat, la data i «Confirma…», que porta a la fitxa, on ja es confirmaven.
- `members.licences.unconfirmed_records`: els registres sense data i els declarats. La confirmació en bloc continua agafant només els que no tenen data.
- `licences.services.declare_existing`: refusa una llicència del mateix tipus que encara no té data, sigui un registre de la fitxa o una que ja és al mòdul. La pàgina ho avisa abans.
- `docs/planning.md`: RN-M06-14 i RN-M06-26.

## Decisions i perquè
- **A part i sense casella:** la regla del 01 diu que la confirmació en bloc no mostra les declarades (RN-M01-77), i no canvia.
- **Només el mateix tipus:** si el soci té un registre antic i una llicència nova, primer diu quan caducava l'antiga i després registra la nova.
- **També les que ja són al mòdul de llicències:** hi passava el mateix.

## Problemes trobats
- El servidor acceptava la mateixa llicència dues vegades. Una prova ho va reproduir abans de l'arreglo.

## Com se sap que funciona
- La xifra de l'Inici és la suma de les tres parts de la llista; qui no pot confirmar registres no en veu cap.
- El registre propi i el que ja ha passat al mòdul no hi surten.
- Al navegador: la secretaria confirma la data declarada des de la llista i la fila desapareix.

## Evidències
- Captures: `captures/2026-12-22_2103_ENC-028b_llicencies-per-confirmar-1280.png` i `-390.png`; `captures/2026-12-22_2103_ENC-028b_la-meva-llicencia-1280.png` i `-390.png`
  *22/12/2026 21:03 (Europa/Madrid) · proves e2e en local, dades inventades · commit 6f71a6be*
- Sortida de proves · commit 6f71a6be · executada el 22/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (llicències, registres de la fitxa, cua de feina i dades de demostració)
  667 passed
  $ pytest -m e2e (confirmar i declarar la caducitat)
  3 passed
  ```

## Termes nous
- Cap.
