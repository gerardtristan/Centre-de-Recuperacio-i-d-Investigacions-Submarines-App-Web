# Textos legals de l'alta: esborrany

> **Substituït (15/12/2026, T-M01-16b).** La versió de la junta ([decisió 115](../decisions/115-respostes-del-propietari-del-14-12-2026.md), punt 4), revisada contra l'RGPD (art. 13 i 14) i la LSSI (art. 21 i 22), és a [`apps/core/legal_texts/`](../../apps/core/legal_texts/) i la publica `python manage.py publica_textos_junta <usuari>`. Aquest esborrany es conserva com a historial; no s'edita.

> **ESBORRANY. NO VIGENT. A VALIDAR: gestoria i assessor de protecció de dades** (i la junta, per als textos que aprova). **No es pot publicar ni fer servir en producció** (checklist H1). Respon a la Q-028 (Q-16), segons la [decisió 072](../decisions/072-respostes-del-responsable-a-la-ronda-1-de-pendents.md).
>
> Cada text es publica a la plataforma com un text legal versionat (T-M01-08). Les dades del club que l'equip no té van marcades **[A validar]** i no s'han d'inventar. Els terminis remeten a l'esborrany de [terminis de conservació](terminis-de-conservacio.md), que tampoc no és vigent.

**Tipus de text que es proposen**
| Codi | Text | A l'alta | Obligatori |
|---|---|---|---|
| `privacy` | Política de privacitat | Sí | Sí (se n'ha d'informar; s'accepta haver-la llegit) |
| `membership_terms` | Condicions de soci | Sí | Sí |
| `guardian_authorization` | Autorització del pare, la mare o el tutor legal | Només per a menors | Sí, per als menors |
| `newsletter` | Consentiment per rebre el butlletí | Sí, **desmarcat per defecte** (Q-031) | No |
| `images` | Consentiment per a l'ús d'imatges | Sí, **desmarcat per defecte** (Q-031) | No |

---

## 1. Política de privacitat (`privacy`)

**Qui és el responsable del tractament.** Centre de Recuperació i d'Investigacions Submarines (C.R.I.S.):
- NIF: [A validar];
- adreça: [A validar];
- correu de contacte: cris@cris.es.

**Per a què fem servir les teves dades i amb quina base legal**
| Finalitat | Dades | Base legal (RGPD, art. 6) |
|---|---|---|
| Gestionar la teva condició de soci: alta, quotes, carnet, baixa i comunicacions del club | Identificació, contacte, data de naixement, tipus de soci, quotes i pagaments | 6.1.b: la relació associativa que tens amb el club |
| Complir les obligacions comptables i fiscals | Quotes, rebuts, pagaments | 6.1.c: obligació legal |
| Tramitar la llicència federativa, quan la demanes | Les dades que demana la federació | 6.1.b [A validar: quines dades exactes demana la FECDAS] |
| Cobrar les quotes per domiciliació, si la tries | Titular i IBAN, xifrat i només al mandat | 6.1.b |
| Enviar-te el butlletí | Correu | 6.1.a: el teu consentiment, que pots retirar quan vulguis |
| Publicar fotos o vídeos on surts | Imatge | 6.1.a: el teu consentiment, que pots retirar quan vulguis |
| Permetre que qualsevol persona amb el codi del teu carnet en comprovi la validesa (per exemple, un centre de busseig) | Si el carnet és vàlid, el teu número de soci sencer i el teu nom de pila. Res més | 6.1.b: forma part del carnet de soci. Ho ha decidit la junta (09/11/2026; [referència de l'acta: a completar]) |
| Mantenir la seguretat de la plataforma i el registre de qui fa cada canvi | Dades de connexió i registre d'activitat | 6.1.f: interès legítim del club |

**Camps opcionals del perfil.** Els pots omplir o deixar en blanc quan vulguis. No són mai necessaris per ser soci. Si no els omples, no canvia res. Els pots esborrar des del perfil. La base legal és el teu consentiment (6.1.a), que pots retirar esborrant el camp.
| Camp | Per a què el fem servir |
|---|---|
| Telèfon fix | Un segon número per contactar-te quan no responguis al mòbil, per a avisos de les activitats o de la teva condició de soci [A validar: assessor] |
| Adreça desglossada (codi postal, població i província) | Enviar-te correspondència postal del club i omplir els tràmits que demanen l'adreça per parts, com la llicència federativa. La província també la demana la declaració dels donatius (model 182), si fas un donatiu deduïble [A verificar: gestoria] |

Aquests camps els veus i els edites tu, i a l'administració només les persones que hi tenen permís. Es conserven, s'exporten i s'anonimitzen com la resta del teu perfil.

**Què no recollim.** Cap dada de salut. L'IBAN només el guardem xifrat al mandat de domiciliació i només si tries aquest mètode.

**Qui més les veu.** Només les persones del club que les necessiten per a la seva funció, segons el seu rol. Fora del club, només:
- proveïdors que treballen per encàrrec nostre i sempre dins la Unió Europea:
  - el servidor (Hetzner);
  - l'emmagatzematge de fitxers (Scaleway, França);
  - el correu (Brevo, França);
  - el proveïdor de pagaments [A verificar: PaynoPain, Espanya];
- la federació (FECDAS), quan tramitem la teva llicència;
- el banc, per a les domiciliacions;
- la gestoria del club [A validar: si en té una d'externa].

No transferim dades fora de la Unió Europea ([035](../decisions/035-dades-nomes-dins-ue.md)).

**Quant de temps les guardem.** Mentre siguis soci. Després de la baixa, només el temps que obliga la llei o que cal per atendre reclamacions, i bloquejades. Els registres econòmics es conserven el temps legal amb les dades personals anonimitzades. Els terminis concrets: [A validar: gestoria; esborrany a terminis-de-conservacio.md]. Les còpies de seguretat poden conservar una dada esborrada fins que caduquen.

**Els teus drets.** Pots demanar accedir a les teves dades, rectificar-les, suprimir-les, oposar-t'hi, limitar-ne el tractament i la portabilitat, i retirar els consentiments en qualsevol moment, sense que afecti el que s'hagi fet abans. Pots fer-ho:
- des del teu perfil, quan la plataforma ho permeti;
- o escrivint a cris@cris.es.

Ho atén l'administració del club (Q-039). Si creus que no hem tractat bé les teves dades, pots reclamar a l'Agència Espanyola de Protecció de Dades (www.aepd.es).

**Menors.** Des dels 14 anys, el menor pot consentir el tractament de les seves dades (LOPDGDD, art. 7). Per als menors de 14 anys, consent el pare, la mare o el tutor legal. Les obligacions econòmiques d'un soci menor les assumeix el seu representant [A validar: assessor de protecció de dades; posició del responsable a la Q-016].

**Decisions automatitzades.** No en prenem cap que tingui efectes jurídics sobre tu.

**Versió.** [número i data que assigna la plataforma en publicar-la].

---

## 2. Condicions de soci (`membership_terms`)

1. En fer-te soci acceptes els estatuts del C.R.I.S. [A validar: enllaç als estatuts vigents] i aquestes condicions.
2. **Quan ets soci.** Quan el club aprova la teva sol·licitud i has pagat la quota del teu tipus. Els menors de 14 anys són simpatitzants i no paguen quota fins a l'1 de gener següent als 14 anys.
3. **Quota.** Pagues la quota sencera del teu tipus, sense prorrata. La quota i el carnet et valen un any des del dia del pagament, fins al mateix dia de l'any següent (si pagues un 29 de febrer, fins al 28 de febrer de l'any següent), i llavors la renoves. Els socis de ple dret la poden pagar en tres terminis repartits al llarg dels 12 mesos (3 × 32 €), quan el club ho ofereixi. Els imports vigents: [es mostren a la pantalla d'ajustos; A validar: junta].
4. **Si no pagues.** Si una quota o un termini queda sense pagar, el club et pot marcar com a impagat i, mentrestant, no pots fer servir els serveis, els cursos ni les activitats del club, i el carnet no és vàlid.
5. **Carnet.** El carnet digital és personal i intransferible. El pot comprovar qualsevol persona amb el codi del carnet. La comprovació mostra si és vàlid, el teu número de soci sencer i el teu nom de pila (decisió de la junta del 09/11/2026; [referència de l'acta: a completar]).
6. **Canvi de tipus.** Pots demanar passar a soci de ple dret: pagues la diferència i el canvi és efectiu quan l'has pagada. El pas a simpatitzant s'aplica a la renovació següent.
7. **Baixa.** La pots demanar quan vulguis des del teu perfil o a la secretaria. Les quotes pendents de després de la data de la baixa s'anul·len; les d'abans s'han de pagar. Conserves el compte personal per consultar el teu historial.
8. **Comunicacions.** Rebràs per correu els avisos necessaris per a la teva condició de soci (rebuts, renovacions, recordatoris). El butlletí només si hi dones el consentiment.
9. **Canvis.** Si aquestes condicions canvien, publicarem una versió nova i t'ho farem saber.

---

## 3. Autorització del pare, la mare o el tutor legal (`guardian_authorization`)

Jo, [nom i cognoms del representant], amb document [tipus i número], declaro que soc el pare, la mare o el tutor legal de [nom i cognoms del menor], i:
1. l'autoritzo a fer-se soci del C.R.I.S. amb el tipus indicat a la sol·licitud;
2. accepto en el seu nom els estatuts i les condicions de soci, i assumeixo les obligacions econòmiques que se'n deriven mentre sigui menor;
3. declaro que he llegit la política de privacitat i, si el menor té menys de 14 anys, consenteixo el tractament de les seves dades per a les finalitats que s'hi descriuen;
4. accepto rebre els avisos del club sobre el menor al meu correu i telèfon (Q-011).

La secretaria comprovarà la meva identitat abans d'aprovar l'alta (Q-043).

---

## 4. Butlletí (`newsletter`)

> **Text definitiu (decisió 085, G-4; 12/11/2026).** Redactat per l'equip per delegació del responsable del projecte, sense revisió d'un assessor de protecció de dades. És el de `apps/members/join.py` (`OPTIONAL_TEXT_CONTENT`).

☐ Vull rebre per correu electrònic el butlletí del C.R.I.S., amb notícies i activitats del club. És opcional: si no l'accepto, puc ser soci igualment i només rebré els avisos necessaris de la meva condició de soci. Puc retirar aquest consentiment en qualsevol moment, des del meu perfil o amb l'enllaç de baixa de cada butlletí. El responsable de les dades és el C.R.I.S.; la resta d'informació és a la política de privacitat.

La casella està **desmarcada per defecte**.

**Base:** consentiment (RGPD, article 6.1.a) i consentiment exprés per a les comunicacions per correu electrònic (LSSI, article 21). Cada butlletí ha de portar l'enllaç de baixa.

---

## 5. Imatges (`images`)

> **Text definitiu (decisió 085, G-4; 12/11/2026).** Redactat per l'equip per delegació del responsable del projecte, sense revisió d'un assessor de protecció de dades.

☐ Autoritzo el C.R.I.S. a publicar fotos i vídeos on se'm pugui reconèixer, fets en activitats del club, al web del club, a les seves xarxes socials i a les seves publicacions (butlletí i memòries), només per donar a conèixer les activitats del club i sense cap ús comercial. És opcional i gratuït: si no l'accepto, puc ser soci i participar en les activitats igualment. Puc retirar aquesta autorització en qualsevol moment des del meu perfil: des d'aleshores no es publicaran imatges noves on se'm reconegui, i puc demanar que es retirin les que ja hi ha als canals del club. Per a un menor de 14 anys, l'autorització la dona el pare, la mare o el tutor legal. El responsable de les dades és el C.R.I.S.; la resta d'informació és a la política de privacitat.

La casella està **desmarcada per defecte**.

**Base:** consentiment (RGPD, article 6.1.a) i consentiment exprés per a l'ús de la imatge (Llei orgànica 1/1982, article 2). **Menors:** a partir dels 14 anys consent el mateix menor (LOPDGDD, article 7; decisió 085, A-5); per sota, el representant, i queda registrat al perfil del menor que l'ha donat ell.

**On es publiquen:** el text ho limita al web del club, les seves xarxes socials i les seves publicacions. Si el club vol publicar en un altre lloc, cal una versió nova del text i un consentiment nou.

---

## Punts que han de revisar l'assessor i la junta
1. Les dades del club (NIF i adreça) i l'enllaç als estatuts.
2. Les bases legals de la taula de la política de privacitat, sobretot la de la llicència federativa.
3. L'edat de 14 anys per al consentiment (Q-016) i la representació en les obligacions econòmiques.
4. Si una versió nova d'un text obliga a tornar-lo a acceptar (Q-029; supòsit actual: no).
5. Si n'hi ha prou amb el registre de qui fa l'alta presencial (Q-030).
6. Amb diverses llengües (P-49): quina versió preval (Q-034, proposta: el català) i si una traducció automàtica d'un text legal és vàlida sense revisió.
7. On es publiquen les imatges i qui decideix retirar-les (P-41).
8. Les finalitats dels camps opcionals del perfil. La nacionalitat i la professió s'han tret (decisió del 09/11/2026) perquè ara no tenen cap finalitat justificable.
9. Com es reflecteix a la política la verificació pública amb el número sencer i el nom de pila.
