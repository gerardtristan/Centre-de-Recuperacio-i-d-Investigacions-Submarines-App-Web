# Preguntes externes que bloquegen entrar en producció

Missatges llestos per enviar, un per propietari. Aquest document no copia cap regla del pla: cada pregunta porta l'identificador que l'enllaça a l'[apèndix de preguntes per propietari](planning.md#preguntes). Quan arribi una resposta, s'actualitza el pla (no aquest document) i es marca aquí com a respost.

**Estat del 29/10/2026** ([058](decisions/058-respostes-fecdas-gestoria-i-cursos.md)): respostes de la FECDAS, la gestoria, el responsable de cursos i sortides i el tresorer, aplicades amb addendes al pla. **Continuen obertes:** les preguntes al banc (secció 3 i seguiment B1 a B5), a PaynoPain (secció 4 i seguiment PP1 a PP4) i la mostra de l'exportació de Cluber (secció 7, pregunta 1). Cada secció diu què està respost i què no; el que falta queda [A verificar] o [A validar] al pla.

Abans d'enviar-los: cap dada personal (ni noms de socis, ni IBAN, ni exportacions reals). Si cal una mostra, ha de ser anonimitzada o inventada.

---

## 1. FECDAS

Preguntes a [preguntes-fecdas](planning.md#preguntes-fecdas).

**Estat (29/10/2026, [058](decisions/058-respostes-fecdas-gestoria-i-cursos.md)):**
- **Respostes:** 3 (365 dies: el mateix dia de l'any següent menys un dia; [M06-addenda-058](planning.md#M06-addenda-058)), 4 (la llicència d'un dia existeix i s'activa), 5 (obertura l'1/12, valor configurable), 6 (la data de naixement es recull; [M01-addenda-058](planning.md#M01-addenda-058)), 7 (el llistat va en el format que triï el club). Tanca els supòsits S-M06-03 i S-M06-12 i el dubte 2 de M06-13.
- **Respost en part:** 1 (tipus Aficionat i Tècnic, amb les durades un dia, any natural i 365 dies; que tots dos tinguin les tres durades és [A verificar: FECDAS]).
- **Obertes:** 2 (preus de la federació i si hi ha trams segons el mes; mentrestant, un preu per tipus i durada) i 8 (devolució d'una llicència ja tramitada).

> Bon dia,
>
> Us escrivim des del C.R.I.S., el club de busseig de Barcelona. Estem preparant una aplicació pròpia per gestionar el club i volem que la part de llicències federatives segueixi exactament el vostre funcionament.
>
> 1. Quins tipus de llicència pot tramitar un club, i dins de cada tipus, quines categories hi ha (aficionat, tècnic, altres)? (S-M06-02, S-M01-17)
> 2. Quins preus tenen aquest any i si canvien segons el mes en què es demana la llicència (trams de l'any)? (S-M06-02)
> 3. En una llicència de 365 dies, quin és exactament l'últim dia vàlid? Per exemple, si comença el 15 de març, acaba el 14 de març de l'any següent? I en un any de traspàs? (S-M06-02)
> 4. Encara existeix la llicència d'un dia? (S-M06-12)
> 5. A partir de quina data es pot demanar la llicència de l'any següent? (S-M06-13)
> 6. El formulari del club per tramitar una llicència demana la data de naixement? (M06-13, dubte 2)
> 7. Com us hem d'enviar el llistat per tramitar: quines dades, en quin format, i si el podeu importar directament? (S-M06-03)
> 8. Si cal anul·lar una llicència que ja s'ha tramitat, es pot retornar l'import? En quines condicions? (S-M06-06)
>
> **Per què ens cal:** l'aplicació calcula les dates de caducitat, avisa de les renovacions i prepara el llistat per a vosaltres. Si les dades no coincideixen amb les vostres, hauríem de corregir-les a mà.
>
> Moltes gràcies.

---

## 2. Gestoria

Preguntes a [preguntes-gestoria](planning.md#preguntes-gestoria).

**Estat (29/10/2026, [058](decisions/058-respostes-fecdas-gestoria-i-cursos.md)):**
- **Respostes:** 2 (la llicència és ingrés del soci i despesa a la federació; tanca S-M06-11 i S-M09-14) i 3 (moviments tardans al període obert amb la data original; confirma RN-T31).
- **Respostes en part:** 1 (es factura tot cobrament; cursos, sortides i material amb IVA; quotes i llicències exemptes. Obert: tipus d'IVA, text d'exempció, Verifactu i servei homologat, P-02 i P-47), 4 (els registres econòmics no s'eliminen mai; obert: el termini legal per anonimitzar-ne les dades personals, Q-14) i 5 (els donatius de persones es fan, amb certificat i model 182; substitueix S-M09-03. Obert: si el club pot emetre certificats deduïbles, P-1259, junta).
- **Sense prioritat:** 6 (el termini d'esmena serà un camp opcional per convocatòria).
- **Respostes provisionals del propietari (17/11/2026, [095](decisions/095-respostes-del-propietari-a-les-preguntes-irreversibles-de-la-fase-1.md)), fins que la gestoria les confirmi per escrit:** 1 (cursos, sortides i material amb IVA general; quotes i llicències exemptes; tipus d'IVA i text d'exempció provisionals; el club farà servir Verifactu amb un servei homologat amb API darrere d'un adaptador, P-293 = A; la gestoria no en fa servir cap) i 4 (Q-14: es mantenen 6 anys, 085-G1, configurable per tipus de document, a l'espera de saber si els ajuts públics demanen més temps).
- Detall a [M09-addenda-058](planning.md#M09-addenda-058).

> Bon dia,
>
> Des del C.R.I.S. estem preparant una aplicació que portarà els cobraments, les despeses i les factures del club. Abans de fer-la servir de debò necessitem saber com ho hem de fer perquè sigui correcte fiscalment i comptable.
>
> 1. Què ha de facturar el club (quotes, cursos, sortides, llicències, material)? Amb quin IVA? Estem obligats a fer servir Verifactu i, si és així, amb quin servei homologat? (P-02, P-47)
> 2. Quan el club cobra una llicència a un soci i després la paga a la federació, s'ha de comptar com a ingrés i despesa del club, o com a diners que el club cobra per compte de la federació? (S-M06-11, S-M09-14)
> 3. Si un cobrament, una devolució o una comissió del banc arriba després d'haver tancat el mes, és correcte comptar-lo al mes que està obert, guardant a part la data original? (RN-T31)
> 4. Quant de temps hem de conservar quotes, rebuts, pagaments, factures i documents d'ajuts? (Q-14, S-M01-15, S-M09A-06)
> 5. Com hem de registrar els donatius de persones i quan cal fer un certificat de donatiu? (S-M09-03)
> 6. Quan un organisme ens demana esmenar la justificació d'un ajut, quin termini tenim per respondre, i es compta en dies hàbils? (S-M09A-08)
>
> **Per què ens cal:** l'aplicació registrarà els moviments i prepararà les factures. Si ho fa d'una manera que no és correcta, ho hauríem de refer després.
>
> Moltes gràcies.

---

## 3. Banc

Preguntes a [preguntes-banc](planning.md#preguntes-banc).

> Bon dia,
>
> Som el C.R.I.S., club de busseig i client de l'entitat. Volem cobrar les quotes dels socis amb rebuts domiciliats des d'una aplicació pròpia, i ens calen algunes dades.
>
> 1. Quin és l'identificador de creditor SEPA del club? Si no en tenim, com el demanem? (P-45 punt 5, S-M05a-01)
> 2. Podem enviar remeses de rebuts en fitxer (pain.008)? Quina versió del fitxer, quins terminis de presentació i com rebem els rebuts retornats? (P-45 punt 5, S-M05b-05)
> 3. Accepteu mandats signats electrònicament des de l'aplicació? (P-45 punt 5)
> 4. Els socis ja tenen mandats signats amb el programa que fem servir ara (Cluber). Es poden traspassar al club, o cal que cada soci en torni a signar un? (S-M01-25, S-M05a-14)
> 5. Quina comissió cobreu per cada rebut i per cada rebut retornat? (S-M05b-05)
>
> **Per què ens cal:** sense l'identificador de creditor i el format de les remeses no podem cobrar quotes per domiciliació. La resposta sobre els mandats ens diu si cal demanar-ne de nous a tots els socis.
>
> Moltes gràcies.

---

## 4. PaynoPain

Preguntes a [preguntes-paynopain](planning.md#preguntes-paynopain) (P-44 i P-45).

> Bon dia,
>
> Des del C.R.I.S., club de busseig de Barcelona, volem cobrar inscripcions, quotes i llicències amb targeta i Bizum des d'una aplicació pròpia, amb el TPV virtual del nostre banc. Ens caldria saber:
>
> 1. El vostre TPV virtual el pot contractar una associació sense ànim de lucre amb el nostre banc? (P-44)
> 2. Qui contracta el servei i quines comissions hi ha per targeta, Bizum, devolucions i contracàrrecs? (P-45 punts 1 i 2)
> 3. On són els servidors i les còpies? Quines empreses hi intervenen? Signeu un contracte d'encarregat del tractament? Hi ha cap transferència de dades fora de la UE? (P-45 punt 3)
> 4. El pagament amb targeta es fa amb un camp incrustat a la nostra pàgina o amb una redirecció a la vostra? (P-45 punt 4)
> 5. Es poden fer devolucions per API, també de Bizum? (P-45 punt 7)
> 6. Es pot guardar la targeta per a renovacions? (P-45 punt 6)
> 7. Teniu entorn de proves i com s'hi accedeix? (P-45 punt 8)
> 8. Com són les liquidacions: agrupades o per operació, i amb l'import brut o net? (P-45 punt 9)
> 9. Bizum: funciona per redirecció o amb una sol·licitud a l'app del client? Quant de temps duren les notificacions de pagament i quantes vegades es reintenten? (P-45 punt 13)
>
> **Per què ens cal:** les dades personals del club només es poden tractar dins la UE, i necessitem saber quines comissions pagarem i com quadrar els cobraments amb el banc.
>
> Moltes gràcies.

---

## 5. Informàtica

Preguntes a [preguntes-informatica](planning.md#preguntes-informatica).

**Estat (29/10/2026, [058](decisions/058-respostes-fecdas-gestoria-i-cursos.md) punt 12):** es mantenen els supòsits del pla tal com són i no s'afluixa el requisit de dades dins la UE (035). Les preguntes continuen pendents de confirmar per informàtica.

> Hola,
>
> Estem acabant el pla de l'aplicació del club i, abans d'entrar en producció, hi ha algunes decisions tècniques que són teves.
>
> 1. Correu: amb quin remitent enviem els correus? (S-M01-19; el proveïdor, Brevo, ja és decidit a la 062)
> 2. Quina eina fem servir per auditar l'accessibilitat? (S-M01-20)
> 3. Xifratge: quina biblioteca fem servir, com separem els rols de la base de dades i qui guarda la còpia de la clau? (S-M05a-10)
> 4. A quina hora corren les comprovacions diàries, qui rep l'avís si es corregeix alguna cosa i on es veu el resum? (RN-M01-41, RN-M01-43)
> 5. Quan algú fa una foto d'una factura amb la càmera des del navegador (Android i iPhone), la foto queda a la galeria o al núvol del telèfon? Hi ha manera d'evitar-ho? (RN-M09-25)
>
> **Per què ens cal:** són condicions per complir el requisit de dades dins la UE i les portes de la checklist de producció.

---

## 6. Responsable de cursos i sortides

Preguntes a [preguntes-cursos-sortides](planning.md#preguntes-cursos-sortides).

**Estat (29/10/2026, [058](decisions/058-respostes-fecdas-gestoria-i-cursos.md)): respostes totes tres.** 1: la llicència d'un dia existeix i s'activa (S-M06-12). 2: tipus Aficionat i Tècnic; els preus són els de la federació, pendents de la FECDAS. 3: per ser instructor d'una sessió cal ser soci actiu i tenir llicència tècnica vigent, en mode bloqueig configurable ([M02-addenda-058](planning.md#M02-addenda-058); RP-M02-02).

> Hola,
>
> Per tancar la part de llicències i activitats de l'aplicació ens calen tres respostes teves.
>
> 1. Avui encara fem servir la llicència d'un dia? (S-M06-12)
> 2. Quins tipus de llicència tramita el club i a quins preus (aficionat, tècnic, altres)? (S-M06-02)
> 3. Els instructors han de tenir la llicència tècnica per fer classes? (RP-M02-02)
>
> **Per què ens cal:** la llicència d'un dia està apagada a l'aplicació fins que ens diguis que existeix, i els preus i el requisit dels instructors fan falta abans de fer servir l'aplicació de debò.

---

## 7. Tresorer

Preguntes a [preguntes-tresorer](planning.md#preguntes-tresorer).

**Estat (29/10/2026, [058](decisions/058-respostes-fecdas-gestoria-i-cursos.md)):**
- **Resposta:** 2 (P-28): Cluber no guarda la data de caducitat de les llicències; s'importen com a «pendents de confirmar» ([M01-addenda-058](planning.md#M01-addenda-058), [M06-addenda-058](planning.md#M06-addenda-058)).
- **Resolta per al format** (09/11/2026, [071](decisions/071-importacio-de-cluber-format-real-i-iban-descartat.md)): 1 (Q-23), amb una mostra inventada; ja no cal la mostra anonimitzada. Continuen obertes, amb el tresorer, les dates i la columna «Renovació» ([P-62](decisions/pendents.md)).

> Hola,
>
> Per poder passar les dades del club a l'aplicació nova sense errors, ens calen dues coses.
>
> 1. Una mostra de l'exportació de Cluber amb les dades **anonimitzades** (noms, DNI, IBAN i contactes inventats o esborrats), perquè la importació la provem amb el format real. (Q-23, S-M01-16)
> 2. Què fa avui Cluber amb les llicències: les guarda, en cobra, avisa quan caduquen? (P-28)
>
> **Per què ens cal:** la importació final de Cluber es fa una sola vegada i ha de quedar bé a la primera; i si Cluber ja porta llicències, cal saber-ho per passar-les al mòdul nou.

---

<a id="seguiment-057"></a>
## 8. Seguiment: banc i PaynoPain (decisió 057)

Preguntes noves després de llegir les tarifes públiques de PaynoPain i l'API Market de CaixaGuissona ([057](decisions/057-tarifes-paynopain-i-api-caixaguissona.md)). Completen els missatges de les seccions 3 i 4, que no canvien. Numerades per ordre de prioritat; cada missatge porta les que toquen a cada propietari.

| Prioritat | Tema | Propietari | Pregunta |
|---|---|---|---|
| 1 | On són les dades i qui són els subencarregats | Banc i PaynoPain | B1, PP1 |
| 2 | Qui contracta el TPV | Banc | B2 |
| 3 | Domiciliació SEPA de PaynoPain | PaynoPain | PP2 |
| 4 | Accés de producció a l'API de moviments sense QSealC i durada del consentiment | Banc | B3 |
| 5 | Dades de cada moviment | Banc | B4 |
| 6 | Remeses, retornats i extractes automàtics | Banc | B5 |
| 7 | Detalls de les tarifes | PaynoPain | PP3, PP4 |

### Missatge de seguiment al banc

> Bon dia,
>
> Com a continuació de la nostra consulta sobre les domiciliacions, hem vist el vostre API Market i ens agradaria fer-vos unes preguntes més.
>
> 1. **(B1)** Qui opera la plataforma de l'API Market i on són els servidors i les còpies? Hi intervé cap empresa fora de la UE? (057)
> 2. **(B2)** El TPV virtual de PaynoPain, el contracta el club amb vosaltres, amb tarifes pròpies del banc, o directament amb PaynoPain amb les seves tarifes públiques? Com arriben les liquidacions al compte: agrupades per dia o una per operació? (P-44, 057)
> 3. **(B3)** Un client que és una associació, sense ser proveïdor de serveis de pagament i sense certificat QSealC, pot tenir accés de **producció** a les API de comptes, saldos i moviments **dels seus propis comptes** per la via «sense certificat»? Quin contracte cal i quin cost té? Quant dura el consentiment: cal tornar a autenticar-se cada 90 o 180 dies, i es pot llegir automàticament cada dia sense que el tresorer hi sigui? (057)
> 4. **(B4)** Quines dades retorna l'API per a cada moviment (concepte complet, nom de l'ordenant, referència, data valor, identificador únic) i quants dies d'històric? (057)
> 5. **(B5)** Hi ha alguna via automàtica (API, EBICS o fitxers per la banca electrònica) per enviar remeses de rebuts (pain.008), rebre els rebuts retornats i descarregar els extractes (Norma 43 o camt.053)? (P-45 punt 5, 057)
>
> **Per què ens cal:** les dades del club només es poden tractar dins la UE, i si podem llegir els moviments automàticament la conciliació serà més ràpida i amb menys errors.
>
> Moltes gràcies.

### Missatge de seguiment a PaynoPain

> Bon dia,
>
> Com a continuació de la nostra consulta, hem vist les vostres tarifes públiques i ens agradaria aclarir alguns punts.
>
> 1. **(PP1)** On es tracten i es guarden les dades (servidors i còpies) i quina és la llista de subencarregats? Hi ha cap transferència de dades fora de la UE? (P-45 punt 3, 057)
> 2. **(PP2)** Gestioneu domiciliacions SEPA? Si és així: quin preu té cada rebut i cada rebut retornat? Custodieu vosaltres els mandats (i l'IBAN) en nom del club? Signeu un contracte d'encarregat del tractament per a aquest servei? (057)
> 3. **(PP3)** Què vol dir que la tarifa Start «s'activa a partir de 2.000 €»? Les comissions porten IVA?
> 4. **(PP4)** La tarifa de Bizum (1,20 + 0,15 €) i la d'Open Banking: l'1,20 és un percentatge?
>
> **Per què ens cal:** si gestioneu les domiciliacions amb custòdia dels mandats, l'aplicació no hauria de guardar l'IBAN dels socis; i necessitem les tarifes completes per tancar el pressupost.
>
> Moltes gràcies.
