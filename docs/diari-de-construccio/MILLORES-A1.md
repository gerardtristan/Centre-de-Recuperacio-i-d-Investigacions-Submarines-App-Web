# MILLORES-A1 · L'entrada no pinta cap menú

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 16/12/2026 22:35 | bf9d63a2 | 10 noves (957 + 95 de l'entorn, en verd) | [A comprovar] |

**En tres línies:** a la pantalla d'entrada ja no surt la barra lateral ni el menú, tant si no hi ha sessió com si en tens una d'una altra àrea oberta. Qui ja ha entrat a la mateixa àrea va directe al seu inici. La sessió oberta no es toca.

## Què s'ha fet
- `/entrar/` i `/gestio/entrar/`, el pas del codi, l'alta del doble factor i la contrasenya temporal es pinten com si no hi hagués sessió: la vista passa un usuari anònim i cap menú d'administració al context.
- Visitar l'entrada de la mateixa àrea amb una sessió vàlida porta a l'inici (soci o administració). Enviar el formulari es comprova igual que abans.
- Cap canvi a la plantilla base ni a la navegació (són de DISSENY).

## Decisions i perquè
- Només la visita (GET) redirigeix: així no canvia res del flux d'autenticació ni del `next`, que continua sent segur.
- Sense captures: la màquina anava justa i no s'ha pogut fer l'e2e.

## Problemes trobats
Una primera versió també redirigia en enviar el formulari, i una prova existent (activar el doble factor i tornar a entrar amb la mateixa sessió) ho va delatar. Ara només la visita redirigeix.

## Com se sap que funciona
Les 10 proves noves fallaven abans (7 de 10) i passen ara; tot `apps/accounts/tests` i les proves de les pàgines d'entrada d'altres mòduls, en verd.

## Termes nous
- **Pantalla d'entrada:** la pàgina on s'escriu l'usuari i la contrasenya (soci o administració).
