# ENC-155 (servidor) · Els títols de les pestanyes

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 11:29 | 1eb5385d4 | les noves (`test_titols_pestanyes_enc155.py`) i les de comptes i permisos, en local | [A comprovar] |

**En tres línies:** la barra de pestanyes demana al servidor el títol de cada pantalla oberta. El servidor el torna amb el permís del moment, i el navegador no en desa cap.

## Què s'ha fet
- Un punt nou, només `POST` i només amb sessió d'administració: rep fins a 30 adreces i torna el títol i la icona de les que el compte pot obrir.
- El mateix servei que ja posa el títol a la cerca i a les dreceres; no n'hi ha un altre.

## Seguretat i privacitat
Una pantalla que el compte no pot obrir no surt a la resposta, i no es diu per què. L'adreça ha de ser de la llista tancada de pantalles. D'una persona anonimitzada només en surt la referència.

## Què queda
La barra (peça de disseny).
