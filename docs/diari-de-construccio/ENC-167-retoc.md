# ENC-167 (retoc) · El botó de guardar, després d'un desat que falla

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 23:54 | a954353df | les 3 de navegador de guardar, en local | [A comprovar] |

**En tres línies:** si desar una activitat fallava i es tornava enrere, el botó no responia. Ara torna a respondre.

## Què s'ha fet
- El botó es torna a activar abans d'enviar el formulari de sempre.

## Com se sap que funciona
Una prova fa fallar el desat i clica dues vegades: abans del canvi, el segon clic no enviava res.

## Per al catàleg
- Cap canvi: és una fallada corregida.
