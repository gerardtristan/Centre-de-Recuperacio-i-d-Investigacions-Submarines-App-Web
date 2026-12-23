# DEMO-ANY-1 · Un any de dades de demostració: el document i el motor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:05 | 3366afb1 | 20 unitàries noves | [A comprovar] |

**En tres línies:** `seed_demo_data --conjunt any` carregarà un any de vida inventat del club, perquè qui prova la plataforma hi trobi història de debò. Aquesta peça hi posa el document amb totes les dades, l'opció i el motor que executa els fets per ordre de data. Les dades de cada mòdul venen a les PR següents.

## Què s'ha fet
- **El document** [dades-demo-any.md](../guies/dades-demo-any.md), tal com l'ha escrit el propietari, enllaçat des de la guia de les dades de demostració.
- **L'opció `--conjunt`**: `proves` (el d'ara, i el que val si no es diu res) o `any`.
- **El motor**, `apps/core/demo_year.py`: llegeix les taules del document, ordena els fets per dia i hora i els executa amb el rellotge al moment de cada un.
- **La contrasenya curta**, `DEMO_PASSWORD`: només la llegeixen la configuració de desenvolupament i la de proves. Sense la variable, val la de sempre.

## Decisions i perquè
- **Les dades es llegeixen del document**, no es tornen a escriure al codi: hi ha més de mil files, i dues còpies acabarien dient coses diferents.
- **Se substitueix el `datetime` que fa servir `timezone.now`, i no la funció.** Els models la guarden com a valor per defecte (`default=timezone.now`); si només es canviés la funció, el registre d'activitat quedaria amb la data d'avui.
- **La cua no hi intervé.** El que un servei hi posa s'executa just després del fet, i cap correu no s'envia: queda com a enviat amb la seva data.
- **Una sola transacció:** si un fet falla, no queda mig any carregat, i l'error diu quin fet era.

## Problemes trobats
- Cap.

## Com se sap que funciona
- Una prova comprova que el registre d'activitat queda amb la data del fet i en l'ordre bo, i una altra que cap correu no surt.
- L'opció nova no crea cap persona del conjunt de proves.

## Evidències
- Sortida de proves · commit 3366afb1 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/core/tests/test_demo_year.py
  20 passed
  ```

## Termes nous
- **Fet:** una cosa que va passar un dia i a una hora (un pagament, una inscripció), escrita al document.
