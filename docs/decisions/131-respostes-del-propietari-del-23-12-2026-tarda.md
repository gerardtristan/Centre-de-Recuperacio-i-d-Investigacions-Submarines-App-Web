# 131. Respostes del propietari del 23/12/2026, tarda: les preguntes obertes del tauler

- **Data:** 23/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 23/12/2026). Cap interruptor no s'encén a producció per aquesta decisió.
- **Completa o canvia:** la [130](130-respostes-del-propietari-del-23-12-2026.md) i les regles del pla que toquen les respostes. Cada regla té una sola edició al seu lloc de [`docs/planning.md`](../planning.md), a la PR del codi (D1).

## Context

Al registre quedaven més de cent cinquanta preguntes obertes. La majoria ja estaven construïdes amb l'opció recomanada i només esperaven una confirmació. Onze respostes del 19/12/2026 no havien arribat mai al repositori. El propietari ho respon tot de cop.

## Decisió

### 1. Les dotze noves

| Pregunta | Resposta | Què vol dir | Codi |
|---|---|---|---|
| P-1087 | **A** | Qui porta les inscripcions o les llicències rep un avís; res no canvia sol | ENC-070; la correcció, apagada |
| P-1210 | **A** | El nom i el NIF també se substitueixen al registre d'activitat, amb un permís de la base de dades només per a això | ENC-064, apagat |
| P-1211 | **A** | També es destrueixen els documents amb el nom d'aquell tercer (factures de despeses, paquets de justificació i comprovants). L'import, la data i el número es queden | ENC-064, apagat |
| P-1232 | **B** | Per a una despesa d'un ajut, els sis anys compten des que es tanca l'ajut, si és després de l'última despesa | ENC-064, apagat |
| P-1230 | **B** | El butlletí s'atura al moment i surt un correu a l'adreça, amb un enllaç per tornar-s'hi a subscriure | ENC-066; el butlletí, apagat |
| P-1224 | **A** | La targeta guardada s'esborra sola el dia de la baixa, com el mandat | ENC-071 |
| P-1220 | **A** | Totes les activitats demanen l'autorització del representant | Ja construït (ENC-054) |
| P-1221 | **B** | L'autorització es pot desfer, amb motiu i registre, mentre la persona no consti com a assistent | ENC-074 |
| P-1222 | **A** | En esborrar la persona, el motiu de revocar un mandat passa a ser una referència, al mandat i al registre | ENC-063 |
| P-1225 | **A** | Un sol text per als dos casos: «El teu mandat ha quedat revocat» | Ja construït (#1046) |
| P-1231 | **B** | L'avís i el botó per recalcular surten també quan canvien les dates o el lloc | ENC-074 |
| P-1233 | **B** | La pantalla d'enviar ensenya també les preferències antigues que algú encara té | ENC-066; el butlletí, apagat |

### 2. Les del 19/12/2026 que s'havien perdut

| Pregunta | Resposta | Què vol dir | Codi |
|---|---|---|---|
| P-1116 | **B** | Un curs necessita almenys una sessió amb instructor per publicar-se | ENC-074 |
| P-1117 | **C** | El soci retira una titulació declarada que no s'ha verificat, la secretaria en rebutja una amb motiu, i un ajust apaga la funció | ENC-075 |
| P-1118 | **B** | El llistat no ensenya les persones amb compte d'administrador | ENC-077 |
| P-1119 | **B** | El servei de mapes de «Obre al mapa» és un ajust. A la web pública no hi surt | ENC-078 |
| P-1132 | **C** | «Avís legal» i «Política de galetes» surten amb l'avís visible «Text provisional», pendent de la junta. El club no té gestoria | ENC-067 |
| P-1133 | **C** | Els PDF es poden pujar abans de la sortida, i el responsable en pot retirar un amb motiu, sense esborrar-lo | ENC-078 |
| P-1134 | **A** | El centre és el centre habitual del lloc | Ja construït (R18-06) |
| P-1135 | **A** | Un centre desactivat no ofereix preu base | Ja construït (R18-06) |
| P-1136 | **C** | Una pantalla «Sol·licituds de baixa» amb la decisió i el motiu, i la secretaria també les rep. Cap devolució automàtica | ENC-076 (vegeu «Límits», punt 4) |
| P-1137 | **C** | Un permís nou només per a la fitxa resumida, per al responsable de cursos i l'instructor de la seva activitat, sense dades de contacte | ENC-077 |
| P-1138 | **B** | En anonimitzar una persona, es neteja el motiu lliure de les seves inscripcions al registre; queden l'acció i la referència | ENC-063 |

### 3. Les antigues en què la recomanada no era el que hi havia construït

| Pregunta | Resposta | Què vol dir | Codi |
|---|---|---|---|
| P-83 | **B** | «Paga ara» torna a la mateixa ordre del proveïdor, sense cap intent nou | ENC-069 |
| P-100 | **B** | Una referència val amb qualsevol prefix ben format, i la conciliació la busca a la base de dades | ENC-068 |
| P-113 | **C** | La línia va «a revisar» amb el motiu «conciliació desfeta», sense proposta | ENC-068 |
| P-137 | **B** | S'espera que la targeta o el Bizum acabin i llavors s'emet el rebut de la transferència | ENC-069 |
| P-138 | **C** | El pas 2 d'una transferència diu «Arriba al banc del club», i el rebut en porta la referència | ENC-069 |
| P-139 | **B** | Als 30 dies (ajust), el càrrec torna a «pendent» i surt un recordatori | ENC-069 |
| P-302 | **B** | Uns dies abans de cobrar amb la targeta guardada, un correu avisa del cobrament i dels quatre darrers dígits | ENC-071; el cobrament automàtic, apagat |
| P-337 | **B** | Casar una línia a mà demana un motiu | ENC-068 |
| P-366 | **B** | Es treu el botó de «Liquidacions»: una liquidació només es confirma amb la seva línia del banc | ENC-068 |
| P-378 | **B** | Es tanquen amb una nota, com els intents | ENC-070 |
| P-197 | **B** | Signar el mandat des d'aquest flux deixa la preferència a «domiciliació» | ENC-072 |
| P-198 | **B** | La invitació porta l'enllaç d'activació del compte | ENC-072 |
| P-251 | **C** | La tresoreria rep un avís per decidir-ho; ni el soci ni el carnet canvien sols | ENC-070 |
| P-305 | **B** | El llistat ensenya l'últim mandat amb el seu estat, i el recompte separa «domiciliació sense mandat actiu» | ENC-072 |
| P-1041 | **A** | L'esborrat s'espera fins que la federació emet la llicència o es cancel·la | ENC-063 |
| P-245 | **B** | Els mateixos intents i, en acabar, un avís per correu a l'administrador | ENC-073 |
| P-592 | **C** | Una factura a una empresa és del club i només s'obre amb el permís de factures | Ja construït (T-M09-32) |
| P-691 | **A** | Les metadades es treuen en pujar el PDF, amb la dependència `pypdf` | ENC-065; la pujada de PDF, apagada |
| P-726 | **B** | Els requisits en text, sense preus, i les properes activitats filtrades per cursos | ENC-067 |
| P-727 | **B** | Només text i l'enllaç, sense la coberta | ENC-067 |
| P-123 | **C** | Els països admesos són un ajust | Ja construït (#230). Continua oberta: la llista l'ha de donar el banc |
| P-531 | **A** (la [110](110-respostes-provisionals-del-propietari-del-06-12-2026.md)) | Cap proposta ni devolució automàtica d'un lloguer pagat | Com està. El missatge diu B, però vegeu «Límits», punt 3 |

### 4. La resta: es confirma la recomanada

«Confirma» diu qui l'havia de respondre: fins que ho faci, és una **resposta provisional del propietari**. Si diu «—», és definitiva.

| Pregunta | Resposta | Què vol dir | Confirma |
|---|---|---|---|
| P-07 | **A** | No es desa res del certificat mèdic; el centre de busseig o l'instructor el comprova fora de la plataforma | — |
| P-11 | **A** | El CLAUDE.md fa de constitució i no es crea cap fitxer nou | — |
| P-13 | **B** | No pujar-les mai; només un resum anonimitzat de les conclusions | — |
| P-14 | **C** | No tocar-lo fins a la propera entrega de l'assignatura | — |
| P-22 | **C** | Deixar el .docx com a document històric i remetre al pla (docs/planning.md) per a la versió vigent | — |
| P-38 | **A** | Fase futura, després del mòdul 02 (que registra l'assistència); llavors es decideixen fites i punts | — |
| P-39 | **A** | Corregir el nom a la propera versió del document incremental (lligat a la P-14) | — |
| P-48 | **A** | No; un sol tresorer i cap acció amb doble aprovació | — |
| P-49 | **A** | Només català a tota la plataforma, de moment (la plataforma ja queda preparada per traduir-se, 061) | — |
| P-53 | **B** | Només és condició si la mesura darrere del proxy encara mostra una diferència apreciable (més de 5 ms de mediana) | — |
| P-81 | **A** | Les quotes van a «General / Quotes de socis»; la resta, al centre de cost que porta el càrrec | — |
| P-84 | **B** | La 00 té el servei que crea el pagament i les dues plantilles de correu | — |
| P-88 | **A** | El trànsit que crea la instal·lació (migrate) no deixa entrada al registre, com els comptes inicials, i el que es creï des d'una pantalla, sí | — |
| P-101 | **A** | Com CA-T09.3, «a revisar» només si hi ha un sol càrrec pendent del mateix import; la resta, «pendents» | tresorer |
| P-102 | **A** | De 24 a 168 hores (d'un dia a una setmana) | tresorer |
| P-103 | **A** | Data d'operació, concepte amb els registres 23 i les referències, un sol compte en euros, fitxer sencer o res | tresorer, banc |
| P-120 | **A** | Fernet de `cryptography` (ja és dependència), una clau per versió, xifra la més alta | informàtica |
| P-121 | **A** | El·lipsi, «ES … 1234», sense cap caràcter prohibit | — |
| P-122 | **A** | L'intent passa de «pagat» a «cancel·lat» i el rebut s'anul·la amb una nota (fila nova) | tresorer |
| P-130 | **A** | «casella» amb botó de ràdio, títol en negreta i descripció, dins d'un grup | — |
| P-133 | **A** | Motiu obligatori i registre, sense tornar a demanar el codi TOTP | — |
| P-135 | **A** | El tresorer la tanca amb un botó i confirmació; tancar-la atura els recordatoris | tresorer |
| P-124 | **A** | Soci actiu o impagat, amb número | tresorer |
| P-128 | **A** | Només passa a «pagar cada vegada» si era la domiciliació o no n'hi havia cap; la targeta guardada es manté | tresorer |
| P-223 | **A** | Cap comprovació del saldo de l'origen | tresorer |
| P-225 | **A** | L'ajust es demana amb l'arqueig, després de veure la diferència a la pantalla | tresorer |
| P-229 | **A** | Sense correu ni anotació fins que el nucli i disseny hi posin les plantilles | — |
| P-136 | **A** | Triar targeta o Bizum deixa la transferència «abandonada», amb avís a la pantalla | tresorer |
| P-195 | **A** | La preferència no es toca; sense mandat actiu, la quota es paga com a RN-M05a-15 | tresorer |
| P-199 | **A** | No es convida; surt a «sense resposta» i l'atén la secretaria | tresorer |
| P-210 | **A** | Un sol recordatori; els que tocaven es donen per enviats | tresorer |
| P-211 | **A** | Una sola campanya oberta; per obrir-ne una altra, es tanca l'anterior | tresorer |
| P-212 | **A** | Cal A4 per entrar; amb A5 sense A4, «no trobat» | — |
| P-241 | **A** | La referència del pagament (transferència o proveïdor) i, si no n'hi ha, la de la liquidació | tresorer |
| P-242 | **A** | Coma decimal, sense separador de milers ni símbol (1234,56), entrada i sortida separades | tresorer |
| P-282 | **A** | Comprovació d'arrencada. A producció, amb un proveïdor configurat, l'entorn ha de ser «live» (el nivell 1 és «live» sense autorització per cobrar) | informàtica |
| P-280 | **A** | El rebut s'obre al navegador on s'ha obert l'enllaç i mentre funciona (7 dies); el correu ja porta el número, el concepte i l'import | tresorer |
| P-292 | **A** | Sense cap reintent possible, surt en registrar el retorn (el tresorer que el registra n'és l'autor); amb un reintent possible, quan el tresorer tria l'alternativa | tresorer |
| P-300 | **A** | Al nivell 2, F1-F6, E6 i B6 s'apliquen a les pàgines públiques que hi hagi llavors i al carnet; la resta, amb la 07 i el 02 | — |
| P-310 | **A** | A la fitxa del soci, «Quotes», un botó per reenviar l'alternativa d'una quota pendent o retornada; registre | secretaria |
| P-338 | **A** | Només la suma exacta; una transferència de més s'exclou amb motiu i el banc la retorna sencera | — |
| P-303 | **A** | L'intent es tanca de seguida, l'adreça del banc no es desa ni s'envia, i el soci rep l'alternativa de pagament | tresorer, informàtica |
| P-309 | **B** | No; la primera quota es paga sempre des de la pantalla, i la targeta guardada només per a les renovacions | tresorer |
| P-331 | **A** | Només el Tresorer, com la conciliació (T4), que també dona càrrecs per pagats; l'administrador el pot donar a un altre rol des de l'editor | tresorer, junta |
| P-332 | **A** | Un sol mètode «manual»; el compte on entra (caixa o banc) diu si era efectiu o un ingrés al banc | tresorer |
| P-334 | **B** | El tipus canvia igualment el dia de la renovació, sense retornar la diferència | tresorer |
| P-367 | **A** | Només s'avisa en revocar; el canvi d'IBAN no avisa | tresorer |
| P-370 | **A** | Els comptes actius amb el rol administrador i, si el desactiva un altre, el compte afectat; el President, no | — |
| P-552 | **A** | A l'exportació, les dades de cada foto (titulació, cara i data); la foto, a part per la vista amb registre | — |
| P-360 | **B** | Els ajustos rebutgen una llista amb el primer recordatori més dies abans que l'avís de renovació (28 dies per mes) | tresorer |
| P-361 | **A** | Un ajust de diners per tipus a la peça comuna; el camp del tipus és el preu inicial | — |
| P-364 | **A** | Import exacte del net, del dia de l'abonament als 5 dies següents; si n'hi ha més d'una, decideix l'identificador al concepte; si no, «a revisar» | tresorer, proveïdor de pagaments |
| P-365 | **A** | La liquidació torna a «rebuda» i es compensa el traspàs del net; les comissions es queden | tresorer |
| P-381 | **A** | El text editat és en català i s'envia així a tothom fins a la P-49 | — |
| P-382 | **A** | Nota opcional, com als ajustos que no són de diners | — |
| P-550 | **A** | El tresorer puja a mà la còpia emmascarada de cada document (tots queden «not_detected») | — |
| P-385 | **A** | Vigent des que es publica | — |
| P-377 | **A** | B6 amb edició (Tresorer i Administrador); sense, «no trobat» | tresorer |
| P-505 | **A** | El web públic del Meteocat (https://www.meteo.cat/) i l'administrador hi posa la pàgina exacta des dels ajustos | — |
| P-503 | **A** | El responsable i qui té AJ10 (configurar els dies dels avisos): d'inici el Tresorer i l'Administrador | tresorer, junta |
| P-427 | **A** | Gratuïtes de moment: preu 0 i VC-59 apagat | tresorer |
| P-446 | **A** | No compleix el requisit, amb el text «Pendent de confirmar»: en mode d'avís s'inscriu marcada; en mode de bloqueig, no | secretaria |
| P-570 | **A** | Cada indicador té una llista de panells i surt a tots, amb la mateixa xifra | — |
| P-571 | **A** | Un tercer tipus «altres» (places, material, dates) que no passa per la supressió de grups petits | — |
| P-640 | **A** | La definició diu el que compta el servei del mòdul (places ocupades de RN-M02-07, revisions dins dels dies d'avís, totes les dates del calendari dels ajuts) | — |
| P-641 | **A** | Els 12 mesos sencers acabats amb el mes en curs | — |
| P-642 | **A** | Activities.stats com està fet: activitats que comencen dins del període, assistència sense reforços, inscripcions per setmana pel dia que es van fer | — |
| P-643 | **A** | Tot de l'informe per departament del 09: marge de les activitats tancades, ingressos i despeses sense activitat; la suma dona el total de l'informe | tresorer |
| P-644 | **A** | Xifra sola de persones per sota de N: «menys de N»; percentatge amb el numerador per sota de N (també 0): «amagat»; material en ús només per al període en curs | — |
| P-645 | **A** | El llindar d'ocupació baixa el canvien el responsable de cursos i l'administrador | — |
| P-646 | **A** | Un indicador nou al panell general: activitats obertes amb l'ocupació per sota del llindar (recompte d'activitats) | — |
| P-647 | **A** | Amb DB1, qualsevol codi del catàleg; sense DB1, cap; sense registre d'activitat; s'esborra amb el compte | — |
| P-660 | **A** | El període que conté avui: mes, trimestre i any en curs, i els darrers 12 mesos sencers | — |
| P-661 | **A** | L'enllaç porta a la pantalla del mòdul tal com és, sense període | — |
| P-663 | **A** | Només l'administrador, per decisió de la junta | junta |
| P-692 | **A** | S'accepta: el compte ràpid ja ho resol | — |
| P-593 | **A** | Excloure-la amb el motiu «sense còpia emmascarada» fins que el tresorer pugi la còpia | tresorer |
| P-572 | **A** | Des de la fitxa del soci i de «Participants», fins que hi hagi una fitxa de persona a l'administració | — |
| P-610 | **A** | Només MP4 (H.264 i AAC), comprovat pel contingut, amb la mida màxima en un ajust | — |
| P-501 | **A** | Només el nombre de llicències per data i categoria, i on és el llistat; cap nom ni enllaç a l'administració | secretaria |
| P-502 | **A** | Amb compte personal, «La meva llicència»; sense, la pàgina pública de llicències | secretaria |
| P-702 | **A** | Cap sessió fins a confirmar el correu; en confirmar-lo, la pàgina porta a l'entrada amb l'adreça on volia anar | — |
| P-704 | **A** | «Per a mi» o «per a una altra persona», sense límit d'edat per a l'altra, com el formulari d'abans; la secretaria revisa | secretaria |
| P-705 | **A** | Omplir només el que la persona del compte no té; res no se sobreescriu i un document d'una altra persona deixa l'avís | secretaria |
| P-706 | **A** | Consentiment al moment només a l'alta «per a mi»; cap subscripció a posteriori en encendre l'interruptor | — |
| P-703 | **A** | Un avís sota el formulari («cal tenir 14 anys o més»), sense camp; l'edat es comprova a «Fer-se soci» | — |
| P-740 | **A** | Verificació des d'un altre navegador amb contrasenya nova, reenviament a una adreça pendent, purga a les 48 hores i invitació a la persona que ja existeix | — |
| P-722 | **D** | Els enllaços a les botigues de Cluber es queden fins al nivell 2; després, es treuen (opció C) | junta |
| P-724 | **A** | Es manté com a pàgina feta a mà, amb les activitats noves llegides del 02 a sobre | junta |
| P-725 | **C** | Enllaç extern quan l'organitza un tercer; les activitats del club s'inscriuen a la plataforma | junta |
| P-728 | **A** | Adreça i enllaç extern al mapa, sense incrustar res | junta |
| P-729 | **C** | Es manté fins que la junta confirmi les condicions de la subvenció | junta |
| P-730 | **B** | Textos nous a partir dels textos legals de la plataforma, abans d'obrir la web. El club no té gestoria: els valida la junta | junta |
| P-731 | **A** | La del pla: motiu, nom, correu i missatge | junta |
| P-876 | **A** | Cap canvi: la retenció només la veu qui té DB1 i no identifica ningú per si sola | — |
| P-840 | **A** | La font de la plataforma, en negreta, amb els colors, la vora, els espais i la «G» de Google | — |
| P-841 | **A** | La icona user-round-key del joc comú (Lucide), sense la marca de la FIDO | — |
| P-530 | **A** | Un ajust del 06 amb el tipus de la primera llicència, buit fins que la secretaria i el tresorer el triïn; mentre és buit no es crea cap llicència inclosa i la llista ho diu | tresorer, secretaria |
| P-648 | **A** | Un total per sota de la mida mínima també surt «menys de N» | — |
| P-649 | **A** | El zero surt «menys de N» sense amagar res més; si les petites sumen entre 1 i N−1, s'amaga també la visible més petita | — |
| P-760 | **A** | 10 notícies per pàgina, canviable de 5 a 50 a «Ajustos» | secretaria, responsable de la web |
| P-687 | **A** | Pujada de vídeo apagada fins que es pugui treure el lloc de les metadades | — |
| P-680 | **A** | En desar l'esborrany, només es rebutja el que és fora d'esquema; els camps obligatoris buits, en publicar | — |
| P-681 | **A** | Codis en anglès com els camps (none, soft, marine, accent…) i títols per defecte per als blocs antics | — |
| P-682 | **A** | Ara, la secció no s'afegeix; una que hi sigui es mou i se'n canvien les variants, sense tocar els blocs de dins | — |
| P-683 | **A** | El 02 dona a la web el preu (el de qui no és soci si l'activitat hi és oberta; si no, el de soci) i una foto publicable | — |
| P-684 | **A** | L'esborrany tal com és quan arriba l'hora (la pantalla ho avisa) | — |
| P-685 | **A** | Es desa amb «s'hi veuen persones» i sense consentiment: no es publica fins que WP3 la revisa | junta |
| P-686 | **A** | Es conserva l'esborrany pendent; l'última versió es torna a posar amb «Torna a aquesta versió» | — |
| P-688 | **A** | Un tipus més al catàleg, `shared` (número del bloc compartit), que es resol abans de pintar | — |
| P-1042 | **B** | Com ara: el tresorer escriu els 2000 cèntims amb el primer preu de cada tipus, amb nota, data, registre i avís | tresorer |

De la P-730 (textos legals de la web), la P-310 (el botó per reenviar l'alternativa) i la P-229 (el correu d'una devolució) en queda codi: ENC-067 i ENC-070. La resta és com està construït.

**Quatre preguntes** (P-690, P-700, P-701 i P-750) havien perdut la fila en una fusió i només eren al tauler: també es tanquen. La P-690 ja l'havia decidit la 110.

### 5. Les que continuen obertes

Depenen de fora: P-02, P-12, P-24, P-27, P-40, P-42, P-44, P-45, P-47, P-194, P-226, P-233, P-234, P-237, P-291, P-444, P-474, P-721, P-723, P-774 i P-123. També la P-21, la P-25 i la P-29 (Cluber, el domini i el calendari de les remeses), que no tenien cap recomanada, i la P-531.

## Límits

1. El que destrueix dades, mou diners o envia el butlletí continua darrere del seu interruptor, apagat a producció.
2. El propietari autoritza els canvis de regla del pla i de la matriu que calguin per a aquestes respostes, i cap altre.
3. **Si una resposta contradiu una decisió anterior, val l'anterior.** Només passa a la P-531: la 110 (06/12/2026) va dir «cap devolució automàtica» (A) i ara la resposta és B, una proposta de devolució automàtica al tresorer. Es queda la A.
4. **P-1136 i la secretaria.** L'opció C deia de donar AC5 a la secretaria, però AC5 també deixa fer inscripcions presencials, i la [059](059-rols-i-permisos-editables.md) diu que la secretaria no en fa (S-M02-16). S'hi posa un permís nou, només per a les sol·licituds de baixa.
5. El club no té gestoria ([115](115-respostes-del-propietari-del-14-12-2026.md)): els textos legals de la web els valida la junta.

## Qui ha de confirmar les provisionals

| Qui | Preguntes |
|---|---|
| Tresorer | P-101, P-102, P-103, P-122, P-135, P-124, P-128, P-223, P-225, P-136, P-195, P-199, P-210, P-211, P-241, P-242, P-280, P-292, P-303, P-309, P-331, P-332, P-334, P-367, P-360, P-364, P-365, P-377, P-503, P-427, P-643, P-593, P-530, P-1042 |
| Banc | P-103 |
| Informàtica | P-120, P-282, P-303 |
| Secretaria | P-310, P-446, P-501, P-502, P-704, P-705, P-530, P-760 |
| Junta | P-331, P-503, P-663, P-722, P-724, P-725, P-728, P-729, P-730, P-731, P-685 |
| Proveïdor de pagaments | P-364, P-299 |
| Responsable de la web | P-760 |
| Junta (Q-19) | P-117 |

## Conseqüències

- [`pendents.md`](pendents.md): les respostes passen a «Resolts», també vint-i-nou files que ja eren respostes o fetes i s'havien quedat a «Oberts». El [tauler](tauler-preguntes.yml) només conserva les obertes.
- Els encàrrecs [ENC-063 a ENC-078](../funcionalitats/encarrecs.md) porten el codi. L'ENC-062 el fa el PILOT, perquè la sessió de disseny està aturada.

## Font

Missatge escrit del propietari del 23/12/2026:

> Respostes del propietari (23/12/2026, tarda). Registra-les en una sola decisió, a pendents.md i al tauler. La cua no era buida: hi ha respostes del 19/12 que no van arribar mai al repositori i moltes preguntes que només esperaven una confirmació.
>
> 1. LES 12 NOVES: P-1087 A, P-1210 A, P-1211 A, P-1232 B, P-1230 B, P-1224 A, P-1220 A, P-1221 B, P-1222 A, P-1225 A, P-1231 B, P-1233 B.
>
> 2. LES DEL 19/12 QUE ES VAN PERDRE: P-1116 B, P-1117 C, P-1118 B, P-1119 B, P-1132 C (l'avís diu «text provisional», pendent de la junta; el club no té gestoria), P-1133 C, P-1134 A, P-1135 A, P-1136 C (cap devolució automàtica), P-1137 C (sense dades de contacte), P-1138 B.
>
> 3. LES ANTIGUES EN QUÈ LA RECOMANADA NO ÉS EL QUE HI HA CONSTRUÏT. Comprova cada una al codi; si ja és feta, només tanca-la:
> - Pagaments i banc: P-83 B, P-100 B, P-113 C, P-123 C (fes l'ajust; la llista la donarà el banc), P-137 B, P-138 C, P-139 B, P-302 B, P-337 B, P-366 B, P-378 B.
> - Socis i mandats: P-197 B, P-198 B, P-251 C, P-305 B, P-1041 A.
> - Altres: P-245 B, P-531 B, P-592 C, P-691 A (autoritzo la dependència pypdf), P-726 B, P-727 B.
>
> 4. LA RESTA DE PREGUNTES OBERTES amb recomanada: confirmo la recomanada. Si és el que hi ha construït, només es tanquen al registre. Les que havia de respondre el tresorer, la junta o la secretaria queden com a «resposta provisional del propietari» fins que ho confirmin.
> No les tanquis si depenen del banc, de PaynoPain, de la FECDAS, d'informàtica o de fitxers del club: P-02, P-12, P-24, P-27, P-40, P-42, P-44, P-45, P-47, P-194, P-226, P-233, P-234, P-237, P-291, P-444, P-474, P-721, P-723, P-774.
>
> LÍMITS
> - El que destrueix dades, mou diners o envia el butlletí continua darrere del seu interruptor, apagat a producció.
> - Autoritzo els canvis de regla del pla i de la matriu que calguin per a aquestes respostes, i cap altre.
> - Si una resposta contradiu una decisió meva anterior, val la decisió anterior i m'ho dius al resum.
>
> DISSENY: la sessió de disseny està aturada. Fes tu l'ENC-062 i les pantalles que surtin d'aquí, amb els components del sistema de disseny i les captures a 1280 i 390 px mirades.
>
> Orquestra amb subagents, fins a tres carrils, i agrupa les PR en lots. Actualitza el catàleg en acabar. Jo provaré al portàtil mentrestant: no cal que paris. Al resum, digues quines preguntes queden obertes i qui les ha de respondre.
>
> Treballa en bucle només mentre hi hagi feina real sense persones de fora; quan no n'hi hagi, fes una passada de revisió, arregla errors amb un màxim de 3 intents i atura't amb el resum D4.
