# 117. Respostes del propietari del 15/12/2026: auditoria del disseny (P-980 a P-993)

- **Data:** 15/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 15/12/2026).
- **Completa:** l'[auditoria del disseny](../plans/auditoria-disseny-2026-12.md) (T-DX-220), apartats 6 a 8, i la [115](115-respostes-del-propietari-del-14-12-2026.md) (P-61, terminis). La 118 (paleta del tema clar, P-980) és de la sessió DISSENY, i la [119](119-carnet-nou-amb-numero-nou-i-carnet-fisic.md) (carnet nou o físic, P-984) és de la sessió REVISIÓ DE DISSENY: cadascuna la registra la seva sessió.

## Context

El 15/12/2026, la sessió REVISIÓ DE DISSENY va fer l'auditoria T-DX-220. N'han sortit 18 errors de funcionament (apartat 6), un pla prioritzat P0 a P2 (apartat 7) i 14 dubtes al tauler (P-980 a P-993, apartat 8). El mateix dia, el propietari va respondre els dubtes i va dir «aplica» al pla.

## Decisió

1. **S'aplica el pla P0 a P2 de l'auditoria** als carrils A (socis i compte) i B (pagaments i activitats): P0-1 a P0-6b, P1-2a, P1-2b, P1-5, P1-6, P1-7, P1-11, P1-12 i els punts de P2 d'aquests carrils. Els carrils D són de la sessió DISSENY.
   - Hi ha una PR per correcció, de menys de 800 línies, amb proves, captures a 1280 i 390 px mirades, la fila d'estat i l'entrada al diari.
   - Repartiment entre sessions, acordat el 15/12/2026:
     - **PILOT:** P0-4, P0-5, P0-6a, P0-6b, P1-2a, P1-2b, P1-5 i aquesta decisió.
     - **REVISIÓ DE DISSENY:** P0-1, P0-2, P0-3, P1-6 (amb la P-989), P1-7, P1-11, P1-12 (P-984), P-991 i P-993.
2. **Respostes definitives (opció A del tauler):**

| ID | Resposta | On s'aplica |
|---|---|---|
| P-982 | Si un pagament amb targeta no es confirma passats N minuts (un ajust), la pantalla diu «No tornis a pagar: ho revisem». L'intent passa a «a revisar», amb avís al tresorer i sense reintent. Va **darrere d'un interruptor apagat**. | P0-5 |
| P-983 | A l'inici de l'administració hi ha una safata «Per revisar» amb comptadors, que només veu qui en té el permís. També s'envia el correu que ja hi ha. | P0-6a |
| P-984 | Carnet nou o físic: un avís diu que l'antic deixa de valer, i cal una doble confirmació. El carnet digital té un número i unes dates nous. El soci tria entre només digital o també físic, amb el preu i el termini d'entrega configurables. Va **darrere d'un interruptor apagat**, amb una decisió numerada (la 119) i una sola edició al lloc de la regla del 01 (D1), en una PR `risc:alt`. | P1-12 |
| P-987 | Els requisits es mostren abans d'inscriure's, a la fitxa de l'activitat, inclosa la llicència vigent el dia de l'activitat. | P0-4 |
| P-988 | La fitxa diu «Queden N de M places», i hi ha un text de cancel·lació per a cada tipus d'activitat, editable a «Ajustos». | P1-5 |
| P-989 | La pàgina de factures diu on és el rebut de la quota i quins pagaments tenen factura, amb un text configurable. La facturació no canvia. | P1-6 |
| P-991 | El total del pagament a terminis es calcula (quota + recàrrec) i deixa de ser un ajust a part. **Correcció del propietari (15/12/2026, nit; P-998 = A, provisional):** el text «96 € en tres terminis, sense recàrrec» de la P-61 era un error: és **96 € en total, amb 6 € de recàrrec** sobre la quota de ple dret de 90 € (3 × 32 €, com deia la 072). Els dos valors són ajustos. L'interruptor dels terminis **queda apagat** fins que el tresorer i la junta ho confirmin per escrit. | REVISIÓ (01) |
| P-992 | Els 11 ajustos sense nom tenen etiqueta i entrada al catàleg, assignada només a qui ja té «Sí» a tot l'apartat. | P1-2a |
| P-993 | Un menor exempt de quota no pot demanar el ple dret. La pantalla diu per què i qui ho pot fer. | REVISIÓ (01) |
| P-980, P-981, P-985, P-986, P-990 | Opció A, que el propietari ha respost a la sessió DISSENY. | DISSENY |

3. **P1-11:** l'avís legal i la política de galetes descriuen un altre lloc web, i es reescriuen per a aquesta plataforma:
   - cap galeta no essencial;
   - res de fora;
   - el responsable i els drets, segons l'RGPD i la LSSI.

   El text queda com a **esborrany** perquè la junta l'aprovi abans de publicar-lo a producció.
4. **Fusions** per la [100](100-risc-alt-es-fusionen-soles-fins-al-final-de-la-prova.md): CI verd, branca al dia, revisió neta, proves, captures i diari.
   - Les PR dels interruptors apagats de diners (P0-5, P0-6b) i d'autenticació (P0-3) es fusionen soles si no encenen res i no toquen diners ni dades reals.
   - La PR de regles del pla del carnet nou (P-984) i la del càlcul del total (P-991) tenen el «fusiona» del propietari, sempre que només portin això.
   - **No s'encén res a producció.**

## Conseqüències

- `pendents.md`: les P-980 a P-993 passen a «Resolts». Al tauler se'n treuen les opcions.
- Les correccions s'apunten a [`docs/estat/DX.md`](../estat/DX.md), una fila per PR, com demana l'auditoria (apartat 7).
- Cap regla congelada (D1) no canvia amb aquesta decisió. Les regles del 01 que canvien (P-984, P-991) van en les seves PR de regla (#724, #731, #732), amb el «fusiona» escrit del propietari amb el número de cada PR (15/12/2026, nit).
- **P-999 (carnet físic, provisional):** el propietari confirma els valors de la 119: preu 0 (amb 0, el físic no es pot triar), 30 dies d'entrega i departament General, fins que la junta decideixi el preu. L'interruptor `members.cards.physical_and_number_enabled` queda apagat.

## Font

Missatge escrit del propietari del 15/12/2026, punts 1 a 4 (resum fidel):

> «1. "aplica" al pla P0-P2 de l'auditoria per als carrils A (socis i compte) i B (pagaments i activitats) […]. 2. Respostes definitives: P-982 A […] darrere d'un interruptor apagat (P0-5). P-983 A […]. P-984 A […] darrere d'un interruptor apagat; decisió numerada i una sola edició al lloc de la regla del 01 (D1), en una PR risc:alt. P-987 A […]. P-988 A […]. P-989 A […]. P-991 A […]. Amb la P-61 (96 € en tres terminis, sense recàrrec) ja resposta, l'opció de terminis es pot encendre. P-992 A […]. P-993 A […]. Les P-980, P-981, P-985, P-986 i P-990 són de DISSENY i ja les tinc respostes allà (A). P1-11: l'avís legal i les galetes descriuen un altre lloc web: reescriu-los per a aquesta plataforma […] i deixa'ls a la junta com a esborrany per aprovar abans de publicar-los a producció. 3. Fusions: tot per la decisió 100 […]. No s'encén res a producció. 4. Registra les respostes en una decisió numerada nova i pendents.md i el tauler al dia (P-980 a P-993 resoltes).»
