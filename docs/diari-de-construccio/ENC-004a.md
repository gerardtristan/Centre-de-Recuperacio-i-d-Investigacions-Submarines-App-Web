# ENC-004a · Safata d'avisos dins la plataforma

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 16:24 | 9c698d68 | 17 unitàries noves, 1 e2e nova (2 proves) | [A comprovar] |

**En tres línies:** quatre tasques esperaven «un lloc on posar l'avís dins l'app». Ara hi és: un avís és d'un sol compte, llegit o no, surt a l'Inici, al menú i a la safata «Avisos», i marcar-lo com a llegit no l'esborra. Encara no el crea cap mòdul: els quatre avisos que l'esperen són l'ENC-004b.

## Què s'ha fet
- Model `core.Notice` (migració `core/0115`) i servei `apps/core/notices.py`: `create`, `for_account`, `unread`, `unread_count` i `mark_read`.
- Safata «Avisos» (`templates/core/avisos.html`), la mateixa a l'àrea del soci (`/avisos/`) i a l'administració, amb «Ves-hi» i «Marca com a llegit».
- Targeta «Avisos» a l'Inici del soci (sota «Què has de fer ara») i a l'Inici d'administració (sota «Per fer ara»): els tres més nous sense llegir.
- Menú del soci: «Avisos», primera entrada d'«El meu compte», amb el número; un punt a «Més», al grup tancat i al «+» del mòbil (que llavors es diu «Més opcions · hi ha avisos sense llegir»).
- RGPD: l'esborrat de la persona n'elimina els avisos i l'exportació els porta.
- Detall: [encàrrec ENC-004](../funcionalitats/encarrecs.md#enc-004) i el §6.36 del [sistema de disseny](../design-system.md).

## Decisions i perquè
- **Obrir no és llegir:** una petició GET no canvia res; un toc sense voler no fa perdre el «Nou». Marcar-lo és un POST, i un avís d'un altre compte respon «no trobat».
- **El comptador no existeix sense res a dir:** sense avisos sense llegir no hi ha l'element al HTML (cap «0», cap punt, cap text amagat). El calcula el servidor amb el compte de la sessió.
- **Un compte, no una persona:** el compte personal i el d'administrador de la mateixa persona no comparteixen cap avís (decisions 015 i 018); la separació de les entrades ja la fa el middleware.
- **Només comptes actius:** un compte desactivat, o d'una persona anonimitzada, no en rep (`create` torna `None`).
- **Esborrat, no anonimització:** un avís no és cap registre legal ni econòmic; amb l'esborrat de la persona s'elimina.
- **L'enllaç només dins la plataforma:** `create` rebutja una adreça d'un altre lloc; la pantalla de destí torna a comprovar el permís.
- **L'entrada del menú de l'administració la posa DISSENY:** fins llavors, les rutes de l'administració són a la llista de pantalles sense menú de la prova del menú.

## Problemes trobats
- Les proves buscaven títols amb apòstrof dins el HTML, on surten escapats (`&#x27;`): els títols de les proves no en porten.
- `baliza.css` i `safata.css` no són a la plantilla base: el número i els punts del menú només tenen estil a les pàgines que les carreguen (l'Inici i la safata). Ho ha de decidir DISSENY.

## Com se sap que funciona
- Primer la prova que falla: `test_notices_enc004.py` fallava (el servei no existia).
- Proves de cada criteri: només el compte que toca, personal i administració separats, obrir no marca, marcar no esborra, només POST, «no trobat» per a un altre compte, compte desactivat o anonimitzat, esborrat i exportació, text escapat i enllaç intern, comptador inexistent sense avisos, l'entrada primera del grup i la targeta de l'Inici.
- E2e `test_safata_avisos_enc004.py` a 1280, 390 i 320 px, en clar i en fosc.

## Evidències
- Captures: `captures/2026-12-21_1624_ENC-004a_inici-soci-1280.png` i `-390.png`, `…_safata-soci-1280.png` i `-390.png`, `…_safata-admin-1280.png` i `-390.png`
  *21/12/2026 16:24 (Europa/Madrid) · local, dades inventades · commit 9c698d68*
