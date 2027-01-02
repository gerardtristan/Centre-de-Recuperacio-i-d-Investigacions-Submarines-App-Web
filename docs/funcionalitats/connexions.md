# Connexions: com s'encadenen les funcions

Part del [catàleg de funcionalitats](cataleg.md). Llegit del codi de `master` 34e94f4b (19/12/2026) i posat al dia a 518a996f (20/12/2026), a 39a3ef11 (21/12/2026), a af690baa, a a9f4f8b9 i a e2dddc68 (22/12/2026) i a 35bdab29, a e5e90ba6, a 0394e6ee i a 34e8a2f1 (23/12/2026) i a c1617fe4, a 8fdb99ca, a 266bc7ca i a df42397f (24/12/2026), a 32449345 (27/12/2026), a 232d8543 i a 3ca70a6f (28/12/2026), a f45ad6c0, a 5caa979b i a 3e7535a0 (29/12/2026), a d94dbc48 (31/12/2026) i a 61874b39 (02/01/2027). Cada funció té un número (A-01, B-17…) i és descrita al seu [fitxer d'àrea](cataleg.md#index-per-perfil); aquí només hi ha com passa la feina d'una a l'altra.

**Llegenda dels diagrames.** Una fletxa contínua és automàtica. Una de punts (`-.->`) és una connexió que **falta** o que es fa **a mà** quan hauria de ser automàtica: la etiqueta ho diu. Una caixa amb el text «apagada», «fictícia» o «sense pantalla» és una funció que avui no es pot fer servir tal com és (vegeu la [llegenda del catàleg](cataleg.md#llegenda)).

## Els fluxos de cap a cap

<a id="flux-1"></a>
### Flux 1 · Fer-se soci → aprovació → quota → pagament → carnet

```mermaid
flowchart LR
  E01["E-01 Portada<br/>(apagada a producció)"] --> A42["A-42 Fer-se soci (web)"]
  A43["A-43 Alta presencial"] --> A44
  A42 --> A44["A-44 Altes pendents"] --> A45["A-45 Aprovar l'alta"]
  A45 --> B01["B-01 Càrrec de la quota"]
  A45 --> A13["A-13 Invitació al compte personal"]
  B23["B-23 Campanya de mandats<br/>(apagada)"] -- "a qui no té compte" --> A13 --> B17
  A45 --> E39["E-39 Butlletí<br/>(apagat)"]
  B01 --> B17["B-17 Triar com pago"]
  B17 --> B03["B-03 Targeta o Bizum<br/>(fictícia)"]
  B17 --> B04["B-04 Transferència"] --> B47["B-47 Conciliació"]
  B17 --> B19["B-19 Mandat SEPA<br/>(apagat)"] --> B27["B-27 Remesa<br/>(fictícia)"]
  B16["B-16 Pagament a mà"] --> B02
  B03 --> B02["B-02 Càrrec pagat"]
  B47 --> B02
  B27 --> B02
  B02 --> A77["A-77 Activar el soci"] --> A79["A-79 El meu carnet"]
```

- **Què funciona:** de l'alta a l'aprovació, la quota, la transferència amb conciliació, el pagament a mà, l'activació i el carnet.
- **On falla:** el cobrament amb targeta, Bizum i remesa és del proveïdor i del banc de proves (MAN-02); el mandat és apagat (MAN-03); la portada pública és apagada fora de la demo (P-772). Cap connexió no falta dins el flux.

<a id="flux-2"></a>
### Flux 2 · Renovació anual, retornats i impagats

```mermaid
flowchart LR
  A66["A-66 Generar les quotes"] --> A67["A-67 Avís previ"] --> A68["A-68 Recordatoris"]
  A66 --> B26["B-26 Targeta guardada<br/>(apagada)"]
  A66 --> B27["B-27 Remesa<br/>(fictícia)"]
  A66 --> B03["B-03 Pagar en línia<br/>(fictícia)"]
  B26 --> B02["B-02 Càrrec pagat"]
  B27 --> B02
  B03 --> B02
  B02 --> A77["A-77 Renovar el soci"]
  B27 --> B30["B-30 / B-31 Retornat"] --> A78["A-78 Avís al tresorer"] --> A89["A-89 Safata d'avisos"]
  A78 -. "a mà (decisió 040)" .-> A70["A-70 Marcar impagat"]
  A66 --> A69["A-69 Candidats a impagat"] --> F29["F-29 Cua de feina<br/>(tresorer)"]
  B30 --> B32["B-32 Reintent o alternativa"]
  B32 --> B57["B-57 Reenviar l'enllaç"]
  B26 --> B57
  B27 --> B59["B-59 Anul·lar la remesa<br/>(fictícia)"] -- "la quota torna a quedar pendent" --> B27
```

- **On falla:** el soci no passa a impagat sol; ho fa a mà el tresorer o, des de la #1139, l'administrador, com diu la decisió 040. Des de la #978, l'alternativa de pagament que un soci ja havia rebut es pot tornar a enviar ([B-57](arees/b-diners.md#b-57)). Des de la #923, l'avís de renovació també arriba a la safata del soci ([A-89](arees/a-base-socis.md#a-89)); els del tresorer ([A-77](arees/a-base-socis.md#a-77), [A-78](arees/a-base-socis.md#a-78)), des de la #1067. Des de la #943, els candidats a impagat surten a la cua de feina del tresorer ([F-29](arees/f-dashboard-configuracio.md#f-29)), que porta a la llista on els marca. Des de la #904 (decisió 125), un impagat ja paga el preu de no soci a activitats i llicències (MAN-31, resolta). Des de la #1044, la baixa d'un soci revoca el seu mandat ([B-20](arees/b-diners.md#b-20)): una quota pendent ja no entra a cap remesa i s'ha de pagar d'una altra manera; des de la #1073 també esborra la targeta guardada ([B-18](arees/b-diners.md#b-18)). Abans de cobrar amb la targeta guardada, un correu avisa el soci (#1073, [B-26](arees/b-diners.md#b-26), apagada). Des de la #1080, una remesa creada per error o rebutjada sencera s'anul·la amb un motiu ([B-59](arees/b-diners.md#b-59)); des de la #1081, la quota d'un soci que és de baixa i ja era en una remesa espera el que digui el banc ([A-61](arees/a-base-socis.md#a-61)); i des de la #1091, ni la remesa ni la targeta guardada tornen a cobrar una quota amb un pagament per revisar o una transferència per confirmar. Des de la #1114 (P-1249 = A), el soci tampoc no la pot tornar a pagar fins que el tresorer tanca aquell pagament ([B-13](arees/b-diners.md#b-13)); si el tanca com a «Fallit», en rep un avís.

<a id="flux-3"></a>
### Flux 3 · Inscripció → pagament → llista → marge

```mermaid
flowchart LR
  C20["C-20 Activitats públiques"] --> C21["C-21 / C-22 / C-23 Inscripció"]
  C21 --> C24["C-24 Requisits"]
  C21 --> B01["B-01 Càrrec"] --> B03["B-03 / B-05 Pagar<br/>(fictícia)"] --> B02["B-02 Càrrec pagat"] --> C26["C-26 Inscripció confirmada"]
  C26 --> C35["C-35 Passar llista"] --> C40["C-40 Apte"] --> C41["C-41 Certificat"]
  C41 -- "si la fitxa té nivell oficial (C-01)" --> C47["C-47 Primera estrella"]
  C27["C-27 Terminis i places ofertes"] --> C28["C-28 Acceptar la plaça"] --> B01
  C29["C-29 Llista d'espera a mà"] --> C28
  C94["C-94 Representant d'un menor de 14 anys"] --> C27
  C21 --> C97["C-97 Autorització d'un altre menor"] --> C35
  C31["C-31 Cancel·lar en nom seu"] --> C32
  C30 -- "fora de termini" --> C98["C-98 Respondre la baixa"] --> C32
  C30["C-30 El soci cancel·la"] --> C32["C-32 Proposta de devolució<br/>(fictícia)"]
  C32 -- "el tresorer o l'administrador<br/>decideix" --> B33["B-33 Devolució<br/>(fictícia)"]
  B33 -. "a mà" .-> D47["D-47 Rectificativa<br/>(apagada)"]
  C32 -- "si se'n desfà el pagament" --> B60["B-60 Anul·lar un càrrec<br/>que ja no s'ha de pagar"]
  B60 -- "o hi casa la transferència bona" --> C32
  C26 --> D10["D-10 Marge"]
  B37["B-37 Moviments"] --> D10
  C35 --> D16["D-16 Repartir despeses<br/>(per participants)"] --> D10
  C17["C-17 Què falta per tancar"] --> D14["D-14 Tancar l'activitat"]
  D10 --> D14
  C13["C-13 Cancel·lar l'activitat"] --> C32
  C13 --> D14
  C39["C-39 Reforç confirmat"] --> B01
  C39 -- "si es cancel·la, per separat" --> C32
  C39 -- "si no el paga" --> B60 --> C17
  C11["C-11 Cancel·lar una sessió"] --> C91["C-91 Allibera el material"]
  C111["C-111 Disponibilitat<br/>dels instructors"] --> C112["C-112 Quadrant:<br/>qui dona cada sessió"] --> C11b["C-11 Instructors<br/>de la sessió"]
  C12["C-12 / C-18 Tancar<br/>inscripcions"] --> D12["D-12 Avís de marge baix<br/>o sense inscrits"]
  D12 -. "si falla el càlcul del marge, no es tanca (MAN-92)" .-> C12
  C09["C-09 / C-10 Preu diferent<br/>de l'estàndard"] --> F15["F-15 Avís al tresorer<br/>i a la junta"]
  C32 --> C17
```

- **Què funciona:** inscriure's (també al taulell una persona que ja existeix, des de la #914), els requisits, pagar (amb el proveïdor de proves), confirmar, passar llista, avaluar, certificar i veure el marge previst. Des de la #918, la llista d'espera es gestiona a mà, una plaça oferta s'accepta a «Les meves activitats» (o, d'un convidat, a Participants) i es cancel·la en nom del participant (MAN-10, resolta). Des de la #925, una despesa es reparteix entre activitats i el marge real ja en porta el cost. Des de la #923, cada correu a l'alumne deixa també un avís a la seva safata ([A-89](arees/a-base-socis.md#a-89)). Des de les #959 i #960, un convidat de menys de 14 anys només l'inscriu el taulell, amb el representant, que rep tots els correus ([C-94](arees/c-activitats-llicencies-material.md#c-94)); si hi falta, no se li ofereix cap plaça. Des de la #1030, la resta de menors s'inscriuen com sempre, però no se'ls pot marcar com a assistents fins que el club registra l'autorització del representant ([C-97](arees/c-activitats-llicencies-material.md#c-97)). Des de la #967, el pagament a mà d'una inscripció o d'una llicència s'obre des de la seva fila ([B-16](arees/b-diners.md#b-16); MAN-38, resolta), i des de la #978 l'enllaç de convidat es pot tornar a enviar ([B-57](arees/b-diners.md#b-57)). Des de la #1070, la baixa que demana un soci fora de termini té pantalla pròpia ([C-98](arees/c-activitats-llicencies-material.md#c-98)), també per a la secretaria, i el soci en rep la resposta amb el motiu (P-1136 = C); des de la #1059, un curs no es publica sense cap sessió i l'autorització d'un menor es pot desfer. Des de la #1068, el pagador rep un correu quan se li tornen els diners. Des de la #1082, un canvi de dates, de lloc, de punt de trobada o de programa avisa els inscrits amb plaça ([C-10](arees/c-activitats-llicencies-material.md#c-10)); des de la #1083, una activitat cancel·lada també es tanca, amb la pèrdua ([D-14](arees/d-despeses-marge-ajuts.md#d-14)); des de la #1087, un preu diferent de l'estàndard avisa el tresorer i la junta ([F-15](arees/f-dashboard-configuracio.md#f-15)); i des de la #1092, un pagament que arriba mentre l'activitat es cancel·la deixa sempre la proposta de devolució. Des de la #1096, el material previst segueix les dates de l'activitat o de la sessió ([C-82](arees/c-activitats-llicencies-material.md#c-82)); des de la #1098, les classes de reforç segueixen la inscripció quan es cancel·la, amb la seva pròpia proposta ([C-32](arees/c-activitats-llicencies-material.md#c-32)). Des de la #1115 (P-1258 = A), el càrrec d'una cosa cancel·lada que torna a pendent no el pot pagar ningú i el decideix el tresorer ([B-60](arees/b-diners.md#b-60)); des de la #1116 (P-1256 = A), també anul·la el d'un reforç que no es paga, i el curs es pot tancar. Des de la #1110, els lloguers segueixen les dates i cancel·lar una sessió n'allibera el material. Des de la #1354, cada instructor diu quan pot ([C-111](arees/c-activitats-llicencies-material.md#c-111)) i el quadrant de la setmana proposa qui dona les sessions on en falten ([C-112](arees/c-activitats-llicencies-material.md#c-112)); des de la #1361, cada sessió diu quants en calen i un curs pot demanar-ne una titulació. Des de la #1313, tancar les inscripcions torna a mirar el marge previst i, des de la #1362, avisa si no s'hi ha apuntat ningú i l'activitat ja té costos ([D-12](arees/d-despeses-marge-ajuts.md#d-12)).
- **On falla:** (1) des de la #895, el tresorer (i, des de la #1139, l'administrador) decideix les propostes de devolució a Cobraments → Devolucions (amb el proveïdor de proves; des de la #1151, amb un codi TOTP nou cada vegada, i mai la d'un càrrec seu), i una proposta oberta ja no bloqueja l'activitat per sempre; la devolució no fa la factura rectificativa, que el tresorer fa a mà des de «Rectificatives» quan la facturació és encesa (MAN-05); (2) repartir una despesa és una acció a mà: la que ningú no reparteix queda al departament i no arriba al marge; el material assignat a cada participant sí que hi arriba des de la #913 (C-82, C-90); (3) anul·lar un pagament a mà (B-56, apagada) no canvia la inscripció: des de la #1067 se n'avisa qui la gestiona, que ho decideix (P-1087 = A); desfer una transferència conciliada ([B-50](arees/b-diners.md#b-50)), també, des de la #1115 (P-1242 = A), però d'un lloguer no se n'avisa ningú ([MAN-70](mancances.md#millora)); (4) els esdeveniments `enrolment.cancelled` i `activity.cancelled` no els escolta ningú: el material reacciona en desar la cancel·lació, funciona i es queda així (P-1082 = B); (5) des de la #1003, el certificat d'un curs obre la tramitació de la primera estrella ([C-47](arees/c-activitats-llicencies-material.md#c-47)) si la fitxa del catàleg té nivell oficial ([C-01](arees/c-activitats-llicencies-material.md#c-01); MAN-57, resolta), però d'inici no hi ha cap nivell: algú els ha de crear i posar a cada fitxa; (6) si falla el càlcul del marge, les inscripcions no es tanquen i, quan tanca el rellotge, les activitats que venen darrere tampoc ([MAN-92](mancances.md#millora)). Si només falla l'avís, des de la #1367 es tanquen igualment i l'avís es torna a provar (MAN-89, resolta).

<a id="flux-4"></a>
### Flux 4 · Llicència → requisit d'una activitat

```mermaid
flowchart LR
  C61["C-61 Demanar la llicència"] --> B01["B-01 Càrrec"] --> B02["B-02 Càrrec pagat<br/>(pagament fictici)"] --> C66["C-66 Llicència pagada"]
  C66 --> C68["C-68 Tramitada i vigent"] --> C69["C-69 Exportar per a la federació"]
  C62["C-62 Ja en tinc una"] --> C70["C-70 Pendents de confirmar"] --> C77
  C68 --> C77["C-77 Llicència vigent"] --> C24["C-24 Requisits d'una activitat"]
  C68 --> C75["C-75 Esdeveniments"] --> A58["A-58 Còpia a la fitxa"] --> A79["A-79 Carnet"]
  A55["A-55 Registre mínim a la fitxa"] -. "a mà" .-> C76["C-76 Pas del 01 al 06"] --> C77
  A56["A-56 Caducitat declarada pel soci"] --> C76 --> C70
  A56 --> C70
  A55 --> C70
  C70 --> A57["A-57 Confirmar en bloc els de la fitxa"] --> A79
  A88["A-88 Importació de Cluber<br/>(apagada)"] --> A55
  C67["C-67 Llistat"] --> C72["C-72 Cancel·lar"] --> C73["C-73 Devolució<br/>(fictícia)"]
  C67 -- "la d'una altra persona" --> C62
  A55 -- "«Afegeix una llicència»" --> C62
```

- **On falla:** (1) els requisits només miren les llicències del 06; les apuntades a la fitxa del soci (01) i les que vindran de Cluber **no compten** fins que l'administrador fa el pas del 01 al 06, que té pantalla des de la #927 (MAN-30, resolta) i s'ha de repetir quan hi ha registres nous; des de la #947, la caducitat que el soci havia declarat a la fitxa no es perd en fer el pas i queda per confirmar; (2) des de la #912 una llicència es cancel·la des del llistat i, si era pagada, la proposta de devolució arriba al tresorer (MAN-12, resolta); la devolució continua amb el proveïdor de proves; (3) des de les #968 i #969 hi ha **una sola** llista de llicències per confirmar ([C-70](arees/c-activitats-llicencies-material.md#c-70)), on surten també els registres de la fitxa que encara no són llicències (MAN-41, resolta); confirmar-ne un a la fitxa val per al carnet, però no compta per als requisits fins al pas del 01 al 06. Des de la #976, qui veu la llicència d'un participant ho decideix LC10 ([C-77](arees/c-activitats-llicencies-material.md#c-77)). Des de la #1001, la llicència que una altra persona ja té es registra des del llistat ([C-62](arees/c-activitats-llicencies-material.md#c-62)) i, des de la #1137, des de la fitxa del soci ([A-55](arees/a-base-socis.md#a-55)): surt al 06 i a la fitxa al moment. Les llicències del 06 entren a l'RGPD des de la #898 ([C-92](arees/c-activitats-llicencies-material.md#c-92)).

<a id="flux-5"></a>
### Flux 5 · Despesa → marge → ajut → justificació

```mermaid
flowchart LR
  D09["D-09 Proveïdors i categories"] --> D01["D-01 Registrar una despesa"]
  D01 --> D03["D-03 Factura o comprovant"]
  D01 --> D50["D-50 Despeses i fitxa"] --> D07["D-07 Pagar la despesa"] --> B37["B-37 Moviments"]
  D50 --> D16["D-16 Repartir entre activitats"] --> D10["D-10 Marge"]
  D21["D-21 Altres ingressos"] --> B37
  D21 -- "si és per a una activitat" --> D10
  D19["D-19 Reobrir el període"] --> D15["D-15 Recalcular el marge"] --> D10
  D16 --> D23["D-23 Informe per departament"]
  D10 -- "ajustos posteriors" --> D23
  D21 --> D23
  D10 --> D14["D-14 Tancar l'activitat"] --> D18["D-18 Tancar el període"]
  B47["B-47 Conciliació"] --> D18
  D25["D-25 Convocatòria"] --> D28["D-28 a D-30 Sol·licitud"] --> D31["D-31 Concedida"] --> D34["D-34 Ingrés de l'ajut"] --> B37
  D01 --> D35["D-35 Lligar despeses a l'ajut"] --> D36["D-36 Paquet de justificació"]
  D34 -- "els departaments amb ingrés" --> D35
  D03 -- "columna «Documents»" --> D35
  D36 --> D37["D-37 Enviar el paquet"] --> D38["D-38 Tancar la sol·licitud"]
  D10 --> D12["D-12 Marge baix"] --> A89["A-89 Safata d'avisos"]
  D28 --> D43["D-43 Avisos dels ajuts"] --> A89
  D37 --> D44["D-44 Paquet enviat que canvia"] --> A89
  D18 --> D52["D-52 Tancar una factura fallida"]
```

- **Què funciona:** els proveïdors i les categories (des de la #889), registrar una despesa i, des de la #908, pagar-la (el moviment arriba a la tresoreria), anul·lar-la i corregir-la, les convocatòries i les sol·licituds d'ajut de cap a cap, lligar despeses a l'ajut i el paquet de justificació (des de la #901), l'ingrés de l'ajut, el marge previst, el tancament d'activitats i de períodes. Des del 21 i el 22/12/2026, també els altres ingressos (#920), repartir una despesa entre activitats, que ja arriba al marge real (#925), l'informe per departament amb CSV (#929) i les hores de voluntariat (#932). Des de la #977, la junta obre la factura i el comprovant d'una despesa lligada a un ajut (P-1083 = A) i el tresorer veu el registre d'activitat dels ajuts ([A-22](arees/a-base-socis.md#a-22)). Des de les #984 i #985, el marge baix i els avisos dels ajuts arriben també a la safata (MAN-47, resolta). Des de la #987, generar o enviar un paquet sense cap despesa demana confirmar-ho (MAN-49, resolta; P-1084 = A). Des de la #1001, de l'informe per departament ([D-23](arees/d-despeses-marge-ajuts.md#d-23)) es passa al marge de cada activitat ([D-10](arees/d-despeses-marge-ajuts.md#d-10)), també la junta; des de la #1015, el correu d'una despesa anul·lada d'un paquet enviat en diu l'import ([D-44](arees/d-despeses-marge-ajuts.md#d-44)). Des de la #1025, una factura fallida que no s'emetrà es tanca amb un motiu i surt de la llista de control del període ([D-52](arees/d-despeses-marge-ajuts.md#d-52)). Des de la #1275, el cost de material previst d'una activitat surt sol, del que cadascú té assignat o necessita ([C-15](arees/c-activitats-llicencies-material.md#c-15)). Des de la #1088, un patrocini o un donatiu es pot lligar a una activitat i compta al seu marge ([D-21](arees/d-despeses-marge-ajuts.md#d-21)); des de la #1089, amb el període reobert, el tresorer recalcula el marge des de la fitxa ([D-15](arees/d-despeses-marge-ajuts.md#d-15)), i des de la #1093 les activitats d'aquell període tornen a sortir per repartir-hi una despesa. Des de la #1084, un ajut per a dos departaments s'ingressa en dues parts ([D-34](arees/d-despeses-marge-ajuts.md#d-34)), i des de la #1108 justifica les despeses de tots dos ([D-35](arees/d-despeses-marge-ajuts.md#d-35), P-1247 = A). Des de la #1107, tancar un període ensenya també les activitats fetes de períodes anteriors ([D-18](arees/d-despeses-marge-ajuts.md#d-18), P-1250 = B). Des de la #1095, el que arriba després de tancar una activitat surt a l'informe per departament com a «Ajustos posteriors», i des de la #1097 una factura o un ingrés tardà s'hi pot lligar, amb confirmació.
- **On falla:** des de la #1129, un paquet de justificació es torna a comprovar en enviar-lo, i des de la #1223 un que ja no és vàlid no es descarrega i l'import d'una despesa no baixa del que té imputat (MAN-77 i MAN-82, resoltes); el cost de les revisions de material i els resultats ambientals no arriben sols a les despeses ni als ajuts (MAN-48); cap informe no llegeix les hores de voluntariat.

<a id="flux-6"></a>
### Flux 6 · Del banc a la tresoreria

```mermaid
flowchart LR
  B27["B-27 Remesa<br/>(fictícia)"] --> B28["B-28 Fitxer pain.008"] --> B29["B-29 Liquidar"]
  B45["B-45 Extracte bancari"] --> B46["B-46 Propostes"] --> B47["B-47 Confirmar"]
  B45 --> B48["B-48 / B-49 Casar a mà"]
  B34["B-34 Liquidacions del proveïdor<br/>(fictícia)"] --> B46
  B34 --> B35["B-35 Consultar-les"] -- "amb la línia del banc" --> B47
  B45 -. "menys els retornats: cap línia (MAN-59)" .-> B29
  B29 --> B42["B-42 Apunts automàtics"]
  B47 --> B02["B-02 Càrrec pagat"] --> A77["A-77 / C-26 / C-66"]
  B42 --> B36["B-36 Saldos"] --> F03["F-03 Panell econòmic"]
  B47 --> D18["D-18 Tancar el període"]
  B50["B-50 Desfer"] --> A78["A-78 Avís"]
  B50 -- "una inscripció o una llicència" --> A89["A-89 Safata d'avisos"]
  B50 -- "si ja era cancel·lada" --> B60["B-60 Anul·lar el càrrec"]
  B45 -- "passat el termini (apagada)" --> D53["D-53 Buidar el concepte"]
  B50 --> B52["B-52 A revisar"] --> B48
```

- **Què funciona:** des de la #1058, una liquidació del proveïdor només es confirma amb la seva línia del banc, casar una línia amb càrrecs a mà demana un motiu, i una conciliació desfeta queda «a revisar».
- **On falla:** una remesa rebutjada sencera s'anul·la des de la #1080 ([B-59](arees/b-diners.md#b-59)), però si el banc abona la remesa menys els retornats immediats, no surt cap línia per casar-la ([MAN-59](mancances.md#bloqueja-deixar-cluber), P-237); una liquidació amb el net diferent, o dues juntes, tampoc: es decidirà quan se sàpiga com paga el proveïdor (P-1237 = D, espera P-45). Els formats del banc són provisionals (P-89, P-103, P-233, P-237, P-291) i el proveïdor és el de proves (MAN-02). Només el tresorer pot fer remeses (MAN-40); la resta de la feina, també l'extracte i la conciliació, la pot fer l'administrador des de la #1139.

<a id="flux-7"></a>
### Flux 7 · Web pública → soci i butlletí

```mermaid
flowchart LR
  E01["E-01 Portada<br/>(apagada)"] --> A42["A-42 Fer-se soci"]
  E34["E-34 Subscriure's<br/>(apagat)"] --> A31["A-31 Consentiments"]
  A08["A-08 / A-09 Crear compte"] --> E38["E-38 Casella del butlletí<br/>(apagada)"]
  A45["A-45 Aprovar l'alta"] --> E39["E-39 Confirmació del butlletí<br/>(apagada)"]
  A08 --> E42["E-42 Benvinguda<br/>(apagada)"] --> E43["E-43 Seguiment per fer-se soci<br/>(apagat)"]
  E29["E-29 Contacte<br/>(apagat)"] --> E30["E-30 Safata de contacte"]
  E30 --> F29["F-29 Cua de feina<br/>(secretaria i administrador)"]
  E34 --> E47["E-47 Subscriptors<br/>(apagada)"]
  A31 --> E36["E-36 Butlletí a l'àrea del soci<br/>(apagat)"]
  A11["A-11 Canviar el correu"] --> E36
  E35["E-35 Preferència<br/>o baixa"] --> E40["E-40 Enviar el butlletí<br/>(apagat)"]
  E41["E-41 Casella «No vull…»"] -- "atura el butlletí" --> E40
  E41 --> AV["Correu a l'adreça<br/>(apagat amb el butlletí)"]
  E15["E-15 Programar"] --> E16["E-16 Publicació programada"] -- "si falla" --> A89["A-89 Safata d'avisos"]
```

- **On falla:** gairebé tot el flux és apagat a l'espera del sí (P-772, P-42, P-770). Des de la #881, els missatges de contacte nous surten a la cua de feina de la secretaria; la de l'administrador, des de la #944 (MAN-33, resolta). Des de la #1032 (MAN-50, resolta), qui envia un butlletí marca a quines preferències arriba ([E-40](arees/e-web.md#e-40), P-1073 = A), i la casella «No vull rebre informació d'activitats» també l'atura ([E-41](arees/e-web.md#e-41), P-1076 = A). En un formulari públic, algú pot marcar la casella amb l'adreça d'una altra persona: des de la #1064 (P-1230 = B), l'adreça rep un correu que ho diu, amb l'enllaç per tornar-s'hi a subscriure. Des de la #991, retirar el consentiment al perfil dona de baixa del butlletí al moment; des de la #992, la subscripció segueix la persona quan canvia el correu d'entrada ([A-11](arees/a-base-socis.md#a-11)). Des de la #971, si falla una publicació programada, qui la va programar en rep un avís; ningú no en rep cap quan s'envia una pàgina a revisió ([MAN-34](mancances.md#millora)).

<a id="flux-8"></a>
### Flux 8 · Esborrar o exportar les dades d'una persona (RGPD)

```mermaid
flowchart LR
  A24["A-24 Demanar l'esborrat"] --> A25["A-25 Atendre-la"]
  A25 --> A["socis i comptes"]
  A25 --> B["B pagaments i tresoreria<br/>(es bloquegen)"]
  A25 --> C02["C activitats (02)"]
  A25 --> E["E web"]
  A25 --> C06["C-92 llicències (06)"]
  C06 --> A23["A-23 Descarregar les meves dades"]
  A25 --> C03["C-93 material (03)"] --> A23
  A25 --> D51["D-51 despeses, ajuts i factures (09)<br/>(les factures es bloquegen)"] --> A23
  A25 --> A89["A-89 safata d'avisos"] --> A23
  A25 --> A28["A-28 Dades bloquejades"] --> A29["A-29 Destruir les vençudes"]
  D51 --> A28
  A29 -. "apagada: el PDF de la factura (MAN-55)" .-> D51
  A29 -. "apagada: els motius escrits a mà" .-> A22
  B20["B-20 / B-25 Mandat que ja no val"] --> B58["B-58 Destruir l'IBAN i el titular<br/>(apagada)"]
  D09["D-09 Proveïdors"] --> D53["D-53 Nom, NIF i documents d'un tercer<br/>(apagada)"]
  X["B-45 Concepte de l'extracte<br/>D-21 Pagador"] --> D53
  D03["D-03 / D-36 / D-46 Documents"] --> D53 --> A22["A-22 Registre d'activitat"]
  C06 -- "l'atura una llicència sense emetre" --> A25
  D52["D-52 Tancar una factura fallida"] --> D51
  A24 --> F29["F-29 Cua de feina<br/>(administrador)"]
```

- **Què funciona:** tots els mòduls amb dades d'una persona s'hi registren: el 06 des de la #898 (MAN-29, resolta) i el material, les despeses, els ajuts i la facturació des de la #936 (MAN-43, resolta). L'esborrat d'una persona menor de 14 anys es respon al representant (#938). Des de la #944, les sol·licituds pendents surten a la cua de l'administrador; des de la #957, el PDF d'una factura d'una persona esborrada l'obren el Tresorer i l'Administrador a «Dades bloquejades», amb un motiu (P-1045 = B); des de la #958, les fotos amb menors on surt la persona es retiren soles; des de la #995, la secretaria retira el consentiment d'imatges de qui no té compte ([A-90](arees/a-base-socis.md#a-90); MAN-52, resolta). Des de la #1055, els motius que algú havia escrit a mà sobre la persona també es netegen, també al registre d'activitat (P-1138 = B, P-1222 = A).
- **On falla:** l'esborrat s'atura si la persona té una llicència pagada o tramitada que la federació encara no ha emès (#1055, P-1041 = A), és responsable d'un ajut obert (P-1044 = A) o té una factura demanada o fallida (P-1046 = A), com ha de ser. Des de la #966, les fallides es tornen a demanar cada dia ([D-48](arees/d-despeses-marge-ajuts.md#d-48); MAN-45, resolta); si no s'han d'emetre, el tresorer les tanca amb un motiu des de la #1025 i deixen d'aturar l'esborrat ([D-52](arees/d-despeses-marge-ajuts.md#d-52), P-1086 = A). Passat el termini legal, la identitat bloquejada es destrueix ([A-29](arees/a-base-socis.md#a-29)); des de la #1113, el termini compta des de l'últim registre econòmic de qualsevol mòdul (abans, una anul·lació o una devolució posterior no hi comptaven). Quatre destruccions més són fetes i continuen **apagades** fins al sí escrit del propietari, perquè no es poden desfer (H8 de la checklist): el PDF de les factures (#993; [MAN-55](mancances.md#millora)), l'IBAN i el titular d'un mandat que ja no val (#1041, [B-58](arees/b-diners.md#b-58)) i el nom i el NIF d'un proveïdor o client que és una persona (#1040, [D-53](arees/d-despeses-marge-ajuts.md#d-53); [MAN-58](mancances.md#millora)). Des de les #1056 i #1057, la D-53 arriba també al registre d'activitat i als documents i, des de la #1112 (P-1235 = A), al concepte de l'extracte i al pagador d'«Altres ingressos», i des de la #1130 (P-1263 i P-1264 = A), al motiu d'excloure una línia, al comprovant d'un pagament a mà i al document d'un altre ingrés. La quarta és la dels motius escrits a quotes, pagaments, tresoreria i factures, que passen a la referència (#1113, P-1234 = C; [MAN-58](mancances.md#millora)).

<a id="flux-9"></a>
### Flux 9 · Configuració, permisos i textos

```mermaid
flowchart LR
  F26["F-26 Desar la matriu"] --> V["Totes les vistes"]
  F26 --> F30["F-30 / F-31 Menús"]
  F13["F-13 / F-14 Ajustos"] --> V
  F13 --> F15["F-15 Avís de canvi de diners"]
  F21["F-21 Textos legals"] --> A42["A-42 Alta"]
  F21 --> B19["B-19 Mandat<br/>(apagat)"]
  F21 --> E34["E-34 Butlletí<br/>(apagat)"]
  F15 --> A89["A-89 Safata d'avisos"]
  F21 --> A89
  F18["F-18 Textos dels correus"] --> T["Correus de socis, activitats,<br/>llicències, material i web"]
  F18 --> T2["Correus de pagaments, ajuts,<br/>despeses, marges i factures"]
```

- **On falla:** a la matriu només queda un permís que no governa res, DB2, que el pla reserva ([MAN-36](mancances.md#millora)): des de la #1026, AC8 governa la llista de participants (la junta ja no hi veu noms) i AC17 ja no hi és. Un avís de text legal no arriba a qui no té compte, i es queda així (P-1070 = A; [MAN-53](mancances.md#millora)); el de canvi de diners arriba a cada persona de la junta que té compte d'administració, i el club els n'ha de donar un a totes abans de producció (P-1071 = B). Des de les #1035, #1036 i #1039, els textos dels correus de pagaments, ajuts, despeses, marges i facturació també s'editen (MAN-32, resolta). Des de la #951, publicar un text legal i canviar un valor de diners deixen un avís a la safata (MAN-37, resolta). Des de la #924, el WP9 governa els blocs compartits de la web (MAN-35, resolta).

<a id="taula"></a>
## Taula: funció → depèn de → alimenta (entre àrees)

Les connexions **dins** una àrea són a cada funció («Depèn de» i «Alimenta»). Aquí hi ha les que passen d'una àrea a una altra. **Com:** automàtic, a mà, falta (hauria de passar i no passa) o apagat.

| Funció | Depèn de | Alimenta | Com |
|---|---|---|---|
| [A-45](arees/a-base-socis.md#a-45) Aprovar una alta | A-44 | [B-01](arees/b-diners.md#b-01) càrrec de la quota; [E-39](arees/e-web.md#e-39) | automàtic (E-39 apagat) |
| [A-61](arees/a-base-socis.md#a-61) Canvis de tipus i baixes | A-59, A-60, [B-59](arees/b-diners.md#b-59) | [B-01](arees/b-diners.md#b-01) càrrec del suplement; anul·lacions; [B-20](arees/b-diners.md#b-20) (la baixa revoca el mandat); [B-18](arees/b-diners.md#b-18) (esborra la targeta guardada); [B-30](arees/b-diners.md#b-30) i [B-32](arees/b-diners.md#b-32) (la quota posterior s'anul·la) | automàtic (el mandat, des de la #1044; la targeta, des de la #1073; la quota en una remesa, des de la #1081) |
| [A-64](arees/a-base-socis.md#a-64) Baixes programades / [A-88](arees/a-base-socis.md#a-88) importació desfeta | A-61; A-87 | [B-20](arees/b-diners.md#b-20) (revoca el mandat); [B-18](arees/b-diners.md#b-18) (esborra la targeta) | automàtic (des de les #1044 i #1073; A-88, apagada) |
| [A-66](arees/a-base-socis.md#a-66) Generar les quotes | A-65, [F-14](arees/f-dashboard-configuracio.md#f-14) | [B-26](arees/b-diners.md#b-26), [B-27](arees/b-diners.md#b-27), [B-03](arees/b-diners.md#b-03) | automàtic |
| [A-13](arees/a-base-socis.md#a-13) Invitació al compte personal | A-45, A-52, [B-23](arees/b-diners.md#b-23) i [B-24](arees/b-diners.md#b-24) (la campanya de mandats), A-95 | [B-17](arees/b-diners.md#b-17) | automàtic (la campanya, apagada; des de la #1074; qui no és soci, des de la #1213) |
| [A-38](arees/a-base-socis.md#a-38) Lliurar els esdeveniments | [B-02](arees/b-diners.md#b-02), [C-75](arees/c-activitats-llicencies-material.md#c-75) | [A-22](arees/a-base-socis.md#a-22) (l'enllaç del correu d'alerta) | automàtic; si falla del tot, un correu a l'adreça d'alertes (des de la #1066) |
| [A-83](arees/a-base-socis.md#a-83) Carnet físic | A-79 | [B-01](arees/b-diners.md#b-01) | automàtic (apagat) |
| [A-33](arees/a-base-socis.md#a-33) Pagaments de persones sense compte | [C-23](arees/c-activitats-llicencies-material.md#c-23), [C-94](arees/c-activitats-llicencies-material.md#c-94), [C-64](arees/c-activitats-llicencies-material.md#c-64), [B-13](arees/b-diners.md#b-13) (un «Fallit») | [B-05](arees/b-diners.md#b-05), [B-57](arees/b-diners.md#b-57) | automàtic; no d'un càrrec que ja no s'ha de pagar (des de la #1115) |
| [A-89](arees/a-base-socis.md#a-89) Safata d'avisos | A-67, A-77, A-78, [B-13](arees/b-diners.md#b-13), [B-50](arees/b-diners.md#b-50), [B-23](arees/b-diners.md#b-23), [C-10](arees/c-activitats-llicencies-material.md#c-10), [C-26](arees/c-activitats-llicencies-material.md#c-26), [C-27](arees/c-activitats-llicencies-material.md#c-27), [C-42](arees/c-activitats-llicencies-material.md#c-42) i els altres correus d'activitat, [C-46](arees/c-activitats-llicencies-material.md#c-46), [C-49](arees/c-activitats-llicencies-material.md#c-49), [C-87](arees/c-activitats-llicencies-material.md#c-87), [C-98](arees/c-activitats-llicencies-material.md#c-98), [D-12](arees/d-despeses-marge-ajuts.md#d-12), [D-36](arees/d-despeses-marge-ajuts.md#d-36), [D-43](arees/d-despeses-marge-ajuts.md#d-43), [D-44](arees/d-despeses-marge-ajuts.md#d-44), [E-16](arees/e-web.md#e-16), [F-15](arees/f-dashboard-configuracio.md#f-15), [F-21](arees/f-dashboard-configuracio.md#f-21); [B-56](arees/b-diners.md#b-56), [B-58](arees/b-diners.md#b-58), [D-45](arees/d-despeses-marge-ajuts.md#d-45) i [D-53](arees/d-despeses-marge-ajuts.md#d-53) | [A-36](arees/a-base-socis.md#a-36) (esborra els llegits, si l'ajust ho diu; des de la #1147), [F-28](arees/f-dashboard-configuracio.md#f-28), [F-30](arees/f-dashboard-configuracio.md#f-30), [F-31](arees/f-dashboard-configuracio.md#f-31) | automàtic (des de les #921 i #923; C-46, F-15 i F-21, des de la #951; E-16, des de la #971; les de D, des de les #984 i #985; C-49, des de la #1063; A-77 i A-78, des de la #1067; C-98, des de la #1070; C-10, des de la #1082; B-50, des de la #1115; B-13, des de la #1119; B-56, B-58, D-45 i D-53, apagades) |
| [A-25](arees/a-base-socis.md#a-25) Esborrat RGPD | A-24; [C-92](arees/c-activitats-llicencies-material.md#c-92) (una llicència sense emetre l'atura) | B, [B-22](arees/b-diners.md#b-22) (el motiu), C (02, [C-92](arees/c-activitats-llicencies-material.md#c-92) i [C-93](arees/c-activitats-llicencies-material.md#c-93)), [D-51](arees/d-despeses-marge-ajuts.md#d-51), E, A-89 | automàtic (03 i 09 des de la #936) |
| [A-23](arees/a-base-socis.md#a-23) Exportació RGPD | B, C (02, [C-92](arees/c-activitats-llicencies-material.md#c-92) i [C-93](arees/c-activitats-llicencies-material.md#c-93)), [D-51](arees/d-despeses-marge-ajuts.md#d-51), E, A-89 | — | automàtic (03 i 09 des de la #936) |
| [A-55](arees/a-base-socis.md#a-55) Registre mínim de llicència | A-88, [C-62](arees/c-activitats-llicencies-material.md#c-62) (afegir-ne una, des de la #1137) | [C-70](arees/c-activitats-llicencies-material.md#c-70), [C-76](arees/c-activitats-llicencies-material.md#c-76), [C-61](arees/c-activitats-llicencies-material.md#c-61) | a mà: el pas de l'administrador (C-76, des de la #927); surt sol a la llista per confirmar (des de la #968) |
| [A-56](arees/a-base-socis.md#a-56) Caducitat declarada pel soci | A-55 | [C-70](arees/c-activitats-llicencies-material.md#c-70), [C-76](arees/c-activitats-llicencies-material.md#c-76) | amb el pas, a mà; queda per confirmar (des de la #947); a la llista única, sol (des de la #969) |
| [A-57](arees/a-base-socis.md#a-57) Confirmar en bloc els registres de la fitxa | A-55, [C-70](arees/c-activitats-llicencies-material.md#c-70) | A-79, [F-29](arees/f-dashboard-configuracio.md#f-29) | a mà, a la llista única (des de la #968) |
| [A-28](arees/a-base-socis.md#a-28) Dades bloquejades | A-25, [D-51](arees/d-despeses-marge-ajuts.md#d-51) | A-29 | automàtic; destruir el PDF de les factures i, des de la #1113, els motius escrits a mà, apagat (espera el sí escrit del propietari; MAN-55 i MAN-58) |
| [A-29](arees/a-base-socis.md#a-29) Destruir les dades vençudes | A-28; [D-51](arees/d-despeses-marge-ajuts.md#d-51); B (l'últim registre econòmic) | [A-22](arees/a-base-socis.md#a-22) (els motius) | automàtic; el PDF i els motius, apagats |
| [A-65](arees/a-base-socis.md#a-65) Tipus de soci | F-14 | [C-64](arees/c-activitats-llicencies-material.md#c-64) (preu de no soci) | automàtic |
| [A-70](arees/a-base-socis.md#a-70) Impagat | [A-78](arees/a-base-socis.md#a-78) | C (preu de no soci, no pot fer d'instructor) i E (no rep els correus de fer-se soci) | a mà; automàtic des de la #904 (decisió 125) |
| [A-31](arees/a-base-socis.md#a-31) Consentiments | [F-21](arees/f-dashboard-configuracio.md#f-21) | [E-34](arees/e-web.md#e-34) i [E-36](arees/e-web.md#e-36) (retirar-lo dona de baixa, des de la #991), [C-52](arees/c-activitats-llicencies-material.md#c-52) (fotos amb menors, des de la #958), [F-21](arees/f-dashboard-configuracio.md#f-21) (a qui s'avisa) | automàtic; la casella «No vull…» d'un formulari ([E-41](arees/e-web.md#e-41)) també el retira, des de la #1032 |
| [A-90](arees/a-base-socis.md#a-90) Retirar el consentiment d'imatges des de la fitxa | A-49 | A-31, [C-52](arees/c-activitats-llicencies-material.md#c-52) (fotos amb menors) | a mà; les fotos, automàtic (des de la #995) |
| [A-49](arees/a-base-socis.md#a-49) Fitxa del soci | A-47; [C-21](arees/c-activitats-llicencies-material.md#c-21) i [C-23](arees/c-activitats-llicencies-material.md#c-23) (les inscripcions); [B-57](arees/b-diners.md#b-57) | [B-61](arees/b-diners.md#b-61) (l'apartat «Pagaments»); [B-21](arees/b-diners.md#b-21) (el mandat); [C-62](arees/c-activitats-llicencies-material.md#c-62) | automàtic, segons el permís (des de les #1175 a #1193) |
| [A-91](arees/a-base-socis.md#a-91) Calendari del club | [F-11](arees/f-dashboard-configuracio.md#f-11) | [C-09](arees/c-activitats-llicencies-material.md#c-09), [C-10](arees/c-activitats-llicencies-material.md#c-10) i [C-11](arees/c-activitats-llicencies-material.md#c-11); [B-27](arees/b-diners.md#b-27), C-12, C-14, C-39, C-78, C-86, [E-15](arees/e-web.md#e-15) i [E-20](arees/e-web.md#e-20) (l'avís d'un dia festiu o tancat) | automàtic (des de les #1189 a #1192; de la [B-27](arees/b-diners.md#b-27) a l'[E-20](arees/e-web.md#e-20), des de la #1339): avisa, no impedeix |
| [A-92](arees/a-base-socis.md#a-92) «Afegeix-ne un de nou» | [B-53](arees/b-diners.md#b-53), [C-03](arees/c-activitats-llicencies-material.md#c-03), [C-04](arees/c-activitats-llicencies-material.md#c-04), [C-07](arees/c-activitats-llicencies-material.md#c-07), [C-71](arees/c-activitats-llicencies-material.md#c-71), [C-96](arees/c-activitats-llicencies-material.md#c-96) (els catàlegs) | [C-01](arees/c-activitats-llicencies-material.md#c-01), [C-09](arees/c-activitats-llicencies-material.md#c-09) a C-11, [C-49](arees/c-activitats-llicencies-material.md#c-49), [C-62](arees/c-activitats-llicencies-material.md#c-62), [C-78](arees/c-activitats-llicencies-material.md#c-78), [C-80](arees/c-activitats-llicencies-material.md#c-80), [C-82](arees/c-activitats-llicencies-material.md#c-82), [C-89](arees/c-activitats-llicencies-material.md#c-89), [D-01](arees/d-despeses-marge-ajuts.md#d-01), [D-06](arees/d-despeses-marge-ajuts.md#d-06), [D-21](arees/d-despeses-marge-ajuts.md#d-21), [D-22](arees/d-despeses-marge-ajuts.md#d-22), [D-28](arees/d-despeses-marge-ajuts.md#d-28), [D-34](arees/d-despeses-marge-ajuts.md#d-34) | automàtic (des de les #1172 i #1180) |
| [A-93](arees/a-base-socis.md#a-93) Fitxa d'un no soci | A-86, A-33; [C-21](arees/c-activitats-llicencies-material.md#c-21), [C-23](arees/c-activitats-llicencies-material.md#c-23) i [C-57](arees/c-activitats-llicencies-material.md#c-57) (les inscripcions); [C-67](arees/c-activitats-llicencies-material.md#c-67); [E-47](arees/e-web.md#e-47) | A-43 («Fes-lo soci»), A-94, A-95; [B-16](arees/b-diners.md#b-16) i [B-61](arees/b-diners.md#b-61); [C-49](arees/c-activitats-llicencies-material.md#c-49) | a mà, segons el permís (des de les #1211 i #1214) |
| [A-95](arees/a-base-socis.md#a-95) Convidar qui no és soci a crear el compte | [C-23](arees/c-activitats-llicencies-material.md#c-23), [C-64](arees/c-activitats-llicencies-material.md#c-64) (apagada); [F-18](arees/f-dashboard-configuracio.md#f-18) (el text) | A-13 | automàtic, una de sola; a mà des de la fitxa (des de les #1213 i #1216) |
| [A-96](arees/a-base-socis.md#a-96) «Com va» | A-44, A-45; [B-02](arees/b-diners.md#b-02); [C-61](arees/c-activitats-llicencies-material.md#c-61), [C-68](arees/c-activitats-llicencies-material.md#c-68); [C-26](arees/c-activitats-llicencies-material.md#c-26), [C-41](arees/c-activitats-llicencies-material.md#c-41), [C-46](arees/c-activitats-llicencies-material.md#c-46), [C-83](arees/c-activitats-llicencies-material.md#c-83); [F-19](arees/f-dashboard-configuracio.md#f-19) (els textos) | A-40, A-42, A-49, A-93; [C-20](arees/c-activitats-llicencies-material.md#c-20); [B-17](arees/b-diners.md#b-17) (el botó de pagar) | automàtic (des de les #1231, #1233, #1247 i #1255) |
| [C-99](arees/c-activitats-llicencies-material.md#c-99) Sessions que es repeteixen | C-10; [A-91](arees/a-base-socis.md#a-91) (els dies que se salta) | C-11; [A-89](arees/a-base-socis.md#a-89) (l'avís) | a mà; se salta sola els festius (des de la #1197) |
| [C-100](arees/c-activitats-llicencies-material.md#c-100) Documents d'una llicència | [C-61](arees/c-activitats-llicencies-material.md#c-61), [C-62](arees/c-activitats-llicencies-material.md#c-62), [C-67](arees/c-activitats-llicencies-material.md#c-67), [C-71](arees/c-activitats-llicencies-material.md#c-71) | [A-49](arees/a-base-socis.md#a-49) (l'apartat de la fitxa); C-92 | a mà; l'esborrat, sol (des de les #1207 i #1210). La caducitat declarada té un màxim de 10 anys (#1228) |
| [C-101](arees/c-activitats-llicencies-material.md#c-101) Còpia del DNI | [C-71](arees/c-activitats-llicencies-material.md#c-71) (la casella), C-44, C-46, C-65, C-68, C-72 | [A-49](arees/a-base-socis.md#a-49), C-43, C-46, C-61, C-67 (l'avís que falta); C-92 | apagat (P-1272); l'esborrat, sol |
| [C-102](arees/c-activitats-llicencies-material.md#c-102) Calendari de l'administració | C-09, C-11, C-26, C-82, C-99; [A-91](arees/a-base-socis.md#a-91) | C-103, C-104 | automàtic (des de les #1238 a #1244): els xocs avisen, no impedeixen |
| [C-103](arees/c-activitats-llicencies-material.md#c-103) Canviar qui dona les sessions | C-102; C-77 | C-11; [A-89](arees/a-base-socis.md#a-89) (l'avís) | a mà (des de la #1243) |
| [C-110](arees/c-activitats-llicencies-material.md#c-110) Guardar una activitat | C-20 | [F-31](arees/f-dashboard-configuracio.md#f-31) (el menú); C-60 i, a través seu, [A-23](arees/a-base-socis.md#a-23) i [A-25](arees/a-base-socis.md#a-25) | a mà (des de la #1352) |
| [C-111](arees/c-activitats-llicencies-material.md#c-111) Disponibilitat dels instructors | C-11; [F-13](arees/f-dashboard-configuracio.md#f-13) (quants dies es guarda) | C-112; C-60; [A-89](arees/a-base-socis.md#a-89) (l'avís si una sessió deixa de quadrar) | a mà; l'avís, sol (des de la #1354) |
| [C-112](arees/c-activitats-llicencies-material.md#c-112) Quadrant de la setmana | C-111, C-11, C-01, C-41, C-49, C-77, C-103; [F-13](arees/f-dashboard-configuracio.md#f-13) (el descans i el màxim) | C-11; [A-89](arees/a-base-socis.md#a-89) (l'avís) | a mà: proposa, i una persona ho confirma (des de la #1354); quants en falten i la titulació, des de la #1361 |
| [E-51](arees/e-web.md#e-51) Posar una foto de la biblioteca | E-22, E-52 | E-02, E-06, E-09, E-26; [C-20](arees/c-activitats-llicencies-material.md#c-20) (la fitxa pública) | a mà (des de la #1335); surt a la web només amb les imatges públiques enceses |
| [F-42](arees/f-dashboard-configuracio.md#f-42) Quant triga cada tràmit | F-10; [A-44](arees/a-base-socis.md#a-44), [B-01](arees/b-diners.md#b-01), [C-46](arees/c-activitats-llicencies-material.md#c-46), [C-67](arees/c-activitats-llicencies-material.md#c-67), [C-98](arees/c-activitats-llicencies-material.md#c-98) | F-02; [B-62](arees/b-diners.md#b-62) (l'enllaç als oberts) | automàtic (des de la #1343) |
| [B-62](arees/b-diners.md#b-62) Pendents per antiguitat | B-01; [F-13](arees/f-dashboard-configuracio.md#f-13) (els trams), [F-42](arees/f-dashboard-configuracio.md#f-42) (l'enllaç) | — | automàtic, només es mira (des de la #1337) |
| [D-12](arees/d-despeses-marge-ajuts.md#d-12) Avís de marge baix o de tancada sense inscrits | D-10, D-11, D-13; [C-15](arees/c-activitats-llicencies-material.md#c-15); [C-12](arees/c-activitats-llicencies-material.md#c-12) i [C-18](arees/c-activitats-llicencies-material.md#c-18) (en tancar inscripcions) | [A-89](arees/a-base-socis.md#a-89) | automàtic (en tancar inscripcions, des de la #1313; sense cap inscrit, des de la #1362); si l'avís no es pot posar a la cua, es tanquen igualment i es torna a provar (des de la #1367) |
| [C-104](arees/c-activitats-llicencies-material.md#c-104) Canviar una activitat de data | C-102; [A-91](arees/a-base-socis.md#a-91) | C-10, C-11, C-82; [A-89](arees/a-base-socis.md#a-89) (l'avís) | a mà (des de la #1245); el material, automàtic |
| [C-105](arees/c-activitats-llicencies-material.md#c-105) Comentaris amb fitxers | C-51; [F-13](arees/f-dashboard-configuracio.md#f-13) (els formats) | [A-35](arees/a-base-socis.md#a-35); C-60; [E-52](arees/e-web.md#e-52) (les imatges, a la biblioteca) | a mà (des de les #1257 i #1258; la biblioteca, automàtic, des de la #1333) |
| [C-106](arees/c-activitats-llicencies-material.md#c-106) Dades pròpies | C-03 (els tipus i els subtipus) | C-09, C-10 i C-14 (la fitxa); C-51 (els resultats); C-54 (les sumes i el CSV) | automàtic (des de les #1260 a #1262) |
| [C-80](arees/c-activitats-llicencies-material.md#c-80) Llistes de material | C-01, C-03, C-96; [A-92](arees/a-base-socis.md#a-92) | C-09, C-10 i C-14 (el material de l'activitat); C-81 (què es pregunta); C-15 | automàtic (des de les #1271 a #1279): la llista es copia en crear l'activitat |
| [C-107](arees/c-activitats-llicencies-material.md#c-107) Costos i preus del material | C-82; C-07 i C-89 (els predeterminats) | C-15, C-90 i [D-10](arees/d-despeses-marge-ajuts.md#d-10) (el cost); C-85 i C-108 (el preu) | a mà, amb motiu (des de la #1285); el preu del material del club, apagat |
| [C-108](arees/c-activitats-llicencies-material.md#c-108) Un preu que puja | C-107; [A-33](arees/a-base-socis.md#a-33) i [A-34](arees/a-base-socis.md#a-34) (un convidat) | C-85, C-83; [A-89](arees/a-base-socis.md#a-89) (l'avís) | apagat, com C-85 (des de les #1286 i #1287; les P-1393 a P-1395 = A, provisionals) |
| [C-109](arees/c-activitats-llicencies-material.md#c-109) Canviar el material demanat | C-81, C-34; [F-13](arees/f-dashboard-configuracio.md#f-13) (fins quan) | C-82, C-15, C-91 | a mà (des de la #1281); el que ja és assignat no canvia sol |
| [F-01](arees/f-dashboard-configuracio.md#f-01) Xifres del dashboard | F-02 a F-06 | [A-47](arees/a-base-socis.md#a-47), [A-69](arees/a-base-socis.md#a-69), [C-08](arees/c-activitats-llicencies-material.md#c-08), [C-67](arees/c-activitats-llicencies-material.md#c-67), [C-86](arees/c-activitats-llicencies-material.md#c-86), [D-02](arees/d-despeses-marge-ajuts.md#d-02), [D-23](arees/d-despeses-marge-ajuts.md#d-23), [D-42](arees/d-despeses-marge-ajuts.md#d-42), [E-30](arees/e-web.md#e-30) | automàtic: l'enllaç obre el llistat ja filtrat (des de les #1196 i #1199) |
| [A-11](arees/a-base-socis.md#a-11) Canviar el correu d'entrada | A-01 | [E-36](arees/e-web.md#e-36) (la subscripció al butlletí) | automàtic (des de la #992; el butlletí, apagat) |
| [A-21](arees/a-base-socis.md#a-21) Elements sense responsable | [C-11](arees/c-activitats-llicencies-material.md#c-11), [C-19](arees/c-activitats-llicencies-material.md#c-19), [D-41](arees/d-despeses-marge-ajuts.md#d-41) | — | automàtic; la reassignació, a mà |
| [A-22](arees/a-base-socis.md#a-22) Registre d'activitat | [D-24](arees/d-despeses-marge-ajuts.md#d-24) (els ajuts, per al tresorer); [D-53](arees/d-despeses-marge-ajuts.md#d-53) i A-29 (la referència) | — | automàtic (des de la #977; D-53 i A-29, apagades) |
| [A-39](arees/a-base-socis.md#a-39) Cercar una persona | — | [C-55](arees/c-activitats-llicencies-material.md#c-55), [C-51](arees/c-activitats-llicencies-material.md#c-51), [C-23](arees/c-activitats-llicencies-material.md#c-23) (des de la #914), [C-62](arees/c-activitats-llicencies-material.md#c-62) (des de la #1001) | automàtic |
| [A-71](arees/a-base-socis.md#a-71) Pagament d'un exsoci | A-77 | [B-33](arees/b-diners.md#b-33) | a mà |
| [A-77](arees/a-base-socis.md#a-77) Activar el soci | [B-02](arees/b-diners.md#b-02) (crida directa) | A-79, [F-05](arees/f-dashboard-configuracio.md#f-05) | automàtic |
| [A-78](arees/a-base-socis.md#a-78) Avís de quota retornada | [B-30](arees/b-diners.md#b-30), [B-33](arees/b-diners.md#b-33), [B-50](arees/b-diners.md#b-50), [B-56](arees/b-diners.md#b-56) (apagada) | A-70, A-89 | automàtic (l'impagat, a mà; B-33 i la safata, des de la #1067) |
| [A-88](arees/a-base-socis.md#a-88) Importació final de Cluber | A-87; B (T-M05a-20) | A-55; [C-50](arees/c-activitats-llicencies-material.md#c-50) | apagada (pantalla des de la #894) |
| [A-35](arees/a-base-socis.md#a-35) Fitxers privats | — | [C-45](arees/c-activitats-llicencies-material.md#c-45), [C-53](arees/c-activitats-llicencies-material.md#c-53), [C-55](arees/c-activitats-llicencies-material.md#c-55), [D-03](arees/d-despeses-marge-ajuts.md#d-03), [D-31](arees/d-despeses-marge-ajuts.md#d-31), [D-35](arees/d-despeses-marge-ajuts.md#d-35) (des de la #977), [D-36](arees/d-despeses-marge-ajuts.md#d-36), [D-49](arees/d-despeses-marge-ajuts.md#d-49) | automàtic |
| [A-42](arees/a-base-socis.md#a-42) Fer-se soci | [E-01](arees/e-web.md#e-01), [F-21](arees/f-dashboard-configuracio.md#f-21) | [E-38](arees/e-web.md#e-38), [E-41](arees/e-web.md#e-41), [E-43](arees/e-web.md#e-43) | automàtic (E apagat) |
| [B-02](arees/b-diners.md#b-02) Càrrec pagat | B-03, B-04, B-16, B-29, B-47 | A-77, A-83, [C-26](arees/c-activitats-llicencies-material.md#c-26), [C-66](arees/c-activitats-llicencies-material.md#c-66), [D-45](arees/d-despeses-marge-ajuts.md#d-45), [E-41](arees/e-web.md#e-41) | automàtic (D-45 i E-41 apagats) |
| [B-33](arees/b-diners.md#b-33) Devolució | [C-32](arees/c-activitats-llicencies-material.md#c-32), [C-73](arees/c-activitats-llicencies-material.md#c-73), [C-85](arees/c-activitats-llicencies-material.md#c-85) (apagada), A-71 | B-06, B-37; [A-78](arees/a-base-socis.md#a-78); [D-47](arees/d-despeses-marge-ajuts.md#d-47) | a mà, des de la #895 (fictícia); el correu al pagador i l'avís d'una quota, sols (#1068 i #1067); la rectificativa, també a mà i apagada (#934) |
| [B-16](arees/b-diners.md#b-16) Pagament a mà | [C-57](arees/c-activitats-llicencies-material.md#c-57), [C-67](arees/c-activitats-llicencies-material.md#c-67) (l'enllaç a la fila); B-04 i B-46 (la transferència anunciada, o la que l'extracte ja porta) | B-02; [D-53](arees/d-despeses-marge-ajuts.md#d-53) (el comprovant, apagat) | a mà (l'enllaç, des de la #967; la transferència, des de la #1128). Des de la #1227, l'extracte es mira sempre |
| [B-56](arees/b-diners.md#b-56) Anul·lar un pagament a mà | B-12, B-16 | [A-78](arees/a-base-socis.md#a-78), [A-89](arees/a-base-socis.md#a-89), [C-57](arees/c-activitats-llicencies-material.md#c-57), [C-67](arees/c-activitats-llicencies-material.md#c-67) (l'avís) | apagat (el sí del propietari) |
| [B-13](arees/b-diners.md#b-13) Decidir un pagament «a revisar» | B-12, B-46 | [A-89](arees/a-base-socis.md#a-89), [A-33](arees/a-base-socis.md#a-33) (un enllaç nou), [C-27](arees/c-activitats-llicencies-material.md#c-27) (el termini torna a comptar); [A-34](arees/a-base-socis.md#a-34), [A-59](arees/a-base-socis.md#a-59), [A-76](arees/a-base-socis.md#a-76), [C-21](arees/c-activitats-llicencies-material.md#c-21), [C-34](arees/c-activitats-llicencies-material.md#c-34), [C-61](arees/c-activitats-llicencies-material.md#c-61), [F-31](arees/f-dashboard-configuracio.md#f-31) («No tornis a pagar» en lloc del botó) | a mà; els avisos, sols (des de la #1119; el correu «Ja pots tornar a pagar», des de la #1128), i els botons (des de la #1127). Des de la #1227, el recordatori de quota també s'espera |
| [B-50](arees/b-diners.md#b-50) Desfer una conciliació | B-47, B-48, B-49 | [A-78](arees/a-base-socis.md#a-78), [A-89](arees/a-base-socis.md#a-89), [C-57](arees/c-activitats-llicencies-material.md#c-57), [C-67](arees/c-activitats-llicencies-material.md#c-67) (l'avís); B-60 | a mà; l'avís, sol (inscripcions i llicències, des de la #1115). **Falta** el d'un lloguer (MAN-70) |
| [B-60](arees/b-diners.md#b-60) Anul·lar un càrrec que ja no s'ha de pagar | B-33, B-50, B-56; [C-32](arees/c-activitats-llicencies-material.md#c-32), [C-39](arees/c-activitats-llicencies-material.md#c-39), [C-73](arees/c-activitats-llicencies-material.md#c-73), [C-85](arees/c-activitats-llicencies-material.md#c-85); [D-10](arees/d-despeses-marge-ajuts.md#d-10) | B-01, B-15; [C-17](arees/c-activitats-llicencies-material.md#c-17) i [D-14](arees/d-despeses-marge-ajuts.md#d-14) (el reforç ja no impedeix tancar); [C-91](arees/c-activitats-llicencies-material.md#c-91) (el material) | a mà, amb motiu (des de les #1115 i #1116); el d'un material lliurat d'una inscripció cancel·lada, apagat (#1301) |
| [B-45](arees/b-diners.md#b-45) / [B-51](arees/b-diners.md#b-51) Línies de l'extracte | — | [D-53](arees/d-despeses-marge-ajuts.md#d-53) (el concepte i el motiu d'excloure-la) | apagat (des de les #1112 i #1130) |
| [B-59](arees/b-diners.md#b-59) Anul·lar una remesa | B-27, B-28, B-45 | B-03, B-04, B-27; [A-61](arees/a-base-socis.md#a-61) (la quota posterior d'una baixa) | a mà, amb motiu (des de la #1080; fictícia) |
| [B-57](arees/b-diners.md#b-57) Reenviar un enllaç de pagament | B-26, B-30, B-32, [A-33](arees/a-base-socis.md#a-33) | [A-34](arees/a-base-socis.md#a-34), [A-49](arees/a-base-socis.md#a-49), B-03, B-05 | a mà (des de la #978; des de la fitxa del soci, #1068) |
| [B-37](arees/b-diners.md#b-37) / [B-42](arees/b-diners.md#b-42) Moviments | [D-07](arees/d-despeses-marge-ajuts.md#d-07), [D-21](arees/d-despeses-marge-ajuts.md#d-21), [D-34](arees/d-despeses-marge-ajuts.md#d-34) | [D-10](arees/d-despeses-marge-ajuts.md#d-10), [D-23](arees/d-despeses-marge-ajuts.md#d-23) | automàtic (D-07 des de la #908 i D-21 des de la #920) |
| [B-36](arees/b-diners.md#b-36) Saldos | B-37 | [F-03](arees/f-dashboard-configuracio.md#f-03) | automàtic |
| [B-15](arees/b-diners.md#b-15) Comptadors «Per revisar» | B-12, B-32 | [F-29](arees/f-dashboard-configuracio.md#f-29) | automàtic |
| [B-47](arees/b-diners.md#b-47) Conciliació | B-45, B-46 | [D-18](arees/d-despeses-marge-ajuts.md#d-18) | automàtic |
| [B-53](arees/b-diners.md#b-53) / [B-54](arees/b-diners.md#b-54) / [B-55](arees/b-diners.md#b-55) Departaments, centres de cost, comptes | — | [C-03](arees/c-activitats-llicencies-material.md#c-03), [C-55](arees/c-activitats-llicencies-material.md#c-55), [D-01](arees/d-despeses-marge-ajuts.md#d-01), [D-28](arees/d-despeses-marge-ajuts.md#d-28), [D-34](arees/d-despeses-marge-ajuts.md#d-34) | automàtic |
| [B-19](arees/b-diners.md#b-19) / [B-23](arees/b-diners.md#b-23) Mandat i campanya | [F-21](arees/f-dashboard-configuracio.md#f-21) (text del mandat), A-47 | [A-13](arees/a-base-socis.md#a-13) (l'enllaç, a qui no té compte), B-27; B-58 | apagat |
| [B-20](arees/b-diners.md#b-20) Revocar el mandat | [A-61](arees/a-base-socis.md#a-61), [A-64](arees/a-base-socis.md#a-64), [A-88](arees/a-base-socis.md#a-88) (la baixa) | B-17, B-27, B-58 | automàtic en una baixa (des de la #1044) |
| [B-58](arees/b-diners.md#b-58) Destruir l'IBAN i el titular | B-19, B-20, B-22, B-25, B-27, B-30 | [A-23](arees/a-base-socis.md#a-23), [A-89](arees/a-base-socis.md#a-89) | apagat (sí escrit del propietari i el banc) |
| [C-21](arees/c-activitats-llicencies-material.md#c-21) / [C-23](arees/c-activitats-llicencies-material.md#c-23) Inscripció | A (soci, naixement, convidat) | [B-01](arees/b-diners.md#b-01), [D-10](arees/d-despeses-marge-ajuts.md#d-10), [E-41](arees/e-web.md#e-41) (la casella «No vull…») | automàtic |
| [C-24](arees/c-activitats-llicencies-material.md#c-24) Requisits | C-77, C-43, C-49; A (naixement) | C-21, C-25 | automàtic; una llicència del 01 compta després del pas (C-76) |
| [C-32](arees/c-activitats-llicencies-material.md#c-32) / [C-73](arees/c-activitats-llicencies-material.md#c-73) Propostes de devolució | C-30, C-72, [C-98](arees/c-activitats-llicencies-material.md#c-98) | [B-33](arees/b-diners.md#b-33); [B-60](arees/b-diners.md#b-60) (el càrrec que torna a pendent) | a mà: el tresorer decideix a «Devolucions» (#895); una de descartada es torna a obrir sola si després entra el pagament bo (#1115) |
| [C-85](arees/c-activitats-llicencies-material.md#c-85) Càrrec del material (llogat i del club) | C-82, C-89, C-91, C-107, C-108 | [B-33](arees/b-diners.md#b-33) (la proposta), [B-60](arees/b-diners.md#b-60) | apagat (cal la MAN-70, la P-1269, i la junta i el tresorer; des de la #1117, i el del club, des de la #1282; d'un curs, el del club no es cobra, #1301) |
| [C-84](arees/c-activitats-llicencies-material.md#c-84) Llista de lloguer | C-82 | [C-83](arees/c-activitats-llicencies-material.md#c-83) (en treure un lloguer, si s'ha d'avisar el centre) | automàtic (des de la #1126); des de la #1228, es recorda fins que s'envia una llista nova |
| [C-92](arees/c-activitats-llicencies-material.md#c-92) Dades del 06 per al RGPD | [A-25](arees/a-base-socis.md#a-25) | [A-25](arees/a-base-socis.md#a-25) i [A-30](arees/a-base-socis.md#a-30) (l'aturen, des de la #1055), [A-23](arees/a-base-socis.md#a-23), [A-26](arees/a-base-socis.md#a-26) | automàtic (des de la #898) |
| [C-93](arees/c-activitats-llicencies-material.md#c-93) Dades del 03 per al RGPD | [A-25](arees/a-base-socis.md#a-25) | [A-23](arees/a-base-socis.md#a-23), [A-26](arees/a-base-socis.md#a-26) | automàtic (des de la #936) |
| [C-15](arees/c-activitats-llicencies-material.md#c-15) / [C-89](arees/c-activitats-llicencies-material.md#c-89) / [C-90](arees/c-activitats-llicencies-material.md#c-90) Cost de material | C-80, C-81, C-82, C-109 (què cal i què és assignat); C-07 (la tarifa); C-107 | [D-10](arees/d-despeses-marge-ajuts.md#d-10), [D-12](arees/d-despeses-marge-ajuts.md#d-12) | automàtic; el previst surt sol des de la #1275 i, sense cap inscripció, és «si s'omple» des de la #1294 |
| [C-48](arees/c-activitats-llicencies-material.md#c-48) Primera llicència inclosa | C-02 | [D-13](arees/d-despeses-marge-ajuts.md#d-13) | automàtic (apagat, P-530) |
| [C-17](arees/c-activitats-llicencies-material.md#c-17) / [C-91](arees/c-activitats-llicencies-material.md#c-91) Bloquejos de tancament | C-32, C-83 | [D-14](arees/d-despeses-marge-ajuts.md#d-14) | automàtic |
| [C-09](arees/c-activitats-llicencies-material.md#c-09) / [C-10](arees/c-activitats-llicencies-material.md#c-10) / [C-14](arees/c-activitats-llicencies-material.md#c-14) Preu diferent de l'estàndard | C-01, C-05 | [F-15](arees/f-dashboard-configuracio.md#f-15) | automàtic (des de la #1087) |
| [C-10](arees/c-activitats-llicencies-material.md#c-10) / [C-11](arees/c-activitats-llicencies-material.md#c-11) Canviar les dates | C-09 | C-82 (els dies i el cost del material del club, previst o lliurat; dels lloguers i del material propi, només els dies); C-91 (una sessió cancel·lada allibera el material) | automàtic (des de la #1096; els lloguers i la sessió, des de la #1110); revisar el lloguer amb el centre, a mà |
| [C-13](arees/c-activitats-llicencies-material.md#c-13) Cancel·lar una activitat | C-09 | C-32; [D-14](arees/d-despeses-marge-ajuts.md#d-14) (es tanca amb la pèrdua) | automàtic; el tancament, a mà (des de la #1083) |
| [C-39](arees/c-activitats-llicencies-material.md#c-39) Reforç confirmat | C-38 | [B-01](arees/b-diners.md#b-01); [D-10](arees/d-despeses-marge-ajuts.md#d-10); [B-60](arees/b-diners.md#b-60) (un de sense pagar) | automàtic (al marge, des de la #1088); anul·lar-lo, a mà (des de la #1116) |
| [C-35](arees/c-activitats-llicencies-material.md#c-35) Passar llista | C-26 | [D-10](arees/d-despeses-marge-ajuts.md#d-10), [D-16](arees/d-despeses-marge-ajuts.md#d-16) | automàtic a D-10; a D-16, en repartir (#925) |
| [C-54](arees/c-activitats-llicencies-material.md#c-54) / [C-86](arees/c-activitats-llicencies-material.md#c-86) Resultats ambientals, revisions de material | — | D (ajuts, despeses) | **falta** cap enllaç (MAN-48) |
| [C-07](arees/c-activitats-llicencies-material.md#c-07) Tarifes de lloguer dels centres | — | [C-82](arees/c-activitats-llicencies-material.md#c-82), [C-84](arees/c-activitats-llicencies-material.md#c-84), C-15, C-107 | automàtic, amb una tarifa vigent (pantalla des de la #928); un canvi de tarifa, a [F-15](arees/f-dashboard-configuracio.md#f-15) |
| [C-20](arees/c-activitats-llicencies-material.md#c-20) Activitats públiques | C-12 | [E-02](arees/e-web.md#e-02), [E-20](arees/e-web.md#e-20); [E-34](arees/e-web.md#e-34) (l'enllaç quan no n'hi ha cap); C-110 (el botó «Guarda») | automàtic (E-34, apagat) |
| [C-52](arees/c-activitats-llicencies-material.md#c-52) Fotos de medi ambient | [A-31](arees/a-base-socis.md#a-31), [A-90](arees/a-base-socis.md#a-90) | [E-06](arees/e-web.md#e-06); [E-52](arees/e-web.md#e-52) (la biblioteca) | apagat |
| [C-94](arees/c-activitats-llicencies-material.md#c-94) Representant d'un convidat menor | C-23, C-57 | [A-33](arees/a-base-socis.md#a-33), [A-34](arees/a-base-socis.md#a-34) | automàtic (des de les #959 i #960) |
| [C-97](arees/c-activitats-llicencies-material.md#c-97) Autorització de la resta de menors | C-57; A (naixement) | C-35; [A-23](arees/a-base-socis.md#a-23) i [A-25](arees/a-base-socis.md#a-25), a través de C-60 | a mà, el club la registra (des de la #1030) |
| [C-98](arees/c-activitats-llicencies-material.md#c-98) Respondre una baixa d'activitat | C-30, C-31 | C-32, C-34, [A-89](arees/a-base-socis.md#a-89), [F-29](arees/f-dashboard-configuracio.md#f-29) | a mà, amb motiu (des de la #1070) |
| [C-62](arees/c-activitats-llicencies-material.md#c-62) a [C-76](arees/c-activitats-llicencies-material.md#c-76) Esdeveniments de llicència | C-68 | [A-58](arees/a-base-socis.md#a-58), [A-55](arees/a-base-socis.md#a-55) (C-62) | automàtic |
| [C-02](arees/c-activitats-llicencies-material.md#c-02) / [C-71](arees/c-activitats-llicencies-material.md#c-71) Preus | — | [F-15](arees/f-dashboard-configuracio.md#f-15) | automàtic |
| [C-59](arees/c-activitats-llicencies-material.md#c-59) / [C-67](arees/c-activitats-llicencies-material.md#c-67) / [C-87](arees/c-activitats-llicencies-material.md#c-87) Xifres | — | [F-04](arees/f-dashboard-configuracio.md#f-04) | automàtic |
| [D-14](arees/d-despeses-marge-ajuts.md#d-14) Tancar l'activitat | D-10, [C-17](arees/c-activitats-llicencies-material.md#c-17) | C (estat «tancada econòmicament»), [F-03](arees/f-dashboard-configuracio.md#f-03) | automàtic |
| [D-20](arees/d-despeses-marge-ajuts.md#d-20) Bloquejar un període tancat | D-18 | [B-39](arees/b-diners.md#b-39), [B-42](arees/b-diners.md#b-42) | automàtic |
| [D-41](arees/d-despeses-marge-ajuts.md#d-41) Responsable d'una sol·licitud | A (rols) | [A-21](arees/a-base-socis.md#a-21) | automàtic |
| [D-02](arees/d-despeses-marge-ajuts.md#d-02) / [D-23](arees/d-despeses-marge-ajuts.md#d-23) / [D-31](arees/d-despeses-marge-ajuts.md#d-31) / [D-42](arees/d-despeses-marge-ajuts.md#d-42) Xifres | — | [F-03](arees/f-dashboard-configuracio.md#f-03), [F-02](arees/f-dashboard-configuracio.md#f-02) | automàtic |
| [D-45](arees/d-despeses-marge-ajuts.md#d-45) Factura automàtica | [B-02](arees/b-diners.md#b-02) | [D-49](arees/d-despeses-marge-ajuts.md#d-49) | apagat (P-02, P-47); si falla, D-48 la torna a demanar cada dia (des de la #966) |
| [D-51](arees/d-despeses-marge-ajuts.md#d-51) Dades del 09 per al RGPD | [A-25](arees/a-base-socis.md#a-25) | [A-23](arees/a-base-socis.md#a-23), [A-25](arees/a-base-socis.md#a-25) (bloquejos), [A-26](arees/a-base-socis.md#a-26), [A-28](arees/a-base-socis.md#a-28) (el PDF, des de la #957) | automàtic (des de la #936) |
| [D-52](arees/d-despeses-marge-ajuts.md#d-52) Tancar una factura fallida | D-45 a D-48 | [A-25](arees/a-base-socis.md#a-25), a través de D-51 (deixa d'aturar l'esborrat) | a mà (des de la #1025) |
| [D-53](arees/d-despeses-marge-ajuts.md#d-53) Nom, NIF i documents d'un tercer | D-01, D-03, D-09, D-21, D-36, D-46, D-52, [B-45](arees/b-diners.md#b-45), [B-51](arees/b-diners.md#b-51), [B-16](arees/b-diners.md#b-16), D-34 | [A-22](arees/a-base-socis.md#a-22), [A-89](arees/a-base-socis.md#a-89), [B-37](arees/b-diners.md#b-37), D-31 | apagat (el sí escrit del propietari) |
| [E-29](arees/e-web.md#e-29) / [E-30](arees/e-web.md#e-30) Contacte | [F-21](arees/f-dashboard-configuracio.md#f-21) | [F-06](arees/f-dashboard-configuracio.md#f-06); [F-29](arees/f-dashboard-configuracio.md#f-29) | automàtic (a la cua de la secretaria des de la #881 i a la de l'administrador des de la #944) |
| [E-16](arees/e-web.md#e-16) Publicació programada | E-15 | [A-89](arees/a-base-socis.md#a-89) (si falla) | automàtic (des de la #971) |
| [E-41](arees/e-web.md#e-41) Excepció de client | [B-02](arees/b-diners.md#b-02) | [C-23](arees/c-activitats-llicencies-material.md#c-23), [C-61](arees/c-activitats-llicencies-material.md#c-61), [C-64](arees/c-activitats-llicencies-material.md#c-64) (casella) | apagat |
| [E-41](arees/e-web.md#e-41) Casella «No vull rebre informació d'activitats» | [A-06](arees/a-base-socis.md#a-06), [A-08](arees/a-base-socis.md#a-08), [A-42](arees/a-base-socis.md#a-42), [A-43](arees/a-base-socis.md#a-43), [C-21](arees/c-activitats-llicencies-material.md#c-21), [C-23](arees/c-activitats-llicencies-material.md#c-23), [C-61](arees/c-activitats-llicencies-material.md#c-61), [C-64](arees/c-activitats-llicencies-material.md#c-64) | E-36, E-38, E-40; [A-31](arees/a-base-socis.md#a-31) | automàtic (des de la #1032; l'avís a l'adreça, des de la #1064); el butlletí, apagat |
| [E-44](arees/e-web.md#e-44) RGPD de la web | [A-25](arees/a-base-socis.md#a-25) | — | automàtic |
| [E-45](arees/e-web.md#e-45) Xifres de la web | — | [F-06](arees/f-dashboard-configuracio.md#f-06) | automàtic |
| [E-05](arees/e-web.md#e-05) Tutorial «Mira com es fa» | E-28 | [B-03](arees/b-diners.md#b-03) (enllaç d'ajuda) | automàtic |
| [F-13](arees/f-dashboard-configuracio.md#f-13) / [F-14](arees/f-dashboard-configuracio.md#f-14) Ajustos | — | totes les àrees | automàtic |
| [F-16](arees/f-dashboard-configuracio.md#f-16) Mètodes del proveïdor | A (doble factor) | [B-03](arees/b-diners.md#b-03), [B-18](arees/b-diners.md#b-18) | automàtic |
| [F-18](arees/f-dashboard-configuracio.md#f-18) Textos dels correus | — | A (correus de socis), E (fer-se soci, contacte i butlletí), C (correus d'activitats, [C-74](arees/c-activitats-llicencies-material.md#c-74) i [C-85](arees/c-activitats-llicencies-material.md#c-85)), B (pagaments i mandats) i D (despeses, marges, ajuts i factures) | automàtic (C i la resta d'E, des de les #954 a #956; B, des de les #1035 i #1036; D, des de la #1039) |
| [F-21](arees/f-dashboard-configuracio.md#f-21) Textos legals | A-31 (a qui s'avisa) | A-42, A-31, [A-89](arees/a-base-socis.md#a-89), [B-19](arees/b-diners.md#b-19), [B-23](arees/b-diners.md#b-23), [C-23](arees/c-activitats-llicencies-material.md#c-23), [E-34](arees/e-web.md#e-34) | automàtic |
| [F-26](arees/f-dashboard-configuracio.md#f-26) Matriu de permisos | A (doble factor) | totes les vistes i menús; A (tanca sessions) | automàtic |
| [F-29](arees/f-dashboard-configuracio.md#f-29) Cua de feina «Per fer ara» | [A-25](arees/a-base-socis.md#a-25), [A-44](arees/a-base-socis.md#a-44), [A-47](arees/a-base-socis.md#a-47), [A-57](arees/a-base-socis.md#a-57), [A-61](arees/a-base-socis.md#a-61), [A-69](arees/a-base-socis.md#a-69), [B-15](arees/b-diners.md#b-15), [C-46](arees/c-activitats-llicencies-material.md#c-46), [C-70](arees/c-activitats-llicencies-material.md#c-70), [C-98](arees/c-activitats-llicencies-material.md#c-98), [D-02](arees/d-despeses-marge-ajuts.md#d-02), [E-30](arees/e-web.md#e-30) | — (enllaços a les llistes) | automàtic; només secretaria, tresorer, administrador i president (candidats a impagat, des de la #943; RGPD i contacte de l'administrador, des de la #944; baixes d'activitat, des de la #1070). **Falten** les altres cues: els recomptes són fets des de la #970 i no surten encara a l'Inici (MAN-21) |
| [F-38](arees/f-dashboard-configuracio.md#f-38) Cerca global | F-11, F-13, F-26, F-30; [A-47](arees/a-base-socis.md#a-47), [A-86](arees/a-base-socis.md#a-86), [B-12](arees/b-diners.md#b-12), [B-37](arees/b-diners.md#b-37), [C-04](arees/c-activitats-llicencies-material.md#c-04), [C-07](arees/c-activitats-llicencies-material.md#c-07), [C-08](arees/c-activitats-llicencies-material.md#c-08), [C-57](arees/c-activitats-llicencies-material.md#c-57), [C-67](arees/c-activitats-llicencies-material.md#c-67), [C-78](arees/c-activitats-llicencies-material.md#c-78), [C-96](arees/c-activitats-llicencies-material.md#c-96), [E-08](arees/e-web.md#e-08), [E-27](arees/e-web.md#e-27), [E-28](arees/e-web.md#e-28) | F-28, F-40 | automàtic, amb el permís de cada llistat (des de les #1297 a #1307) |
| [F-39](arees/f-dashboard-configuracio.md#f-39) Dreceres de l'Inici | F-13, F-26, F-30; [A-25](arees/a-base-socis.md#a-25) (l'esborrat) | F-28; [A-23](arees/a-base-socis.md#a-23) | a mà, cadascú les seves (des de les #1304 a #1306) |
| [F-40](arees/f-dashboard-configuracio.md#f-40) / [F-41](arees/f-dashboard-configuracio.md#f-41) Barra de pestanyes i pestanyes fixades | F-26, F-30, F-38; [A-25](arees/a-base-socis.md#a-25) (l'esborrat) | [A-23](arees/a-base-socis.md#a-23) (les fixades) | automàtic; fixar-ne una, a mà (des de les #1308 a #1310) |
| [F-35](arees/f-dashboard-configuracio.md#f-35) Dades de demostració | — | totes les àrees; [E-01](arees/e-web.md#e-01) i, des de la #1027, [E-06](arees/e-web.md#e-06) (les fotos) | a mà (ordre); sola, el primer cop que arrenca el servidor de proves |

<a id="revisio"></a>
## Revisió: repeticions i connexions d'un sol costat

- **Números repetits:** cap. Hi ha 419 funcions, i una de retirada ([F-07](arees/f-dashboard-configuracio.md#f-07)), i cada número és únic.
- **Funcions que se solapen, deixades a totes dues àrees perquè cada una en descriu una part:** [A-12](arees/a-base-socis.md#a-12) (seguretat del compte) i [F-32](arees/f-dashboard-configuracio.md#f-32) (aparença), a la mateixa pantalla; [B-15](arees/b-diners.md#b-15) (els comptadors) i [F-29](arees/f-dashboard-configuracio.md#f-29) (la cua de feina que els ensenya); [A-38](arees/a-base-socis.md#a-38) (la cua d'esdeveniments) i [B-02](arees/b-diners.md#b-02) (l'esdeveniment «càrrec pagat»).
- **Funcions repetides a l'app, no al catàleg:** cap pantalla. Des de les #968 i #969, [A-57](arees/a-base-socis.md#a-57) (els registres de la fitxa) i [C-70](arees/c-activitats-llicencies-material.md#c-70) (les llicències) són a la mateixa llista, i [A-56](arees/a-base-socis.md#a-56) i [C-63](arees/c-activitats-llicencies-material.md#c-63), a la mateixa pantalla del soci (MAN-41, resolta). Les dades encara són en dos llocs, el 01 i el 06, fins que l'administrador fa el pas (C-76); la decisió 052 les vol al 06.
- **Connexions que només sortien d'un costat, arreglades als fitxers d'àrea:** [B-01](arees/b-diners.md#b-01) no deia quines funcions creen els càrrecs; [B-33](arees/b-diners.md#b-33) no esmentava [A-71](arees/a-base-socis.md#a-71); [C-55](arees/c-activitats-llicencies-material.md#c-55) no esmentava [A-39](arees/a-base-socis.md#a-39); a la passada CAT-07, [C-27](arees/c-activitats-llicencies-material.md#c-27) no esmentava C-30 ni C-31, [C-91](arees/c-activitats-llicencies-material.md#c-91) no esmentava C-31 i [C-67](arees/c-activitats-llicencies-material.md#c-67) no esmentava C-72. A la revisió fins a la #980, [A-57](arees/a-base-socis.md#a-57) deia que es confirmaven en bloc les dates declarades pel soci, i és al revés: només els registres sense data. A la revisió fins a la #997, [C-01](arees/c-activitats-llicencies-material.md#c-01) deia que la fitxa del catàleg demanava el nivell oficial, i no el demana (MAN-57); [A-49](arees/a-base-socis.md#a-49) deia que la fitxa portava a A-56 i A-57, que són a l'àrea del soci i a la llista de llicències; i s'han completat les connexions de les fitxes canviades que només sortien d'un costat. A la revisió fins a la #1020, [C-03](arees/c-activitats-llicencies-material.md#c-03) no esmentava les titulacions (C-43, C-49 i C-50), ni [C-47](arees/c-activitats-llicencies-material.md#c-47) el càrrec que crea (B-01) i la llicència pagada (C-66); i l'índex per perfil posava [C-30](arees/c-activitats-llicencies-material.md#c-30) al convidat i no al soci, i C-44, C-45, C-57 i C-62 no hi sortien a tots els perfils que les fan. A la revisió fins a la #1052, la casella «No vull rebre informació d'activitats» ([E-41](arees/e-web.md#e-41)) no sortia a cap dels formularis que la porten (A-08, A-42, C-21, C-23, C-61 i C-64), ni [C-56](arees/c-activitats-llicencies-material.md#c-56) l'enllaç a C-57. A la revisió fins a la #1078, [A-06](arees/a-base-socis.md#a-06) i [A-43](arees/a-base-socis.md#a-43) no esmentaven la casella «No vull…», [B-35](arees/b-diners.md#b-35) no sortia a la conciliació ([B-47](arees/b-diners.md#b-47)) i [C-51](arees/c-activitats-llicencies-material.md#c-51) no esmentava els adjunts (C-53). A la revisió fins a la #1094 s'han completat les connexions de les fitxes canviades que només sortien d'un costat, sobretot de la llista de cursos i sortides ([C-08](arees/c-activitats-llicencies-material.md#c-08)), la d'ajuts ([D-24](arees/d-despeses-marge-ajuts.md#d-24)) i les remeses ([B-27](arees/b-diners.md#b-27)). A la revisió fins a la #1121, també: [B-01](arees/b-diners.md#b-01) no sortia a les funcions que creen un càrrec, ni [A-40](arees/a-base-socis.md#a-40) a les que hi porten.
- **Connexions d'un sol costat que són mancances, no errors del catàleg:** [C-54](arees/c-activitats-llicencies-material.md#c-54) i [C-86](arees/c-activitats-llicencies-material.md#c-86) → 09 (cap enllaç; MAN-48). [D-48](arees/d-despeses-marge-ajuts.md#d-48) ja té la tasca que el crida des de la #966 (MAN-45, resolta). [A-25](arees/a-base-socis.md#a-25) → 03, 09 i facturació ja hi és des de la #936 (C-93, D-51).
- **Una troballa comprovada al codi, resolta:** la inscripció presencial ([C-23](arees/c-activitats-llicencies-material.md#c-23)) només demanava les dades d'un convidat nou i, sense document, en creava una persona nova encara que ja existís. Des de la #914 (ENC-013, P-1203 = A) primer es busca la persona amb el selector ([A-39](arees/a-base-socis.md#a-39)) i no es duplica (MAN-42, resolta).
