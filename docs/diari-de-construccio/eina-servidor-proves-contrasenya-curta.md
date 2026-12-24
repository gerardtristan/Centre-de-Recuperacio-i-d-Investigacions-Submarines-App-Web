# Eina · Servidor de proves: la contrasenya curta als comptes d'abans

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 24/12/2026 16:20 – 17:00 | 4ac7bef3 | 6 noves | [A comprovar] |

No és una tasca del pla: és un error de l'eina del [servidor de proves](eina-servidor-de-proves-portatil.md) ([decisió 099](../decisions/099-servidor-de-proves-al-portatil.md)).

**En tres línies:** en arrencar el portàtil, arrenca.ps1 demanava la contrasenya curta nova (`cris1954`), però la base ja tenia les dades d'abans, amb la contrasenya antiga, i `seed_demo_data` no la toca si la base no és buida. Cap compte no hi entrava. Ara, en arrencar amb dades, la contrasenya curta es posa als comptes inventats.

## Què s'ha fet
- Ordre `posa_contrasenya_demo` (apps/accounts): posa `DEMO_PASSWORD` als comptes d'administració «…-demo» i als personals de example.org. Només a l'entorn de proves i amb la base «db»; sense `DEMO_PASSWORD` no fa res.
- `entrypoint.sh` la crida quan la base ja té dades. La guia ho explica.

## Com se sap que funciona
- `test_posa_contrasenya_demo.py` (6): els comptes inventats reben la contrasenya; els altres no canvien; fora de proves o amb una altra base, es nega.
- Prova manual amb la configuració de proves, un any de dades i un host `.trycloudflare.com` amb `X-Forwarded-Proto: https`: amb les dades acabades de carregar, `admin-demo` i `oriol.planas@example.org` entren amb la contrasenya curta (CSRF correcte). Amb la contrasenya antiga als 68 comptes, després de l'ordre tots dos tornen a entrar.
- No provat aquí: Docker al Windows del portàtil. [A comprovar] al portàtil.
