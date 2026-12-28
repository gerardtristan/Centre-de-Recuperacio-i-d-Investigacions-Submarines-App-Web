# ENC-126 (c) · El menú sap on ets

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 21:05 | b9104e42 | 20 (les de navegació del menú) | [A comprovar] |

**En tres línies:** les pantalles d'«Afegeix-ne un de nou», quan s'obren soles, i la fitxa d'un pagament ara deixen marcada al menú l'entrada d'on pengen. Abans no en marcaven cap.

## Què s'ha fet
- Nou rutes d'afegir ràpid penjades del seu catàleg, i la fitxa d'un pagament de «Pagaments» (`apps/accounts/navigation.py`).
- Tretes de la llista de pantalles soltes de la prova de navegació.

## Com se sap que funciona
`apps/accounts/tests/test_navigation_subpages.py`: cada ruta de l'administració té una entrada o és solta, mai totes dues coses.

- Sortida de proves · commit b9104e42 · executada el 27/12/2026 en local (PostgreSQL):
  ```
  20 passed
  ```
