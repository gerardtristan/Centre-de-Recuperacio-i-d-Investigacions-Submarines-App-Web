# Checklist de producció — Plataforma C.R.I.S.

Aquest fitxer és la llista de comprovació que ha de seguir qualsevol persona o assistent que desenvolupi la plataforma. Cap mòdul es dona per acabat fins que passa les portes que li corresponen.

## 1. Decisió: primer web, després app
Es construeix primer una app-web (web responsive instal·lable com a PWA). L'app nativa o d'escriptori no entra a l'abast actual.

Motius:
- Una sola base de codi per a ordinador, tauleta i mòbil, sense passar per botigues d'aplicacions.
- Les funcions que necessita el club (carnet digital amb QR, passar llista, assignar material, pagar, consultar) no exigeixen accés profund al dispositiu.
- Una PWA s'instal·la a Android i a iOS; a iOS les notificacions push només funcionen si l'usuari l'ha afegida a la pantalla d'inici i ha donat permís.
- Més endavant, la mateixa web es pot empaquetar per a les botigues si cal.

Quan reconsiderar-ho: si fan falta notificacions fiables a iOS sense instal·lació, funcions de maquinari (Bluetooth, NFC, càmera avançada) o presència a les botigues.

Requisits PWA: HTTPS, manifest, service worker, carnet i llista d'assistència disponibles amb poca cobertura (al moll sovint n'hi ha poca).

## 2. Portes (quan s'ha de complir cada cosa)
- Porta 0 — abans del primer codi: repositori, README, secrets, ambients, esquelet de CI.
- Porta 1 — abans d'ensenyar una demo a la junta: staging, domini i SSL, pàgines d'error, proves bàsiques, autenticació a cada endpoint, còpies.
- Porta 2 — abans de dades reals de socis: RGPD, política de privacitat, doble factor, prova de restauració, limitació de peticions, auditoria de dependències, registres, esborrat de compte.
- Porta 3 — abans d'obrir-ho als socis: monitoratge, alertes, SEO, proves en dispositius i xarxes lentes, pla de marxa enrere provat, cookies, accessibilitat, correu de confirmació del mandat (G3). SPF, DKIM, DMARC i plantilles (G1, G2) són de la porta 2.
- Continu: auditoria de dependències cada mes, prova de restauració cada trimestre, rotació de claus cada any o davant d'una filtració.

**Dos nivells de producció** (decisió 025):
- **Nivell 1, producció de mandats** (05a acabat i provat): Stripe en mode real només per recollir mandats, **sense cap cobrament real**. Requereix l'autorització expressa de la junta i les portes 0, 1 i 2 superades, en particular HTTPS (A7), secrets (A3), còpies i restauració (D1, D2, D6), RGPD i consentiments (H1, H3, text del mandat) i registre d'activitat (C8). De la porta 3, només el que afecta el flux de signatura de mandats (marcat «N1» a la columna Porta):
  - A6 pla de marxa enrere;
  - E3 monitoratge de la web i l'API del flux;
  - E4 alertes de caiguda, errors, certificat i còpia fallida;
  - B5 flux en mòbil (Android, iOS) i navegadors habituals;
  - B8 accessibilitat bàsica del flux;
  - G3 correu de confirmació del mandat.
- **Nivell 2, producció completa** (05b acabat i provat): cobraments reals i baixa de Cluber. Requereix l'autorització expressa de la junta i les portes 0 a 3 completes: la resta de la porta 3 (B6, E5, E6, F1-F7, H2, H5) i la part de nivell 2 de B5, B8, E3 i E4. F1 a F6, E6 i B6 s'apliquen a les pàgines públiques que hi hagi en aquell moment i al carnet; no s'espera cap mòdul de la fase 2 (P-300 = A, [131](decisions/131-respostes-del-propietari-del-23-12-2026-tarda.md)).
- En tots dos nivells, la plataforma només guarda l'IBAN xifrat al mandat, per a la domiciliació (decisió 044, que substitueix la custòdia de Stripe després de la 042). Els documents de justificació d'ajuts que porten IBAN segueixen la decisió 051 (xifrats, només tresorer i junta, còpia emmascarada).

## 3. Llista per categories

### A. Repositori i lliurament
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| A1 | CI/CD | Pipeline que a cada canvi executa proves, anàlisi estàtica i auditoria de dependències; desplega a staging automàticament i a producció amb aprovació | El pipeline és verd abans de fusionar | 0 |
| A2 | Ambients | Local, staging (còpia de producció amb dades inventades) i producció | Tres configuracions separades i documentades | 0 |
| A3 | Secrets fora del repositori | Claus, contrasenyes i tokens en variables d'entorn o gestor de secrets | Escaneig de secrets al CI; cap secret a l'historial | 0 |
| A4 | Rotar claus filtrades | Procediment escrit; si una clau surt al repositori, es rota i es revisa l'historial | Simulacre una vegada | 2 |
| A5 | README | Com instal·lar, executar, provar, desplegar, fer una còpia i restaurar; qui és responsable | Una persona nova ho posa en marxa seguint-lo | 0 |
| A6 | Pla de marxa enrere | Cada desplegament es pot revertir; migracions de base de dades compatibles amb la versió anterior | Reversió provada a staging | 3 · N1 |
| A7 | Domini propi i SSL | Domini existent del club, certificat renovat automàticament, redirecció a HTTPS | Alerta de caducitat; prova externa de SSL | 1 |
| A8 | Extensions de PostgreSQL abans de migrar | Abans de migrar `equipment/0009`, `core/0134` i `core/0149` a producció, qui administra la base de dades executa `CREATE EXTENSION btree_gist;`, `CREATE EXTENSION unaccent;` (la cerca dels llistats, ENC-120) i `CREATE EXTENSION pg_trgm;` (els noms semblants de la cerca global, ENC-153). Per tornar enrere el codi no cal desfer la `core/0134` ni la `core/0149`; si mai es desfan, ho ha de fer el propietari de l'extensió. L'usuari de l'aplicació no té permisos d'administrador ([P-474](decisions/pendents.md), provisional fins que ho confirmi informàtica; [105](decisions/105-respostes-del-propietari-a-les-preguntes-per-al-pilot-del-23-11-2026.md)) | Pas a la llista del desplegament; la migració passa sense error | 1 |

### B. Proves
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| B1 | Proves unitàries | Prioritat màxima: càlcul del marge, quotes, canvi de simpatitzant a ple dret, preus de llicències, llista d'espera, imputació de material | Cobertura mínima dels càlculs econòmics del 100% | 1 |
| B2 | Proves de fum | Després de cada desplegament: inici de sessió, carnet, inscripció, pagament de prova, pàgina d'inici | S'executen automàticament a staging i producció | 1 |
| B3 | Proves de regressió | Cada error corregit deixa una prova que l'evita | Llista d'errors amb prova associada | 2 |
| B4 | Proves de permisos | Per a cada rol: què pot i què no pot; el soci només veu el seu, l'instructor només les seves sessions. Els permisos són editables des de l'app (decisió 059): cal provar la configuració inicial, el motor (unió de rols, abast, efecte a la petició següent), cada regla protegida i les garanties de l'editor | Proves per cel·la generades des de la configuració inicial (`docs/planning.md#rols-i-permisos-059-matriu`) i proves de CA-RP-01 a CA-RP-14 | 1 |
| B5 | Proves en diversos dispositius | Mòbil (Android i iOS), tauleta i ordinador; navegadors principals | Llista de dispositius provats i resultat | 3 · N1: flux de mandat en mòbil (Android, iOS) i navegadors habituals · N2: la resta de pantalles i la tauleta |
| B6 | Proves amb xarxa lenta | Carnet i llista d'assistència amb poca cobertura; estats de càrrega i errors clars | Emulació de 3G i mode sense connexió | 3 |
| B7 | Estats reals | Pàgines 404 i 500 pròpies, estats buits («encara no hi ha inscripcions») i estats de càrrega | Revisió de cada pantalla | 1 |
| B8 | Accessibilitat | Contrast, navegació amb teclat, etiquetes de formulari, text alternatiu, mida de lletra; objectiu WCAG 2.2 AA | Auditoria automàtica i revisió manual | 3 · N1: bàsica del flux de mandat (contrast, teclat, etiquetes, errors clars) · N2: WCAG 2.2 AA completa |
| B9 | Proves d'importació | Importació de socis i de l'extracte bancari amb casos incorrectes, duplicats i fitxers buits | Fitxers de prova | 2 |

### C. Seguretat
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| C1 | Autenticació a cada endpoint | Per defecte tot exigeix sessió i permís; només es marquen com a públics els endpoints que ho són | Prova automàtica que recorre totes les rutes sense sessió | 1 |
| C2 | Doble factor i comptes d'administrador | TOTP obligatori per a qualsevol compte que entri per l'administració (inclosos instructor i Departament d'Història) i per als comptes d'emergència; opcional per als comptes de soci. Cada persona té un únic perfil; un administrador té dos comptes: soci (correu únic) i administrador (nom d'usuari únic, entrada separada, diversos rols possibles, correu no únic només per a notificacions, sense recuperació per correu: la restableix un altre administrador o s'hi entra amb codis de recuperació fora de línia). El registre d'activitat guarda quin compte ha fet cada acció. Vegeu docs/decisions/015 i 018 | No es pot accedir a l'administració sense segon factor; el compte d'administrador no té cap enllaç de recuperació per correu; proves de restabliment per un altre administrador i amb codi de recuperació; l'editor de permisos demana el TOTP de nou per desar i rebutja qualsevol canvi que deixi menys d'un administrador operatiu (decisió 059) | 2 |
| C3 | Limitació de peticions | Inici de sessió, recuperació de contrasenya, formularis públics i API | Prova de càrrega i bloqueig temporal | 2 |
| C4 | Restabliment de contrasenya | **Comptes de soci:** enllaç per correu d'un sol ús amb caducitat, sense revelar si el correu existeix. **Comptes d'administrador:** cap restabliment per correu; el fa un altre administrador (queda al registre d'activitat) o s'entra amb un codi de recuperació d'un sol ús guardat fora de línia (decisió 018) | Prova de principi a fi per a cada tipus de compte; comprovar que l'entrada d'administració no ofereix cap enllaç de recuperació per correu. Abans del nivell 1, mesurar darrere del proxy la diferència de temps entre una adreça amb compte i una sense (`tools/mesura_recuperacio.py`): si la mediana passa de 5 ms, s'ha de corregir abans d'obrir (P-53 = B, 131) | 1 |
| C5 | Verificació de correu | **Comptes de soci:** queden pendents fins a confirmar el correu. **Comptes d'administrador:** els crea un administrador i no es verifiquen per correu (el correu no és únic i només serveix per a notificacions) | Prova de principi a fi | 1 |
| C6 | Auditoria de dependències | Pipeline que falla amb vulnerabilitats greus; revisió mensual | Informe a cada execució | 2 |
| C7 | Configuració de producció | Mode de depuració desactivat, secret fora del repositori i capçaleres de seguretat; si es fa servir Django, executar la comprovació de desplegament | La comprovació no mostra avisos | 2 |
| C8 | Registre d'activitat | Qui, quan, què i valor anterior en dades de socis i diners | Es consulta des de l'administració | 1 |
| C9 | Pagaments | Verificar la firma de cada notificació del proveïdor, notificacions idempotents, mai donar un pagament per fet només pel navegador. Stripe en mode de proves fora dels dos nivells de producció (decisió 025). Al nivell 1 (05a), mode real només per a mandats i cap cobrament real; al nivell 2 (05b), producció completa. La plataforma no guarda l'IBAN, excepte xifrat al mandat (044) | Proves amb notificacions repetides i falsificades; proves de domiciliació fallida, reintent i rebut retornat; prova que al nivell 1 no es pot crear cap cobrament real; revisió del model de dades: l'únic camp amb IBAN és el xifrat del mandat (044) | 2 |
| C10 | Fitxers pujats | Tipus i mida limitats, emmagatzematge privat, enllaços temporals | Prova amb fitxers maliciosos | 2 |
| C11 | Usuaris de la base de dades | Dos usuaris de PostgreSQL: un per a les migracions (propietari de les taules) i un altre per a l'app en funcionament, sense ser propietari ni superusuari, de manera que no pugui desactivar els disparadors del registre d'activitat (T-M01-07) ni canviar l'estructura | Comprovar que l'usuari de l'app no pot fer `ALTER TABLE core_auditentry DISABLE TRIGGER` ni `DROP TRIGGER` | 1 |
| C12 | Claus del QR del carnet | `CARD_QR_KEYS` (una o més parelles «identificador:clau», separades per comes; clau de 32 caràcters o més) i `CARD_QR_ACTIVE_KEY` (l'identificador amb què s'emet) només a l'entorn, mai al repositori ni als registres. Obligatòries a producció: sense, l'aplicació no arrenca (comprovació `members.E001`). Rotació (079, A-01): cada carnet porta la versió i l'identificador de la clau, i una clau es pot rotar sense reemetre tots els carnets: s'afegeix la nova, es posa com a activa i es conserva l'antiga mentre hi hagi carnets que la facin servir. Si una clau es filtra: s'afegeix la nova com a activa, `python manage.py reemet_carnets --clau <identificador> --motiu "…"` revoca i reemet els carnets d'aquella clau, i després es treu la vella | La comprovació de desplegament del CI arrenca producció amb una clau de mostra generada en cada execució; prova de la rotació i de `reemet_carnets` (`apps/members/tests/test_cards_079.py`); simulacre de rotació a staging | 2 |
| C13 | Clau de l'IBAN del mandat (044) | `MANDATE_ENCRYPTION_KEYS` («versió:clau Fernet» separades per comes) només a l'entorn, mai al repositori, a la base de dades ni als registres; còpia fora del servidor per les persones que fixi la junta. Rotació: s'afegeix la clau nova amb una versió més alta, es tornen a xifrar els IBAN (`apps/payments/crypto.rotate`), es comprova que cap mandat no té la versió vella i es treu de l'entorn. La còpia de la clau vella es guarda mentre hi hagi còpies de la base de dades xifrades amb ella. Una clau mal formada atura `manage.py check` (`payments.E005`). Obligatòria a producció: sense, l'aplicació no arrenca (`payments.E006`). Rotació: `python manage.py rota_clau_mandats` | Proves de xifratge, rotació i restauració (`apps/payments/tests/test_crypto.py`, CA-M05a-13); prova de restauració d'una còpia real amb la clau abans del nivell 1 i després de cada rotació (044) | 2 |
| C14 | Canvi de la clau secreta (MAN-73) | Avui el servidor no pot conservar la clau anterior: falta una variable d'entorn per a `SECRET_KEY_FALLBACKS`. Sense, si es canvia `DJANGO_SECRET_KEY`, no es reconeixerien les línies de l'extracte ja buidades ni el «no vull rebre informació» d'un client de la web ([MAN-73](funcionalitats/mancances.md#millora), [133](decisions/133-respostes-del-propietari-del-24-12-2026-tarda.md)) | Prova: amb la clau nova i l'anterior a la variable, tots dos casos es continuen reconeixent. No es canvia la clau ni s'encén cap destrucció (H8) abans de fer-ho | 3 |

### D. Dades i continuïtat
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| D1 | Còpies de la base de dades | Diàries, fora del servidor principal, també dels documents pujats | Alerta si falla una còpia | 1 |
| D2 | Prova de restauració | Restaurar l'última còpia en un entorn net i comprovar que es pot entrar i que les dades són coherents | Informe de cada prova, cada trimestre | 2 |
| D3 | Límits de despesa i alertes de facturació | Límit mensual al proveïdor d'allotjament, correu i pagaments, amb avís al responsable | Alerta configurada i provada | 1 |
| D4 | Allotjament a la UE | Servidor i còpies dins la UE | Documentat | 1 |
| D5 | Migracions | Les migracions es proven amb dades de staging abans de producció | Pipeline | 1 |
| D6 | Migració de carpetes dels fitxers privats (T-M00-16, P-890) | Passar la migració de carpetes dels fitxers privats (T-M00-16) contra l'emmagatzematge de Scaleway en un entorn de proves, amb fitxers inventats, abans de cap dada real ([115](decisions/115-respostes-del-propietari-del-14-12-2026.md)) | Informe de la prova: cap fitxer perdut i cap fila que apunti a un fitxer que no hi és | 2 (abans del nivell 1) |

### E. Observabilitat
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| E1 | Registres | Estructurats, sense contrasenyes ni dades personals innecessàries. PostgreSQL no escriu cap consulta, perquè porten el text que es busca i dades de persones: `log_statement=none`, `log_min_duration_statement=-1` i `log_min_error_statement=panic` (el valor per defecte, `error`, hi escriu la consulta que falla). Les consultes lentes (E5) es miren amb `pg_stat_statements`, que no en desa els valors (RN-M01-110) | Revisió d'exemples i `SHOW` dels tres valors a la base de producció | 2 |
| E2 | Seguiment d'errors | Avís amb la traça cada vegada que hi ha un error en producció | Error provocat a staging | 2 |
| E3 | Monitoratge de disponibilitat | Comprovació externa cada pocs minuts de la web i del carnet | Alerta quan cau | 3 · N1: web i API del flux de mandat · N2: carnet |
| E4 | Alertes | Qui rep què: errors, caiguda, còpia fallida, certificat a punt de caducar, despesa | Simulacre | 3 · N1: caiguda, errors, certificat, còpia fallida · N2: la resta (despesa) |
| E5 | Monitoratge de rendimiento | Temps de resposta i consultes lentes; objectiu de càrrega de pàgina raonable en mòbil | Informe mensual | 3 |
| E6 | Analítica | Només la que es pugui justificar. Segons l'AEPD, les cookies d'audiència només estan exemptes de consentiment si només mesuren l'audiència en nom de l'editor, donen dades anònimes i agregades i no es creuen amb altres tractaments ni permeten seguir l'usuari entre llocs. Una opció és una eina pròpia o sense cookies | Revisió de les quatre condicions | 3 |

### F. Web pública i SEO
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| F1 | Sitemap i robots.txt | Només pàgines públiques; l'àrea de socis i l'administració queden excloses | Prova automàtica | 3 |
| F2 | Dades estructurades | Organització, esdeveniments (cursos, sortides, conferències) i preguntes freqüents | Validador de dades estructurades | 3 |
| F3 | AEO (respostes de cercadors i assistents) | Pàgines de preguntes freqüents clares, textos que responen directament i dades de contacte coherents | Revisió manual | 3 |
| F4 | Imatges OG i favicon | Logotip del club per a previsualitzacions en xarxes i icona de l'app | Prova en xarxes | 3 |
| F5 | Optimització d'imatges | Formats moderns, mides adaptades i càrrega diferida | Informe de rendiment | 3 |
| F6 | Memòria cau | Memòria cau del navegador per a recursos estàtics i del servidor per a pàgines públiques | Capçaleres comprovades | 3 |
| F7 | Idioma | Català i, si es decideix, castellà i anglès amb etiquetes d'idioma. Totes les cadenes que veu l'usuari, marcades com a traduïbles ([061](decisions/061-plataforma-preparada-per-traduir.md)); cap llengua activa sense les seves traduccions revisades (P-49) | Revisió | 3 |

### G. Correu
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| G1 | SPF, DKIM i DMARC | Perquè els correus de la plataforma (rebuts, carnets, avisos, butlletins) no acabin a brossa. Es configuren a **cris1954.cat**, el domini remitent des de la [116](decisions/116-domini-del-correu-cris1954-cat.md) (els correus surten de cris@cris1954.cat, que també rep les respostes). Ho fa el propietari quan es prepari el nivell 1 (resposta del 16/12/2026), amb els [passos de G1](#g1-passos), sense trencar el correu actual del club | Brevo marca el domini «autenticat» i un correu de prova arriba amb SPF o DKIM i DMARC «pass» ([passos](#g1-passos)) | 2 |
| G2 | Plantilles i enllaç de baixa | Butlletins només amb consentiment i amb enllaç de baixa | Prova | 2 |
| G3 | Correu de confirmació del mandat | En signar un mandat, el soci rep un correu des de cris1954.cat (resposta a cris@cris1954.cat, [116](decisions/116-domini-del-correu-cris1954-cat.md)) amb la referència del mandat, l'ID de creditor, la data de signatura i com revocar-lo. Si l'envia Stripe o la plataforma és [A validar] | Prova de principi a fi en mode de proves; revisió del text amb la junta | 3 · N1 |
| G4 | Esborrar la targeta guardada també al proveïdor | Quan el soci esborra la targeta guardada, la plataforma demana al proveïdor que n'esborri la referència (operació de l'adaptador, T-M05a-27; [P-402](decisions/pendents.md), [105](decisions/105-respostes-del-propietari-a-les-preguntes-per-al-pilot-del-23-11-2026.md)) | Prova amb el proveïdor real en mode de proves | 3 · N1 |

<a id="g1-passos"></a>
#### G1: passos per autenticar cris1954.cat a Brevo

Els fa el propietari quan es prepari el nivell 1 (resposta del 16/12/2026). Calen l'accés al compte de Brevo del club i al tauler DNS de cris1954.cat (on és el DNS: [A validar: junta, P-25]). Els valors exactes dels registres els genera Brevo per a cada compte: es copien del tauler de Brevo i no s'escriuen enlloc més ([font: ajuda de Brevo](https://help.brevo.com/hc/en-us/articles/12163873383186)).

1. **A Brevo:** «Senders, Domains & Dedicated IPs» → «Domains» → afegir `cris1954.cat` → «Authenticate» i triar la configuració manual. Brevo mostra els registres que cal crear.
2. **Al DNS de cris1954.cat**, crear els registres que mostra Brevo:
   | Registre | Tipus | Nom (host) | Valor |
   |---|---|---|---|
   | Codi de Brevo | TXT | `@` (el domini) | `brevo-code:…` (el que dona Brevo) |
   | DKIM | CNAME (dos registres) o TXT (un registre), el que ofereixi Brevo | `brevo1._domainkey` i `brevo2._domainkey` (CNAME), o el nom que doni Brevo (TXT) | El destí o la clau que dona Brevo |
   | DMARC | TXT | `_dmarc` | Per començar, `v=DMARC1; p=none; rua=mailto:cris@cris1954.cat` (només informes). Quan els informes surtin bé unes setmanes, es passa a `p=quarantine` |
3. **SPF:** Brevo no el demana per autenticar el domini, perquè el DMARC passa amb el DKIM alineat. Si el domini ja té un registre SPF (el del servei que rep el correu de cris@cris1954.cat), **no se'n crea un segon**: un domini només pot tenir un registre `v=spf1`. Si Brevo en proposa un, s'afegeix el seu `include:` al registre que ja hi ha.
4. **Abans de tocar res:** apuntar els registres MX, SPF i DMARC que ja hi ha (per no trencar la bústia de cris@cris1954.cat) i, si n'hi ha un de DMARC, editar-lo en lloc de crear-ne un altre (Brevo dona error amb dos).
5. **Comprovar:**
   - a Brevo, «Authenticate» → «Verify»: el domini queda «autenticat» (el DNS pot trigar fins a 48 hores);
   - des d'un terminal: `nslookup -type=TXT cris1954.cat`, `nslookup -type=CNAME brevo1._domainkey.cris1954.cat` (o el TXT del DKIM) i `nslookup -type=TXT _dmarc.cris1954.cat` tornen els valors creats;
   - enviar un correu de prova de la plataforma (entorn de proves, adreça inventada que sigui d'un compte de correu propi) i mirar-ne l'original: `dkim=pass` amb `d=cris1954.cat` i `dmarc=pass`;
   - la bústia de cris@cris1954.cat continua rebent correu (enviar-n'hi un des de fora).
6. **Apuntar-ho:** data, qui ho ha fet i el resultat de les comprovacions, a la fila G1 d'aquesta checklist en passar la porta 2.

### H. Legal i privacitat
| ID | Requisit | Com s'aplica al C.R.I.S. | Com es comprova | Porta |
|---|---|---|---|---|
| H1 | Política de privacitat i condicions | Redactades amb la junta; qui és el responsable, per a què es fan servir les dades i quant de temps es guarden | Publicades i enllaçades als formularis. Abans del nivell 2, revisar amb l'assessor de protecció de dades que les referències del proveïdor i de la transferència es quedin en clar en esborrar una persona ([P-420](decisions/pendents.md), provisional) | 2 |
| H2 | Consentiment de cookies | Si hi ha cookies no tècniques: consentiment previ i opció de rebutjar tan visible com la d'acceptar | Revisió amb la pàgina oberta per primera vegada | 3 |
| H3 | Esborrat de compte i de dades | Un soci pot demanar l'esborrat i l'exportació de les seves dades; es conserven només les dades que obliga la llei (per exemple, factures) | Prova de principi a fi | 2 |
| H4 | Dades de salut | No es guarden a la plataforma | Revisió del model de dades | 1 |
| H5 | Protocol per a menors | Si hi ha menors, protocol i persona de referència fora de l'app. Si hi ha socis menors, el mandat SEPA de la seva quota l'ha de signar el titular del compte bancari. [A validar: el club té socis menors d'edat?] | Confirmar amb la junta | 3 · N2 |
| H6 | Comptes de la junta | Cada persona de la junta té un compte d'administració amb el rol Junta, encara que només miri: sense compte, no li arriba l'avís quan canvia un valor de diners (P-1071 B, [130](decisions/130-respostes-del-propietari-del-23-12-2026.md)) | Comparar la llista de la junta amb els comptes actius que tenen aquest rol | 3 · N2 |
| H7 | Dades de la web validades | La secretaria valida l'adreça, el telèfon, l'horari i els enllaços de les pàgines inicials (també els de les fotos i els del menú) abans de publicar-les. Fins llavors es queden en esborrany a producció (P-1131 C, decisió 130) | La secretaria repassa cada pàgina a l'editor i ho confirma per escrit, amb la data | 3 |
| H8 | Destruccions de dades que no es poden desfer | L'IBAN i el titular dels mandats antics: `EXPIRED_MANDATE_DATA_DESTROY_ENABLED` és apagada i no s'encén a producció sense el sí escrit del propietari: no es pot desfer. Abans, el banc confirma que en té prou amb sis anys des que el mandat deixa de valer [A verificar] (P-1077 A, [130](decisions/130-respostes-del-propietari-del-23-12-2026.md)). El mateix sí cal per a `EXPIRED_INVOICE_PDFS_DESTROY_ENABLED` (P-1074 A) i `EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED` (P-1075 A, P-1210 A, P-1211 A i P-1232 B, decisió 131): el nom i el NIF d'un tercer, també al registre d'activitat, i els documents que el porten, amb el comprovant d'un pagament a mà i el document d'un «Altre ingrés» (P-1264 A, decisió 133) i la resolució d'un ajut denegat o tancat que no té cap ingrés (MAN-84, decisió 137) o, si en té algun, la que una altra va substituir (P-1297 B, decisió 140). També buida el concepte de les línies de l'extracte del banc i canvia per una referència el pagador d'«Altres ingressos» (P-1235 A, decisió 132), i buida el motiu d'excloure una línia (P-1263 A, decisió 133) i el de desfer-ho (MAN-83, decisió 137). L'empremta que evita tornar a importar una línia buidada depèn de `DJANGO_SECRET_KEY`: si es canvia, l'anterior ha de quedar a `SECRET_KEY_FALLBACKS`, que encara no es pot posar (C14). I per a `EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED` (P-1234 C, decisió 132): els motius escrits a mà dels registres econòmics d'una persona esborrada | La resposta del banc i el sí del propietari, per escrit i amb la data; fins llavors, cap de les quatre variables no és a l'entorn de producció | 3 |
| H9 | Llicències confirmades abans d'obrir inscripcions | A producció no s'obre cap inscripció del mòdul 02 fins que la secretaria ha fet la confirmació en bloc de les llicències d'any natural pendents de confirmar (al pas únic al 06, a «Persones › Llicències», pestanya «Per confirmar»; abans, amb la confirmació en bloc del 01) i ha revisat la llista de «pendents de confirmar» ([RN-M02-34, CA-M02-36](planning.md#M02-7-regles)). Fins llavors, aquestes llicències no compten com a vigents en inscriure's. No ho comprova el codi | La secretaria ho confirma per escrit, amb la data i quantes en queden a «Per confirmar» i per què. Amb la confirmació en bloc per fer, el punt no es pot marcar | 3, en obrir el 02 |
| H10 | Cobrament del lloguer de material | `equipment.rental_charges_enabled` és apagat. Abans d'encendre'l cal fer la [MAN-70](funcionalitats/mancances.md#millora): que desfer la conciliació o anul·lar el pagament a mà d'un lloguer avisi el responsable de material, i que la pantalla on el soci demana la baixa sumi els lloguers pagats a l'import que es proposarà tornar. El tresorer i la junta també han de confirmar la P-1262 A (decisió 133) | Les proves de la MAN-70 i el sí del propietari, per escrit i amb la data | 3 |

### I. Funcions d'IA (només si s'afegeixen)
No aplica a l'abast actual. Si més endavant s'afegeix una funció amb un model d'IA (per exemple, identificar espècies), cal: avaluacions amb casos reals, proves contra injecció de prompts, alternativa quan el servei no respongui, gestió dels límits de context i límit de despesa.

## 4. Elements de la llista original que s'han descartat
- Les línies «ТОВ ЭНТАЗЯВ» i «rotate any keys that leaked C» eren text sobrant; la rotació de claus s'ha inclòs com a A4.

## 5. Extres propis del C.R.I.S.
- Carnet digital i llista d'assistència amb mode sense connexió.
- Càlcul del marge amb proves que comparin el resultat de la plataforma amb el càlcul manual d'una sortida real.
- Importació de Cluber i del banc amb previsualització i opció de desfer.
- Dades de prova inventades a staging; mai dades reals fora de producció.
- Responsable de manteniment nomenat a la junta i calendari de tasques periòdiques.

## 6. Com s'ha de treballar
- Abans de començar un mòdul, copiar les files que li afecten a un issue com a criteris d'acceptació.
- No es fusiona cap canvi si el pipeline falla.
- A cada porta, es revisa la llista i es deixa constància de què s'ha complert, què no i per què.
