# Error · El correu del mandat revocat deia «Has revocat» també quan ho feia la tresoreria

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 10:55 | 3312e50d | 2 adaptades; 152 dels textos i de la revocació, en verd | [A comprovar] |

**En tres línies:** quan la tresoreria revoca un mandat a petició escrita, el soci rebia un correu que deia «Has revocat el mandat». No ho havia fet ell a la plataforma. Ara el text diu «El teu mandat ha quedat revocat» i val per als dos casos.

## Què s'ha fet
- El text per defecte de `mandat-revocat` a `apps/payments/email_texts.py`. Al final demana que responguin si no ho han fet ni ho han demanat.

## Decisions i perquè
- **Un sol text i no dos:** diu la veritat en els dos casos i no cal mantenir-ne un altre. És la P-1225, reversible: el text es pot canviar des d'«Ajustos».
- **La baixa d'un soci no envia aquest correu** (ENC-061): ja rep el de la baixa.

## Com se sap que funciona
- Amb el text antic, dues proves fallen: la del text de cada cas i la de la tresoreria que revoca.

## Evidències
- Cap pantalla no canvia: per això no hi ha captures.
- Sortida de proves · commit 3312e50d · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (amb el text antic)
  2 failed, 56 passed
  $ pytest -q (textos i revocació de mandats)
  152 passed
  ```
