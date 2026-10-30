# PaynoPain i API de Caixa Guissona

Recerca del 28/10/2026. Només recerca i recomanació: no modifica el pla ni cap mòdul aprovat. Totes les xifres són de pàgines públiques i són **[A verificar]** a l'oferta contractual.

## 1. PaynoPain: cost real

Font: https://paynopain.com/comisiones-pasarela-pago/ (targetes de consum europees).

| Tarifa | Condicions |
|---|---|
| **Start** | 0,60 % + 0,15 € per operació. Liquidació a D+4. Sense permanència. Apple Pay i Google Pay inclosos. |
| **Plana** | 20 €/mes (físic i en línia), inclou 2.000 € processats. Liquidació a D+2. Sense permanència. |
| **A mida** | Més de 50.000 €/mes. No ens afecta. |
| Targetes internacionals | 2,80 % + 0,15 € |
| Targetes d'empresa de l'EEE | 1,80 % + 0,15 € |
| **Bizum** | 1,20 + 0,15 € (la pàgina no diu si l'1,20 és %; ho suposem). |
| Open Banking (pagament des del banc del pagador) | 1,20 + 0,15 € |
| Liquidació instantània | 1 % |
| TPV físic (si el club en volgués) | 9 €/mes i aparell des de 80 € |

**No publicat:** domiciliació SEPA, devolucions, contracàrrecs, quota d'alta, IVA de les comissions, on són les dades.

**Exemples per operació (tarifa Start):**

| Import | Targeta UE | Bizum |
|---|---|---|
| Quota de 35 € | 0,36 € | 0,57 € |
| Quota de 90 € | 0,69 € | 1,23 € |
| Inscripció de 200 € | 1,35 € | 2,55 € |

**Start o Plana:** amb 2.000 €/mes en tiquets de 50 € (40 operacions), Start costa 12 € + 6 € = 18 €, menys que els 20 € de la Plana. Amb el volum previsible del club, **Start**, sense quota fixa. La frase «Start s'activa a partir de 2.000 €» és ambigua: cal preguntar-ho.

**Comparació amb la decisió 043:** PaynoPain Start (0,36 € a 35 €) és més barat que MONEI (≈0,67 €) i Mollie (0,88 €), i semblant a PAYCOMET (≈0,27 €) però sense els ≈19 €/mes. Si es confirmen les dades dins la UE, reforça l'opció (a).

**Llicència:** PaynoPain diu tenir llicència d'entitat de pagament supervisada pel Banc d'Espanya (anunci del 10/11/2022), que inclou adquirència, transferències i **domiciliacions**. Número de registre i seu: [A verificar].

### Com respon a P-44 i P-45

| Pregunta | Resposta pública | Estat |
|---|---|---|
| P-44: el pot contractar una associació amb el nostre banc? | La pàgina ofereix contractació directa sense permanència; no diu res d'associacions ni de si va via Caixa Guissona. | Oberta |
| P-45.1-2: qui contracta i comissions | Targeta i Bizum, sí (taula). Devolucions i contracàrrecs, no. | Parcial |
| P-45.3: servidors, subencarregats, contracte d'encarregat, transferències fora UE | No consta (només certificats PCI DSS i ISO). | **Oberta, és la clau de la 035** |
| P-45.4: camp incrustat o redirecció | Ja ho sabíem per la documentació de Paylands: totes dues. | Resposta |
| P-45.6: targeta guardada | Documentació de Paylands: tokenització amb 3DS inicial. | Resposta |
| P-45.7: devolucions per API (també Bizum) | No consta. | Oberta |
| P-45.8: entorn de proves | No consta en aquesta pàgina. | Oberta |
| P-45.9: liquidacions | D+4 (Start) o D+2 (Plana); la comissió es descompta de la liquidació, és a dir, **import net**. Agrupada o per operació: no consta. | Parcial |
| P-45.13: Bizum, notificacions | No consta. | Oberta |

## 2. API Market de Caixa Guissona

Font: https://apimarket.caixaguissona.com (pàgines Productes i Funcionament). **La pàgina del swagger no és accessible des d'aquí** (es carrega amb JavaScript i el nostre accés a aquest domini està bloquejat), així que no he pogut veure els endpoints. El que segueix és el que és públic.

**Productes (v1 i v2.0.0 de cadascun):**

| API | Què fa |
|---|---|
| ACCOUNTS | Llista dels comptes de pagament. |
| BALANCES | Saldo disponible d'un compte. |
| TRANSACTIONS | Moviments d'un compte. |
| PAYMENTS | Iniciar un pagament des d'un compte del banc, sense targeta; confirmar, consultar estat, fons disponibles, llistar i cancel·lar pagaments. |

**Què és:** pel catàleg (comptes, saldos, moviments i iniciació de pagaments), el menú «TPP» i el certificat eIDAS QSealC, és l'**API d'accés obert de la directiva europea de pagaments (PSD2)**. Està pensada per a proveïdors tercers autoritzats.

**Condicions d'accés:**
- Dues vies de registre: amb certificat **QSealC** (l'han de tenir els proveïdors tercers autoritzats) o **sense certificat**, amb un formulari i «un flux d'aprovació per part de l'entitat».
- Entorn de proves obert de bon començament; per a producció «cal sol·licitar l'accés».
- Autenticació OAuth (secret per aplicació).
- Durada del consentiment, autenticació reforçada del titular i cost: **no consten**. Telèfon de suport: 973 550 100 (dl-dv, 9-17.30 h).

**Què NO hi ha:** cap API de domiciliacions SEPA, remeses (pain.008), mandats, rebuts retornats, TPV o Bizum.

**Dades dins la UE (035, 042, 043):** el banc és espanyol i ja és qui té les dades del compte, així que llegir-les per API no afegeix cap proveïdor nou. El que cal confirmar és on s'executa la plataforma de l'API (sembla una plataforma de tercers, «BEWeb») [A verificar].

### Substitueix o completa PaynoPain?

**La completa; no la substitueix.**
- **TRANSACTIONS i BALANCES** serveixen per a la **conciliació** (spec 04): llegir els moviments del compte cada dia i quadrar transferències amb referència única, liquidacions de PaynoPain i remeses. Seria la millora de la importació d'extractes en fitxer (Norma 43), que s'hauria de mantenir com a camí de reserva.
- **PAYMENTS** inicia pagaments **des de comptes de Caixa Guissona**. Només serviria per als socis que tinguin compte a Caixa Guissona, o perquè el club enviï pagaments des del seu compte, cosa que el pla no vol (l'app no mou diners sola). Per cobrar des de qualsevol banc caldria l'«Open Banking» de PaynoPain (1,20 + 0,15 €).
- Targeta i Bizum continuen anant per PaynoPain; la domiciliació SEPA, per remesa pain.008 al banc (044) o per PaynoPain si la seva tarifa de domiciliació és bona.
- **Risc:** si producció només és per a proveïdors autoritzats amb QSealC, el club no hi podria accedir directament. La via «sense certificat» fa pensar que sí, però s'ha de confirmar.

## 3. Preguntes noves

### Per al banc (afegir a la secció 3 de `preguntes-externes.md`)
1. Un client empresa o associació, sense ser proveïdor autoritzat (sense QSealC), pot obtenir accés de **producció** a ACCOUNTS, BALANCES i TRANSACTIONS **dels seus propis comptes** per la via «sense certificat»? Quin contracte cal i quin cost té?
2. Quant dura el consentiment? Cal que el titular s'autentiqui de nou cada 90 o 180 dies? Es pot llegir automàticament cada dia sense que el tresorer hi sigui?
3. Quines dades retorna TRANSACTIONS per moviment (concepte complet, nom de l'ordenant, referència, data valor, identificador únic)? Quants dies d'històric?
4. Hi ha alguna via automàtica (API, EBICS o fitxers per banca electrònica) per enviar remeses pain.008, rebre rebuts retornats i descarregar extractes Norma 43 o camt.053?
5. Qui opera la plataforma de l'API i on són els servidors? Tot dins la UE?
6. El TPV de PaynoPain es contracta a través del banc amb tarifes pròpies o amb les tarifes públiques de PaynoPain? Com arriben les liquidacions al compte (agrupades per dia o per operació)?

### Per a PaynoPain (afegir a la secció 4)
7. Tarifa de domiciliació SEPA (per rebut i per rebut retornat), devolucions i contracàrrecs.
8. Què vol dir «Start s'activa a partir de 2.000 €»? Les comissions porten IVA?
9. Bizum 1,20: és percentatge?

## 4. Canvis que proposo (pendents de la confirmació de gery)
- **043:** omplir la columna (a) amb les tarifes públiques de PaynoPain i la llicència, i mantenir-ho [A verificar] fins a l'oferta.
- **preguntes-externes.md:** afegir les preguntes 1-9.
- **Spec 04 / arquitectura:** anotar la lectura de moviments per API de Caixa Guissona com a millora opcional de la conciliació, amb la importació Norma 43 com a base.
- **016 / 037 (pressupost):** recalcular la part variable amb la tarifa Start.

## Fonts
- PaynoPain, comissions: https://paynopain.com/comisiones-pasarela-pago/
- PaynoPain, llicència (10/11/2022): https://paynopain.com/en/?p=7524
- Caixa Guissona API Market: https://apimarket.caixaguissona.com/productos i https://apimarket.caixaguissona.com/funcionamiento
