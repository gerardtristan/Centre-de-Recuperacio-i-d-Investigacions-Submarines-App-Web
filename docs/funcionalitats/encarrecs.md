# Encàrrecs per a les sessions de codi

Feina que surt de les [mancances](mancances.md) i que alguna sessió ha de fer. La sessió CATÀLEG només els escriu: qui en pren un l'apunta a l'estat del seu mòdul ([`docs/estat/`](../estat/README.md)) amb el número ENC i, en acabar, se'n marca aquí la PR.

**Per a tots els encàrrecs:**
- Res no s'encén a producció ni toca diners o dades reals: es prova amb dades inventades i amb el proveïdor i el banc de proves (decisió 092). Una funció que encara espera una resposta es construeix darrere d'un interruptor apagat (D2).
- Es fa amb les regles que ja són al [pla](../planning.md): si n'hi falta una, no es decideix a la PR; s'obre la pregunta al [tauler](../decisions/tauler-preguntes.yml).
- Definició de fet de `CLAUDE.md`: proves, `pytest -m e2e` en verd, captures a 1280 i 390 px, només components del [sistema de disseny](../design-system.md), entrada al diari de construcció i, si hi ha una prova e2e nova, la seva línia a `.claude/hooks/e2e_map.py`.
- Una entrada nova del menú d'administració, a `apps/accounts/navigation.py` (el menú és de DISSENY: canvi mínim i avisar-la).

| ENC | Per a | Prioritat | Què | Espera | PR |
|---|---|---|---|---|---|
| [ENC-001](#enc-001) | PILOT | Bloqueja deixar Cluber | Pantalla per llançar la importació final de Cluber | — | fet a la #894 |
| [ENC-002](#enc-002) | PILOT | Bloqueja deixar Cluber | Devolucions i propostes de devolució | — (P-229 = A i P-251 = C, fetes a l'[ENC-070](#enc-070)) | fet a la #895 i #905 |
| [ENC-003](#enc-003) | DISSENY | Important | Component i wireframe de la safata d'avisos | — (P-1200 = A, 19/12/2026) | fet a la #885 |
| [ENC-004](#enc-004) | PILOT | Important | Safata d'avisos i els quatre avisos que l'esperen | — (P-1200 = A; ENC-003 fet a la #885) | fet: (a) #921 · (b) #923 · menú, #922 |
| [ENC-005](#enc-005) | PILOT | Important | Llista d'espera, acceptar una plaça oferta i cancel·lar en nom del participant | — (P-1136 = C: [ENC-076](#enc-076)) | fet a la #918 |
| [ENC-006](#enc-006) | PILOT | Important | Pantalles del material (03) | — | fet a la #910 (a), #913 (b), #915 (c) i #916 (d) |
| [ENC-007](#enc-007) | PILOT | Important | Cancel·lar una llicència | — | fet a la #912 |
| [ENC-008](#enc-008) | PILOT | Important | Dades inicials de les llicències (T-M06-21) | — (P-1201 = A: la llicència d'un dia, apagada) | fet a la #911 |
| [ENC-009](#enc-009) | PILOT | Important | Pantalles del 09 que falten (primer, els proveïdors: sense, no es pot desar cap despesa) | — | fet: (a) #889 · (a3) #901 · (a2) #908 · (b) #920 · (c) #925 · (d) #929 · (e) #932 · (f) #934 |
| [ENC-010](#enc-010) | PILOT | Millora | Posar al dia documents desfasats (portes del nivell 2, P-691, comentaris) | — | fet a la #931 |
| [ENC-011](#enc-011) | PILOT | Important | Les llicències del 06 a l'exportació i l'esborrat RGPD | — | fet a la #898 |
| [ENC-012](#enc-012) | PILOT | Important | Pantalla del pas dels registres de llicència del 01 al 06 | — | fet a la #927 |
| [ENC-013](#enc-013) | PILOT | Important | Inscripció presencial d'una persona que ja existeix | — (P-1203 = A, decisió 123) | fet a la #914 |
| [ENC-014](#enc-014) | PILOT | Important | Quatre comptadors per a la cua de feina de l'Inici d'administració (#881) | — | fet a la #887, #890 i #892 |
| [ENC-015](#enc-015) | PILOT | Millora | Comptador de «candidats a impagat» per a la cua de feina del tresorer | — | fet a la #935 (a la cua des de la #943) |
| [ENC-016](#enc-016) | PILOT | Important | Un soci impagat no compta com a soci per al preu ni per als correus de soci (error) | — | fet a la #904 |
| [ENC-017](#enc-017) | PILOT | Important | Corregir un pagament registrat a mà, anul·lant-lo amb motiu | — (P-333 = A i P-1087 = A; encendre-ho espera el sí) | fet a la #953 (apagat) |
| [ENC-018](#enc-018) | PILOT | Important | Textos de tots els correus editables des de l'app | — (P-383 = B) | fet: (a) #954 · (b) #955 · (c) #1035 i #1036 · (d) #956 · (e) #1039 |
| [ENC-019](#enc-019) | PILOT | Important | Protocol de menors i dades del representant | — | fet a la #938 (el que en surt, ENC-024 i ENC-025, també fet) |
| [ENC-020](#enc-020) | PILOT | Millora | Guies de cada responsable amb els noms reals dels botons | — (falta que les llegeixi cada responsable) | fet a la #999 |
| [ENC-021](#enc-021) | PILOT | Important | El material (03), els ajuts (09) i la facturació a l'exportació i l'esborrat RGPD | — | fet a la #936 |
| [ENC-022](#enc-022) | PILOT | Important | Tarifes de lloguer dels centres i plantilles de material típic (03) | — | fet a la #928 (a) i #930 (b) |
| [ENC-023](#enc-023) | PILOT | Important | Obrir el PDF d'una factura d'una persona esborrada, amb M13, motiu i registre | — (P-1045 = B; la facturació continua apagada) | fet a la #957 |
| [ENC-024](#enc-024) | PILOT | Important | Fotos on surten menors: consentiment registrat de cada persona | — (P-1050 = B; les fotos de la web continuen apagades) | fet a la #958 |
| [ENC-025](#enc-025) | PILOT | Important | Un convidat menor de 14 anys s'inscriu al taulell, amb el representant | — (P-1052 = B) | fet: (a) #959 · (b) #960 |
| [ENC-026](#enc-026) | PILOT | Millora | Avisos que no arriben: homologacions, textos legals i canvis de diners | — (P-1070 = A i P-1071 = B) | fet a la #951 |
| [ENC-027](#enc-027) | PILOT | Millora | Enllaç al pagament a mà des dels participants i les llicències | — | fet a la #967 |
| [ENC-028](#enc-028) | PILOT | Millora | Una sola llista de llicències per confirmar | — | fet: (a) #947 · la llista única, #968 i #969 |
| [ENC-029](#enc-029) | PILOT i DISSENY | Millora | Cues de feina que falten a l'Inici d'administració | — | en part: DISSENY, #943 i #944 · PILOT, #970 |
| [ENC-030](#enc-030) | PILOT | Millora | Web: subscriptors, adreça i títol d'una pàgina, blocs que no es pinten i avís si falla una publicació | — (fora de l'encàrrec: P-42; P-682 = A; P-691 = A, a l'[ENC-065](#enc-065)) | fet: (d) #971 · (b) #972 · (c) #973 · (a) #974 |
| [ENC-031](#enc-031) | PILOT | Millora | Qui pot obrir les pantalles en construcció | — | fet a la #952 |
| [ENC-032](#enc-032) | PILOT | Millora | Permisos sense funció i esdeveniments sense receptor (sense canviar la matriu) | — (la resta, a l'[ENC-055](#enc-055)) | fet: (a) #975 · (b) #976 · (c) #977 · (d) #978 · comentaris, #1002 · la resta, #1026 |
| [ENC-033](#enc-033) | PILOT | Millora | Tornar a demanar cada dia les factures fallides | — (la facturació continua apagada: P-02 i P-47) | fet a la #966 |
| [ENC-034](#enc-034) | PILOT | Millora | Carregar l'inventari del club des d'un fitxer, i poder-ho desfer | — | fet: (a) #982 i #983 · (b) #989 |
| [ENC-035](#enc-035) | PILOT | Millora | Avisos de marge baix i d'ajuts, a la safata | — | fet: (a) #984 · (b) #985 |
| [ENC-036](#enc-036) | PILOT | Millora | Material típic d'una activitat concreta | — (P-1072 = C: [ENC-056](#enc-056)) | fet a la #986 |
| [ENC-037](#enc-037) | PILOT | Millora | Avís si la justificació d'un ajut no porta cap despesa | — (P-1084 = A) | fet a la #987 |
| [ENC-038](#enc-038) | PILOT | Millora | Noms en català al registre d'activitat i textos petits | — | fet a la #988 |
| [ENC-039](#enc-039) | PILOT | Millora | Pantalla dels tipus de material | — (P-1085 = A) | fet a la #990 |
| [ENC-040](#enc-040) | PILOT | Millora | Butlletí: el consentiment retirat, el canvi de correu i la preferència | — (la resta, a l'[ENC-058](#enc-058)) | fet: (a) #991 · (b) #992 · la resta, #1032 |
| [ENC-041](#enc-041) | PILOT | Millora | Passat el termini legal, destruir el PDF de les factures d'una persona esborrada | — (P-1074 = A; encendre-ho espera el sí escrit del propietari) | fet a la #993 (apagat) |
| [ENC-042](#enc-042) | PILOT | Millora | Quant de temps es guarden el titular i l'IBAN d'un mandat que ja no val | — (P-1077 = A: [ENC-053](#enc-053)) | fet: la pregunta, #994 · la destrucció, #1041 (apagada) |
| [ENC-043](#enc-043) | PILOT | Millora | Retirar el consentiment d'imatges des de la fitxa del soci | — | fet a la #995 |
| [ENC-044](#enc-044) | PILOT | Millora | Registre d'activitat amb camps, llistes i imports llegibles, i tipus de material desactivats | — (P-1086 = A: [ENC-051](#enc-051)) | fet a la #1000 |
| [ENC-045](#enc-045) | PILOT | Millora | Enllaços que faltaven, textos equivocats, agències de titulació i la llicència que algú ja té | — | fet a la #1001 |
| [ENC-046](#enc-046) | PILOT | Millora | Un nom en català per a cada acció del registre d'activitat | — | fet a la #1002 |
| [ENC-047](#enc-047) | PILOT | Important | El nivell oficial que es tramita, a la fitxa del catàleg | — | fet a la #1003 |
| [ENC-048](#enc-048) | PILOT | Millora | Enllaços que només surten amb el permís i l'import a l'avís d'una despesa anul·lada | — | fet a la #1015 |
| [ENC-049](#enc-049) | PILOT | Millora | Dos textos: l'ajust general de requisits a la fitxa del catàleg i «Descarrega el CSV» | — | fet a la #1018 |
| [ENC-050](#enc-050) | PILOT | Millora | Els últims camps en anglès del registre d'activitat i un codi intern a la remesa | — | fet a la #1020 |
| [ENC-051](#enc-051) | PILOT | Important | Tancar una factura fallida que no s'emetrà | — | fet a la #1025 |
| [ENC-052](#enc-052) | PILOT | Millora | Passat el termini legal, el nom i el NIF de proveïdors i clients que són persones, per una referència | — | fet a la #1040 (apagat; errors, #1050). Per encendre-ho: el sí escrit del propietari (la resta, a l'[ENC-064](#enc-064), l'[ENC-101](#enc-101) i l'[ENC-113](#enc-113)) |
| [ENC-053](#enc-053) | PILOT | Millora | Passat el termini legal, destruir l'IBAN i el titular d'un mandat que ja no val | — | fet a la #1041 (apagat; errors, #1050). Per encendre-ho: la confirmació del banc i el sí escrit del propietari |
| [ENC-054](#enc-054) | PILOT | Important | L'autorització del representant per a cada activitat | — (P-1220 = A; P-1221 = B, a l'[ENC-074](#enc-074)) | fet a la #1030 (un detall, #1045) |
| [ENC-055](#enc-055) | PILOT | Important | Participants amb AC8, AC17 fora de la matriu i la RN-M03-21 corregida | — | fet a la #1026 |
| [ENC-056](#enc-056) | PILOT | Millora | Tornar a calcular el cost de material previst d'una activitat | — (P-1231 = B, a l'[ENC-074](#enc-074)) | fet a la #1031 (errors, #1037 i #1045) |
| [ENC-057](#enc-057) | PILOT | Important | La web sense codis interns, i amb les fotos del club a la demo | — | fet a la #1027 |
| [ENC-058](#enc-058) | PILOT | Important | El butlletí i el que ha triat cada persona | — (P-1230 = B i P-1233 = B, a l'[ENC-066](#enc-066)) | fet a la #1032 (apagat; un error, #1045) |
| [ENC-059](#enc-059) | PILOT | Millora | «Marca-ho tot com a llegit» als avisos | — | fet a la #1028 |
| [ENC-060](#enc-060) | PILOT | Millora | Proves que fallen a vegades | — | fet a la #1049 |
| [ENC-061](#enc-061) | PILOT | Important | La baixa d'un soci revoca el seu mandat | — | fet a la #1044 (el text del correu, #1046) |
| [ENC-062](#enc-062) | PILOT | Millora | El §6.36 del sistema de disseny, al dia amb «Marca-ho tot com a llegit» | — | fet a la #1066 |
| [ENC-063](#enc-063) | PILOT | Important | L'esborrat d'una persona neteja els motius lliures i s'espera si té una llicència en tràmit | — (P-1138 = B, P-1222 = A, P-1041 = A) | fet a la #1055 |
| [ENC-064](#enc-064) | PILOT | Millora | Les destruccions arriben al registre d'activitat i als documents, i els ajuts compten des que es tanquen | — (P-1210 = A, P-1211 = A, P-1232 = B) | fet a la #1056 i #1057 |
| [ENC-065](#enc-065) | PILOT | Important | Els PDF de la web, sense metadades | — (P-691 = A, amb la dependència `pypdf`) | fet a la #1061 |
| [ENC-066](#enc-066) | PILOT | Millora | Butlletí: un avís a qui l'hi aturen, i les preferències antigues a la pantalla d'enviar | — (P-1230 = B, P-1233 = B) | fet a la #1064 |
| [ENC-067](#enc-067) | PILOT | Important | Textos provisionals de la web: avís legal, galetes, formació i la revista | — (P-1132 = C, P-730 = B, P-726 = B, P-727 = B) | fet a la #1065 |
| [ENC-068](#enc-068) | PILOT | Important | Conciliació: referències amb qualsevol prefix, línies desfetes, motiu en casar a mà i liquidacions només amb la seva línia | — (P-100 = B, P-113 = C, P-337 = B, P-366 = B) | fet a la #1058 |
| [ENC-069](#enc-069) | PILOT | Important | Una targeta deixada a mitges i les transferències | — (P-83 = B, P-137 = B, P-138 = C, P-139 = B) | fet a la #1062 |
| [ENC-070](#enc-070) | PILOT | Important | Notificacions sense intent, devolucions i pagaments anul·lats: que algú se n'assabenti | — (P-378 = B, P-251 = C, P-1087 = A, P-310 = A, P-229 = A i RN-M05b-17) | fet a la #1067 i #1068 |
| [ENC-071](#enc-071) | PILOT | Important | Targeta guardada: avís abans de cobrar i esborrat el dia de la baixa | — (P-302 = B, P-1224 = A) | fet a la #1073 |
| [ENC-072](#enc-072) | PILOT | Important | Mandats: triar i signar en un sol pas, invitació amb activació i estat del mandat al llistat | — (P-197 = B, P-198 = B, P-305 = B) | fet a la #1074 |
| [ENC-073](#enc-073) | PILOT | Millora | Un avís quan un esdeveniment intern esgota els reintents | — (P-245 = B) | fet a la #1066 |
| [ENC-074](#enc-074) | PILOT | Important | Cursos amb sessió, autoritzacions que es poden desfer i cost antic per dates o lloc | — (P-1116 = B, P-1221 = B, P-1231 = B) | fet a la #1059 |
| [ENC-075](#enc-075) | PILOT | Important | Titulacions declarades: retirar, rebutjar i apagar | — (P-1117 = C) | fet a la #1063 |
| [ENC-076](#enc-076) | PILOT | Important | Pantalla «Sol·licituds de baixa» d'una activitat | — (P-1136 = C, sense cap devolució automàtica) | fet a la #1069 i #1070 |
| [ENC-077](#enc-077) | PILOT | Important | La fitxa resumida d'un participant, per a qui porta l'activitat, i el llistat de persones sense administració | — (P-1137 = C, P-1118 = B) | fet a la #1071 |
| [ENC-078](#enc-078) | PILOT | Millora | Adjunts de medi ambient abans de la sortida, i el servei de mapes com a ajust | — (P-1133 = C, P-1119 = B) | fet a la #1075 |
| [ENC-079](#enc-079) | PILOT | Millora | Les proves de migració deixen la base de proves sense les dades sembrades | — | fet a la #1076 |
| [ENC-080](#enc-080) | PILOT | Important | Revisió dels lots Q i R: errors petits de «Per fer ara», les despeses, el missatge als inscrits i les remeses | — (P-137 = B) | fet a la #1077 |
| [ENC-081](#enc-081) | PILOT | Important | Anul·lar una remesa, amb motiu | — (L-M05b-04) | fet a la #1080 |
| [ENC-084](#enc-084) | PILOT | Important | Tancar econòmicament una activitat cancel·lada amb despeses, amb la factura de cancel·lació del centre | — | fet a la #1083 |
| [ENC-085](#enc-085) | PILOT | Millora | Sis casos límit petits dels ajuts i de la facturació | — | fet a la #1084 |
| [ENC-082](#enc-082) | PILOT | Important | Una quota que és en una remesa no s'anul·la mentre és al banc | — (L-M05b-07, RN-M05b-22, RN-M01-20) | fet a la #1081 |
| [ENC-083](#enc-083) | PILOT | Important | Casos límit de les activitats: les places ocupades, l'avís quan canvia una activitat i l'enllaç al butlletí | — | fet a la #1082 |
| [ENC-086](#enc-086) | PILOT | Important | Una peça de baixa, en revisió o amb la revisió vençuda surt marcada i no es lliura | — (CA-M03-12, RN-M03-03) | fet a la #1086 |
| [ENC-090](#enc-090) | PILOT | Millora | Detalls de criteris: el punt de la checklist per obrir inscripcions, l'intent rebutjat als ajuts al registre i tres textos que no deien la veritat | — (CA-M02-36, CA-M09A-13) | fet a la #1090 |
| [ENC-087](#enc-087) | PILOT | Important | El tresorer rep l'avís quan una activitat té un preu diferent de l'estàndard | — (RN-M02-06, RN-M02-41, CA-M02-02) | fet a la #1087 |
| [ENC-088](#enc-088) | PILOT | Important | Els ingressos directes d'una activitat (reforços, patrocinis i lloguer cobrat) al seu marge, i un ajut mai a una activitat | — | fet a la #1088 |
| [ENC-089](#enc-089) | PILOT | Important | «Recalcula el marge» d'un període reobert, amb els moviments tardans, i les anul·lacions a l'ajust posterior | — | fet a la #1089 |
| [ENC-092](#enc-092) | PILOT | Important | Una inscripció o un pagament que arriben mentre es cancel·la l'activitat | — (RN-M02-07, RN-M02-13, RN-M02-37) | fet a la #1092 |
| [ENC-091](#enc-091) | PILOT | Important | Cap cobrament automàtic no torna a cobrar una quota que potser ja s'ha pagat, i una remesa anul·lada no deixa avisos per enviar | — (P-392, RN-M05b-04, 10 i 31, L-M05b-04) | fet a la #1091 |
| [ENC-093](#enc-093) | PILOT | Important | Una sortida cancel·lada amb la factura arribada quan el seu període ja és tancat, a la llista de control del següent | — | fet a la #1093 |
| [ENC-094](#enc-094) | PILOT | Important | «Ajustos posteriors» a l'informe per departament: el que entra per a una activitat ja tancada | — | fet a la #1095 |
| [ENC-096](#enc-096) | PILOT | Important | Lligar una factura o un ingrés tardà a una activitat ja tancada, amb confirmació | — | fet a la #1097 |
| [ENC-095](#enc-095) | PILOT | Important | Canviar les dates d'una activitat mou també els dies reservats del seu material, i cancel·lar-la no trepitja un lliurament | — (RN-M03-02, 08 i 20) | fet a la #1096 |
| [ENC-097](#enc-097) | PILOT | Important | En cancel·lar un curs o una inscripció, els càrrecs de les classes de reforç també s'anul·len o es proposen per tornar | — (RN-M02-12, 13, 15 i 37; P-1253) | fet a la #1098 |
| [ENC-098](#enc-098) | PILOT | Millora | Cap ingrés amb data futura, i cada acció d'un ajut sense permís queda al registre | — (P-224, CA-M09A-13) | fet a la #1101 |
| [ENC-099](#enc-099) | PILOT | Important | La devolució d'una llicència cancel·lada proposa el que queda per tornar, i un pagament desfet s'explica | — (CA-M06-13) | fet a la #1102 |
| [ENC-100](#enc-100) | PILOT | Bloqueja deixar Cluber | Un sol NIF del club a tot arreu: G61454070 | — (P-1243 = B, P-940) | fet a la #1106 |
| [ENC-101](#enc-101) | PILOT | Important | Passat el termini legal, els motius dels registres econòmics, el concepte de l'extracte i el pagador perden el nom (apagat) | — (P-1234 = C, P-1235 = A) | fet a la #1112 i #1113 |
| [ENC-102](#enc-102) | PILOT | Important | Un càrrec amb un pagament per revisar no es pot tornar a pagar | — (P-1249 = A) | fet a la #1114 |
| [ENC-103](#enc-103) | PILOT | Important | Un càrrec que torna a «pendent» quan la inscripció o la llicència ja és cancel·lada, i l'avís en desfer una transferència | — (P-1258 = A, P-1242 = A) | fet a la #1115 |
| [ENC-104](#enc-104) | PILOT | Important | El tresorer anul·la un reforç que no es paga | — (P-1256 = A) | fet a la #1116 |
| [ENC-105](#enc-105) | PILOT | Millora | El material segueix les dates i les sessions, i una peça lliurada compta «en ús» | — (P-1254 = A, P-1255 = A, P-1257 = A) | fet a la #1110 |
| [ENC-106](#enc-106) | PILOT | Important | Proposta de devolució d'un lloguer pagat quan es cancel·la (apagat) | — (P-531 = B) | fet a la #1117 |
| [ENC-107](#enc-107) | PILOT | Millora | La justificació d'un ajut admet despeses dels departaments que n'han rebut diners | — (P-1247 = A) | fet a la #1108 |
| [ENC-108](#enc-108) | PILOT | Millora | Acabar i tornar a obrir un projecte de medi ambient | — (P-1248 = A) | fet a la #1109 |
| [ENC-109](#enc-109) | PILOT | Millora | Les activitats fetes de períodes anteriors sense tancar, a la llista de control | — (P-1250 = B) | fet a la #1107 |
| [ENC-110](#enc-110) | PILOT | Important | Amb dues peticions de reforç, l'alumne només deu la que ja ha començat | — (P-1253 = A) | fet a la #1118 |
| [ENC-111](#enc-111) | PILOT | Millora | Errors petits de la revisió del lot W | — (P-1257 = A, P-1247 = A i P-1248 = A) | fet a la #1118 |
| [ENC-112](#enc-112) | PILOT | Important | Errors de la revisió del lot X: tancar un pagament «a revisar» | — (P-1249 = A) | fet a la #1119 i #1121 |
| [ENC-113](#enc-113) | PILOT | Important | Passat el termini legal, el motiu d'excloure una línia de l'extracte, el comprovant d'un pagament a mà i el document d'un «Altre ingrés» (apagat) | — (P-1263 = A, P-1264 = A) | fet a la #1130 |
| [ENC-114](#enc-114) | PILOT | Important | Editar una sortida amb el tipus desactivat, una proposta de devolució que no tocava i el menú en anul·lar un reforç | — (MAN-66, MAN-69 i MAN-74) | fet a la #1125 |
| [ENC-115](#enc-115) | PILOT | Important | «Paga ara» no surt en un càrrec que té un pagament per revisar | — (MAN-65) | fet a la #1127 |
| [ENC-116](#enc-116) | PILOT | Important | Treure una assignació de material, i el material propi lliurat segueix les dates | — (MAN-67 i MAN-72) | fet a la #1126 |
| [ENC-117](#enc-117) | PILOT | Important | Un paquet de justificació es torna a comprovar en enviar-lo, i un ingrés d'ajut anul·lat es veu anul·lat | — (MAN-68 i MAN-71) | fet a la #1129 |
| [ENC-118](#enc-118) | PILOT | Important | Un import cobrat diferent, un pagament a mà amb una transferència anunciada i el correu «Ja pots tornar a pagar» | — (MAN-64, P-1266 = A, P-1267 = A) | fet a la #1128 |
| [ENC-119](../plans/millores-2026-12/lot-a.md#enc-119) | DISSENY | Millora | Les peces comunes del llistat i de la fitxa | — | fet a la #1136 |
| [ENC-120](../plans/millores-2026-12/lot-a.md#enc-120) | PILOT | Millora | El servei comú de llistats, als socis i als pagaments | — | fet a la #1170, la #1171 i la #1173; retocs a la #1200 |
| [ENC-122](../plans/millores-2026-12/lot-a.md#enc-122) | PILOT | Millora | Tot nom porta a la seva fitxa | — | fet a la #1145; les pantalles de diners (P-1293), a la #1190 |
| [ENC-121](../plans/millores-2026-12/lot-a.md#enc-121) | PILOT | Millora | La resta de llistats | l'ENC-120 | fet: tresoreria i pagaments, a la #1176, la #1186 i la #1188; activitats, homologacions i baixes, a la #1177, llicències, a la #1179, i material, web i registre d'activitat, a la #1181, la #1183 i la #1184 |
| [ENC-123](../plans/millores-2026-12/lot-a.md#enc-123) | PILOT | Millora | Seccions plegables a la fitxa del soci | l'ENC-119 | fet a la #1175, la #1178 i la #1182; retocs a la #1200 |
| [ENC-124](../plans/millores-2026-12/lot-a.md#enc-124) | DISSENY | Millora | «Altes pendents» a tota l'amplada | — | fet a la #1146 |
| [ENC-125](../plans/millores-2026-12/lot-a.md#enc-125) | PILOT | Millora | Duplicar des del llistat d'activitats | — | fet a la #1150 |
| [ENC-126](../plans/millores-2026-12/lot-a.md#enc-126) | PILOT | Millora | «Afegeix-ne un de nou» als desplegables de catàleg | — | fet a la #1172 i la #1180 |
| [ENC-127](../plans/millores-2026-12/lot-b.md#enc-127) | PILOT | Millora | Treure els avisos llegits | — | fet a la #1147 |
| [ENC-128](../plans/millores-2026-12/lot-b.md#enc-128) | PILOT | Millora | Xifres exactes al dashboard | — | fet a la #1142 |
| [ENC-129](../plans/millores-2026-12/lot-b.md#enc-129) | PILOT | Millora | Cada xifra porta al seu llistat, ja filtrat | l'ENC-120 i l'ENC-121 | fet: socis, quotes, llicències, material i missatges, a la #1196; places, ajuts, departaments i despeses sense factura, a la #1199 |
| [ENC-130](../plans/millores-2026-12/lot-g.md#enc-130) | PILOT | Millora | L'administrador té, de sortida, tots els permisos editables | — | fet a la #1139 |
| [ENC-131](../plans/millores-2026-12/lot-g.md#enc-131) | PILOT i DISSENY | Millora | La fitxa d'un pagament | — | fet a la #1167 i la #1169; retocs a la #1200 |
| [ENC-132](../plans/millores-2026-12/lot-g.md#enc-132) | PILOT i DISSENY | Millora | Mandats enllaçats, conciliació entenedora i «Mode consulta» | — | fet a la #1193 i la #1195; retocs, a la #1203 |
| [ENC-133](../plans/millores-2026-12/lot-d.md#enc-133) | PILOT | Millora | Afegir una llicència amb el tipus d'una llista | — | fet a la #1137 |
| [ENC-134](../plans/millores-2026-12/lot-d.md#enc-134) | PILOT i DISSENY | Millora | Documents d'una llicència | — (marcar el DNI, la P-1272) | fet: servidor a la #1207 i la #1208; pantalles a la #1210 i la #1212; retocs de disseny, a la #1215 i la #1218 |
| [ENC-135](../plans/millores-2026-12/lot-d.md#enc-135) | DISSENY i PILOT | Millora | Una homologació, pas a pas | — | fet: servidor a la #1148, pantalles a la #1154 |
| [ENC-136](../plans/millores-2026-12/lot-c.md#enc-136) | PILOT | Millora | Aprovar o rebutjar des de la fitxa de l'alta | — | fet a la #1135; l'historial, a la #1174 |
| [ENC-137](../plans/millores-2026-12/lot-c.md#enc-137) | DISSENY | Millora | «Usuaris» i «Preu general» a tots els textos | — | substituït per la decisió 136, fet a la #1185 |
| [ENC-138](../plans/millores-2026-12/lot-c.md#enc-138) | PILOT i DISSENY | Millora | Llistat i fitxa de no soci | l'ENC-120 | fet: (a), a la #1205; (b), a la #1211; (c), a la #1214; retocs de disseny, a la #1218 |
| [ENC-139](../plans/millores-2026-12/lot-c.md#enc-139) | PILOT | Millora | El butlletí, a la seva pantalla | l'ENC-121 | fet a la #1206 |
| [ENC-140](../plans/millores-2026-12/lot-c.md#enc-140) | PILOT | Millora | El compte és la norma | l'ENC-138 i l'ENC-141 | fet: (a), a la #1213; (b), a la #1216 |
| [ENC-141](../plans/millores-2026-12/lot-c.md#enc-141) | PILOT | Millora | CLAUDE.md, la frase dels comptes | el «fusiona la #N» del propietari | fet a la #1134 |
| [ENC-142](../plans/millores-2026-12/lot-e.md#enc-142) | PILOT | Millora | Tipus d'activitat amb característiques | — | (a), fet a les #1232 i #1235; (b), fet a les #1246, #1249 i #1254 |
| [ENC-143](../plans/millores-2026-12/lot-e.md#enc-143) | PILOT i DISSENY | Millora | Menú: Cursos i Activitats | l'ENC-142 | fet a la #1241 (amb el menú, #1237) |
| [ENC-144](../plans/millores-2026-12/lot-e.md#enc-144) | PILOT i DISSENY | Millora | Inscripció presencial completa | l'ENC-140 (la part b) | fet: els passos i el material, a la #1229; (a), a la #1240; (b), a la #1242; (c), l'edat i l'abast, a la #1250 |
| [ENC-145](../plans/millores-2026-12/lot-e.md#enc-145) | PILOT | Millora | Historial de baixes | — | fet a la #1177 |
| [ENC-146](../plans/millores-2026-12/lot-e.md#enc-146) | PILOT i DISSENY | Millora | «Impacte ambiental», pestanya de l'activitat, amb comentaris i fitxers | — | fet: la peça del fil, a la #1226; la comprovació dels fitxers, fet a la #1230; l'ajust dels formats, fet a la #1234; la pestanya, fet a la #1248; els comentaris amb fitxers, a les #1257, #1258 i #1259 |
| [ENC-147](../plans/millores-2026-12/lot-e.md#enc-147) | PILOT i DISSENY | Millora | Medi ambient: resultats, projectes i documents | l'ENC-146 | fet: projectes i documents, a la #1251; els resultats, a la #1252; el menú, a les #1247 i #1256 |
| [ENC-148](../plans/millores-2026-12/lot-f.md#enc-148) | PILOT i DISSENY | Millora | Llistes de material, amb obligatori i opcional | l'ENC-142 | fet a les #1271, #1272 i #1273; les respostes de la decisió 139, a la #1279 |
| [ENC-149](../plans/millores-2026-12/lot-f.md#enc-149) | PILOT | Millora | Retirar el cost de material previst | l'ENC-148 | fet a les #1274 i #1275 |
| [ENC-150](../plans/millores-2026-12/lot-f.md#enc-150) | PILOT i DISSENY | Millora | Pestanya «Material» de l'activitat | l'ENC-148 | fet a les #1277, #1278 i #1281 |
| [ENC-151](../plans/millores-2026-12/lot-f.md#enc-151) | PILOT i DISSENY | Millora | Costos i preus en bloc, i preu del material del club | l'ENC-150; encendre-ho, la P-1269 (junta) | fet, amb els càrrecs apagats: el preu i el càrrec, a les #1280 i #1282; el canvi en bloc, la pantalla i l'acceptació del participant, a les #1284 a #1287 |
| [ENC-152](../plans/millores-2026-12/lot-f.md#enc-152) | DISSENY i PILOT | Millora | Les pantalles del grup Material | l'ENC-148 | fet a les #1276 i #1283 |
| [ENC-153](../plans/millores-2026-12/lot-h.md#enc-153) | PILOT i DISSENY | Millora | Cerca global amb Ctrl+K | l'ENC-120 | (a) feta a la #1297, la #1298 i la #1299; (b) a la #1302 i la #1303; (c) a la #1307 |
| [ENC-154](../plans/millores-2026-12/lot-h.md#enc-154) | DISSENY i PILOT | Millora | La pàgina d'inici | l'ENC-153 | feta a la #1304, la #1305 i la #1306 |
| [ENC-155](../plans/millores-2026-12/lot-h.md#enc-155) | DISSENY i PILOT | Millora | Una barra de pestanyes per a tot | l'ENC-136 | fet a les #1308 i #1309 |
| [ENC-156](../plans/millores-2026-12/lot-h.md#enc-156) | PILOT i DISSENY | Millora | Fixar, tancar-les totes, córrer i tirar enrere | l'ENC-155 | fet a les #1308 i #1310 |
| [ENC-157](../plans/millores-2026-12/lot-i.md#enc-157) | DISSENY | Millora | Estructura i gest | — | fet a la #1149 i la #1164: Solapas, Trámite i Teletipo, acceptats (decisió 135); Retorno, a la #1194, acceptat pel propietari el 28/12/2026; Recoveco i Hojaldre, a la #1204, acceptats pel propietari el 28/12/2026 (decisió 137); la resta de recursos, enllaçats des de la comparació a la #1347 (la P-1420 i la P-1421, a l'ENC-182). Tancat: Parrilla, Reasigna i Solape no es fan (decisió 142) |
| [ENC-158](../plans/millores-2026-12/lot-j.md#enc-158) | PILOT i DISSENY | Millora | J-1. Triar i moure un bloc sense recarregar | — | fet a la #1138 i la #1141; dues persones, #1168; sense límit a la pràctica per desfer, #1336 |
| [ENC-159](../plans/millores-2026-12/lot-j.md#enc-159) | PILOT | Millora | J-2. Escriure sobre la pàgina | l'ENC-158 | fet a la #1160, la #1161 i la #1162; retocs a la #1198 |
| [ENC-160](../plans/millores-2026-12/lot-j.md#enc-160) | DISSENY i PILOT | Millora | J-3. «+» entre blocs i seccions ja fetes | l'ENC-158 | fet a la #1323 |
| [ENC-161](../plans/millores-2026-12/lot-j.md#enc-161) | PILOT i DISSENY | Millora | J-4. Fotos sense sortir de la pàgina | l'ENC-158 | fet a la #1320 i la #1321; pantalla, a la #1346 (HEIC, no: P-1374) |
| [ENC-162](../plans/millores-2026-12/lot-j.md#enc-162) | PILOT i DISSENY | Millora | J-5. Arrossegar a la pàgina i columnes | l'ENC-160 | fet a la #1340; pantalla, a la #1345 |
| [ENC-163](../plans/millores-2026-12/lot-a.md#enc-163) | DISSENY i PILOT | Millora | Els imports es veuen i s'escriuen com a euros | — | fet: (a) a la #1140, (b) a la #1158 |
| [ENC-164](../plans/millores-2026-12/lot-e.md#enc-164) | PILOT i DISSENY | Millora | Dades pròpies als resultats i a les activitats | l'ENC-142 i l'ENC-146 | fet a les #1260, #1261 i #1262; el nom i el valor al registre, a la #1263 |
| [ENC-165](../plans/millores-2026-12/lot-i.md#enc-165) | PILOT i DISSENY | Millora | El calendari de l'administració | l'ENC-142 i l'ENC-169 | fet: les peces de (a), a la #1222, de (b), a la #1224, i de (c), a la #1225; el servidor de (a), fet a la #1238 i #1239; el de (b), a la #1243; de (c), el mes, a la #1244, i moure, a la #1245; l'entrada del menú, a la #1253 |
| [ENC-166](../plans/millores-2026-12/lot-i.md#enc-166) | PILOT i DISSENY | Millora | Finances per àmbit i pagaments pendents per antiguitat | — | fet a la #1316, la #1317 i la #1337 |
| [ENC-167](../plans/millores-2026-12/lot-i.md#enc-167) | PILOT i DISSENY | Millora | Guardar una activitat | — | fet a la #1325; pantalla, a la #1352; retoc, a la #1356 |
| [ENC-168](../plans/millores-2026-12/lot-i.md#enc-168) | DISSENY i PILOT | Millora | Signatures de correu | — | fet a la #1314 |
| [ENC-169](../plans/millores-2026-12/lot-a.md#enc-169) | DISSENY i PILOT | Millora | Finestres emergents i reconfirmacions | — | fet a la #1143 i la #1156 |
| [ENC-170](../plans/millores-2026-12/lot-e.md#enc-170) | PILOT i DISSENY | Millora | Triar dates amb el calendari del club | — | fet a la #1192 i la #1197; estil del mes, a la #1201; retocs, a la #1203; la resta de formularis, a la #1339 |
| [ENC-171](../plans/millores-2026-12/lot-i.md#enc-171) | PILOT i DISSENY | Millora | Disponibilitat d'instructors i quadrant | l'ENC-165 | fet de la #1326 a la #1329; pantalla, a la #1354 |
| [ENC-172](../plans/millores-2026-12/lot-i.md#enc-172) | DISSENY i PILOT | Millora | «Com va»: el recorregut, a l'àrea del soci | l'ENC-135 | feta: la peça i la mostra, a la #1220; «Fer-se soci», a la #1231; la llicència, a la #1233; el curs i l'activitat, a la #1247; la fitxa pública de l'activitat, a la #1255 |
| [ENC-173](../plans/millores-2026-12/lot-b.md#enc-173) | PILOT i DISSENY | Millora | Quant triga cada tràmit | l'ENC-129 | fet a la #1318 i la #1319; pantalla, a la #1343 |
| [ENC-174](../plans/millores-2026-12/lot-h.md#enc-174) | DISSENY i PILOT | Millora | La barra del mòbil recorda on eres | — | fet a la #1194, acceptat el 28/12/2026; la part de l'administració, amb l'ENC-155 (#1309) |
| [ENC-175](../plans/millores-2026-12/lot-h.md#enc-175) | DISSENY i PILOT | Millora | Dues pantalles de costat | l'ENC-156 | fet a la #1357 |
| [ENC-176](../plans/millores-2026-12/lot-j.md#enc-176) | PILOT i DISSENY | Millora | El mapa de la web | l'ENC-158 | fet a la #1341 i la #1342; pantalla, a la #1349 |
| [ENC-177](../plans/millores-2026-12/lot-j.md#enc-177) | DISSENY i PILOT | Millora | Aspecte de tota la pàgina i vista per amplades | l'ENC-158 | fet a la #1322 i la #1330 |
| [ENC-178](../plans/millores-2026-12/lot-j.md#enc-178) | PILOT i DISSENY | Millora | La biblioteca de fotos del club | l'ENC-161 | fet de la #1331 a la #1335; pantalla, a la #1351 |
| [ENC-179](#enc-179) | PILOT | Important | Les respostes del 28/12/2026 i nou mancances del lot del 24/12/2026 | — (decisió 137) | fet: (a), a la #1228; (b), a la #1227; (c), a la #1223 |
| [ENC-180](#enc-180) | PILOT | Important | Les respostes del 30/12/2026 i «Ho porto tot», abans de l'onada 6 | — (decisió 140) | (a) fet a la #1291; (b) fet a la #1294; (c) fet a la #1300 i la #1301; (d) fet a la #1293; (e) fet a la #1295 |
| [ENC-181](#enc-181) | PILOT | Important | Les set respostes del 30/12/2026 a la tarda, abans de l'onada 7 | — (decisió 141) | fet a la #1313 |
| [ENC-182](#enc-182) | PILOT | Important | L'últim lot petit de la 134: les respostes del 31/12/2026, i Firefox i WebKit | — (decisió 142) | fet a la #1360, la #1361, la #1362 i la #1363 (fusionades amb la #1364) |

Els encàrrecs ENC-119 a ENC-178 són els deu lots de millores de la [decisió 134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md). L'especificació de cadascun i l'ordre són a [`docs/plans/millores-2026-12/`](../plans/millores-2026-12/README.md).

<a id="enc-001"></a>
## ENC-001 · per a PILOT · bloqueja deixar Cluber

- **Què cal fer:** la T-M05a-20 fins on es pot sense producció: un pas «Confirma la importació» a continuació de la prova de Cluber, que cridi `final.confirm` i ensenyi el resultat (socis creats, files pendents o excloses, carnets emesos) i l'opció de desfer (`final.undo`, amb motiu). La importació continua tancada per `CLUBER_FINAL_IMPORT_ALLOWED` (variable, fals per defecte).
- **On:** 01 i 00; Configuració → Importació de Cluber (prova) (`/gestio/importacions/cluber/`); `apps/members/imports/final.py`, `apps/members/views/admin.py` (`cluber_preview_view`), la plantilla de la prova i `apps/members/admin_urls.py`.
- **Criteris d'acceptació:** (1) amb la variable apagada, la pantalla diu que la importació final és tancada i no escriu res; (2) amb la variable encesa en una prova, importa el fitxer d'exemple inventat i ensenya el resum; (3) desfer demana motiu i queda al registre d'activitat; (4) només l'administrador hi entra, amb el doble factor; (5) cap IBAN ni dada de salut a la pantalla ni als registres.
- **Regla o pregunta:** regles CA-M01-22, CA-M01-23 i CA-M05a-16 ([M05a, tasques](../planning.md#M05a-10-tasques)). La importació real, només a producció, amb còpies i el sí del propietari ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md), punt 6). Les dades que encara esperen el tresorer i la junta (P-62) no aturen la pantalla. PR `risc:alt` (importacions).

<a id="enc-002"></a>
## ENC-002 · per a PILOT · bloqueja deixar Cluber

- **Què cal fer:** (a) a la fitxa d'un pagament pagat, «Torna els diners» (total o parcial, amb motiu), que crida `payments.refunds.refund`; (b) una llista «Devolucions» amb les propostes pendents (`RefundProposal` del 02 i `LicenceRefundProposal` del 06) i les sol·licituds de devolució, amb «Fes la devolució» i «Descarta» (amb motiu, `refunds.discard`).
- **On:** 05b, 02 i 06; Cobraments → Pagaments (`/gestio/pagaments/`) i una entrada nova «Devolucions» al grup Cobraments; `apps/payments/refunds.py`, `apps/payments/payment_admin_views.py`, `templates/payments/payments.html`.
- **Criteris d'acceptació:** (1) només el tresorer (B5) veu els botons i la llista; la resta, «no trobat»; (2) la devolució fa un moviment nou a la tresoreria, no en modifica cap; (3) no es pot tornar més del que s'ha pagat; (4) tornar a enviar el formulari no fa una segona devolució (clau única); (5) prova de cap a cap amb el proveïdor de proves: inscripció pagada → cancel·lada → proposta → devolució feta → rebut anul·lat.
- **Regla o pregunta:** regles de T-M05b-13, T-M02-15 i T-M06-12 i decisió 095 (P-250). Es construeix amb l'opció per defecte que ja té el servei; la P-229 (correu al pagador i nota al rebut) i la P-251 (devolució total d'una quota i el soci) ja tenen resposta i són fetes a l'[ENC-070](#enc-070). PR `risc:alt` (diners, encara que sigui amb el proveïdor de proves). La devolució tampoc no crida `invoicing.issue_rectification` ([D-47](arees/d-despeses-marge-ajuts.md#d-47)): amb la facturació apagada no cal; si el pla del [09](../planning.md#M09) ho demana en encendre-la, cal connectar-ho.

<a id="enc-003"></a>
## ENC-003 · per a DISSENY · important

- **Què cal fer:** la peça «safata d'avisos» al sistema de disseny (document i CSS) i el wireframe de les dues zones: el soci (inici i menú) i l'administració (inici). Estats: sense avisos, amb avisos sense llegir, llegit, error i sessió caducada.
- **On:** `docs/design-system.md`, `static/css/`, les plantilles d'inici del soci i de l'administració. Hi ha una pantalla en construcció que es pot reaprofitar (`/gestio/en-construccio/`, «avisos»).
- **Criteris d'acceptació:** wireframe a 1280, 390 i 320 px, clar i fosc; un avís no ensenya dades d'una altra persona; el comptador no diu res a qui no té avisos.
- **Regla o pregunta:** P-1200 = A (19/12/2026). **Fet a la #885** (T-DX-336): peça `safata` al sistema de disseny (§6.36), dos wireframes (`/en-construccio/safata-avisos/` i `safata-avisos-admin`) amb els cinc estats, i «Avisos per a tu» a la safata sencera («Avisos i novetats»). Per a l'ENC-004: obrir un avís no el marca com a llegit (és «Marca com a llegit», un POST); el comptador no existeix sense avisos i el menú porta un punt a cada contenidor tancat del camí (§6.36; al mòbil, el «+» de Ramillete amb el nom «hi ha avisos sense llegir»); seguiment: «Marca'ls tots com a llegits» (§6.36); el compte personal i el d'administrador no barregen avisos; una sessió caducada porta a la pantalla de sempre.

<a id="enc-004"></a>
## ENC-004 · per a PILOT · important

- **Què cal fer:** el servei d'avisos dins l'app (un avís per compte, llegit o no) i connectar-hi els quatre que l'esperen: l'avís de renovació de la quota (T-M01-43c), el de la campanya de mandats en fixar la remesa (T-M05a-13e), els avisos d'activitats (T-M02-21) i el de revisions de material (T-M03-14).
- **On:** 00 (servei comú) i 01, 05a, 02 i 03; les plantilles de l'ENC-003.
- **Criteris d'acceptació:** cada avís arriba només al compte que toca; marcar-lo com a llegit no l'esborra; un compte desactivat o anonimitzat no en rep; el correu continua com ara.
- **Regla o pregunta:** P-1200 = A (19/12/2026) i el disseny de l'ENC-003, fet a la #885: el servei segueix el §6.36 del [sistema de disseny](../design-system.md) i les dues pantalles en construcció (`/en-construccio/safata-avisos/` i `safata-avisos-admin`, [F-34](arees/f-dashboard-configuracio.md#f-34)). Ja no espera cap pregunta. Toca `apps/core` (una migració): cal agafar el torn del nucli. PR `risc:alt` (migració). **Fet** a la #921 (el servei i les dues safates; [A-89](arees/a-base-socis.md#a-89)), la #922 (menú, DISSENY) i la #923 (els quatre avisos). Els que no hi arribaven: [ENC-026](#enc-026) i [ENC-035](#enc-035), tots dos fets.

<a id="enc-005"></a>
## ENC-005 · per a PILOT · important

- **Què cal fer:** (a) a Participants d'una activitat, la llista d'espera amb la posició, «Mou» (canviar la posició, amb motiu) i «Ofereix la plaça» (amb motiu si se salta l'ordre); (b) a «Les meves activitats», «Accepta la plaça» i «No la vull» per a una plaça oferta: avui el correu `oferta-placa` diu que s'accepta allà i no hi ha cap botó, i la plaça caduca sola ([C-28](arees/c-activitats-llicencies-material.md#c-28)); per a un convidat, ho fa qui té AC5; (c) «Cancel·la en nom del participant» (AC5, amb motiu; [C-31](arees/c-activitats-llicencies-material.md#c-31)).
- **On:** 02; Activitats → Cursos i sortides → fitxa → Participants (`/gestio/activitats/<id>/participants/`); `apps/activities/waitlist.py` (`move`, `offer_to`), la vista i la plantilla de participants.
- **Criteris d'acceptació:** (1) només amb AC16 d'edició, i amb l'abast «les seves activitats» només a les seves; (2) cap forat a les posicions; (3) cada moviment al registre amb la posició anterior; (4) amb les inscripcions tancades no es pot oferir cap plaça; (5) e2e a 1280 i 390 px.
- **Regla o pregunta:** RN-M02-09, AC5 i AC16 ([M02](../planning.md#M02)). Qui rep la sol·licitud de baixa d'un soci a una activitat és la [P-1136](../decisions/pendents.md) (= C, feta a l'[ENC-076](#enc-076)): el punt (c) no en depèn.

<a id="enc-006"></a>
## ENC-006 · per a PILOT · important

- **Què cal fer:** en PR petites, una per pantalla: (a) inventari de peces (alta, edició, canvi d'estat i baixa amb motiu, historial); (b) assignar material a un participant i lliurar-lo, retornar-lo o marcar-lo com a no fet servir; (c) registrar una revisió i veure les peces vençudes; (d) llista de lloguer per centre (CSV i impressió). Un grup «Material» al menú ja existeix.
- **On:** 03; Material (`/gestio/material/…`); `apps/equipment/inventory.py`, `assignments.py`, `handover.py`, `reviews.py`, `rentals.py`, `views.py`, `admin_urls.py`.
- **Criteris d'acceptació:** els permisos MT de la matriu (MT3 a MT13) (responsable de material, i l'instructor només el que la matriu li dona); una peça no es pot assignar dues vegades els mateixos dies (la base de dades ja ho impedeix: la pantalla ha de dir-ho clar); cap preu ni llista escrit al codi; la guia del responsable de material (T-M03-21) es completa amb els noms reals dels botons.
- **Regla o pregunta:** regles del [03](../planning.md#M03). El cobrament del lloguer continua apagat (P-531). Cap pregunta nova.

<a id="enc-007"></a>
## ENC-007 · per a PILOT · important

- **Què cal fer:** «Cancel·la la llicència» (amb motiu) al llistat de llicències, per a les sol·licitades, pagades o tramitades. Si ja estava pagada, crea la proposta de devolució, que després es fa des de l'ENC-002.
- **On:** 06; Persones → Llicències (`/gestio/llicencies/`); `apps/licences/services.py` (`cancel`), `apps/licences/views.py`.
- **Criteris d'acceptació:** una llicència vigent no es pot cancel·lar (RN-M06-09); el càrrec pendent queda anul·lat; el motiu, al registre; només amb LC6.
- **Regla o pregunta:** T-M06-12 i RN-M06-09 ([M06](../planning.md#M06)). Cap pregunta.

<a id="enc-008"></a>
## ENC-008 · per a PILOT · important

- **Què cal fer:** la T-M06-21: les dades inicials de la decisió 058 (els sis tipus de llicència, el recàrrec de 2000 cèntims, l'obertura de la temporada l'1/12 i el camp `card_format`), com a dades editables des de l'app.
- **On:** 06; migracions de dades de `apps/licences/` i `models.py`; Configuració → Tipus i preus de llicència.
- **Criteris d'acceptació:** CA-M06-30 i CA-M06-31; cada valor es canvia des de l'app amb data d'entrada en vigor i registre; la migració es pot desfer.
- **Regla o pregunta:** decisió 058 i [M06, tasques](../planning.md#M06-10-tasques). **La llicència d'un dia:** P-1201 = A (decisió 123, 19/12/2026): l'interruptor `licences.day_enabled` queda apagat a les dades inicials i l'encén qui tingui el permís quan el club ho decideixi. PR `risc:alt` (migració).

<a id="enc-009"></a>
## ENC-009 · per a PILOT · important

- **Què cal fer:** en PR petites, començant per (a): (a) categories de despesa i proveïdors (crear, editar, desactivar; VC-33): avui una instal·lació nova no pot desar cap despesa, perquè el formulari demana un proveïdor actiu i no n'hi ha cap ni cap manera de crear-ne ([D-09](arees/d-despeses-marge-ajuts.md#d-09)); (a2) pagar, anul·lar i corregir una despesa ([D-06 a D-08](arees/d-despeses-marge-ajuts.md#d-06)): sense, cap despesa no arriba a la tresoreria; (a3) lligar despeses a un ajut ([D-35](arees/d-despeses-marge-ajuts.md#d-35)): sense, el paquet de justificació surt buit; (b) altres ingressos: patrocini i donatiu, amb el seu moviment; (c) repartir una despesa entre activitats (per participants, a parts iguals o a mà), des de la despesa; (d) informe per departament, subtipus i projecte, amb el CSV; (e) hores de voluntariat; (f) factura manual i rectificativa ([D-46, D-47](arees/d-despeses-marge-ajuts.md#d-46)), apagades amb la facturació.
- **On:** 09; Despeses i ajuts; `apps/expenses/views.py`, `income.py`, `allocation.py`, `volunteering.py`, `apps/margins/reports.py`, `apps/grants/` i `apps/invoicing/`.
- **Criteris d'acceptació:** els permisos MG de la matriu; la suma repartida no passa de l'import (CA-M09-06); el CSV en cèntims i protegit contra fórmules (CA-M09-20); un ajut no porta activitat (CA-M09-09); les hores de voluntariat, sense noms.
- **Regla o pregunta:** regles del [09](../planning.md#M09). Cap pregunta. PR `risc:alt` les de diners (a2, b, c i f). La facturació continua apagada (P-02, P-47). **Fet:** (a) #889, (a2) #908, (a3) #901, (b) #920, (c) #925, (d) #929, (e) #932 i (f) #934. La (f) és apagada amb la resta de la facturació i no enllaça el PDF (P-592); la rectificativa es fa a mà.

<a id="enc-010"></a>
## ENC-010 · per a PILOT · millora

- **Què cal fer:** (a) tornar a revisar [`docs/estat/portes-nivell-2.md`](../estat/portes-nivell-2.md) amb el `master` d'avui: F1 (ara hi ha `sitemap.xml` i `robots.txt`), F3 (preguntes freqüents a `/ajuda/`), F7 i H2, i la web pública, que ja existeix; (b) la P-691 (pujar PDF a la web) es cita al codi i a l'ajust `website.pdf_uploads_enabled` però no té fila a [`pendents.md`](../decisions/pendents.md): afegir-la amb el número que ja té; (c) treure els comentaris desfasats de `website.join_emails_enabled` i `website.client_exception_enabled` (P-770 i P-710 ja són respostes; [E, notes](arees/e-web.md#notes)).
- **On:** documentació (`docs/estat/`, `docs/decisions/pendents.md`) i comentaris de `apps/website/`.
- **Criteris d'acceptació:** cada punt diu l'estat d'avui amb l'evidència (fitxer o prova); no se'n dona cap per superat.
- **Regla o pregunta:** cap. **Fet** a la #931, en els tres punts.

<a id="enc-011"></a>
## ENC-011 · per a PILOT · important

- **Què cal fer:** `licences.export_personal_data(person)` i `licences.anonymise(person)`, registrats a la base de privacitat (`core.privacy.register`, com fan `activities`, `members`, `payments`, `treasury` i `website`). Avui l'app de llicències no s'hi registra: una persona que demana les seves dades no hi veu les llicències del 06, i en esborrar-la les llicències conserven les dades ([A-23, A-25](arees/a-base-socis.md#a-25)).
- **On:** 06 i 00; `apps/licences/apps.py`, un `apps/licences/privacy.py` nou.
- **Criteris d'acceptació:** (1) L-M06-06: la llicència queda anonimitzada i el càrrec i el cobrament es bloquegen, no s'esborren (028, 058 punt 7); (2) l'exportació inclou les llicències i les sol·licituds de la persona, sense dades d'una altra; (3) proves amb dades inventades per a soci, no soci i convidat.
- **Regla o pregunta:** contracte i L-M06-06 de [M06, serveis](../planning.md#M06-8-serveis) i [M06, seguretat i RGPD](../planning.md#M06-12-seguretat). Cap pregunta. PR `risc:alt` (RGPD). Abans d'enllestir-ho, mirar també si el 03 (assignacions de material), el 09 (responsables d'ajuts) i la facturació guarden dades personals que s'hi hagin de registrar.

<a id="enc-012"></a>
## ENC-012 · per a PILOT · important

- **Què cal fer:** la pantalla que falta de la T-M06-14 (LC11): la prova del pas dels registres mínims de llicència del 01 al 06, la confirmació i desfer, amb el servei que ja hi ha (`apps/licences/imports.py`). Avui els requisits d'una activitat només miren les llicències del 06 (`licences.current`), i una llicència registrada a la fitxa del soci (o que vindrà de Cluber) no hi compta fins que es fa aquest pas ([C-76](arees/c-activitats-llicencies-material.md#c-76), [C-24](arees/c-activitats-llicencies-material.md#c-24)).
- **On:** 06; Configuració o Persones → Llicències; `apps/licences/imports.py`, una vista i una plantilla noves.
- **Criteris d'acceptació:** (1) només l'administrador (LC11) amb doble factor; (2) la prova no escriu res i diu quantes són noves, ja passades, sense caducitat o de tipus desconegut; (3) confirmar i desfer amb motiu, al registre d'activitat; (4) e2e amb dades inventades.
- **Regla o pregunta:** P-M06-H i CA-M06-14 ([M06, tasques](../planning.md#M06-10-tasques)). Cap pregunta. PR `risc:alt` (importacions). Amb dades reals, només a producció i amb el sí del propietari. **Fet** a la #927 ([C-76](arees/c-activitats-llicencies-material.md#c-76)). El pas s'ha de tornar a fer quan hi ha registres nous a la fitxa; la llista repetida del 01 és l'[ENC-028](#enc-028).

<a id="enc-013"></a>
## ENC-013 · per a PILOT · important

- **Què cal fer:** a la inscripció presencial ([C-23](arees/c-activitats-llicencies-material.md#c-23)), poder triar una persona que ja existeix (soci o no soci amb fitxa) abans d'omplir el formulari de convidat, amb el preu que li toca; només si no hi és, es crea la persona nova.
- **On:** 02; Activitats → Cursos i sortides → fitxa → Participants; `apps/activities/guests.py`, la vista i la plantilla de la inscripció presencial; el selector de persones del 00 ([A-39](arees/a-base-socis.md#a-39)).
- **Criteris d'acceptació:** (1) inscriure un soci que ja existeix no crea cap persona nova; (2) el selector no ensenya més dades de les que AC5 permet; (3) el preu és el de soci si la persona és sòcia el dia de l'activitat; (4) e2e amb dades inventades.
- **Regla o pregunta:** P-1203 = A (decisió 123, 19/12/2026): primer es busca la persona amb el selector del 00; si hi és, s'inscriu amb el seu preu; si no, formulari de convidat. Ja no espera res.


<a id="enc-014"></a>
## ENC-014 · per a PILOT · important

- **Què cal fer:** quatre comptadors que avui no existeixen per a la cua de feina de l'Inici d'administració (T-DX-334, #881): homologacions pendents, socis impagats, remeses per enviar i línies del banc sense conciliar.
- **On:** un servei de lectura a cada app que té les dades (02, 01, 05b i 04); cap app no escriu als models d'una altra. La cua (`apps/accounts/work_queue.py`), les plantilles i el CSS són de DISSENY.
- **Criteris d'acceptació:** (1) cada servei retorna només el nombre; (2) respecta els permisos de rol i d'objecte: qui no pot veure la llista no veu el comptador; (3) proves de cada comptador i del cas zero; (4) cap plantilla ni CSS; (5) en fusionar-la, s'avisa DISSENY perquè els col·loqui a la cua de feina amb el mateix xip.
- **Regla o pregunta:** encàrrec del propietari del 19/12/2026. Cap pregunta. PR `risc:mitja`.
- **Fet:** els quatre comptadors, a la #887 (PILOT); posats a la cua de feina amb el mateix xip a la #890 (secretaria: homologacions pendents; T-DX-337) i a la #892 (tresorer: socis impagats, línies bancàries sense conciliar i remeses per enviar; T-DX-338), de DISSENY. No cal repetir-lo.

<a id="enc-015"></a>
## ENC-015 · per a PILOT · millora

- **Què cal fer:** un comptador amb el nombre de socis «candidats a impagat» (els que la plataforma proposa i el tresorer ha de marcar o no), per a la cua de feina de l'Inici d'administració del tresorer.
- **On:** 01 (`apps/members/fees.py`, a partir de `unpaid_candidates`); la cua (`apps/accounts/work_queue.py`), les plantilles i el CSS són de DISSENY.
- **Criteris d'acceptació:** (1) el servei retorna només el nombre i és el mateix que la pantalla «Quotes i impagats» marca com a «Candidat a impagat»; (2) respecta els permisos: qui no pot veure «Quotes i impagats» (P10) obté 0; (3) proves del comptador i del cas zero; (4) cap plantilla ni CSS; (5) en fusionar-la, s'avisa DISSENY perquè la posi a la cua del tresorer amb el mateix xip i portant a «Quotes i impagats», on s'actua (marcar i desmarcar l'impagat).
- **Regla o pregunta:** idea de DISSENY (T-DX-338), recollida pel propietari el 20/12/2026. És la xifra d'actuar-hi, a diferència de «socis impagats» (#892), que és una vista de consulta del llistat de socis. Cap pregunta. PR `risc:mitja`. **Fet** a la #935: `fees.unpaid_candidates_count`. Surt a la cua del tresorer des de la #943 (DISSENY).

<a id="enc-016"></a>
## ENC-016 · per a PILOT · important

- **Què cal fer:** que un soci impagat ([A-70](arees/a-base-socis.md#a-70)) no compti com a soci per al preu de soci de les activitats i de les llicències, ni com a soci actiu per fer d'instructor. Els correus de fer-se soci de la web (benvinguda i seguiment) continuen sense anar a un impagat, que ja és soci. És un error ([MAN-31](mancances.md)): primer la prova que el reprodueix, que ha de fallar, i després l'arreglo, una sola vegada al servei comú.
- **On:** 01 (`members.is_member`, `apps/members/services.py`), que fan servir el 02 (`apps/activities/enrolment.py`, `sessions.py` i les vistes de la inscripció i de la pàgina pública), el 06 (`apps/licences/services.py` i `personal_views.py`) i el 07 (`apps/website/join_emails.py`).
- **Criteris d'acceptació:** (1) un impagat que s'inscriu a una activitat o demana una llicència paga el preu de no soci (o no s'hi pot inscriure, si l'activitat és només per a socis); (2) el preu ja copiat a una inscripció o a una llicència no canvia (RN-M02-04 i RN-M06-04); (3) un impagat no rep la benvinguda ni el seguiment de fer-se soci; (4) un impagat continua entrant a la seva àrea, veient el que deu i pagant-ho; (5) cap migració ni valor nou al codi.
- **Regla o pregunta:** P-71 resolta ([085](../decisions/085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md)): l'impagat el marca a mà el tresorer. Canvia el contracte de `members.is_member` de [M01-8](../planning.md#M01-8-serveis) («actiu o impagat»), congelat per la D1: decisió 125 i una sola edició al pla, a la mateixa PR del codi. PR `risc:alt` (diners: preus).

<a id="enc-017"></a>
## ENC-017 · per a PILOT · important

- **Què cal fer:** corregir un pagament registrat a mà per error ([MAN-18](mancances.md)) anul·lant-lo amb motiu, mai editant-lo: el pagament i el seu ingrés no es modifiquen; la correcció deixa els seus propis moviments i el rebut anul·lat.
- **On:** 04 i 05b, i el càrrec del 00; Cobraments → Pagaments, a la fitxa d'un pagament registrat a mà (`/gestio/pagaments/`); el registre manual de la P-12 i la correcció de la [045](../decisions/045-correccio-transferencia-conciliada-per-error.md), que resol el mateix cas per a una transferència conciliada.
- **Criteris d'acceptació:** (1) només qui pot fer el registre manual (M14) veu l'acció, i amb motiu obligatori; (2) cap pagament, ingrés ni rebut no s'edita ni s'esborra: es fan anul·lacions i contramoviments; (3) tot o res; (4) registre d'activitat amb qui, quan, el motiu i el valor anterior; (5) tornar a enviar el formulari no fa una segona correcció; (6) un pagament que no és manual no té l'acció.
- **Regla o pregunta:** «les correccions són anul·lacions amb motiu» (`CLAUDE.md`). Com queda el càrrec (torna a pendent, opció A, recomanada, o anul·lat, opció B) és la [P-333](../decisions/pendents.md), oberta: es construeix amb l'opció recomanada del [tauler](../decisions/tauler-preguntes.yml) darrere d'un interruptor apagat, que no s'encén a producció sense la resposta del tresorer (D2). PR `risc:alt` (diners). **Fet** a la #953 ([B-56](arees/b-diners.md#b-56)), apagat amb `payments.manual_payment_correction_enabled`. La P-333 ja té resposta (A, decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md)); la P-1087 (què passa amb la inscripció o la llicència) també (A, decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md)), feta a l'[ENC-070](#enc-070). Per encendre'l falta el sí.

<a id="enc-018"></a>
## ENC-018 · per a PILOT · important

- **Què cal fer:** que els textos de tots els correus es puguin canviar des de l'app, com ja es fa amb els de l'àrea de socis ([F-18](arees/f-dashboard-configuracio.md#f-18)): els de pagaments, activitats, llicències, material, ajuts i web ([MAN-32](mancances.md)). En PR petites, una per mòdul.
- **On:** el servei de textos editables del 00 (T-M00-08) i Configuració → Ajustos → Textos dels correus i de l'ajuda; els correus de cada mòdul (05a i 05b, 02, 06, 03, 09 i 07).
- **Criteris d'acceptació:** (1) cada correu té el seu text per defecte i la llista de variables, amb les obligatòries que no es poden treure; (2) vista prèvia amb dades inventades sense desar; (3) desar-lo buit torna al text per defecte; (4) permís «veure» i «veure i editar» per apartat, que assigna l'administrador, i registre del valor anterior; (5) el correu que surt fa servir el text desat.
- **Regla o pregunta:** regla «Valors i llistes de negoci» de `CLAUDE.md` (textos d'ajuda) i T-M00-08. **Fet:** (a) activitats, a la #954; (b) llicències i material, a la #955; (d) web, a la #956. (c) pagaments, a la #1035 i #1036, amb totes les variables obligatòries (P-383 = B, [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md)). (e) despeses, marges, ajuts i facturació, a la #1039. Els correus de compte i seguretat es queden al codi.

<a id="enc-019"></a>
## ENC-019 · per a PILOT · important

- **Què cal fer:** comprovar amb proves que la plataforma fa el que el [protocol de protecció de menors](../protocols/proteccio-de-menors.md) li demana (§5, imatges, i §8, dades dels menors) i que les dades del representant arriben on toca ([MAN-20](mancances.md)), i arreglar el que no ho faci: les comunicacions d'un menor van al representant (RN-M01-78, T-M01-41), un menor de 14 anys no té compte personal, la data de naixement només la veuen la secretaria i l'administrador, i la imatge d'un menor només amb el consentiment registrat. La recollida del contacte del representant dels menors donats d'alta abans de la `members/0017` (T-M01-44) és un procediment de la secretaria, sense codi ([085](../decisions/085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md), S-7).
- **On:** 01 (`apps/members/`: alta, fitxa i `members.recipients`) i els mòduls que envien correus o publiquen imatges de persones (02, 06 i 07).
- **Criteris d'acceptació:** (1) una prova per a cada punt del §8 del protocol i per al consentiment d'imatges d'un menor; (2) la resta de rols veu «menor d'edat», no la data; (3) cap dada de salut ni còpia de documents d'identitat; (4) proves amb dades inventades; (5) el que ja es complia es diu amb la prova que ho demostra.
- **Regla o pregunta:** P-33 resolta: protocol aprovat tal com és ([115](../decisions/115-respostes-del-propietari-del-14-12-2026.md)); H5 de la [checklist](../checklist-produccio.md). Abans d'admetre menors, la junta ha de fer els passos de l'apartat 10 del protocol, fora de l'app. Si alguna part toca l'RGPD i no la diuen el pla o el protocol, s'hi posa l'opció més conservadora darrere d'un interruptor apagat i es pregunta al [tauler](../decisions/tauler-preguntes.yml) (D2). PR `risc:alt` (RGPD). **Fet** a la #938: una prova per punt del protocol, i van al representant els correus de l'enllaç de convidat i de l'esborrat. La foto d'un menor (P-1050 = B, [ENC-024](#enc-024)) i el convidat menor de 14 anys (P-1052 = B, [ENC-025](#enc-025)) també són fets. Queda la T-M01-44, que és un procediment de la secretaria.

<a id="enc-020"></a>
## ENC-020 · per a PILOT · millora

- **Què cal fer:** completar les guies en esborrany de cada responsable (T-M02-27, T-M03-21, T-M06-18, T-M09-24 i T-M09A-14; [guies en esborrany](../estat/fase2-pendents-externs.md#guies-en-esborrany)) amb els noms reals dels botons i de les pantalles ([MAN-19](mancances.md)). Les pantalles de l'ENC-006, l'ENC-009 i l'ENC-012, que calien, ja existeixen des del 22/12/2026.
- **On:** les guies dels mòduls 02, 03, 06 i 09 (documentació).
- **Criteris d'acceptació:** (1) cada pas diu el nom del botó i el camí del menú tal com surten a l'app; (2) cap ruta de l'administració ni cap dada real; (3) les guies continuen marcades «esborrany» fins que les revisa el responsable que les fa servir.
- **Regla o pregunta:** cap. La revisió de cada responsable és fora de l'app. **Fet** a la #999: les cinc guies, amb 345 noms de menús i botons comprovats; continuen en esborrany fins que les llegeixi cada responsable ([MAN-19](mancances.md#important)).

<a id="enc-021"></a>
## ENC-021 · per a PILOT · important

- **Què cal fer:** registrar el material (03), els ajuts (09) i la facturació a la base de privacitat (`core.privacy.register`), com ja fan el 01, el 02, el 05b, la 04, el 06 i el 07 ([MAN-43](mancances.md)). L'exportació ha d'incloure les necessitats i les assignacions de material de la persona, les sol·licituds i els requeriments d'ajut de què és responsable i les factures a nom seu; en esborrar-la, la nota de l'assignació de material passa a un text neutre, qui aprova l'esborrat veu un avís si la persona és responsable d'un ajut obert, i les factures es bloquegen com la resta de registres econòmics, sense esborrar-les. Detall de què guarda cada model al [diari de l'ENC-011](../diari-de-construccio/ENC-011.md).
- **On:** 03, 09 i facturació; un `privacy.py` a `apps/equipment/`, `apps/grants/`, `apps/expenses/` i `apps/invoicing/`, registrats des del `ready` de cada app. La 00 no canvia.
- **Criteris d'acceptació:** (1) l'exportació d'una persona inclou les dades de cada app, sense dades d'una altra persona; (2) en esborrar-la, cap registre econòmic (factura, despesa, càrrec) no s'esborra: les dades personals es bloquegen (decisions 028 i 058, punt 7); (3) el registre d'activitat d'aquests mòduls passa a la referència «A-NNNN»; (4) proves amb dades inventades per a soci, no soci i responsable d'un ajut.
- **Regla o pregunta:** «Esborrar les dades d'una persona» de `CLAUDE.md` i decisions 028 i 058, punt 7. Si alguna part no la diu el pla (per exemple, què passa amb un ajut obert del qual la persona és responsable), s'hi posa l'opció més conservadora darrere d'un interruptor apagat i es pregunta al [tauler](../decisions/tauler-preguntes.yml) (D2). PR `risc:alt` (RGPD), una per app si cal. **Fet** a la #936 ([C-93](arees/c-activitats-llicencies-material.md#c-93) i [D-51](arees/d-despeses-marge-ajuts.md#d-51)). Qui obre el PDF d'una persona esborrada és a l'[ENC-023](#enc-023) (P-1045 = B), fet a la #957.

<a id="enc-022"></a>
## ENC-022 · per a PILOT · important

- **Què cal fer:** les dues pantalles del 03 que falten perquè el material dels participants (ENC-006) funcioni de cap a cap ([MAN-44](mancances.md)): (a) a cada centre de busseig, editar-lo, desactivar-lo i les tarifes de lloguer per tipus de material (cost, preu de soci i de no soci, des de, retirar-la amb nota; [C-07](arees/c-activitats-llicencies-material.md#c-07)); (b) les plantilles de material típic per fitxa del catàleg o tipus de sortida (tipus i quantitat; [C-80](arees/c-activitats-llicencies-material.md#c-80)), perquè el bloc «Material» de la inscripció ([C-81](arees/c-activitats-llicencies-material.md#c-81)) surti.
- **On:** 03; Material (`/gestio/material/…`); `apps/equipment/centres.py` (centres i tarifes amb versions), `apps/equipment/typical.py` (`set_template_line`), `views.py`, `admin_urls.py`; l'entrada del menú, a `apps/accounts/navigation.py` (avisar DISSENY, i la P-1127 si el grup Material creix).
- **Criteris d'acceptació:** (1) les tarifes, amb MT8 d'edició (el Responsable de cursos, només veure); les plantilles, amb MT5; sense, «no trobat»; (2) una tarifa nova és una versió amb data d'entrada en vigor, registre i l'avís de canvi de diners al tresorer (regla «Valors i llistes de negoci»); cap preu escrit al codi; (3) amb una tarifa vigent, «llogat a un centre» s'assigna a Material dels participants i la línia surt a la llista de lloguer (prova de cap a cap); (4) amb una plantilla, el bloc «Material» surt a la inscripció d'una activitat nova; (5) e2e a 1280 i 390 px.
- **Regla o pregunta:** regles del [03](../planning.md#M03) (T-M03-05 i T-M03-06). Cap pregunta. El càrrec del lloguer al participant continua apagat (P-531). PR `risc:alt` la de les tarifes (diners). **Fet** a la #928 (a) i la #930 (b). La llista de material típic d'una activitat concreta no hi entrava: és l'[ENC-036](#enc-036).

<a id="enc-023"></a>
## ENC-023 · per a PILOT · important

- **Què cal fer:** que el PDF d'una factura d'una persona esborrada es pugui obrir només amb M13, amb un motiu i deixant-ne constància, com la resta de dades bloquejades ([A-28](arees/a-base-socis.md#a-28), [D-51](arees/d-despeses-marge-ajuts.md#d-51)). Avui no l'obre ningú. La facturació continua apagada, com ara: es prova amb el servei de facturació de proves.
- **On:** facturació i 00; `apps/invoicing/privacy.py` (`pdf_can_open`), `apps/invoicing/apps.py` (la guarda del fitxer), `apps/core/locked_data.py` i `apps/core/views/locked_data.py` (Accés i RGPD → Dades bloquejades).
- **Criteris d'acceptació:** (1) sense M13, o sense motiu, el PDF no s'obre i la resposta és «no trobat», també per a qui té MG9; (2) amb M13 i motiu, s'obre i el registre d'activitat diu qui, quan i per què; (3) la factura d'una persona activa s'obre com ara; (4) la factura no canvia ni s'esborra; (5) `billing.enabled_charge_kinds` continua buit; (6) proves amb dades inventades.
- **Regla o pregunta:** P-1045 = B (resposta del propietari, 22/12/2026); decisions 028 i 058, punt 7. Cap pregunta. PR `risc:alt` (RGPD). **Fet** a la #957 ([A-28](arees/a-base-socis.md#a-28)). Una diferència amb el criteri (1), declarada a la PR: qui té M13 i no hi posa el motiu torna a veure el formulari, no «no trobat»; el PDF no s'obre.

<a id="enc-024"></a>
## ENC-024 · per a PILOT · important

- **Què cal fer:** en pujar una foto amb persones, qui la puja marca també «hi surten menors d'edat». Una foto amb menors només es publica si diu quines persones hi surten i totes tenen el consentiment d'imatges registrat a la plataforma; si una el retira, la foto es retira de la web ([MAN-20](mancances.md#important), [E-22](arees/e-web.md#e-22), [C-52](arees/c-activitats-llicencies-material.md#c-52), [A-31](arees/a-base-socis.md#a-31)). Les fotos de la web continuen apagades, com ara.
- **On:** 07, 02 i 00; `apps/website/media.py` (`MediaAsset`, `check_publishable`, `retire`), `apps/activities/environment_photos.py` i els consentiments de la 00. No hi ha cap pantalla de biblioteca de fotos (P-843): la marca va al servei i als llocs on avui es puja una foto.
- **Criteris d'acceptació:** (1) una foto marcada «hi surten menors» sense les persones, o amb una sense consentiment registrat, no es pot publicar i el missatge diu què falta, sense dir de qui; (2) amb tots els consentiments, sí; (3) quan una persona retira el consentiment, la foto deixa de sortir a la petició següent; (4) les fotos ja pujades sense la marca no es publiquen soles; (5) `website.public_images_enabled` i `activities.environment_photos_enabled` continuen apagats; (6) proves amb dades inventades.
- **Regla o pregunta:** P-1050 = B (resposta del propietari, 22/12/2026); [protocol de menors](../protocols/proteccio-de-menors.md), §5. Canvia la RN-M07-05 ([M07, regles](../planning.md#M07-7-regles)) i la RN-M02-23 ([M02, regles](../planning.md#M02-7-regles)): una sola edició de cada regla, a la mateixa PR. PR `risc:alt` (RGPD i migració). **Fet** a la #958 ([C-52](arees/c-activitats-llicencies-material.md#c-52), [E-22](arees/e-web.md#e-22)). A la biblioteca de la web, que no té pantalla per dir qui surt a una foto, una amb menors no es publica mai.

<a id="enc-025"></a>
## ENC-025 · per a PILOT · important

- **Què cal fer:** un menor de 14 anys que no és soci no s'inscriu com a convidat al web: ho fa el taulell, amb el nom, el correu i el telèfon del representant i la seva autorització per a aquella activitat, i tots els correus van al representant ([MAN-20](mancances.md#important), [C-22](arees/c-activitats-llicencies-material.md#c-22), [C-23](arees/c-activitats-llicencies-material.md#c-23)). Avui el correu va a l'adreça que s'escriu al formulari i ningú no demana cap autorització.
- **On:** 02 i 01; `apps/activities/guests.py`, `forms.py`, `views/admin_activities.py` i `views/member_enrolment.py`; el destinatari, amb la regla que ja existeix (`apps/members/recipients.py`).
- **Criteris d'acceptació:** (1) al web, una data de naixement de menys de 14 anys no crea cap persona ni inscripció i diu que cal contactar amb el club, sense més detall; (2) al taulell, sense les dades del representant i l'autorització no es pot inscriure; (3) queda qui ha registrat l'autorització i quan; (4) l'enllaç per pagar i els altres correus de l'activitat van al representant, mai al menor; (5) de 14 anys en amunt, tot continua igual; (6) cap còpia de documents ni cap dada de salut; (7) e2e a 1280 i 390 px amb dades inventades.
- **Regla o pregunta:** P-1052 = B (resposta del propietari, 22/12/2026); [protocol de menors](../protocols/proteccio-de-menors.md), §6 i §8; RN-M01-78. Canvia la RN-M02-35 ([M02, regles](../planning.md#M02-7-regles)) a la mateixa PR. PR `risc:alt` (RGPD i migració). **Fet**: (a) la inscripció al taulell, a la #959; (b) els menors inscrits abans, sense representant, a la #960 ([C-94](arees/c-activitats-llicencies-material.md#c-94)).

<a id="enc-026"></a>
## ENC-026 · per a PILOT · millora

- **Què cal fer:** fer arribar tres avisos que avui no arriben ([MAN-37](mancances.md#millora)), amb la safata que ja existeix ([A-89](arees/a-base-socis.md#a-89)): (a) el titular d'una homologació, quan es tramita, es fa o es rebutja ([C-46](arees/c-activitats-llicencies-material.md#c-46)); (b) les persones amb compte, quan es publica una versió nova d'un text legal que els afecta ([F-21](arees/f-dashboard-configuracio.md#f-21)); (c) el tresorer i la junta, quan canvia un valor de diners, també sense correu de notificació ([F-15](arees/f-dashboard-configuracio.md#f-15)).
- **On:** 02 i 00; `apps/activities/filings.py`, `apps/core/consents.py`, `apps/core/business_settings.py` (`notify_money_change`) i `apps/core/notices.py` (`create`, `create_for_person`).
- **Criteris d'acceptació:** (1) cada avís arriba només al compte que toca i porta a una pantalla que pot obrir; (2) l'avís de l'homologació no diu el motiu del rebuig ni cap dada d'una altra persona; (3) publicar un text legal no fa tornar a acceptar res; (4) els correus que ja s'envien no canvien; (5) un compte desactivat no rep res; (6) proves de cada cas.
- **Regla o pregunta:** P-1200 = A i [sistema de disseny](../design-system.md), §6.36. Qui és «la junta» a l'avís de diners continua sent la S-AJ-02 [A validar]: es fa servir la mateixa llista que el correu. A qui s'avisa d'un text legal nou no ho diu el pla: una opció per defecte i la pregunta al [tauler](../decisions/tauler-preguntes.yml) (D2). PR `risc:mitja`. Els avisos de marge baix i d'ajuts (MAN-47) no hi entren: són a l'[ENC-035](#enc-035). **Fet** a la #951: qui rep l'avís d'un text legal és la P-1070, i la junta sense compte d'administrador, la P-1071, amb resposta des del 23/12/2026 (A i B, decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md)): no calen més canvis de codi. La #951 no toca la S-AJ-02.

<a id="enc-027"></a>
## ENC-027 · per a PILOT · millora

- **Què cal fer:** un enllaç «Registra un pagament a mà…» al costat d'un càrrec pendent a la llista de participants d'una activitat ([C-57](arees/c-activitats-llicencies-material.md#c-57)) i al llistat de llicències ([C-67](arees/c-activitats-llicencies-material.md#c-67)), que porti a la pantalla que ja existeix ([B-16](arees/b-diners.md#b-16); [MAN-38](mancances.md#millora)).
- **On:** 02 i 06; les vistes i plantilles de les dues llistes i `core.charges.can_record_manual_payment`, que ja decideix quan surt l'enllaç a la fitxa del soci.
- **Criteris d'acceptació:** (1) l'enllaç surt només amb M14 i un càrrec pendent que no és d'un mateix; (2) a la llista no hi surt cap import a qui avui no el veu; (3) la pantalla de destí torna a comprovar el permís; (4) després de registrar-lo, la inscripció queda confirmada i la llicència, pagada; (5) sense consultes de més per fila; (6) e2e a 1280 i 390 px.
- **Regla o pregunta:** P-1112 (decisió 126) i RN-72. Cap pregunta. PR `risc:mitja`: no canvia com es registra un pagament. **Fet** a la #967: l'enllaç porta a la pantalla que ja hi havia ([B-16](arees/b-diners.md#b-16)).

<a id="enc-028"></a>
## ENC-028 · per a PILOT · millora

- **Què cal fer:** deixar una sola llista de llicències per confirmar i una sola manera de declarar-ne la caducitat, les del 06 ([C-70](arees/c-activitats-llicencies-material.md#c-70) i [C-63](arees/c-activitats-llicencies-material.md#c-63)), i treure les del 01 ([A-57](arees/a-base-socis.md#a-57) i [A-56](arees/a-base-socis.md#a-56); [MAN-41](mancances.md#millora)). Els registres de la fitxa que encara no s'han passat al 06 s'han de passar abans ([C-76](arees/c-activitats-llicencies-material.md#c-76)) i no se'n pot perdre cap.
- **On:** 06 i 01; `/gestio/llicencies/pendents/` i `/gestio/llicencies/per-confirmar/`, l'àrea del soci i la cua de feina ([F-29](arees/f-dashboard-configuracio.md#f-29), que avui té una xifra per a cada llista). El menú i les pestanyes són de DISSENY.
- **Criteris d'acceptació:** (1) una llicència per confirmar surt en un sol lloc; (2) el que un soci ja havia declarat a la fitxa es conserva; (3) l'adreça antiga porta a la nova; (4) l'Inici de la secretaria té una sola xifra; (5) el carnet i els requisits d'una activitat continuen dient el mateix (proves); (6) cap permís de la matriu no canvia.
- **Regla o pregunta:** decisió 052 (font única al 06; [M06](../planning.md#M06-7-regles)). Si alguna regla del 01 s'ha de canviar, una sola edició al pla a la mateixa PR (D1). PR `risc:alt` si porta migració de dades; si no, `risc:mitja`. **Fet:** (a) a la #947, el criteri (2): el pas del 01 al 06 conserva la caducitat que ha declarat el soci; (b) a la #968, la llista única, una sola xifra a l'Inici i un sol lloc on el soci diu la data; i a la #969, els registres que el soci ja havia declarat, que amb la #968 no sortien a cap llista. Els registres de la fitxa no s'esborren: surten a la llista única fins que l'administrador els passa a llicències.

<a id="enc-029"></a>
## ENC-029 · per a PILOT i DISSENY · millora

- **Què cal fer:** les cues de feina que falten a l'Inici d'administració ([MAN-33](mancances.md#millora) i [MAN-21](mancances.md#millora), [F-29](arees/f-dashboard-configuracio.md#f-29)). **PILOT** fa els comptadors i els filtres de les llistes de destí per a: el responsable de cursos, el responsable de material, l'instructor, el tresorer (devolucions per decidir) i el responsable de comunicació (pàgines enviades a revisió). **DISSENY** fa la cua de l'administrador (T-DX-346) i posa tots els comptadors a l'Inici, també el de candidats a impagat, que ja és fet (#935). El president no té cap cua de despeses: una despesa no té estat «per aprovar».
- **On:** PILOT, un servei de recompte a cada mòdul (02, 03, 05b i 07), com els de l'ENC-014 i l'ENC-015; DISSENY, `apps/accounts/work_queue.py`, les plantilles i el CSS.
- **Criteris d'acceptació:** (1) cada comptador torna només un nombre, i és el mateix que ensenya la llista de destí; (2) qui no pot obrir la llista obté 0; l'instructor només compta les seves sessions; (3) prova del cas zero; (4) cap nom ni import a l'Inici; (5) la PR de PILOT no porta cap plantilla ni CSS de l'Inici; (6) quan és fusionada, s'avisa DISSENY.
- **Regla o pregunta:** P-1121 = A; [mapa, §8.4](../plans/mapa-funcions-per-perfil.md#84-fase-b-pestanyes-i-fase-c-inici-per-perfil-una-pr-per-grup): un perfil cada vegada. Cap pregunta. PR `risc:mitja`. **En part** (DISSENY): els candidats a impagat a la cua del tresorer (#943), i les sol·licituds RGPD i els missatges de contacte a la de l'administrador (#944). **Part de PILOT feta** a la #970: set recomptes, cadascun amb el filtre de la seva llista (activitats per tancar, reforços per resoldre, sessions passades sense llista, revisions vençudes, activitats amb material no retornat, devolucions per decidir i pàgines enviades a revisió). Queda que **DISSENY** els posi a l'Inici, un perfil cada vegada.

<a id="enc-030"></a>
## ENC-030 · per a PILOT · millora

- **Què cal fer:** les parts de la web que falten ([MAN-34](mancances.md#millora)), en PR petites: (a) el llistat de subscriptors al butlletí i la seva exportació (WP7); (b) canviar l'adreça i el títol d'una pàgina ja creada, amb la redirecció de l'adreça antiga, que el codi ja sap fer ([E-02](arees/e-web.md#e-02)); (c) els blocs que no es pinten: «Fitxer» i «Secció»; (d) un avís si falla una publicació programada ([E-16](arees/e-web.md#e-16)).
- **On:** 07; `apps/website/` (subscripcions, pàgines, `render.NOT_YET`, `run_scheduled_actions`) i `apps/core/notices.py` per a (d). Les entrades del menú són de DISSENY.
- **Criteris d'acceptació:** (1) (a) només amb WP7, amb cada exportació al registre d'activitat, protegida contra fórmules i sense cap dada que no calgui per al butlletí; (2) (b) amb els permisos de les pàgines que diu la matriu (WP1a i WP1b), l'adreça antiga porta a la nova i no se'n pot repetir cap; (3) (c) cap bloc que es pugui afegir deixa de sortir a la web, i mentre no es pugui pintar no es pot afegir; (4) (d) avisa a la safata qui la va programar, amb el motiu; (5) cap interruptor de la web no s'encén; (6) e2e a 1280 i 390 px.
- **Regla o pregunta:** regles del [07](../planning.md#M07-7-regles). Fora d'aquest encàrrec: la importació de Brevo (P-42) i pujar PDF (P-691). El bloc «Secció» espera la P-682: mentrestant, l'opció per defecte. PR `risc:alt` la (a) (dades personals); la resta, `risc:mitja`. **Fet:** (d) a la #971, un avís a la safata de qui l'havia programat ([E-16](arees/e-web.md#e-16)); (b) a la #972 ([E-46](arees/e-web.md#e-46)); (c) a la #973, «Fitxer» ja es pinta amb l'interruptor encès i «Bloc nou» només ofereix el que sortiria a la web ([E-25](arees/e-web.md#e-25), [E-09](arees/e-web.md#e-09)); (a) a la #974 ([E-47](arees/e-web.md#e-47)). «Secció» continua sense poder-se afegir (P-682 = A, decisió 131), i els PDF es netegen des de l'[ENC-065](#enc-065) (P-691 = A). El que queda és a MAN-34.

<a id="enc-031"></a>
## ENC-031 · per a PILOT · millora

- **Què cal fer:** que les pantalles en construcció no les obri qualsevol persona amb sessió al servidor de proves ([MAN-39](mancances.md#millora), [F-34](arees/f-dashboard-configuracio.md#f-34)). Avui, amb `SHOW_UNDER_CONSTRUCTION` encès, també un soci hi entra si en sap l'adreça.
- **On:** 00; `apps/core/under_construction.py` (`can_see`), `apps/previews/` i `config/settings/` (`dev.py` i `staging.py`).
- **Criteris d'acceptació:** (1) al servidor de proves, un compte personal rep «no trobat» a `/en-construccio/` i a cada pantalla; (2) hi entra un compte d'administrador, i a producció només amb DX1, com ara; (3) DISSENY i les proves e2e les poden continuar obrint en local; (4) una prova per a cada cas.
- **Regla o pregunta:** P-90 (resposta C: a producció, només amb el permís). Cal tenir-ho fet abans del nivell 1. Si es vol que la persona de proves hi entri sense ser administradora, és una pregunta nova. PR `risc:mitja`. **Fet** a la #952: al servidor de proves, com a producció, només un compte d'administrador amb DX1, que d'inici no té cap rol.

<a id="enc-032"></a>
## ENC-032 · per a PILOT · millora

- **Què cal fer:** revisar els permisos que no governen cap funció i els esdeveniments que ningú no escolta ([MAN-36](mancances.md#millora)), i fer **només el que no canvia la matriu de permisos**: (a) connectar o treure els esdeveniments `enrolment.cancelled`, `activity.cancelled` i `activity_done`, amb els comentaris que en parlen; (b) fer servir un permís que ja té la regla o la tasca escrita al pla (per exemple, LC10, que té el servei fet; el registre d'activitat dels ajuts, AJ11; el lloguer puntual, MT6b, T-M03-23). Treure, ajuntar o reassignar un permís (B7, AC8, AC17, MT13 i els que quedin) és una pregunta per a la junta, no feina d'aquest encàrrec. DB2 es queda: el pla el reserva (RN-M08-06).
- **On:** 02, 03, 05b, 06, 09 i 00; `apps/core/events.py`, `apps/activities/extensions.py`, `apps/core/permission_catalog.py` (només comentaris).
- **Criteris d'acceptació:** (1) una taula a la PR amb cada permís i cada esdeveniment, què en diu el pla i què se n'ha fet; (2) cap fila de la matriu ni cap permís inicial no canvia (la prova de la matriu passa igual); (3) cap esdeveniment sense receptor queda documentat com si en tingués; (4) una prova per a cada funció nova; (5) la pregunta per a la junta, amb opcions A a D i recomanació, al [tauler](../decisions/tauler-preguntes.yml) i a [pendents](../decisions/pendents.md).
- **Regla o pregunta:** [matriu](../planning.md#rols-i-permisos-059-matriu) i decisió 059. La pregunta per a la junta, l'ha d'obrir qui faci l'encàrrec. PR `risc:mitja`; `risc:alt` si toca diners o permisos. **En part:** (a) a la #975, repàs dels altres llocs on passava el mateix (una llicència amb el càrrec anul·lat, l'avís del lloguer, el doble clic a «Altres ingressos») i dels comentaris dels avisos per correu; (b) a la #976, LC10 i MT6b; (c) a la #977, AJ11 i el C5 de la junta; (d) a la #978, B7 ([B-57](arees/b-diners.md#b-57)). Les preguntes: AC8 (P-1080), AC17 (P-1081), els esdeveniments de cancel·lació (P-1082) i els documents que obre la junta (P-1083). El criteri (3), a la #1002: els comentaris del codi ja diuen que ningú no escolta els dos esdeveniments de cancel·lació ni `activity_done`. Les quatre ja tenen resposta (decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md)): la P-1083 = A es queda com és, i la resta és feta a l'[ENC-055](#enc-055) (#1026). **Fet**, tret de DB2, que el pla reserva. L'MT13 (la càrrega inicial de l'inventari, T-M03-17) ja té funció des de la #982 ([ENC-034](#enc-034)).

<a id="enc-033"></a>
## ENC-033 · per a PILOT · millora

- **Què cal fer:** una tasca diària que torni a demanar les factures fallides ([D-48](arees/d-despeses-marge-ajuts.md#d-48), [MAN-45](mancances.md#resoltes)). El servei ja existia i cap tasca no el cridava: una factura fallida s'hi quedava per sempre i no deixava esborrar les dades de la persona (P-1046 = A).
- **On:** 09; `apps/invoicing/` (`tasks.py` i `services.py`) i les pantalles «Factura manual» i «Rectificatives».
- **Criteris d'acceptació:** (1) amb la facturació apagada, la tasca no fa res; (2) una factura que falla no atura les altres; (3) quan la factura surt, la persona ja es pot esborrar; (4) tornar a enviar el formulari no fa una segona factura; (5) si el servei falla, la pantalla ho diu; (6) una prova per a cada cas.
- **Regla o pregunta:** P-1046 = A (decisió 128) i regles del [09](../planning.md#M09-7-regles). Cap pregunta. PR `risc:alt` (facturació i una migració). **Fet** a la #966. La facturació continua apagada (P-02 i P-47); abans de connectar un servei real (P-293), cada petició ha de portar una clau perquè un segon intent no faci una altra factura.

<a id="enc-034"></a>
## ENC-034 · per a PILOT · millora

- **Què cal fer:** la càrrega inicial de l'inventari (T-M03-17; el permís MT13 no governava res, [MAN-36](mancances.md#millora)): (a) pujar un full de càlcul, veure què entrarà i confirmar-ho; (b) desfer una càrrega.
- **On:** 03; Material → Inventari → «Carrega l'inventari des d'un fitxer» (`/gestio/material/inventari/carrega/`); `apps/equipment/imports.py` i `views_imports.py`.
- **Criteris d'acceptació:** (1) la previsualització no escriu cap peça i diu l'error de cada fila; (2) confirmar és tot o res; una peça que ja hi és no canvia i un tipus que no existeix és un error; (3) el mateix contingut no es carrega dues vegades; (4) desfer demana motiu i només es pot si cap peça no s'ha assignat, revisat ni canviat; (5) només amb MT13; (6) tot queda al registre d'activitat; (7) dades inventades.
- **Regla o pregunta:** P-M03-G i CA-M03-17 ([M03](../planning.md#M03)). Cap pregunta. PR `risc:alt` (importació i migració). **Fet:** (a) a la #982 (el servei) i la #983 (la pantalla); (b) a la #989 ([C-95](arees/c-activitats-llicencies-material.md#c-95)). La T-M03-17 queda completa.

<a id="enc-035"></a>
## ENC-035 · per a PILOT · millora

- **Què cal fer:** que l'avís de marge baix i els dels ajuts arribin també a la safata, a més del correu ([MAN-47](mancances.md#resoltes)): (a) el marge baix ([D-12](arees/d-despeses-marge-ajuts.md#d-12)) i els terminis ([D-43](arees/d-despeses-marge-ajuts.md#d-43)); (b) els del paquet de justificació ([D-36](arees/d-despeses-marge-ajuts.md#d-36) i [D-44](arees/d-despeses-marge-ajuts.md#d-44)).
- **On:** 09; `apps/margins/alerts.py`, `apps/grants/reminders.py` i `package.py`, amb el servei d'avisos de la 00 ([A-89](arees/a-base-socis.md#a-89)).
- **Criteris d'acceptació:** (1) els reben els mateixos comptes que el correu, també sense correu de notificació; (2) l'enllaç només hi és si el compte pot obrir la pantalla; (3) cap avís no es repeteix; (4) els correus no canvien; (5) una prova per a cada avís.
- **Regla o pregunta:** RN-M09-14, RN-M09A-04 i RN-M09A-18 ([M09](../planning.md#M09)). Cap pregunta. PR `risc:alt`. **Fet:** (a) a la #984 i (b) a la #985. L'import d'una despesa anul·lada d'un paquet enviat, que RN-M09A-18 demana, és a l'avís de la safata i, des de la #1015 ([ENC-048](#enc-048)), també al correu.

<a id="enc-036"></a>
## ENC-036 · per a PILOT · millora

- **Què cal fer:** veure i canviar la llista de material típic d'una activitat concreta ([C-80](arees/c-activitats-llicencies-material.md#c-80), [MAN-46](mancances.md#resoltes)). El servei ja existia.
- **On:** 03 i 02; el botó «Material típic» de la fitxa de l'activitat i la taula «Properes activitats» de «Material típic»; `apps/equipment/typical.py`.
- **Criteris d'acceptació:** (1) només amb MT5; (2) sense llista pròpia, la pantalla ensenya la plantilla i en desar-la es copia; (3) una activitat feta o cancel·lada només es consulta; (4) no canvia les inscripcions fetes, el material assignat ni cap càrrec; (5) queda al registre; (6) e2e a 1280 i 390 px.
- **Regla o pregunta:** RN-M03-17 ([M03](../planning.md#M03)). Si s'ha de tornar a calcular el cost previst és la P-1072 (= C, decisió 130): no canvia sol, i la fitxa avisa i el deixa recalcular ([ENC-056](#enc-056), #1031). PR `risc:mitja`. **Fet** a la #986.

<a id="enc-037"></a>
## ENC-037 · per a PILOT · millora

- **Què cal fer:** que un ajut no es pugui marcar «justificat» amb un paquet sense cap despesa sense que ningú se n'adoni ([D-36](arees/d-despeses-marge-ajuts.md#d-36), [D-37](arees/d-despeses-marge-ajuts.md#d-37), [MAN-49](mancances.md#resoltes)).
- **On:** 09; «Justificació de l'ajut»; `apps/grants/package.py` i `views.py`.
- **Criteris d'acceptació:** (1) un avís i una casella obligatòria abans de generar-lo i abans d'enviar-lo, també si totes les despeses han quedat excloses; (2) el servidor ho torna a comprovar; (3) la confirmació queda al registre d'activitat; (4) un paquet amb despeses funciona com ara.
- **Regla o pregunta:** el pla no diu res d'un paquet buit: P-1084 = A (decisió 130), no es prohibeix. PR `risc:alt`. **Fet** a la #987.

<a id="enc-038"></a>
## ENC-038 · per a PILOT · millora

- **Què cal fer:** petits arranjaments de text trobats a les revisions: els valors del registre d'activitat, amb el nom en català ([A-22](arees/a-base-socis.md#a-22), [MAN-56](mancances.md#resoltes)); el nom de l'ajust al correu d'un canvi de diners ([F-15](arees/f-dashboard-configuracio.md#f-15)); «Torna als pagaments» ([B-33](arees/b-diners.md#b-33), [B-56](arees/b-diners.md#b-56)); el grup del menú a «Altres ingressos»; i avisos més clars sobre els ajuts en aprovar un esborrat ([A-25](arees/a-base-socis.md#a-25)).
- **On:** 00, 05b i 09; `apps/core/views/audit.py`, `apps/core/business_settings.py`, `apps/grants/privacy.py` i les plantilles.
- **Criteris d'acceptació:** (1) un estat, un rol o un consentiment surt amb el nom que ja té al codi; (2) cap permís ni cap dada no canvia; (3) una prova per a cada cas.
- **Regla o pregunta:** cap pregunta. PR `risc:mitja`. **Fet** a la #988. El que quedava del registre (les accions sense text, la columna «Camp» i els imports) ho han fet l'[ENC-044](#enc-044), l'[ENC-046](#enc-046) i l'[ENC-050](#enc-050).

<a id="enc-039"></a>
## ENC-039 · per a PILOT · millora

- **Què cal fer:** la pantalla dels tipus de material ([C-96](arees/c-activitats-llicencies-material.md#c-96), [MAN-54](mancances.md#resoltes)): afegir-ne, canviar-los i desactivar-los.
- **On:** 03; Material → Inventari → «Tipus de material» (`/gestio/material/tipus/`); `apps/equipment/`.
- **Criteris d'acceptació:** (1) l'editen els qui tenen MT8 d'edició i el Responsable de cursos només el veu; la matriu no canvia; (2) el nom és únic, sense distingir majúscules ni accents; (3) un tipus no s'esborra mai; (4) la mida d'un tipus en ús no canvia; (5) queda al registre.
- **Regla o pregunta:** T-M03-02 i VC-27 ([M03](../planning.md#M03)); regla «Valors i llistes de negoci» de `CLAUDE.md`. Què passa amb un tipus desactivat a les inscripcions noves és la P-1085 (= A, decisió 130): no es demana. PR `risc:mitja`. **Fet** a la #990. La marca d'un tipus desactivat a «Material típic» és feta a la #1000 ([ENC-044](#enc-044)). Un detall sense encàrrec: el nom de l'MT8 a la matriu només parla de centres i tarifes.

<a id="enc-040"></a>
## ENC-040 · per a PILOT · millora

- **Què cal fer:** que el butlletí faci cas del que diu la persona ([MAN-50](mancances.md#resoltes)): (a) retirar el consentiment al perfil atura el butlletí ([A-31](arees/a-base-socis.md#a-31)); (b) la subscripció segueix el correu d'entrada quan canvia ([A-11](arees/a-base-socis.md#a-11), [E-36](arees/e-web.md#e-36)); i què se'n fa de la preferència que tria el subscriptor ([E-35](arees/e-web.md#e-35), [E-40](arees/e-web.md#e-40)).
- **On:** 07, 01 i 00; `apps/website/newsletter.py`, `apps/members/views/personal.py` i `apps/accounts/email_links.py`.
- **Criteris d'acceptació:** (1) l'efecte de retirar-lo és immediat, també en un enviament que ja és a la cua; (2) la subscripció només es mou amb el consentiment de la mateixa persona, i un «no» posterior de l'adreça nova mana; (3) els enllaços de baixa ja enviats continuen valent; (4) `website.newsletter_enabled` continua apagat; (5) proves amb dades inventades.
- **Regla o pregunta:** CA-17.3 de la [spec 00](../../specs/00-base-comuna/spec.md) i decisió [122](../decisions/122-retirada-del-butlleti-posterior-a-la-sollicitud.md). PR `risc:alt` (RGPD). **Fet:** (a) a la #991, (b) a la #992 i la resta, la preferència (P-1073 = A) i la casella «No vull rebre informació d'activitats» (P-1076 = A), a l'[ENC-058](#enc-058) (#1032).

<a id="enc-041"></a>
## ENC-041 · per a PILOT · millora

- **Què cal fer:** destruir, passat el termini legal, el PDF de les factures d'una persona esborrada, que porta el nom i el document ([A-29](arees/a-base-socis.md#a-29), [D-51](arees/d-despeses-marge-ajuts.md#d-51), [MAN-55](mancances.md#millora)), i que el termini compti també l'última factura.
- **On:** 00 i facturació; `apps/core/locked_data.py` (la mateixa tasca diària) i `apps/invoicing/`; variable `EXPIRED_INVOICE_PDFS_DESTROY_ENABLED`.
- **Criteris d'acceptació:** (1) apagat, no es destrueix res; (2) encès, només el PDF de persones esborrades amb el termini vençut i la identitat ja destruïda; (3) la factura conserva el número, els imports i les dates; (4) queda al registre, sense cap nom; (5) una factura posterior allarga el termini; (6) proves amb dades inventades.
- **Regla o pregunta:** decisions 028 i 058 (punt 7) i T-M09-29 ([M09](../planning.md#M09)). PR `risc:alt` (RGPD). **Fet** a la #993, apagat (irreversible): la P-1074 té resposta (A, decisió 130), i encendre'l a producció demana el sí escrit del propietari. El nom i el NIF que no són de cap persona de la plataforma (P-1075 = A) són a l'[ENC-052](#enc-052).

<a id="enc-042"></a>
## ENC-042 · per a PILOT · millora

- **Què cal fer:** decidir quant de temps es guarden el titular i l'IBAN xifrat d'un mandat que ja no val ([B-20](arees/b-diners.md#b-20), [B-25](arees/b-diners.md#b-25), [MAN-58](mancances.md#millora)), i després destruir-los. Quan es va escriure, no es destruïen mai.
- **On:** 05a i 00; `apps/payments/` (el mandat i el seu IBAN xifrat).
- **Criteris d'acceptació:** (1) la pregunta, amb opcions i recomanació, al [tauler](../decisions/tauler-preguntes.yml) i a [pendents](../decisions/pendents.md); (2) quan hi hagi resposta, una tasca que destrueixi només el que ha vençut, apagada fins al sí del propietari.
- **Regla o pregunta:** P-1077 = A (decisió 130; irreversible: RGPD i dades xifrades); decisions [044](../decisions/044-domiciliacio-sepa-iban-i-mandat-xifrats.md) i 115 (Q-14). **Fet:** la pregunta, a la #994; la destrucció, a l'[ENC-053](#enc-053) (#1041), apagada. No bloqueja el nivell 1.

<a id="enc-043"></a>
## ENC-043 · per a PILOT · millora

- **Què cal fer:** que la secretaria pugui retirar el consentiment d'imatges d'un soci que ho demana al club, també d'un menor de 14 anys, que no té compte ([A-90](arees/a-base-socis.md#a-90), [MAN-52](mancances.md#resoltes)).
- **On:** 01 i 00; fitxa del soci → «Consentiments»; `apps/members/member_edit.py` i `apps/core/consents.py`.
- **Criteris d'acceptació:** (1) motiu obligatori i al registre d'activitat; (2) només es pot retirar, mai donar; (3) ningú no ho fa del seu propi soci; (4) es retira també el consentiment que venia de Cluber; (5) les fotos amb menors on consta la persona es retiren soles ([C-52](arees/c-activitats-llicencies-material.md#c-52)); (6) amb P5, P4 i C2, i sense, «no trobat»; (7) dades inventades.
- **Regla o pregunta:** decisió 128 (P-1050 = B) i [protocol de menors](../protocols/proteccio-de-menors.md), §5. Cap pregunta. PR `risc:alt` (RGPD). **Fet** a la #995.

<a id="enc-044"></a>
## ENC-044 · per a PILOT · millora

- **Què cal fer:** quatre arranjaments de les revisions: el registre d'activitat, amb el nom dels camps, les llistes i els imports en euros ([A-22](arees/a-base-socis.md#a-22), [MAN-56](mancances.md#resoltes)); la marca d'un tipus de material desactivat a «Material típic» ([C-80](arees/c-activitats-llicencies-material.md#c-80)); mirar si una factura fallida pot aturar un esborrat ([D-51](arees/d-despeses-marge-ajuts.md#d-51)); i la fila B6 de les [portes del nivell 2](../estat/portes-nivell-2.md).
- **On:** 00, 03 i 09; `apps/core/views/audit.py`, `apps/equipment/views_typical.py` i les plantilles.
- **Criteris d'acceptació:** (1) un camp surt amb el nom del model o de l'ajust; (2) els imports, en euros; (3) el que es desa no canvia i un valor que no s'entén surt igual; (4) els valors ocults (C1, C2) ho continuen sent; (5) un tipus desactivat es distingeix a la llista i als dos formularis.
- **Regla o pregunta:** si s'apaga la facturació i queda una factura fallida, el pla no deia si mana l'esborrat o la factura: P-1086 = A (decisió 130), el tresorer la pot tancar ([ENC-051](#enc-051), #1025). PR `risc:mitja`. **Fet** a la #1000.

<a id="enc-045"></a>
## ENC-045 · per a PILOT · millora

- **Què cal fer:** el que va sortir en escriure les guies (ENC-020): (a) enllaços que faltaven (de «Homologacions» a [C-47](arees/c-activitats-llicencies-material.md#c-47), de Participants a les titulacions d'un soci, [C-49](arees/c-activitats-llicencies-material.md#c-49), i de l'informe per departament al marge, [D-10](arees/d-despeses-marge-ajuts.md#d-10)), «Demana la baixa» al club i cap número de mòdul ni codi intern als textos; (b) pantalla per a les agències de titulació ([C-03](arees/c-activitats-llicencies-material.md#c-03)) i per registrar la llicència que una altra persona ja té ([C-62](arees/c-activitats-llicencies-material.md#c-62)).
- **On:** 02, 06 i 09; Homologacions, Participants, Informe per departament, Catàleg de cursos i Llicències.
- **Criteris d'acceptació:** (1) cada enllaç surt només amb el permís de la pantalla on porta, i la matriu no canvia; (2) l'agència de destinació no es pot desactivar; (3) només es pot triar una persona que ha sortit a la cerca; (4) la llicència no fa cap càrrec ni cap tramitació i queda al registre; (5) una prova mira que cap text visible porti un codi intern.
- **Regla o pregunta:** VC-55, RN-M06-14 i P-572 = A. Cap pregunta nova; qui rep la baixa continua a la P-1136. PR `risc:mitja`. **Fet** a la #1001. Unes quantes etiquetes internes dels models encara porten el número d'un mòdul: canviar-les demana una migració.

<a id="enc-046"></a>
## ENC-046 · per a PILOT · millora

- **Què cal fer:** que cada acció que el codi escriu al registre d'activitat tingui un nom en català ([A-22](arees/a-base-socis.md#a-22), [MAN-56](mancances.md#resoltes)), i els comentaris del codi que quedaven de l'[ENC-032](#enc-032).
- **On:** 00; `apps/core/audit_labels.py` i `apps/core/views/audit.py`.
- **Criteris d'acceptació:** (1) una prova llegeix el codi i falla si una acció no té nom o si dos noms són iguals; (2) els filtres van per ordre alfabètic del nom; (3) no canvia el que es desa ni qui ho veu.
- **Regla o pregunta:** cap pregunta. PR `risc:baix`. **Fet** a la #1002. Els noms no els ha llegit encara ningú de la secretaria.

<a id="enc-047"></a>
## ENC-047 · per a PILOT · important

- **Què cal fer:** triar a la fitxa del catàleg el nivell oficial que es tramita a la federació ([C-01](arees/c-activitats-llicencies-material.md#c-01), [MAN-57](mancances.md#resoltes)). Cap pantalla no el podia posar, i per això cap certificat no obria la tramitació de primera estrella ([C-47](arees/c-activitats-llicencies-material.md#c-47)).
- **On:** 02; Activitats → Catàleg de cursos → «Fitxa nova» i «Dades de la fitxa»; `apps/activities/catalogue.py` i `forms.py`.
- **Criteris d'acceptació:** (1) amb AC6 i el valor anterior al registre; (2) només nivells actius de l'agència de destinació; (3) una fitxa sense nivell es comporta com abans; (4) e2e: el responsable tria el nivell, s'emet el certificat i la secretaria veu l'alumne a la llista.
- **Regla o pregunta:** RN-M02-52 i RN-M02-57 ([M02, addenda de la 104](../planning.md#M02-addenda-104)). Quins cursos en porten ho ha de dir el responsable de cursos i sortides [A verificar]. PR `risc:mitja`. **Fet** a la #1003.

<a id="enc-048"></a>
## ENC-048 · per a PILOT · millora

- **Què cal fer:** el que va sortir de seguir tots els enllaços amb l'any de dades de demostració: dos enllaços que portaven a «no trobat» (el nom d'un projecte, [C-03](arees/c-activitats-llicencies-material.md#c-03), i «Torna a la fitxa de l'activitat», [C-51](arees/c-activitats-llicencies-material.md#c-51)) i l'import d'una despesa anul·lada al correu d'un paquet ja enviat ([D-44](arees/d-despeses-marge-ajuts.md#d-44)).
- **On:** 02 i 09; el catàleg, «Resultats ambientals» i el correu `avis-ajut-paquet`.
- **Criteris d'acceptació:** (1) l'enllaç d'un projecte només surt amb AC14, i el de l'activitat, amb AC7; (2) el correu diu l'import, i cap dada personal; (3) la matriu no canvia.
- **Regla o pregunta:** RN-M09A-18. Cap pregunta. PR `risc:baix`. **Fet** a la #1015.

<a id="enc-049"></a>
## ENC-049 · per a PILOT · millora

- **Què cal fer:** dos textos petits de la passada de revisió: a la fitxa del catàleg, «Mode de requisits per defecte» deia «Cap» quan el que val és l'ajust general ([C-01](arees/c-activitats-llicencies-material.md#c-01)); i als subscriptors del butlletí, «Baixa el CSV» quan la resta de pantalles diuen «Descarrega el CSV» ([E-47](arees/e-web.md#e-47)).
- **On:** 02 i 07; `apps/activities/forms.py` i `templates/website/admin/subscribers.html`.
- **Criteris d'acceptació:** (1) l'opció buida diu el valor de l'ajust general, com als tipus de sortida; (2) el que es desa no canvia.
- **Regla o pregunta:** cap pregunta. PR `risc:baix`. **Fet** a la #1018.

<a id="enc-050"></a>
## ENC-050 · per a PILOT · millora

- **Què cal fer:** dues coses que va trobar la passada del catàleg fins a la #1017: uns quants camps del registre d'activitat sortien en anglès («Role», «Name», «Status»; [A-22](arees/a-base-socis.md#a-22), [MAN-56](mancances.md#resoltes)), i la pantalla d'una remesa ensenyava el codi «(P-233)» ([B-28](arees/b-diners.md#b-28)).
- **On:** 00 i 05b; `apps/core/views/audit.py` i `templates/payments/remittance.html`.
- **Criteris d'acceptació:** (1) «Rol», «Nom», «Número» i «Estat» surten en català a tots els objectes; (2) el que es desa no canvia; (3) l'avís de la remesa continua, perquè la P-233 és oberta.
- **Regla o pregunta:** cap pregunta nova. PR `risc:baix`. **Fet** a la #1020. No toca els textos «(P-727)» i «(P-728)» de la web de la demostració, que va treure l'[ENC-057](#enc-057) (#1027, P-1131 = C), ni els noms d'objectes amb número de mòdul, que demanen una migració.

<a id="enc-051"></a>
## ENC-051 · per a PILOT · important

- **Què cal fer:** Que el tresorer pugui tancar una factura fallida com a «no s'emetrà», amb motiu, també amb la facturació apagada.
- **On:** 09; Facturació; `apps/invoicing`.
- **Criteris d'acceptació:** (1) motiu obligatori i registre; (2) la factura es conserva i no es torna a demanar mai; (3) l'esborrat de la persona ja no hi queda aturat; (4) només amb el permís de factures del tresorer.
- **Regla o pregunta:** P-1086 = A. PR `risc:alt`. Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1025 ([D-52](arees/d-despeses-marge-ajuts.md#d-52)).

<a id="enc-052"></a>
## ENC-052 · per a PILOT · millora

- **Què cal fer:** Sis anys després de l'última despesa o factura, el nom i el NIF d'un proveïdor o client que sigui una persona passen a ser una referència.
- **On:** 09; `apps/expenses` i `apps/invoicing`, tasca periòdica.
- **Criteris d'acceptació:** (1) interruptor apagat; (2) cap import, data ni número no canvia; (3) si no se sap que és una persona, no es toca; (4) repetir-ho no fa res més.
- **Regla o pregunta:** P-1075 = A i RN-M09-31. No s'encén a producció sense el sí escrit del propietari. PR `risc:alt` (RGPD). Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1040 ([D-53](arees/d-despeses-marge-ajuts.md#d-53)), apagat, amb errors corregits a la #1050. Encendre-la a producció demana el sí escrit del propietari (H8 de la [checklist](../checklist-produccio.md)); la P-1210 (el registre d'activitat), la P-1211 (els documents) i la P-1232 (la despesa d'un ajut) són fetes a l'[ENC-064](#enc-064), la P-1235 (el concepte de l'extracte i el pagador), a l'[ENC-101](#enc-101), i la P-1263 i la P-1264 (el motiu d'excloure una línia, un comprovant i el document d'un altre ingrés), a l'[ENC-113](#enc-113).

<a id="enc-053"></a>
## ENC-053 · per a PILOT · millora

- **Què cal fer:** Sis anys després que un mandat deixi de valer, es destrueixen l'IBAN xifrat i el nom del titular; la referència i les dates es queden.
- **On:** 05a; `apps/payments`, tasca periòdica.
- **Criteris d'acceptació:** (1) interruptor apagat; (2) mai un mandat actiu o recent; (3) cap IBAN ni nom al registre; (4) les pantalles i les remeses antigues continuen obrint-se.
- **Regla o pregunta:** P-1077 = A; el termini, confirmat amb el banc abans d'encendre-ho [A verificar]. No s'encén a producció sense el sí escrit del propietari. PR `risc:alt` (RGPD). Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1041 ([B-58](arees/b-diners.md#b-58)), apagat, amb errors corregits a la #1050. Encendre-la a producció demana el sí escrit del propietari (H8 de la [checklist](../checklist-produccio.md)) i que el banc confirmi el termini. El motiu escrit en revocar un mandat és la P-1222.

<a id="enc-054"></a>
## ENC-054 · per a PILOT · important

- **Què cal fer:** Que un menor de 14 a 17 anys, o un soci de menys de 14, surti a «Participants» amb «Falta l'autorització» fins que el taulell o el responsable registra que la té.
- **On:** 02; Participants i Passar llista.
- **Criteris d'acceptació:** (1) qui i quan, sense cap document; (2) sense ella no es pot marcar com a assistent, tampoc sense connexió; (3) qui no pot veure l'edat, no la veu; (4) exportació i esborrat RGPD.
- **Regla o pregunta:** P-1053 = B i [protocol de menors](../protocols/proteccio-de-menors.md), §6. PR `risc:alt` (menors i RGPD). Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1030 ([C-97](arees/c-activitats-llicencies-material.md#c-97)); a la #1045, la marca surt també a «Pendents de pagament». Després, P-1220 = A (a totes les activitats) i P-1221 = B (es pot desfer: [ENC-074](#enc-074)).

<a id="enc-055"></a>
## ENC-055 · per a PILOT · important

- **Què cal fer:** Que la llista de participants i el CSV demanin AC8 (la junta deixa de veure els noms), que el permís AC17, que no fa res, surti de la matriu, i que la RN-M03-21 digui el que fa el codi.
- **On:** 02, 03 i 00; Participants, matriu de permisos i pla.
- **Criteris d'acceptació:** (1) la junta continua veient l'ocupació i l'horari i cap nom; (2) els altres rols veuen el mateix que abans; (3) les propostes de devolució continuen creant-se soles.
- **Regla o pregunta:** P-1080, P-1081 i P-1082 = B. PR `risc:alt` (permisos). Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1026 ([C-57](arees/c-activitats-llicencies-material.md#c-57)).

<a id="enc-056"></a>
## ENC-056 · per a PILOT · millora

- **Què cal fer:** Que la fitxa de l'activitat avisi que el material típic ha canviat i porti un botó per tornar a calcular el cost previst.
- **On:** 02 i 03; fitxa de l'activitat.
- **Criteris d'acceptació:** (1) el cost no canvia sol; (2) el botó, només amb AC23, amb confirmació i registre; (3) corregir-lo a mà també treu l'avís.
- **Regla o pregunta:** P-1072 = C, RN-M02-43 i RN-M03-25. Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1031 ([C-15](arees/c-activitats-llicencies-material.md#c-15)); a la #1037, la còpia d'una activitat surt amb el cost calculat, i a la #1045, l'avís surt també en canviar el tipus d'una sortida. Les dates i el lloc (P-1231 = B), a l'[ENC-074](#enc-074).

<a id="enc-057"></a>
## ENC-057 · per a PILOT · important

- **Què cal fer:** Treure els codis interns, com «(P-728)», dels textos de la web, i que la demo i les proves surtin amb les fotos del club que ja són al repositori.
- **On:** 07; pàgines inicials i dades de demostració.
- **Criteris d'acceptació:** (1) una prova falla si torna a sortir cap codi; (2) la secretaria valida les dades abans de producció (checklist, H7); (3) l'interruptor d'imatges continua apagat per defecte.
- **Regla o pregunta:** P-1131 = C, P-1130 = B i decisió 107. Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1027 ([E-06](arees/e-web.md#e-06), [E-19](arees/e-web.md#e-19)).

<a id="enc-058"></a>
## ENC-058 · per a PILOT · important

- **Què cal fer:** Que qui escriu el butlletí marqui a quines preferències arriba, i que la casella «No vull rebre informació d'activitats» també l'aturi.
- **On:** 07, 02 i 06; Butlletí i formularis d'inscripció i de llicència.
- **Criteris d'acceptació:** (1) qui no n'ha triat cap el rep sempre; (2) la casella val com una baixa; (3) el butlletí continua apagat.
- **Regla o pregunta:** P-1073 i P-1076 = A, i RN-M07-06. PR `risc:alt` (RGPD). Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1032 ([E-40](arees/e-web.md#e-40), [E-41](arees/e-web.md#e-41)); a la #1045, el «no» d'un menor de 14 anys es desa per al representant. La P-1230 i la P-1233 (= B) són fetes a l'[ENC-066](#enc-066).

<a id="enc-059"></a>
## ENC-059 · per a PILOT · millora

- **Què cal fer:** Un botó a la safata d'avisos per marcar-los tots com a llegits.
- **On:** 00; Avisos.
- **Criteris d'acceptació:** (1) només els avisos del compte que entra; (2) només els que ja hi eren en obrir la pàgina; (3) el comptador del menú baixa.
- **Regla o pregunta:** Petició del propietari del 23/12/2026; [sistema de disseny](../design-system.md), §6.36. Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1028 ([A-89](arees/a-base-socis.md#a-89)). El sistema de disseny encara el dona per no fet: [ENC-062](#enc-062).

<a id="enc-060"></a>
## ENC-060 · per a PILOT · millora

- **Què cal fer:** Trobar i arreglar la causa de les proves que fallen de tant en tant al CI, i posar al dia el missatge del hook amb la decisió 129.
- **On:** Proves e2e, `test_periodes` i `.claude/hooks/`.
- **Criteris d'acceptació:** (1) cap prova saltada ni desactivada; (2) cada causa, reproduïda o dita tal com és; (3) el hook no comprova menys que abans.
- **Regla o pregunta:** Petició del propietari del 23/12/2026 i decisió 129. Decisió [130](../decisions/130-respostes-del-propietari-del-23-12-2026.md). **Fet** a la #1049. Només proves i eines: no canvia res de l'app.

<a id="enc-061"></a>
## ENC-061 · per a PILOT · important

- **Què cal fer:** Que la baixa d'un soci revoqui el seu mandat de domiciliació amb motiu «baixa». Avui continua actiu fins que caduca, i una quota pendent encara podria entrar en una remesa.
- **On:** 01 i 05a; aprovació de la baixa i `apps/payments/mandates.py`.
- **Criteris d'acceptació:** (1) el mandat queda revocat quan la baixa té efecte, a la mateixa operació; (2) una quota pendent no entra a cap remesa nova i es pot pagar d'una altra manera; (3) si té un rebut que ja pot ser al banc, la tresoreria rep l'avís; (4) qui torna a ser soci en pot signar un de nou.
- **Regla o pregunta:** Regla L-M05a-05, ja aprovada; error trobat a l'ENC-053 (23/12/2026). PR `risc:alt` (pagaments). **Fet** a la #1044 ([B-20](arees/b-diners.md#b-20)); el text del correu, a la #1046 (P-1225). La targeta guardada d'un soci de baixa és la P-1224.

<a id="enc-062"></a>
## ENC-062 · per a PILOT · millora

- **Què cal fer:** posar al dia el §6.36 «Safata d'avisos» del [sistema de disseny](../design-system.md). Encara diu que «Marca'ls tots com a llegits» és un seguiment i que no és d'aquesta peça, i des de la #1028 ([ENC-059](#enc-059)) la pantalla ja té el botó, amb el text «Marca-ho tot com a llegit».
- **On:** `docs/design-system.md`, §6.36 («Seguiment per a l'ENC-004» i «No és d'aquesta peça»); [A-89](arees/a-base-socis.md#a-89).
- **Criteris d'acceptació:** (1) el text descriu el botó: quan surt, quins avisos marca i on va a la pantalla; (2) no diu enlloc que falta; (3) si DISSENY en canvia l'aspecte, captures a 1280 i 390 px.
- **Regla o pregunta:** cap pregunta. PR `risc:baix` si només és el document.

<a id="enc-063"></a>
## ENC-063 · per a PILOT · important

- **Què cal fer:** l'esborrat d'una persona neteja els motius lliures i s'espera si té una llicència en tràmit.
- **On:** `apps/activities/privacy.py`, `apps/payments/` i `apps/licences/`.
- **Criteris d'acceptació:** (1) cap motiu lliure de la persona no queda al registre ni a la seva fila; queden l'acció i la referència; (2) amb una llicència pagada o tramitada que la federació no ha emès, l'esborrat s'espera i ho diu; (3) s'allibera quan s'emet o es cancel·la.
- **Regla o pregunta:** P-1138 = B, P-1222 = A, P-1041 = A. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (RGPD).

<a id="enc-064"></a>
## ENC-064 · per a PILOT · millora

- **Què cal fer:** les destruccions arriben al registre d'activitat i als documents, i els ajuts compten des que es tanquen.
- **On:** `apps/expenses/retention.py`, `apps/invoicing/retention.py`, `apps/grants/` i el registre de la 00.
- **Criteris d'acceptació:** (1) apagat, no canvia res; (2) el registre només es pot modificar per a aquestes referències; (3) un document amb algú que encara no ha vençut no es toca; (4) l'import, la data i el número es queden.
- **Regla o pregunta:** P-1210 = A, P-1211 = A, P-1232 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (destrueix dades). No s'encén a producció sense el sí escrit del propietari.

<a id="enc-065"></a>
## ENC-065 · per a PILOT · important

- **Què cal fer:** els PDF de la web, sense metadades.
- **On:** `apps/website/media.py`.
- **Criteris d'acceptació:** (1) el PDF desat no porta autor, programa ni XMP; (2) un PDF xifrat o malmès es rebutja amb un missatge clar; (3) l'interruptor continua apagat.
- **Regla o pregunta:** P-691 = A, amb la dependència `pypdf`. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (dependència nova).

<a id="enc-066"></a>
## ENC-066 · per a PILOT · millora

- **Què cal fer:** butlletí: un avís a qui l'hi aturen, i les preferències antigues a la pantalla d'enviar.
- **On:** `apps/website/newsletter.py` i els formularis públics.
- **Criteris d'acceptació:** (1) un sol correu, amb un enllaç per tornar-s'hi a subscriure, que no fa res només obrint-lo; (2) el formulari no revela si l'adreça hi era; (3) qui envia veu les preferències antigues; (4) el butlletí continua apagat.
- **Regla o pregunta:** P-1230 = B, P-1233 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (RGPD).

<a id="enc-067"></a>
## ENC-067 · per a PILOT · important

- **Què cal fer:** textos provisionals de la web: avís legal, galetes, formació i la revista.
- **On:** `apps/website/`, pàgines inicials.
- **Criteris d'acceptació:** (1) les dues pàgines legals ensenyen «Text provisional» fins que qui edita la web el treu; (2) les galetes que hi surten són les que la plataforma posa; (3) cap preu escrit a mà a «Formació»; (4) la revista, sense coberta.
- **Regla o pregunta:** P-1132 = C, P-730 = B, P-726 = B, P-727 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:mitja`.

<a id="enc-068"></a>
## ENC-068 · per a PILOT · important

- **Què cal fer:** conciliació: referències amb qualsevol prefix, línies desfetes, motiu en casar a mà i liquidacions només amb la seva línia.
- **On:** `apps/treasury/`.
- **Criteris d'acceptació:** (1) una referència antiga es continua proposant si canvia el prefix; (2) una línia desfeta va «a revisar» sense proposta; (3) sense motiu, no es casa a mà; (4) cap liquidació no es confirma sense línia del banc.
- **Regla o pregunta:** P-100 = B, P-113 = C, P-337 = B, P-366 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (diners).

<a id="enc-069"></a>
## ENC-069 · per a PILOT · important

- **Què cal fer:** una targeta deixada a mitges i les transferències.
- **On:** `apps/payments/`.
- **Criteris d'acceptació:** (1) «Paga ara» torna a la mateixa ordre i no hi pot haver dos cobraments; (2) la transferència conciliada té el seu rebut quan l'altre intent acaba; (3) els textos diuen qui confirma; (4) als 30 dies (ajust), «pendent» i un sol recordatori.
- **Regla o pregunta:** P-83 = B, P-137 = B, P-138 = C, P-139 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (pagaments).

<a id="enc-070"></a>
## ENC-070 · per a PILOT · important

- **Què cal fer:** notificacions sense intent, devolucions i pagaments anul·lats: que algú se n'assabenti.
- **On:** `apps/payments/`, i avisos a activitats i llicències.
- **Criteris d'acceptació:** (1) una notificació es tanca amb una nota; (2) en tornar una quota sencera, la tresoreria rep un avís i el soci no canvia; (3) en anul·lar un pagament a mà, qui porta la inscripció o la llicència rep un avís; (4) el botó per reenviar l'alternativa, a la fitxa del soci, només amb B7; (5) el pagador rep un correu de la devolució i, si és parcial, el rebut ho diu.
- **Regla o pregunta:** P-378 = B, P-251 = C, P-1087 = A, P-310 = A, P-229 = A i RN-M05b-17. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (pagaments).

<a id="enc-071"></a>
## ENC-071 · per a PILOT · important

- **Què cal fer:** targeta guardada: avís abans de cobrar i esborrat el dia de la baixa.
- **On:** `apps/payments/checkout.py` i `saved_cards`.
- **Criteris d'acceptació:** (1) sense avís enviat, no es cobra; (2) el correu diu l'import, el dia i els quatre darrers dígits; (3) la baixa esborra la targeta a la mateixa operació; (4) el cobrament automàtic continua apagat.
- **Regla o pregunta:** P-302 = B, P-1224 = A. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (pagaments).

<a id="enc-072"></a>
## ENC-072 · per a PILOT · important

- **Què cal fer:** mandats: triar i signar en un sol pas, invitació amb activació i estat del mandat al llistat.
- **On:** `apps/payments/`, amb un servei a `apps/accounts/`.
- **Criteris d'acceptació:** (1) signar des de «Com pago la quota» desa «domiciliació»; (2) l'enllaç d'activació és d'un sol ús i caduca; (3) el llistat diu si el mandat ha caducat, és bloquejat o revocat, i el recompte ho separa.
- **Regla o pregunta:** P-197 = B, P-198 = B, P-305 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (mandats).

<a id="enc-073"></a>
## ENC-073 · per a PILOT · millora

- **Què cal fer:** un avís quan un esdeveniment intern esgota els reintents.
- **On:** `apps/core/events.py`.
- **Criteris d'acceptació:** (1) un sol correu a l'administrador, sense cap dada personal; (2) un error que es repeteix no omple la bústia.
- **Regla o pregunta:** P-245 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:mitja`.

<a id="enc-074"></a>
## ENC-074 · per a PILOT · important

- **Què cal fer:** cursos amb sessió, autoritzacions que es poden desfer i cost antic per dates o lloc.
- **On:** `apps/activities/`.
- **Criteris d'acceptació:** (1) un curs sense cap sessió amb instructor no es publica i el missatge ho diu; (2) una autorització es desfà amb motiu si la persona no consta com a assistent; (3) canviar les dates o el lloc fa sortir l'avís del cost.
- **Regla o pregunta:** P-1116 = B, P-1221 = B, P-1231 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (menors).

<a id="enc-075"></a>
## ENC-075 · per a PILOT · important

- **Què cal fer:** titulacions declarades: retirar, rebutjar i apagar.
- **On:** `apps/activities/`.
- **Criteris d'acceptació:** (1) el soci en retira una que no s'ha verificat; (2) la secretaria en rebutja una amb motiu; (3) amb l'ajust apagat no se'n declaren de noves.
- **Regla o pregunta:** P-1117 = C. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (dades personals).

<a id="enc-076"></a>
## ENC-076 · per a PILOT · important

- **Què cal fer:** pantalla «Sol·licituds de baixa» d'una activitat.
- **On:** `apps/activities/`, menú d'activitats i matriu de permisos.
- **Criteris d'acceptació:** (1) cada sol·licitud té estat, qui l'ha tractada i motiu; (2) un permís nou, també per a la secretaria, que no li deixa fer inscripcions presencials; (3) el soci sap la resposta; (4) cap diner no es torna sol.
- **Regla o pregunta:** P-1136 = C, sense cap devolució automàtica. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (permisos).

<a id="enc-077"></a>
## ENC-077 · per a PILOT · important

- **Què cal fer:** la fitxa resumida d'un participant, per a qui porta l'activitat, i el llistat de persones sense administració.
- **On:** `apps/activities/`, `apps/members/` i matriu de permisos.
- **Criteris d'acceptació:** (1) el responsable de cursos i l'instructor de l'activitat veuen titulacions i requisits, sense cap dada de contacte; (2) un altre instructor, no; (3) la junta continua sense veure cap nom.
- **Regla o pregunta:** P-1137 = C, P-1118 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:alt` (permisos).

<a id="enc-078"></a>
## ENC-078 · per a PILOT · millora

- **Què cal fer:** adjunts de medi ambient abans de la sortida, i el servei de mapes com a ajust.
- **On:** `apps/activities/`.
- **Criteris d'acceptació:** (1) un PDF es pot pujar abans; (2) es retira amb motiu i queda al registre; (3) l'adreça del mapa es canvia des de l'app i només admet `https:`.
- **Regla o pregunta:** P-1133 = C, P-1119 = B. Decisió [131](../decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md). PR `risc:mitja`.

<a id="enc-079"></a>
## ENC-079 · per a PILOT · millora

- **Què cal fer:** que les proves que desfan i refan migracions deixin la base de proves tal com l'han trobada. Tres (agències, ubicació dels llocs i nivells) s'enduien els rols, els permisos i els ajustos, i la passada següent amb `--reuse-db` fallava en altres fitxers.
- **On:** 00; `conftest.py` (`CommittedDataTestCase`) i les proves de migració de cada mòdul.
- **Criteris d'acceptació:** (1) l'error, reproduït abans d'arreglar-lo; (2) un sol arreglo, a la peça comuna, que també val per a les proves de migració que vinguin; (3) cap prova saltada ni desactivada.
- **Regla o pregunta:** cap pregunta. PR `risc:baix`: només proves.

<a id="enc-080"></a>
## ENC-080 · per a PILOT · important

- **Què cal fer:** una passada de revisió dels lots Q i R. (1) «Per fer ara» del tresorer i de l'administrador no compta les transferències que esperen el rebut: surt sol. (2) Una factura no pot tenir una data futura (s'acceptava l'any 9999). (3) El missatge als inscrits no enllaça ni torna a una fitxa que qui l'envia no pot obrir. (4) Una transferència no paga un càrrec que ja és en una remesa: la remesa es liquida sencera i ja no es podia casar.
- **On:** 00 (`accounts/work_queue.py`), 09 (`expenses/services.py`), 02 (`views/message.py`) i 04 (`treasury/reconciliation.py`).
- **Criteris d'acceptació:** cada error, primer amb la prova que el reprodueix; cap migració; el rebut que espera es continua veient a «Pagaments»; la conciliació d'una transferència amb una targeta o un Bizum en curs continua com a la P-137 (B).
- **Regla o pregunta:** P-137 (B, decisió 131), P-224 i RN-T17. PR `risc:alt`: toca la conciliació.

<a id="enc-081"></a>
## ENC-081 · per a PILOT · important

- **Què cal fer:** anul·lar una remesa creada per error, o rebutjada sencera pel banc, amb motiu. Els intents queden «fallit» i les quotes es poden tornar a pagar o entrar en una remesa nova. De passada, la data de valor en pagar una despesa, i la del contramoviment en anul·lar-la, no poden ser futures (s'acceptava l'any 9999).
- **On:** 05b, «Anul·la la remesa…» a la fitxa de la remesa (`payments/remittances.py`, `payments/remittance_views.py`); 09, la fitxa d'una despesa (`expenses/views.py`).
- **Criteris d'acceptació:** (1) tot o res, amb motiu i registre d'activitat; (2) es rebutja si la remesa ja és casada amb el banc, si algun rebut ja és cobrat o retornat, o si l'extracte té una línia oberta amb el seu import; (3) amb el fitxer descarregat, demana la casella «He comprovat al banc que no n'ha abonat cap part», que queda al registre; (4) anul·lar i casar alhora no surten bé totes dues; (5) només qui pot crear remeses; (6) la confirmació diu que no s'ha d'anul·lar si el banc n'ha abonat una part, que el fitxer que ja és al banc s'anul·la allà i que els socis rebran un avís nou amb la remesa nova.
- **Regla o pregunta:** [L-M05b-04 i L-M05b-05](../planning.md#M05b-9-criteris), RN-M05b-04 i P-224. Cap canvi de regla. PR `risc:alt` (pagaments).

<a id="enc-084"></a>
## ENC-084 · per a PILOT · important

- **Què cal fer:** una activitat cancel·lada amb despeses es pot tancar econòmicament i el marge mostra la pèrdua; el tresorer hi reparteix la factura de cancel·lació del centre. Fins ara no s'hi podia repartir res, no es podia tancar i, si ja tenia una despesa, aquesta desapareixia de l'informe del departament.
- **On:** 09 (`margins/closing.py`, `margins/views.py`, `margins/period_closing.py`, `expenses/allocation_views.py`) i 02 (`activities/closing.py`).
- **Criteris d'acceptació:** (1) CA-M09-39, de principi a fi; (2) l'activitat continua «cancel·lada»: cap certificat, avís, càrrec ni devolució nova; (3) tancada, no es torna a tancar ni s'hi canvia res; (4) amb despeses i sense tancar, surt a la llista de control del període; (5) cap migració.
- **Regla o pregunta:** L-M09-04, RN-M09-32, CA-M09-39 i T-M09-31 ([M09](../planning.md#M09-addenda-060)). PR `risc:alt`: toca els marges.

<a id="enc-085"></a>
## ENC-085 · per a PILOT · millora

- **Què cal fer:** sis casos límit petits del mòdul 09. (1) Un ajut per a dos departaments: un ingrés per a cadascun, a la mateixa sol·licitud. (2) Una factura que falla avisa el tresorer a la safata. (3) Una devolució sense factura surt a «Rectificatives» amb el motiu. (4) Una convocatòria sense tancament surt al calendari com a oberta. (5) La justificació es compara amb l'import concedit. (6) Una sol·licitud que s'ha quedat sense responsable surt al calendari, i els avisos van al tresorer.
- **On:** 09 (`grants/income.py`, `grants/views.py`, `grants/reminders.py`, `invoicing/services.py` i `invoicing/admin_views.py`).
- **Criteris d'acceptació:** cada cas, amb la prova que primer falla; cap migració ni cap correu nou; la facturació continua apagada.
- **Regla o pregunta:** L-M09-05, L-M09-06, L-M09-08, L-M09A-01, L-M09A-03 i L-M09A-05 ([09](../planning.md#M09-9-criteris) i [ajuts](../planning.md#M09-ajuts-9-criteris)). PR `risc:alt`: toca els ingressos i les factures.

<a id="enc-082"></a>
## ENC-082 · per a PILOT · important

- **Què cal fer:** una baixa, una exempció o una anul·lació de la quota anul·lava un càrrec que ja era en una remesa enviada, i després la remesa no es podia casar mai. Ara el càrrec no s'anul·la mentre és al banc: la baixa tira endavant i la quota espera; eximir-la o anul·lar-la es rebutja amb un missatge clar. De passada, el llistat de remeses buit diu quants socis tenen la domiciliació activa (L-M05b-10).
- **On:** 00 (`core/charges.py`, la guarda comuna de `cancel`), 05b (`payments/attempts.py`, `remittances.py`, `returns.py`) i 01 (`members/member_requests.py`).
- **Criteris d'acceptació:** (1) una baixa amb la quota a la remesa no impedeix casar l'abonament; (2) si el banc cobra, el pagament surt a «Pagaments per revisar» i no es torna res sol; (3) si la remesa s'anul·la o el rebut torna, la quota posterior a la baixa s'anul·la amb motiu i no s'envia cap alternativa de pagament; (4) crear una remesa i anul·lar una quota alhora no deixa cap càrrec anul·lat a la remesa; (5) casar una remesa que no es pot casar dona un missatge, no un error 500.
- **Regla o pregunta:** [L-M05b-07 i L-M05b-10](../planning.md#M05b-9-criteris), RN-M05b-22, RN-M01-20 i RN-M01-89. Cap canvi de regla. PR `risc:alt` (pagaments).

<a id="enc-083"></a>
## ENC-083 · per a PILOT · important

- **Què cal fer:** tres casos límit del pla que no estaven construïts. (1) Les places d'una activitat no poden baixar per sota de les ocupades (L-M02-03). (2) Si canvien les dates, el lloc, el punt de trobada o el programa del dia d'una activitat oberta o posterior, els inscrits confirmats, pendents de pagament i amb plaça oferta reben el correu de canvi de programa, un per desat (RN-M02-18, L-M02-04). (3) Sense cap activitat publicada, la llista pública enllaça el butlletí, només si és encès (L-M02-09).
- **On:** 02; `apps/activities/services.py`, `sessions.py`, `notifications.py` i `email_texts.py`; `templates/activities/public_list.html`.
- **Criteris d'acceptació:** el missatge diu quantes places hi ha d'ocupades; inscriure's i baixar les places alhora no deixa mai més gent que places; un sol avís encara que canviïn tres camps, i cap si no canvia res del que importa; cap avís a la llista d'espera ni d'un esborrany; el text del correu s'edita a «Ajustos», com els altres.
- **Regla o pregunta:** L-M02-03, L-M02-04, L-M02-09, RN-M02-07 i RN-M02-18. Cap regla no canvia. Migració `activities/0045`, només de dades (l'ajust buit del text nou). PR `risc:alt`, per la migració.

<a id="enc-086"></a>
## ENC-086 · per a PILOT · important

- **Què cal fer:** una peça que no superava la revisió quedava de baixa, però les assignacions futures no ho deien i «Lliura» continuava actiu: es podia donar a un participant un regulador que no havia passat la revisió. Ara surt marcada, no hi ha botó i el servidor ho rebutja. Val igual per a una baixa feta a mà, una peça perduda, una d'en revisió i una amb la revisió que venç abans de l'últim dia.
- **On:** 03, «Material dels participants» i el material d'una activitat. La regla és en un sol lloc (`equipment/inventory.py`, `unusable`) i la fan servir assignar, lliurar i les marques (`equipment/assignments.py`, `handover.py`).
- **Criteris d'acceptació:** (1) la marca diu per què i surt a l'assignació i a la llista d'activitats; (2) `deliver` ho rebutja i no en queda cap rastre com si s'hagués lliurat; (3) quan la peça torna de la revisió, es pot lliurar; (4) donar de baixa i lliurar alhora no deixa cap peça de baixa lliurada; (5) acabada l'activitat, un lliurament que ja es va fer es pot apuntar; (6) cap avís nou.
- **Regla o pregunta:** [CA-M03-12, RN-M03-03 i RN-M03-04](../planning.md#M03-9-criteris). Cap canvi de regla ni migració. PR `risc:mitja`.

<a id="enc-090"></a>
## ENC-090 · per a PILOT · millora

- **Què cal fer:** cinc detalls que el pla demana o que una pantalla deia malament. (1) La checklist de producció té el punt que falta: confirmar en bloc les llicències d'any natural abans d'obrir inscripcions (H9). (2) Un compte d'administració sense permís que obre els ajuts rep «no trobat», com fins ara, i l'intent queda al registre d'activitat. (3) Els textos de la baixa diuen que també s'esborra la targeta guardada. (4) En registrar el fitxer de retornats, el missatge diu que la quota de qui ja és de baixa i no la deu queda anul·lada. (5) El missatge d'una quota retornada diu on es decideix el retorn.
- **On:** `docs/checklist-produccio.md`; 09 (`grants/views.py`); 01 (`members/fees.py`, les pantalles de la baixa i de resoldre una quota); 05b (`payments/return_views.py`).
- **Criteris d'acceptació:** (1) el punt no es pot marcar amb la confirmació per fer; (2) l'entrada diu qui i amb quin permís, i qui sí que hi pot entrar no en deixa cap; (3) la promesa del text és certa: la baixa ja esborra la targeta; (4) singular i plural; (5) una quota retornada continua sense poder-se eximir ni anul·lar fins que es decideix.
- **Regla o pregunta:** [CA-M02-36 i RN-M02-34](../planning.md#M02-9-criteris), [CA-M09A-13](../planning.md#M09-ajuts-9-criteris), [L-M05a-05](../planning.md#M05a-9-criteris) i P-1224 A. Cap canvi de regla ni migració, i el motor de permisos no es toca. PR `risc:mitja`.

<a id="enc-087"></a>
## ENC-087 · per a PILOT · important

- **Què cal fer:** el pla diu que, si una activitat es desa amb un preu diferent de l'estàndard, el tresorer en rep el correu i l'avís a l'app. No sortia cap avís: la nota era obligatòria i quedava al registre, però ningú no se n'assabentava.
- **On:** 02; `apps/activities/services.py` i `duplicate.py`, amb el servei comú `apps/core/business_settings.py` (`notify_money_change`), que no canvia.
- **Criteris d'acceptació:** en crear, en editar i en duplicar, un sol avís per desat, amb l'activitat, l'estàndard, el preu d'abans i el nou; cap si el preu no canvia, torna a l'estàndard o no hi ha estàndard; un esborrany també avisa; el reben els mateixos comptes que ja reben el canvi de preu d'un lloc (tresorer i junta).
- **Regla o pregunta:** RN-M02-06, RN-M02-41, RN-M02-44, RN-AJ-04, CA-M02-02 i CA-M02-43. Cap regla no canvia. Sense migració. PR `risc:mitja`.

<a id="enc-088"></a>
## ENC-088 · per a PILOT · important

- **Què cal fer:** el marge d'una activitat comptava zero en «Altres ingressos directes» i no veia les classes de reforç pagades. Ara hi compten, un sol cop, els reforços, els patrocinis lligats a l'activitat i el lloguer cobrat al participant, menys les devolucions i amb les comissions. Un ajut no es pot posar mai a una activitat.
- **On:** 09 (`margins/services.py`, `margins/reports.py`, `expenses/models.py`, `expenses/income.py` i `expenses/income_views.py`, pantalla «Altres ingressos»).
- **Criteris d'acceptació:** (1) el marge real i el previst porten aquests ingressos i les seves comissions; (2) cap ingrés no compta dues vegades: el que porta l'activitat és al marge i no a la línia del departament; (3) un ajut amb activitat es rebutja al servei i a la base de dades (CA-M09-09 i CA-M09A-12); (4) un marge congelat no canvia: el que arriba després surt com a ajust posterior, i una activitat tancada no s'ofereix a «Altres ingressos»; (5) un ingrés anul·lat resta a l'informe el dia que s'anul·la; (6) el lloguer al participant continua apagat.
- **Regla o pregunta:** RN-M09-02, 03, 06, 07 i 08, RN-M02-15 i RN-M03-11 ([M09](../planning.md#M09-7-regles)). Cap regla no canvia. PR `risc:alt`: toca els marges i porta la migració `expenses/0014`.

<a id="enc-089"></a>
## ENC-089 · per a PILOT · important

- **Què cal fer:** quan l'administració reobre un període per corregir un error, el tresorer pot recalcular el marge d'una activitat des de la seva pantalla. El servei ja existia i cap pantalla no el cridava. La pantalla llista a part els moviments tardans, que no hi compten. L'«ajust posterior» d'un marge congelat inclou també el que s'ha anul·lat.
- **On:** 09 (`margins/period_closing.py`, `margins/closing.py`, `margins/services.py`, `margins/views.py` i `templates/margins/activity.html`).
- **Criteris d'acceptació:** (1) CA-M09-26, amb una comissió tardana de veritat: no hi compta, surt a la llista i es queda al període obert amb la data de valor original; (2) recalcular demana MG7, una casella i un període reobert, i queda al registre; (3) el marge anterior es conserva; (4) l'anul·lació d'una comissió, d'un patrocini o d'una despesa surt com a ajust posterior; (5) d'una factura tardana de lloguer només compta la diferència amb l'estimació; (6) cap migració.
- **Regla o pregunta:** RN-M09-04, 07, 16 i 24, RN-T29 i RN-T31 ([M09](../planning.md#M09-7-regles)). Cap regla no canvia. PR `risc:alt`: toca els marges.

<a id="enc-092"></a>
## ENC-092 · per a PILOT · important

- **Què cal fer:** si algú s'inscrivia mentre el responsable cancel·lava l'activitat, la inscripció quedava viva i es podia pagar sense cap proposta de devolució. I si el pagament entrava mentre es cancel·lava o caducava la inscripció, el càrrec quedava anul·lat, pagat i sense cap rastre per al tresorer.
- **On:** 02 i 03; `apps/activities/cancellation.py`, `charges.py`, `deadlines.py`, `leave_requests.py`, `reinforcement.py` i `certificates.py`; `apps/equipment/assignments.py`.
- **Criteris d'acceptació:** en cancel·lar l'activitat no queda cap inscripció viva ni cap càrrec pendent, guanyi qui guanyi; un pagament que arriba mentre es cancel·la deixa la proposta de devolució, i un que arriba mentre caduca confirma la inscripció; el pagament d'una inscripció d'una activitat cancel·lada no la confirma mai; tothom bloqueja l'activitat abans que les inscripcions.
- **Regla o pregunta:** RN-M02-07, RN-M02-08, RN-M02-13, RN-M02-37 i el pas 4 de P-M02-D. Cap regla no canvia. Sense migració. PR `risc:alt` (pagaments); cap diner no es mou sol.

<a id="enc-091"></a>
## ENC-091 · per a PILOT · important

- **Què cal fer:** sis errors de pagaments d'una revisió independent. (1) Una quota amb un pagament «a revisar» entrava a la remesa i es cobrava amb la targeta guardada: es podia cobrar dues vegades. (2) Una quota amb una transferència proposada i sense confirmar, també. (3) Confirmar una transferència mentre es creava una remesa podia deixar la quota pagada i alhora al banc. (4) Una remesa d'un sol rebut i una transferència del mateix import es bloquejaven l'una a l'altra. (5) El soci rebia «No hem pogut cobrar la quota» mentre el banc la cobrava. (6) L'avís previ d'una remesa anul·lada que encara era a la cua s'enviava. I dos més de la revisió del lot U: (7) una transferència importada mentre el rebut constava com a retornat no tenia proposta, i el reintent tornava a cobrar la quota. (8) Casar una línia a mà i casar l'abonament de la remesa alhora es podien quedar esperant l'un a l'altre.
- **On:** 05b (`payments/attempts.py`, `uncollectable`, la regla única; `remittances.py` i `checkout.py`), 04 (`treasury/reconciliation.py`) i 00 (`core/mail.py`, `withdraw`).
- **Criteris d'acceptació:** (1 i 2) la previsualització diu el motiu, crear la remesa no l'agafa, i torna a entrar-hi quan es decideix que no estava pagada; la targeta guardada tampoc no avisa ni cobra; (3) mai pagada i en una remesa alhora, provat amb dues connexions; (4) la remesa s'anul·la i la transferència es confirma; (5) cap correu mentre un altre cobrament és en curs; (6) l'avís no surt, no s'esborra i queda amb el motiu; un que ja ha sortit no canvia; (7) la previsualització, crear la remesa i les dues tasques de la targeta guardada posen al dia les propostes de l'extracte abans de mirar res, una sola vegada; (8) casar-la a mà es rebutja sense esperar, provat amb dues connexions.
- **Regla o pregunta:** [P-392](../decisions/pendents.md), [RN-M05b-04, RN-M05b-10](../planning.md#M05b-7-regles), RN-M05b-31 i [L-M05b-04](../planning.md#M05b-9-criteris). Cap canvi de regla: el soci que paga des de la pantalla continua com diu la P-982. Migració `payments/0039` (una columna buida). PR `risc:alt` (pagaments i migració).

<a id="enc-093"></a>
## ENC-093 · per a PILOT · important

- **Què cal fer:** si la factura de cancel·lació del centre arriba quan el període de la sortida ja és tancat, la llista de control del període següent demana tancar l'activitat. Fins ara no la demanava ningú i la pèrdua no sortia a cap informe. El mateix amb qualsevol altre diner d'una cancel·lada: un patrocini, o la comissió d'un cobrament que s'ha tornat. I, amb un període reobert, l'error que l'ha fet reobrir es pot corregir de debò.
- **On:** 09 (`margins/period_closing.py`, `margins/periods.py`, `margins/services.py`, `expenses/allocation.py` i `expenses/allocation_views.py`).
- **Criteris d'acceptació:** (1) surt a la llista fins que l'activitat es tanca o la despesa s'anul·la; (2) surt un sol cop, encara que també vingui portada del període anterior; (3) una activitat antiga no impedeix mai tancar: es pot portar amb un motiu nou cada vegada; (4) una sortida d'un període posterior espera el seu; (5) mentre el període és reobert, les seves activitats tornen a sortir a «Reparteix entre activitats» i a «Altres ingressos», i un repartiment mal fet es pot refer; (6) una despesa anul·lada després de la fi del període continua al marge recalculat, com un ingrés; (7) cap migració.
- **Regla o pregunta:** L-M09-04, RN-M09-07, RN-M09-15, RN-M09-16, RN-M09-26, RN-M09-32 i RN-T29 ([M09](../planning.md#M09-7-regles)). Les activitats «fetes» d'un període ja tancat no canvien: RN-M09-15 diu «acabades dins el període». PR `risc:alt`: toca el tancament de períodes.

<a id="enc-094"></a>
## ENC-094 · per a PILOT · important

- **Què cal fer:** l'informe per departament té una línia «Ajustos posteriors», a la pantalla i al CSV, amb el que ha entrat dins el període per a activitats que ja eren tancades: devolucions, comissions, altres ingressos directes, repartiments d'una factura tardana i anul·lacions. Fins ara aquests diners només es veien a la pantalla de cada activitat.
- **On:** 09 (`margins/adjustments.py`, `margins/reports.py`, `margins/report_views.py` i `templates/margins/report.html`).
- **Criteris d'acceptació:** (1) cada import surt al període on entra i una sola vegada: ni al marge congelat o recalculat, ni a «Despeses sense activitat», ni a «Altres ingressos»; (2) la suma dels informes de tots els períodes és el marge real d'ara, també amb un període reobert i un marge recalculat; (3) l'informe d'un període tancat no canvia quan s'anul·la una despesa pagada (RN-T29); (4) el «Marge de les activitats» del tauler continua sent el congelat, i el text ho diu; (5) cap migració.
- **Regla o pregunta:** CA-M09-11, CA-M09-22, CA-M09-25, RN-M09-04, 07, 16 i 24 i L-M09-02 ([M09](../planning.md#M09-7-regles)). Cap regla no canvia. PR `risc:alt`: toca els marges.

<a id="enc-096"></a>
## ENC-096 · per a PILOT · important

- **Què cal fer:** «Reparteix entre activitats» i «Altres ingressos» deixen triar una activitat ja tancada econòmicament. El servei ja ho permetia, però cap pantalla no hi arribava, i una factura o un patrocini que arribava tard només podia anar al departament.
- **On:** 09 (`expenses/allocation_views.py`, `expenses/income_views.py`, `templates/expenses/allocate.html` i `templates/expenses/other_income.html`).
- **Criteris d'acceptació:** (1) les tancades surten a part, plegades i amb «tancada» a l'etiqueta; (2) abans de desar, un avís diu que el marge tancat no canvia i cal marcar una casella; sense la casella, el servidor ho rebutja i no desa res; (3) l'import surt a «Ajustos posteriors» de la fitxa del marge i de l'informe, i el marge congelat no canvia; (4) un ajut continua sense poder anar a cap activitat, i un ingrés amb data d'un període tancat es rebutja com fins ara; (5) sense MG3 o MG4 amb edició, «no trobat»; (6) cap migració ni cap ruta nova.
- **Regla o pregunta:** L-M09-02, RN-M09-07, RN-M09-08, RN-M09-16 i CA-M09-11 ([M09](../planning.md#M09-7-regles)). Cap regla no canvia. PR `risc:alt`: toca els marges.

<a id="enc-095"></a>
## ENC-095 · per a PILOT · important

- **Què cal fer:** en canviar les dates d'una activitat o el dia d'una sessió, les peces del club ja assignades conservaven els dies vells: quedaven ocupades quan no calia i lliures quan es feien servir. Ara les previstes i les ja lliurades passen als dies nous, amb el cost d'ús recalculat. Si la peça ja és en una altra activitat, el canvi es fa igual: una de prevista surt marcada i no es pot lliurar fins que es torna a assignar, i una de lliurada conserva els dies vells i continua a «no retornat». Qui canvia les dates veu quantes peces cal tornar a assignar. I si una peça es lliura mentre es cancel·la l'activitat, la cancel·lació ja no esborra el lliurament.
- **On:** 03 (`equipment/assignments.py`, `follow_dates`; `closing.py`; `handover.py`) i 02 (`activities/extensions.py`, `register_date_follower`; `services.py`, `sessions.py`).
- **Criteris d'acceptació:** (1) la peça queda lliure els dies vells i ocupada els nous; (2) una classe de reforç segueix la seva sessió, no l'activitat; (3) el que ja s'ha retornat o tancat, el material llogat, el propi i el càrrec al participant no canvien; una peça ja lliurada no es pot prometre a ningú més els dies nous; (4) amb la peça ocupada, cap error 500, provat amb dues peticions alhora, també mentre es passa llista; (5) el missatge no porta cap dada personal; (6) una peça lliurada just abans de cancel·lar l'activitat surt per retornar.
- **Regla o pregunta:** [RN-M03-02, RN-M03-08, RN-M03-14, RN-M03-19 i RN-M03-20](../planning.md#M03-7-regles). Cap canvi de regla ni migració. PR `risc:mitja`.

<a id="enc-097"></a>
## ENC-097 · per a PILOT · important

- **Què cal fer:** en cancel·lar un curs o una inscripció, el càrrec d'un reforç confirmat es quedava com estava. Si era pendent, es podia pagar i el curs no es podia tancar mai. Si era pagat, el tresorer no en tenia cap proposta de devolució.
- **On:** 02 (`activities/cancellation.py`, `settle_charges`; `charges.py`, `lock_charges`; `models.py`, `RefundProposal`; `privacy.py`; `member_cancellation.py`, `paid_cents`; `deadlines.py`; `notifications.py`), 05b (`payments/refunds.py`, `refundable`) i 09 (`margins/services.py`, el marge previst).
- **Criteris d'acceptació:** (1) si el club cancel·la el curs, el reforç pendent s'anul·la i ja no es pot pagar; (2) el pagat té la seva proposta, del 100 %, i el tresorer la fa o la descarta a part de la del curs; (3) un reforç que s'està pagant s'espera i es resol quan el pagament acaba; (4) si l'alumne es dona de baixa, igual, però el reforç que ja ha començat i no ha pagat es continua devent; (5) el motiu de la cancel·lació també s'esborra del registre d'aquest càrrec; (6) el marge previst només compta els reforços de qui continua inscrit; (7) la proposta és el que queda per tornar, sense el que ja s'ha tornat; (8) si el pagament s'ha desfet, el tresorer llegeix per què no es pot tornar; (9) la pantalla de baixa diu tot el que l'alumne ha pagat, i un curs gratuït amb un reforç pagat compta com a pagat; (10) si s'anul·la a mà el pagament d'un reforç, ho sap qui porta les inscripcions; (11) fer caducar places sense pagar i casar transferències alhora no es bloquegen.
- **Regla o pregunta:** [RN-M02-12, 13, 15, 37 i 67](../planning.md#M02-7-regles), RN-T11 i RN-M09-06. Cap regla no canvia. El pla no diu què passa amb un reforç ja començat quan és l'alumne qui es dona de baixa: [P-1253](../decisions/pendents.md). El lloguer de material pagat continua sense proposta (P-531 A, decisió 131). Migració `activities/0046` (dues restriccions). PR `risc:alt` (pagaments i migració).

<a id="enc-098"></a>
## ENC-098 · per a PILOT · millora

- **Què cal fer:** dos forats que ha trobat la passada del catàleg. (a) «Altres ingressos» i l'ingrés d'un ajut acceptaven una data futura, que un traspàs, un arqueig i el pagament d'una despesa ja rebutgen. (b) Els intents sense permís als ajuts només quedaven al registre en obrir una pantalla, i no en enviar una acció de la fitxa.
- **On:** 09 (`expenses/income_views.py`, `grants/forms.py`, `grants/views.py`).
- **Criteris d'acceptació:** (1) una data de demà es rebutja amb un missatge i no es desa res; (2) preparar, afegir un document, resoldre o registrar un ingrés sense permís respon «no trobat», no canvia res i queda al registre amb el permís que falta i la sol·licitud; (3) qui té permís no hi deixa cap línia.
- **Regla o pregunta:** P-224 i [CA-M09A-13](../planning.md#M09-ajuts-9-criteris). Cap regla no canvia ni cap migració. PR `risc:mitja`.

<a id="enc-099"></a>
## ENC-099 · per a PILOT · important

- **Què cal fer:** dos errors que l'ENC-097 ha arreglat a les activitats i que les llicències també tenien. (a) La proposta de devolució era de tot l'import, encara que ja se n'hagués tornat una part: el tresorer no la podia fer mai, perquè passava del cobrat. (b) Si la conciliació del pagament es desfeia després de cancel·lar, «Fes la devolució» donava un error del servidor. I dos més, comuns al 02 i al 06, que ha trobat la revisió del lot: (c) una devolució que es quedava pendent i després es descartava deixava els diners sense proposta; (d) una proposta amb la devolució descartada ja no es podia tornar a fer.
- **On:** 06 (`licences/services.py`, `licences/day.py`) i 02 (`activities/cancellation.py`), amb el càlcul del 05b (`payments/refunds.py`).
- **Criteris d'acceptació:** (1) d'una llicència de 90 € amb 20 € ja tornats, la proposta és de 70 € i es pot fer; (2) una devolució pendent o descartada no redueix la proposta; (3) si el pagament s'ha desfet, la pantalla ho explica i la proposta es pot descartar; (4) després de descartar la devolució d'una proposta, la proposta es pot tornar a fer, i mai no es torna més del cobrat; (5) si algú descarta una devolució mentre una altra persona la torna a provar, el proveïdor no la rep.
- **Regla o pregunta:** [CA-M06-13](../planning.md#M06-9-criteris) i RN-T11. Cap regla no canvia ni cap migració. PR `risc:alt` (diners).

<a id="enc-100"></a>
## ENC-100 · per a PILOT · bloqueja deixar Cluber

- **Què cal fer:** el carnet i els rebuts portaven un NIF, i la política de privacitat i l'avís legal, un altre. El bo és G61454070.
- **On:** 00 (`CLUB_TAX_ID`), 01 (carnet), 05b (rebuts) i 07 (avís legal).
- **Criteris d'acceptació:** (1) el carnet, el rebut, la política de privacitat i l'avís legal porten el mateix NIF, i una prova ho comprova; (2) el número antic no surt enlloc del codi ni de les dades de demostració. Les factures les fa el proveïdor de facturació: la plataforma no hi escriu el NIF del club.
- **Regla o pregunta:** P-1243 = B, P-940 ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-101"></a>
## ENC-101 · per a PILOT · important

- **Què cal fer:** (a) quan es destrueix la identitat bloquejada, els motius escrits a mà dels registres econòmics de la persona passen a la referència; (b) passats els sis anys, es buida el concepte de les línies de l'extracte i el pagador d'«Altres ingressos» passa a una referència.
- **On:** 00, 04, 05b i 09.
- **Criteris d'acceptació:** (1) abans del termini, res no canvia; (2) els imports, les dates i el saldo es queden; (3) una línia buidada que es torna a importar es reconeix com a repetida; (4) l'empremta no deixa endevinar el text; (5) amb l'interruptor apagat no es destrueix res.
- **Regla o pregunta:** P-1234 = C, P-1235 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-102"></a>
## ENC-102 · per a PILOT · important

- **Què cal fer:** amb una targeta o un Bizum «a revisar», el soci encara podia tornar a pagar, i potser ja se li havia cobrat.
- **On:** 05b (`payments/checkout.py`) i 01 (inici del soci).
- **Criteris d'acceptació:** (1) cap mètode no deixa pagar mentre hi hagi un pagament per revisar, i la pantalla ho diu; (2) val també per al convidat; (3) quan el tresorer el resol com a no cobrat, es pot tornar a pagar; (4) l'escombrada de VC-70 continua apagada.
- **Regla o pregunta:** P-1249 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-103"></a>
## ENC-103 · per a PILOT · important

- **Què cal fer:** si es desfeia la conciliació després de cancel·lar, el càrrec es podia tornar a pagar i no en sortia cap proposta nova. I ningú de les inscripcions ni de les llicències no se n'assabentava.
- **On:** 02, 04, 05b i 06.
- **Criteris d'acceptació:** (1) el soci, el convidat i els cobraments automàtics ja no el poden pagar; (2) si el tresorer el casa amb la transferència bona, surt una proposta de devolució nova, i mai no es torna més del cobrat; (3) el tresorer el pot anul·lar amb un motiu; (4) en desfer una transferència, qui porta les inscripcions o les llicències rep l'avís i el correu.
- **Regla o pregunta:** P-1258 = A, P-1242 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-104"></a>
## ENC-104 · per a PILOT · important

- **Què cal fer:** un reforç confirmat i sense pagar no es podia anul·lar des de cap pantalla, i el curs no es podia tancar.
- **On:** 02 i 09 (pantalla del marge de l'activitat).
- **Criteris d'acceptació:** (1) amb motiu obligatori i registre, només amb el permís del tresorer; (2) no si ja és pagat, si és en una remesa o si té un pagament en curs o per revisar; (3) després, el curs es pot tancar.
- **Regla o pregunta:** P-1256 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-105"></a>
## ENC-105 · per a PILOT · millora

- **Què cal fer:** (a) el lloguer es quedava amb els dies vells; (b) una sessió cancel·lada deixava les peces ocupades; (c) una peça ja lliurada sortia com a disponible fins al primer dia.
- **On:** 03 (`equipment/assignments.py`) i 02 (sessions).
- **Criteris d'acceptació:** (1) els lloguers en segueixen només els dies, mai el cost, el preu ni el càrrec, i en desar es diu quants cal revisar amb el centre; (2) en cancel·lar una sessió, les peces previstes queden lliures i les lliurades no es toquen; (3) una peça lliurada no s'ofereix a ningú abans que s'acabin els seus dies.
- **Regla o pregunta:** P-1254 = A, P-1255 = A, P-1257 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-106"></a>
## ENC-106 · per a PILOT · important

- **Què cal fer:** un lloguer pagat es quedava pagat quan es cancel·lava la inscripció, l'activitat o l'assignació, sense cap proposta per al tresorer. La resposta substitueix la A de la 110.
- **On:** 03 (`equipment/rental_charges.py`), amb les propostes del 02 i les devolucions del 05b.
- **Criteris d'acceptació:** (1) surt una sola proposta, del que queda per tornar; (2) cap diner no torna sense que el tresorer l'aprovi; (3) `equipment.rental_charges_enabled` continua apagat.
- **Regla o pregunta:** P-531 = B ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-107"></a>
## ENC-107 · per a PILOT · millora

- **Què cal fer:** l'ingrés d'un ajut es pot repartir entre dos departaments, però a la justificació només s'hi podien lligar les despeses d'un.
- **On:** 09 (`apps/grants/`).
- **Criteris d'acceptació:** (1) s'hi poden lligar les despeses de qualsevol departament amb un ingrés d'aquell ajut; (2) les d'un altre departament es rebutgen al servidor.
- **Regla o pregunta:** P-1247 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-108"></a>
## ENC-108 · per a PILOT · millora

- **Què cal fer:** un projecte acabat sortia per sempre a la llista per triar.
- **On:** 02 (catàleg de projectes).
- **Criteris d'acceptació:** (1) «Dona'l per acabat» i «Torna'l a obrir», amb AC6 i registre; (2) un d'acabat no surt a les sortides noves; (3) les sortides que ja el tenen el conserven, també en editar-les.
- **Regla o pregunta:** P-1248 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-109"></a>
## ENC-109 · per a PILOT · millora

- **Què cal fer:** una activitat feta d'un període ja tancat i sense tancar no sortia a cap llista, i no arribava mai a l'informe.
- **On:** 09 (`margins/period_closing.py`).
- **Criteris d'acceptació:** (1) surt a la llista de control del període següent; (2) l'excepció documentada permet tancar el període igualment; (3) una d'acabada que ningú ha marcat com a feta no hi surt.
- **Regla o pregunta:** P-1250 = B ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-110"></a>
## ENC-110 · per a PILOT · important

- **Què cal fer:** les classes de reforç no deien de quina petició eren. Qui en tenia dues i només n'havia començat una es quedava devent els dos càrrecs en donar-se de baixa.
- **On:** 02 (`reinforcement.py`, `cancellation.py`). Migració `activities/0047`, una columna buida.
- **Criteris d'acceptació:** (1) la petició que no ha començat s'anul·la i la que ha començat es continua devent; (2) el que és pagat es proposa per tornar, com fins ara; (3) una classe d'abans, sense petició, compta per a totes.
- **Regla o pregunta:** P-1253 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-111"></a>
## ENC-111 · per a PILOT · millora

- **Què cal fer:** una persona no podia recollir un sol cop la mateixa peça per a dues activitats seves, un identificador que no és un número donava un error al catàleg de cursos, i dues línies del pla deien el d'abans.
- **On:** 03 (`handover.py`, `assignments.py`), 02 (`admin_catalogue.py`) i el pla (CA-M09A-09 i RN-M02-21).
- **Criteris d'acceptació:** (1) la mateixa persona recull la peça un sol cop, i entremig no s'assigna a ningú més; (2) un identificador que no és un número és «no trobat».
- **Regla o pregunta:** P-1257 = A, P-1247 = A i P-1248 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-112"></a>
## ENC-112 · per a PILOT · important

- **Què cal fer:** tancar una revisió com a «Pagat» fallava si la persona havia triat després una transferència; tancar-la com a «Fallit» no avisava qui paga ni li tornava el termini; i la pàgina d'inici demanava pagar un suplement que ja era a revisar.
- **On:** 05a i 05b (`reviews.py`, `attempts.py`, `checkout.py`), 02 (`deadlines.py`, `notifications.py`), la pàgina d'inici i el pla (RN-M02-08 i RN-M02-37).
- **Criteris d'acceptació:** (1) tancar com a «Pagat» descarta la transferència que esperava i registra un sol pagament; (2) tancar com a «Fallit» avisa qui paga i li torna el termini sencer; (3) un suplement a revisar no es demana de pagar.
- **Regla o pregunta:** P-1249 = A ([decisió 132](../decisions/132-respostes-del-propietari-del-24-12-2026.md)).

<a id="enc-113"></a>
## ENC-113 · per a PILOT · important

- **Què cal fer:** les destruccions ja buidaven el concepte de l'extracte i els documents amb el nom d'un tercer, però deixaven aquests tres, que també poden portar un nom.
- **On:** 04 (`treasury/retention.py`), 05b i 09 (`expenses/retention.py`).
- **Criteris d'acceptació:** (1) amb l'interruptor apagat no es toca res; (2) amb l'interruptor encès, passat el termini, el motiu es buida a la línia i al registre d'activitat, i els dos documents es destrueixen; (3) l'import, la data i el número es queden; (4) abans del termini no es toca res.
- **Regla o pregunta:** P-1263 = A, P-1264 = A ([decisió 133](../decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)).

<a id="enc-114"></a>
## ENC-114 · per a PILOT · important

- **Què cal fer:** (a) una sortida amb un tipus o subtipus desactivat no es podia desar; (b) qui es donava de baixa devent un reforç, amb un altre «a revisar», i després el pagava, rebia una proposta de devolució; (c) la pàgina per anul·lar un reforç marcava «Devolucions» al menú.
- **On:** 02 (`activities/services.py`, `cancellation.py`) i el menú (`accounts/navigation.py`).
- **Criteris d'acceptació:** (1) la sortida conserva el tipus que ja tenia, i no se'n pot triar cap altre de desactivat; (2) no es proposa tornar un reforç que l'alumne devia, i sí els altres; (3) el menú marca «Cursos i sortides» quan s'hi arriba des del marge.
- **Regla o pregunta:** MAN-66, MAN-69 i MAN-74 ([decisió 133](../decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)).

<a id="enc-115"></a>
## ENC-115 · per a PILOT · important

- **Què cal fer:** el botó sortia a vuit llocs i portava a una pantalla que diu que no es torni a pagar. I el text deia sempre que faltava la confirmació del banc, encara que el motiu fos un altre.
- **On:** 01, 02, 05b i 06 (les plantilles amb el botó i `payments/_status.html`).
- **Criteris d'acceptació:** (1) el botó no surt en cap dels vuit llocs mentre es revisa, i hi surt «No tornis a pagar»; (2) torna a sortir quan la revisió es tanca com a no cobrada; (3) el text val per a qualsevol motiu.
- **Regla o pregunta:** MAN-65 ([decisió 133](../decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)).

<a id="enc-116"></a>
## ENC-116 · per a PILOT · important

- **Què cal fer:** (a) cap pantalla deixava treure una assignació equivocada; (b) el material propi ja lliurat conservava els dies vells quan l'activitat canviava de dates.
- **On:** 03 (`handover.py`, `assignments.py` i «Material dels participants»).
- **Criteris d'acceptació:** (1) «Treu-la» demana un motiu i deixa registre, amb els permisos de sempre; (2) no es pot treure una peça ja lliurada; (3) canvien només els dies. Assignar per sessions espera la P-1268.
- **Regla o pregunta:** MAN-67 i MAN-72 ([decisió 133](../decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)).

<a id="enc-117"></a>
## ENC-117 · per a PILOT · important

- **Què cal fer:** (a) un paquet ja generat es podia enviar amb una despesa que després se n'havia exclòs; (b) un ingrés d'ajut anul·lat es veia igual que un de viu.
- **On:** 09 (`apps/grants/`).
- **Criteris d'acceptació:** (1) si les despeses han canviat, no es pot enviar i es demana que es generi de nou; (2) un paquet que no ha canviat s'envia com sempre; (3) l'ingrés anul·lat porta l'etiqueta i no suma.
- **Regla o pregunta:** MAN-68 i MAN-71 ([decisió 133](../decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)).

<a id="enc-118"></a>
## ENC-118 · per a PILOT · important

- **Què cal fer:** (a) si s'havia cobrat un import diferent, ningú no avisava qui paga i el càrrec es podia tornar a pagar; (b) un pagament en efectiu no es podia registrar fins que la transferència anunciada caducava; (c) una quota, una llicència o un reforç no rebien cap correu quan la revisió deia que no s'havia cobrat.
- **On:** 05b (`reviews.py`, `attempts.py`, `checkout.py`, `email_texts.py`).
- **Criteris d'acceptació:** (1) la pantalla diu al tresorer que apunti o torni els diners abans de tancar com a «Fallit», i qui paga llegeix el missatge de la decisió 133; (2) el pagament a mà deixa abandonada la transferència anunciada, i es rebutja si l'extracte en porta cap línia; (3) el correu és nou i editable, i ningú no en rep dos.
- **Regla o pregunta:** MAN-64, P-1266 = A, P-1267 = A ([decisió 133](../decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)).

<a id="enc-179"></a>
## ENC-179 · per a PILOT · important

Les respostes del propietari del 28/12/2026 que demanen codi i les mancances que va dir d'arreglar ([decisió 137](../decisions/137-respostes-del-propietari-del-28-12-2026.md)). Tres PR `risc:alt`, sense fitxers en comú. Va abans de l'onada 4 de la 134.

- **(a) Persones, activitats, llicències i material:** P-1276 B, P-1285 B (MAN-88), P-1288 B, MAN-85 i MAN-86.
- **(b) Cobraments:** P-1294 B, P-1295 B, MAN-75, MAN-76 i MAN-80.
- **(c) Ajuts, despeses i retenció:** MAN-77, MAN-82, MAN-83 i MAN-84.
- **Criteris d'acceptació:** (1) cada mancança té una prova que fallava abans de l'arreglo; (2) mai no hi ha dues invitacions vigents per a la mateixa persona, tampoc amb dues inscripcions alhora; (3) sense P4, el concepte d'un carnet físic no porta el número de soci ni al llistat ni a la fitxa de «Pagaments», i tampoc no s'hi pot buscar; (4) el rebut només s'obre amb B6; (5) l'interruptor de les destruccions continua apagat, i apagat no destrueix res; (6) un paquet de justificació ja enviat es continua obrint.

<a id="enc-180"></a>
## ENC-180 · per a PILOT · important

Les respostes del propietari del 30/12/2026 que demanen codi i el botó «Ho porto tot» ([decisió 140](../decisions/140-respostes-del-propietari-del-30-12-2026.md)). Va abans de l'onada 6 de la 134.

- **(a) Textos del pla:** P-1306, P-1333, P-1337, P-1351, P-1361, P-1365, P-1366, P-1367 i P-1391, i les regles que canvien amb (b), (c) i (d). Una PR només amb això.
- **(b) Marge previst:** P-1364 B (si no hi ha cap inscripció, cost i ingressos per totes les places, al preu de soci), P-1366 B (en un curs, només els dies amb pràctica), P-1368 B (en un curs, el més alt entre el demanat i l'assignat) i P-1369 B (un cop feta, només el que es va assignar).
- **(c) Càrrecs del material, apagats:** P-1357 B (un sol correu al convidat), P-1371 B (als cursos no es cobra el del club), P-1390 B (una peça no feta servir no es paga), P-1396 D (el tresorer anul·la, amb motiu) i, a part de l'interruptor, P-1358 B (falten unitats: material pendent).
- **(d) Medi ambient, dades personals i ajuts:** P-1332 B (un document de recerca, lligat a un projecte), P-1335 C (el text dels comentaris a l'exportació, si s'ha revisat), P-1346 B (dues persones desen alhora els resultats) i P-1297 B (la resolució substituïda, amb el seu termini).
- **(e) «Ho porto tot»** a la inscripció: marca tots els obligatoris com a «el porto»; cada un es pot canviar després. Sense JavaScript, el botó no hi és i tot funciona com ara.
- **Criteris d'acceptació:** (1) el càlcul del marge previst té cobertura completa i exemples numèrics; (2) amb les dades de demostració d'un any, el marge real i els períodes tancats són els mateixos, al cèntim, abans i després; (3) amb `equipment.rental_charges_enabled` apagat no es crea cap càrrec ni surt cap correu; (4) amb les destruccions apagades no es destrueix res; (5) cap text d'un comentari no surt en una exportació sense que algú l'hagi revisat; (6) qui desa uns resultats que han canviat no tapa res i veu el que hi ha ara.

<a id="enc-181"></a>
## ENC-181 · per a PILOT · important

Les respostes del propietari del 30/12/2026 a la tarda que demanen codi ([decisió 141](../decisions/141-respostes-del-propietari-del-30-12-2026-tarda.md)). Va abans de l'onada 7 de la 134.

- **P-1376 B:** a la cerca global, els pagaments i els càrrecs els troba qui els veu al llistat (B6). El nom de qui paga només surt, i només s'hi busca, amb P4.
- **P-1377 B:** a la cerca global, una llicència es troba pel número i pel nom amb els permisos del llistat de llicències, sense P4.
- **P-1373 B:** qui pot pujar documents de recerca pot posar, canviar o treure el projecte d'un que ja hi és, i queda al registre.
- **P-1372 B:** a l'exportació de dades d'una persona, el text d'un comentari retirat hi surt si qui atén la sol·licitud l'ha revisat. Tot continua darrere de `GDPR_ADMIN_NOTES_EXPORT_ENABLED`, apagat.
- **P-1397 B:** l'avís de marge baix també es mira quan es tanquen les inscripcions, amb els inscrits de debò; un sol avís.
- **Criteris d'acceptació:** (1) la prova que recorre cada font de la cerca amb un compte sense permís continua verda, i sense P4 no surt ni es pot buscar cap nom de qui paga; (2) canviar el projecte d'un document sense permís es rebutja al servidor; (3) amb l'interruptor apagat, l'exportació és la mateixa que abans; (4) tancar i reobrir les inscripcions no repeteix l'avís si el marge no ha canviat.

<a id="enc-182"></a>
## ENC-182 · per a PILOT · important

Les respostes del propietari del 31/12/2026 que demanen codi ([decisió 142](../decisions/142-respostes-del-propietari-del-31-12-2026.md)). És l'últim lot de la 134.

- **(a) Instructors.** P-1383 B: cada sessió diu quants instructors calen (d'inici, 1) i el quadrant busca els que falten. P-1384 B: cada curs del catàleg diu quina titulació d'instructor demana; el camp neix buit, i buit vol dir que no es comprova. P-1385 B: en confirmar el quadrant només s'avisa cada instructor.
- **(b) Avís, adreça i fotos.** P-1354 B: si es tanquen les inscripcions sense cap inscrit i l'activitat té algun cost previst, un sol avís al responsable i al tresorer. P-1398 B: l'adreça postal del club és un ajust que neix buit; l'edita la secretaria. P-1378 B: qui ha pujat una foto des d'una pàgina en pot corregir el text alternatiu, l'autor i el permís d'ús, i res més.
- **(c) Pantalles.** P-1420 C: la pestanya oberta creix només quan el seu títol no s'hi llegeix. P-1421 C: a la inscripció presencial, el resum del pas «Material» s'omple mentre es tria.
- **(d) Navegadors.** Les pestanyes, la cerca global i les dues pantalles de costat, a Firefox i a WebKit.
- **Criteris d'acceptació:** (1) amb una sessió que en demana dos i en té un, el quadrant en busca un i mai no proposa el mateix dues vegades; (2) un curs sense titulació posada proposa el mateix que abans, i amb titulació no proposa qui no la té; (3) en confirmar el quadrant, cap inscrit no rep cap correu; (4) tancar, reobrir i tornar a tancar sense inscrits no repeteix l'avís, i sense cap cost no en surt cap; (5) sense permís de biblioteca, no es pot canviar cap altra dada d'una foto pròpia ni cap de la foto d'un altre; (6) amb el moviment reduït, les dues pantalles fan el mateix sense moure's; (7) sense JavaScript, el resum surt com abans.
