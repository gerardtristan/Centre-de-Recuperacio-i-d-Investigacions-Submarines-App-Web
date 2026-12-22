# Error · Qui acabava d'entrar podia tornar a la pantalla d'entrada

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 20:50 | a15e2af4, c3d80f49 | 2 noves; 1.570 dels fitxers afectats, en verd | [A comprovar] |

**En tres línies:** de tant en tant, algú que acabava d'entrar tornava a la pantalla d'entrada sense cap missatge. Passava si una petició que el navegador fa sol arribava tard al servidor. Ara aquestes peticions no toquen la sessió.

## Què passava
1. El navegador demana `/service-worker.js` pel seu compte a les pàgines, amb la galeta de sessió que té en aquell moment.
2. La persona entra. La sessió d'abans s'esborra i el navegador rep la galeta de la nova.
3. El servidor atén llavors la petició endarrerida. `ImportedPoliciesMiddleware` hi llegia la sessió vella, que ja no existeix, i Django responia «esborra la galeta de sessió».
4. El navegador esborrava la galeta nova, i la pàgina següent portava a l'entrada.

La trobava la llesca 2 de `test_flux_primer_euro.py`, que va fallar en dues de les vuit primeres execucions completes en paral·lel ([decisió 127](decisio-127.md)). **També podia passar a una persona real**, però molt poques vegades: cal que la petició trigui més que la persona a entrar.

## Què s'ha fet
- `apps/members/policies.py`: `ImportedPoliciesMiddleware` mira primer tot el que no necessita la sessió (si la vista és pública, el nom de la ruta i si és de l'administració) i només després qui és la persona. Per a un importat de Cluber que no ha acceptat les polítiques no canvia res.
- `/favicon.ico` (`apps/core/views/pwa.py`): resposta buida, sense llegir la sessió. Cap pàgina declara una icona, i per això Chromium la demana a cada una. Fins ara li responia la pàgina «no trobat», que també llegeix la sessió i esborrava la galeta igual.

## Decisions i perquè
- **S'arregla l'aplicació i no la prova.** La prova tenia raó. No s'hi ha afegit cap espera ni cap repetició.
- **`/favicon.ico` respon aquí i no a la plantilla base.** Així no canvia res del que es veu: la pestanya continua sense icona.
- **La resta de peticions que el navegador fa sol no passen per Django.** El `manifest.json`, les icones i els estils són a `/static/`, que al servidor de proves serveix Caddy. Sense connexió, el carnet surt de la còpia del navegador.

## Problemes trobats
- **La primera explicació era dolenta.** S'havia dit que el service worker no tocava la sessió: la vista no ho fa, però un middleware que hi passa abans, sí.
- **Repetir la prova no servia:** 180 repeticions seguides en verd ([51141311445](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51141311445)). Per això s'ha forçat l'ordre: el servidor de la prova reté la petició fins que la sessió vella ja no hi és.

## Com se sap que funciona
Un sol job a la branca de prova ([#948](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/pull/948), que no es fusiona), abans i després de l'arreglo ([51152172025](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51152172025)):

| | Abans | Després |
|---|---|---|
| Els dos fluxos de «fer-se soci», amb l'ordre forçat, tres vegades cada un | 6 de 6 fallen, amb el mateix error que al CI | 6 de 6 passen |
| Peticions endarrerides que esborren la galeta | 6 | 0 |
| Prova unitària de la petició endarrerida | falla | passa |

- `test_pwa.py`: la prova nova, amb `/service-worker.js` i `/favicon.ico`.
- `test_policies_079.py`, sense cap canvi, en verd: els importats continuen havent d'acceptar les polítiques.
- `test_clau_acces.py`, que també falla de tant en tant després d'entrar: amb l'ordre forçat va fallar una de dues vegades abans de l'arreglo i cap de dues després ([51150127162](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51150127162) i 51152172025). La causa pot ser la mateixa; no hi ha cap registre d'una fallada seva per confirmar-ho.

## Seguretat i privacitat
- `/favicon.ico` és una ruta pública nova, declarada a `test_access.py`. No porta cap dada.
- Cap control d'accés no canvia: les vistes públiques ja no passaven pel desviament de les polítiques; ara, a més, no s'hi llegeix la sessió.

## Evidències
- Sense captures: cap canvi visible.
- Sortida de proves · mateix codi que el commit c3d80f49 · executada el 22/12/2026 al CI (51152172025):
  ```
  $ pytest -q apps/core/tests/test_pwa.py apps/core/tests/test_access.py apps/members/tests/test_policies_079.py apps/accounts/tests
  1570 passed
  ```

## Termes nous
- **Service worker**: un fitxer que el navegador deixa funcionant en segon pla. Aquí serveix per veure el carnet sense connexió.
- **Middleware**: codi pel qual passen totes les peticions abans d'arribar a la pàgina.
