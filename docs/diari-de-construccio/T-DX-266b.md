# T-DX-266b · El tresorer tria targeta o Bizum en lligar una notificació sense intent (P-1006 B)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 18/12/2026 22:05 | fb923baf | 15 unitàries noves, 4 adaptades i 1 e2e nova | [A comprovar] |

**En tres línies:** la T-DX-266 lligava una notificació del proveïdor sense intent a un càrrec i en registrava el pagament sempre com a targeta, perquè la notificació no diu si va ser targeta o Bizum (P-1006, opció A per defecte). El propietari ha respost «P-1006 B, tal com és al tauler» (18/12/2026): el tresorer tria targeta o Bizum en lligar-la, amb el motiu. Tot continua darrere de l'interruptor `payments.unmatched_notification_actions_enabled`, apagat.

## Què s'ha fet
- `reviews.link_event(event, charge, *, reason, method, by)`: el mètode és obligatori i ha de ser un dels que passen pel proveïdor (`providers.base.ORDER_METHODS`: targeta i Bizum, els valors de `PaymentAttempt.Method`). Si no, error abans de tocar res. L'intent s'obre amb aquest mètode, i `processing.pay` el passa al pagament (`attempt.payment_method`). El registre d'activitat («notificació lligada») porta el mètode als detalls.
- El formulari «Lliga-la a un càrrec» (`payments/event_review.html`) té el camp «Com s'ha cobrat»: dos botons d'opció (`RadioSelect` dins de `camp`, patró de la T-DX-230), sense cap triat d'entrada, amb l'ajuda «Mira-ho al portal del proveïdor». Sense triar-ne cap o amb un altre valor, l'error surt al camp i al resum d'errors, i no s'escriu res.
- `docs/decisions/pendents.md`: la P-1006 passa a «Resolts» (B). `tauler-preguntes.yml`: surt de «noves».

## Decisions i perquè
- **La llista surt del codi que ja hi era**, `ORDER_METHODS` de l'adaptador del proveïdor, la mateixa que decideix quines ordres es poden obrir. No s'ha escrit cap llista nova.
- **Cap opció triada d'entrada**: si en sortís una, el tresorer la podria deixar sense mirar-la, que és el que la B vol evitar.
- **La comissió no canvia aquí.** `processing.pay` no calcula cap comissió: la dona la liquidació del proveïdor (`treasury.settlements.fee_split`). El mètode decideix el compte de l'ingrés (RN-T08), i targeta i Bizum van al mateix trànsit del proveïdor. El que canvia és el mètode del pagament, el de l'intent, el del rebut i el dels informes per mètode.
- Els permisos no canvien: B6 amb edició, M14 per lligar-la i, si és una quota, el permís de quotes.

## Com se sap que funciona
- `apps/payments/tests/test_notificacions_sense_intent_dx266.py` (les proves noves s'han escrit primer i fallaven, 17 en vermell): el formulari mostra targeta i Bizum, cap de triat i cap altre mètode. Sense mètode, buit, o «transferència», «manual», «targeta guardada» o «domiciliació»: error al formulari i error al servei, sense pagament, decisió ni moviment. El motiu continua sent obligatori. Un Bizum queda com a Bizum al pagament i a l'intent, amb l'ingrés al trànsit i el mètode al registre. Les proves de la T-DX-266 passen el mètode.
- `apps/payments/tests/test_route_permissions.py`: la crida declarada de `link_event` porta el mètode.
- `apps/core/tests/e2e/test_notificacio_lligada_dx266b.py`: al navegador, cap opció triada; si s'envia sense mètode, surt l'error i no hi ha cap pagament; amb Bizum, es lliga i el pagament és Bizum.

## Seguretat i privacitat
- El control és al servidor: el formulari limita les opcions i el servei torna a comprovar el mètode. Una petició feta a mà amb un altre mètode no escriu res.
- La notificació continua sense cap dada personal. El mètode no ho és.

## Evidències
- `captures/2026-12-18_2205_T-DX-266b_notificacio-1280.png` i `-390.png`: el formulari amb «Com s'ha cobrat» i cap opció triada.
- `captures/2026-12-18_2205_T-DX-266b_sense-metode-1280.png` i `-390.png`: l'error «Tria si s'ha cobrat amb targeta o amb Bizum.» al resum i al camp.

*18/12/2026 22:05 (Europa/Madrid) · local, dades inventades (prova e2e) · commit fb923baf*
