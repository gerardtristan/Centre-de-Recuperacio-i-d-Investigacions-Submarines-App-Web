# 135. Respostes del propietari del 27/12/2026: les sis preguntes de l'onada 1 i els tres primers gestos

- **Data:** 27/12/2026
- **Estat:** Acceptada (dos missatges escrits del propietari del 27/12/2026). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa:** la [134](134-millores-de-la-plataforma-lots-a-a-j.md). Si una resposta canvia una regla del pla, el text es canvia una sola vegada al seu lloc, a la PR del codi (D1).

## Context

En construir la primera onada de la 134 van sortir sis preguntes. El propietari també havia de dir si els gestos de Solapas, Trámite i Teletipo li semblaven bé.

## Decisió

«Confirma» diu qui més l'ha de respondre: fins que ho faci, és una **resposta provisional del propietari**. Si diu «—», és definitiva.

| Pregunta | Resposta | Què vol dir | Codi | Confirma |
|---|---|---|---|---|
| P-1274 | **A** | Ningú no resol la devolució d'un càrrec seu: la fa, la descarta o anul·la el càrrec un altre compte amb el permís | Ja construït (#1151) | junta i tresorer |
| P-1275 | **B** | Les activitats i els pagaments surten a la fitxa del soci, cada secció només per a qui en té permís. Vegeu el punt 5 | Fet a l'ENC-123 | — |
| P-1290 | **Una altra: surt el nom** | Una sol·licitud d'alta ja resolta ensenya el nom de la persona, a més de l'estat, qui l'ha resolta i quan, el motiu, el tipus i, amb P4, el número de soci. Vegeu el punt 4 | Complement de l'ENC-136 | secretaria |
| P-1291 | **A** | «Corregeix» es queda per als registres antics de llicència fins que passin a «Llicències» | Ja construït (ENC-133) | secretaria |
| P-1292 | **A** | A la fitxa només s'hi apunten llicències vigents i amb número. No afecta la tramitació d'una llicència nova: vegeu el punt 1 | Ja construït (ENC-133) | secretaria |
| P-1293 | **B** | El nom d'un soci porta a la fitxa també a remeses, retornats, devolucions, «Reenvia l'enllaç», conciliació i pagament a mà | Amb l'ENC-121 (a) | — |
| P-1302 | **B** | A l'editor de pàgines, si una altra persona ha desat després del teu últim canvi, «Desfés» i «Refés» s'apaguen, amb un avís | Complement de l'ENC-158 | — |

**Els gestos de Solapas, Trámite i Teletipo** (ENC-157) queden acceptats.

## Com s'ha entès

1. **Una llicència nova es continua tramitant sense número (P-1292).** El propietari ho ha demanat expressament i s'ha comprovat al codi i amb les proves del 06. El número només es demana al final, quan la federació la confirma i es marca vigent (P-M06-E, pas 4). El soci la demana i la paga sense número, i la secretaria la tramita. Un alumne nou de la llista «Titulacions i llicències per tramitar» també comença sense número (RN-M06-28).
2. **La P-1292 només parla de «Ja en té una»**, el formulari per apuntar una llicència que la persona ja té (RN-M06-14).
3. **Qui no és soci** només pot demanar una llicència de pagament si la junta activa la llicència per a no socis (RN-M06-03). Això no canvia. La inclosa en un curs no en depèn.
4. **El nom d'una alta resolta (P-1290)** surt perquè l'historial digui de qui era cada alta. Avui cap llista no ensenya les altes resoltes (MAN-87), així que «Altes pendents» tindrà també un «Historial», la més recent primer. La resta de dades de la persona (naixement, document, adreça, contacte i textos acceptats) continuen sense sortir-hi. Ho veu qui ja podia veure les altes (P3a). Si les dades de la persona s'han anonimitzat, hi surt la referència i no el nom.
5. **Activitats i pagaments a la fitxa (P-1275)** demanen el permís de la pantalla on la dada ja es veia. Les activitats, el de la fitxa d'una activitat (AC7) i, a més, el de la llista de participants (AC8), que és qui diu quines persones hi van inscrites, amb el seu abast. Els pagaments, el del llistat de pagaments (B6). Cap permís ni rol no canvia: amb la configuració inicial les veuen el tresorer i l'administrador, i la secretaria no.

## Conseqüències

- [`pendents.md`](pendents.md): les sis i la P-1275 passen a «Resolts». El [tauler](tauler-preguntes.yml) només conserva les obertes.
- Comença l'onada 2 de la [134](../plans/millores-2026-12/README.md).

## Font

Missatges escrits del propietari del 27/12/2026:

> Totes les recomanades i els gestos bé. Endavant amb l'onada 2. A la P-1292, confirma'm que es pot continuar tramitant des de zero la llicència d'un bussejador nou sense número.

I, més tard, sobre la P-1290:

> perdó, ha de sortir el nom ja que així es veu un historial ordenat en el que pots saber de qui era aquella alta.

I, sobre la P-1275, a l'opció «B: hi surten totes dues coses, cadascuna només per a qui en té permís»:

> si, aquesta
