# DEMO-ANY-9 · Un any de dades de demostració: el portàtil, la contrasenya curta i la comprovació final

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 01:20 | 60929480 | 2 unitàries noves i 11 amb l'any sencer | [A comprovar] |

**En tres línies:** el portàtil i l'entorn de proves ja carreguen un any de vida del club en lloc del conjunt petit. Tothom hi entra amb una mateixa contrasenya curta, que es tria el primer cop i no surt del portàtil. Els recomptes i els imports del document es comproven sols amb una prova.

## Què s'ha fet
- **`arrenca.ps1`** demana la contrasenya curta el primer cop i la desa a `deploy/proves/local/demo.env`, que no va al repositori. Amb Retorn, val la de sempre. També ensenya els dotze comptes.
- **`entrypoint.sh`** carrega `--conjunt any`, i el correu de la bústia diu com s'hi entra.
- **L'espera** d'arrencada passa de 5 a 15 minuts, i l'script avisa d'entrada si al portàtil li falta la clau dels fitxers.
- **La taula 16.1 sencera** es comprova amb tot l'any carregat, i també el cobrat per mes, el saldo i els marges.
- El nivell oficial dels cursos es posa pel servei del catàleg (ENC-047) i no directament a la base.

## Decisions i perquè
- **La contrasenya curta** l'ha autoritzada el propietari (22/12/2026), només per a local i proves. Producció no llegeix `DEMO_PASSWORD`.
- **L'script no crea la clau que falta:** les claus no es toquen soles. Diu on és la solució a la guia.

## Problemes trobats
- La primera càrrega real va fallar: guardar factures demana `FILE_ENCRYPTION_KEYS`, i les proves automàtiques sempre en tenen una. Un portàtil preparat abans del 24/11/2026 pot no tenir-la.
- La càrrega pot passar dels 5 minuts que esperava l'script en un portàtil lent.
- La verificació completa va trobar que les dades d'activitats importaven el mòdul del marge, i el 02 no ho pot fer. Ara les activitats les tanca el mòdul del marge, com a l'app. El resultat és el mateix: les proves de l'any sencer donen els mateixos imports.

## Com se sap que funciona
- **Càrrega real, amb l'ordre:** 2.341 fets en 2 min 16 s amb la configuració de desenvolupament i en 2 min 9 s amb la del portàtil i una contrasenya curta. Els 68 comptes hi entren. Una segona càrrega es refusa.
- **Al navegador:** els dotze càrrecs entren amb contrasenya i doble factor. Mirats l'inici de cada un, la llista de socis, les activitats, el calendari d'ajuts, una sortida feta, un curs, l'inventari, el quadre de la junta, la web i l'àrea d'un soci, a 1280 i 390 px. Cap error ni cap pantalla més ampla que el mòbil.
- **No comprovat:** l'arrencada sencera amb Docker en un portàtil de 4 GB.

## Diferències amb el document
Quan una dada no encaixa amb una regla de l'app, mana l'app.

- D:/CRIS/tmp/dades-demo-any-cris.md no hi era: s ha fet servir la còpia adjunta al xat, sencera.
- 3.2 a 3.6 i 9 (PR 3): ni la fitxa del catàleg ni l'activitat tenen cap camp per a la imatge o el cartell: no s'han carregat (les fotos ambientals tampoc: són darrere d'un interruptor apagat).
- 3.3: un lloc només té notes internes: la zona, el nivell habitual i la nota pública hi van juntes.
- 3.6: les places per defecte surten dels cursos de l'apartat 9; Introtec, nocturn i IN1E, 6 (el document no les diu). L'IN1E queda inactiu amb preu 0.
- 3.6: el preu d'una classe de reforç és 0 € als cursos (el document no en diu cap i, sense preu, l'app no deixa programar el reforç de la 142).
- 3.6: el B1E i el bateig queden oberts a no socis amb el mateix preu, perquè la G09 (F09) i les G01 a G05 s'hi inscriuen.
- 9: l'ajust VC-46 passa de «bloqueig» a «avís» l'1/09/2025: els cursos de gener (C03 i C12) es publiquen abans que l'instructor tingui la llicència de l'any vinent.
- 9: un preu diferent del de la fitxa (C03 i C12, 475 €) porta la nota que l'app exigeix, amb el text de la taula 3.6.
- 9: l'app no té preu de simpatitzant (C11, 190 €): només soci i no soci. Cap alumne del C11 no és simpatitzant.
- 9: «Fet» (C06, C07 i C08) es registra com a «apte», amb certificat de l'especialitat: l'app només té «apte» i «no apte».
- 9.1: qui falta a una pràctica no hi té avaluació (143 el 15/11/2025, 151 el 25/04 i el 16/05/2026), encara que el document digui «Assolit per a tothom».
- 9.1: la 142 (C09) queda com a «no apta» amb el motiu «Pendent de reforç» i la proposta d'una classe oberta; el resultat es pot canviar mentre no hi hagi certificat.
- 9.1: els tràmits es marquen «tramitats» 7 dies després del curs i «fets» als 15; els de C09 queden tramitats.
- 8.2 i 9.1: la llicència inclosa dels B1E la crea l'app en emetre el certificat, només als aptes: 30/11/2025 (141, 142, 144 i 145) i 21/06/2026 (149, 150, 152 i 153). El document la posa el 10/10/2025 i el 08/04/2026, també al 143 i al 151, que no són aptes.
- 9: amb compte propi, cada alumne s'inscriu ell mateix; qui no en té (G02 a G05 i G12), presencialment per `cursos-demo`, i paga amb un enllaç de convidat.
- Web 14: les fotos de la web i de les notícies es carreguen, però no es veuen a la web pública: `website.public_images_enabled` és apagat i la P-1130 (fotos a la web de la demo) espera el propietari.
- Web 14.1: les notícies no tenen «destacada»; la del curs B3E queda publicada.
- Web 14.2 i 14.3: el butlletí i el formulari de contacte són apagats d'inici (P-42, P-486); el conjunt «any» els encén i dona els missatges de contacte al Responsable de comunicació, perquè es puguin provar.
- Web 14.3: un missatge de contacte no té l'estat «Llegit»; el de Clara Noguera queda tancat («Contestat per telèfon»), i així els nous són els dos que diu l'avís de 14.4.
- Web 14.4: els avisos de les revisions de material no s'hi escriuen perquè ja els crea la tasca diària del material («Hi ha material per revisar»); el recordatori de F01, només si l'app no l'ha enviat.
- 10.4: cap cartell carregat: l'activitat no té cap camp per a la imatge (com als cursos).
- 10.1: «Fira de Cornellà» i «Barcelona» no són a la taula 3.3: es creen com a llocs, sense notes.
- 10.1 i 11: la jornada inclusiva (J02) i la jornada oberta (F12) no tenen departament al document: van a «Sortides / Trobades». La J01, a «Comunicació / Fires».
- 10.1: les activitats amb nivell demanen llicència en mode «avís», que és el que l'app porta d'inici; no en bloqueja cap.
- 10.2: el 112 (S11) i el 104 (S20) s'inscriuen darrere del que tanca la llista: el document no en diu el dia. El 104 és el tresorer i es decideix ell mateix la devolució: és l'únic rol que ho pot fer.
- 10.2 (S09): el 119 i la 117 queden «en llista d'espera» amb la sortida tancada: l'app no en buida la llista.
- 10.2 (J01): l'activitat dura tres dies i l'app hi guarda una sola marca d'assistència per persona.
- 11: el document no diu quan es publiquen: 12 dies abans de la càrrega. Els pendents de pagar s'hi inscriuen a D−1 i amb el termini màxim (240 hores), perquè no caduquin de seguida.
- 11: les sessions de F06, F09 i F10 copien l'horari i el lloc dels cursos iguals de l'apartat 9; F11, una immersió de 20:00 a 22:00 a Palamós. El document no en diu l'instructor: Núria Coll (F06 i F09) i David Rius (F10 i F11).
- 13.1 i 16.3: el cost de les llicències tramitades no és a cap taula de despeses: hi entra una factura per mes (`PROVA-FED-AAAA-MM`) d'un proveïdor i una categoria nous, «Federació de busseig (prova)» i «Llicències de la federació». A l'app hi ha, per tant, més de 50 despeses.
- 13.2: totes les factures porten adjunt el mateix PDF d'una pàgina («Document de prova»): sense factura, l'app no deixa tancar l'activitat. Cap despesa porta comprovant del banc.
- 13.2: l'IVA «exempt» és 0 €: l'app no distingeix exempt de zero.
- 13.3: un ingrés no té concepte, només pagador: el text del document va al pagador.
- 13.4: les dates de detecció i preparació, l'import demanat a J3 (1.500 €), el motiu de la denegació i els noms dels documents de J2 no són al document: són inventats.
- 13.4 (J1): l'app no deixa presentar una sol·licitud amb un document per fer: el certificat bancari pendent és un requeriment que obre el club el 10/06/2026, amb el termini de la justificació.
- 13.6: l'app no tanca un exercici sencer, sinó períodes d'un mes: els quatre del 2025 queden tancats el 31/01/2026 i els dotze del 2026, oberts.
- 13.6: les liquidacions de targeta i Bizum són setmanals i sense comissió (el document no en compta cap); el proveïdor descompta del banc les devolucions de cobraments ja abonats.
- 16.2 i 16.3: l'app cobra 28.494,00 € i el saldo final és de 21.541,00 €, 35,00 € menys que el document: el soci 154 és exempt de quota per edat el 2026 (Q-002). A l'app el saldo és banc, caixa i el que el proveïdor encara no ha abonat (les targetes del desembre no arriben al banc fins que el tresorer casa la liquidació), i hi ha a part els diners que el document deixa fora: el suplement del 146, el carnet físic del 135 i les inscripcions futures.
- 3.5: el rang d'un nivell és únic a tota la llista: els de la FECDAS són 10, 20… 60 i els de PADI, 11, 21 i 31 (el document en repeteix els números).
- 3.7: la llicència inclosa als cursos la tria `tresorer-demo`: l'administrador no té aquest permís.
- 4: el consentiment d'imatges i les polítiques dels importats porten la data de l'1/09/2025.
- 8.1: les titulacions que només diuen l'any queden amb l'1 de gener; la de la secretària (106) la verifica l'administrador, perquè ningú no pot verificar la seva.
- 5: les quotes «Anterior a l'any de demostració» són només la data d'última renovació dels importats: cap càrrec ni cap moviment.
- 5: l'app cobra quota a partir dels 15 anys: el 154 (Lluc, nascut el 2014) és exempt i no paga els 35 € de 03/2026. Quotes de 03/2026: 755 € en lloc de 790 €; total de l'any: 5.730 € en lloc de 5.765 €.
- 5 i 3: l'app genera la quota 15 dies abans; per tenir-la 30 dies abans, com diu el document, el tresorer canvia els ajustos dels recordatoris (−30) i de l'avís de renovació (2 mesos) l'1/09/2025.
- 5.2: una remesa cobra tots els rebuts el mateix dia: n'hi ha una per dia de cobrament de la taula 5 (26, amb el reintent del 131), i no 13. Els rebuts i els totals de cada mes són els del document.
- 5.2: l'app demana 14 dies d'avís previ, no 5: les remeses es generen 14 dies abans, i el mandat del 103 se signa el 03/09/2025 perquè hi càpiga la del 18/09.
- 6.1: l'app posa com a data d'alta el dia de l'aprovació: s'aproven el dia de l'alta i no l'endemà de la sol·licitud. La primera quota es paga el mateix dia.
- 6.1: els números van per ordre d'aprovació: el 154 s'aprova l'01/04/2026, després del 153, i aquesta és la seva data d'alta (el document diu 26/03/2026).
- 6.1 i 6.3: el formulari web no admet passaports (Q-017): entren com a DNI i la secretaria en corregeix el tipus el mateix dia.
- 6.2: el carnet físic del 135 té un preu inventat de 5,00 € (l'app no l'ofereix sense preu). No surt a la taula 16.2: suma 5,00 € al cobrat de 05/2026 i al saldo final de 16.3.
- 6.2: el 128 va importat amb una adreça i un telèfon antics, inventats, perquè la correcció del 02/02/2026 deixi els de la taula 4.
- 6.3: Olga Cot (304) no és una persona a l'app: és la representant escrita a la sol·licitud de la seva filla.
- 8.2: la llicència de 365 dies compta el primer dia: la del 148 caduca el 10/03/2027 i la del 156, el 08/09/2027 (el document diu l'endemà).
- 5: el suplement del 146 (18/05/2026) és de 55,00 €, la diferència entre les dues quotes. La taula 16.2 no el compta: suma 55,00 € al cobrat de 05/2026 i al saldo final de 16.3.
- 12.1: la «talla» dels ploms («joc 6 kg») va a la nota de la peça: el tipus Ploms no porta talla a l'app.
- 12.1: la PLO-06 es dona de baixa el dia de la càrrega de l'inventari (01/09/2025): el document no en diu la data.
- 12.2: la REG-06 queda amb la propera revisió de la taula (20/11/2027) des de la revisió del 2025, i al taller des del 18/11/2026, que és quan hi van anar les altres. La revisió del 18/11/2026 no porta cost: el document només en dona el total de la factura.
- 12.2: l'AMP-04 és al taller amb una revisió de tipus «una altra»: el document no en diu el motiu.
- 12.3: un lot es lliura i es torna a cada sessió de pràctica (C01 i C04, 360 assignacions). El 143 i el 151 no van a tres d'aquestes sessions: aquell dia el seu lot consta com a «no s'ha fet servir».
- 12.3: NEO-06 i ORD-02 són a nom de la 132 a la S29, i no a la S28 (hi té plaça a totes dues, el mateix dia): l'app no deixa tancar una activitat amb material sense tornar, i la S28 és «Tancada» i la S29, «Feta».
- 12.3: el lloguer té un cost per al club (22 € per persona), que l'app suma al marge: el de S12 i el de S21 surten 44 € per sota de l'apartat 16.4. Cap càrrec al soci: l'interruptor del lloguer és apagat.
- 12.3: l'«equip propi» es desa com a resposta de la inscripció («porto el meu») a totes les immersions fetes, amb el material típic; per a qui té lot o lloguer, cap resposta.
- 12.3: una plantilla de material típic és d'una fitxa o d'un tipus de sortida: «piscina» va al bateig, i «mar», a B1E, B2E, B3E, reciclatge, nocturn, i a les sortides d'immersió, de sèniors i de medi ambient.
- 12 i 14.4: l'avís diari de revisions de material només s'executa el dia de la càrrega, perquè el responsable en trobi un sense llegir.

## Evidències
- Sortida de proves · commit 60929480 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/expenses/tests/test_demo_year_09.py
  11 passed in 209.24s
  ```
- [Quadre de la junta](captures/2026-12-23_0113_DEMO-ANY-9_quadre-1280.png) · [al mòbil](captures/2026-12-23_0113_DEMO-ANY-9_quadre-390.png)
- [Inici del tresorer](captures/2026-12-23_0113_DEMO-ANY-9_inici-tresorer-1280.png) · [al mòbil](captures/2026-12-23_0113_DEMO-ANY-9_inici-tresorer-390.png)
- [Llista de socis](captures/2026-12-23_0113_DEMO-ANY-9_socis-1280.png)
- [Activitats](captures/2026-12-23_0113_DEMO-ANY-9_activitats-1280.png) · [al mòbil](captures/2026-12-23_0113_DEMO-ANY-9_activitats-390.png)
- [Una sortida feta](captures/2026-12-23_0113_DEMO-ANY-9_sortida-1280.png) · [un curs](captures/2026-12-23_0113_DEMO-ANY-9_curs-1280.png)
