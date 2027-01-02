# A. Base, comptes, socis i carnet

Part del [catàleg de funcionalitats](../cataleg.md). Llegit del codi de `master` 61874b39 (02/01/2027). Mòduls: 00 Base comuna i 01 Socis i carnet. Apps: `core`, `accounts`, `members`.

Com es llegeix: «Qui» porta la referència de la matriu de permisos (P4, M6…) i l'abast de la configuració inicial; l'administrador la pot canviar a «Rols i permisos» (F). Les rutes d'administració comencen per `/gestio/` (es pot canviar a la instal·lació). Els menús són els de la configuració inicial. Sense permís, cada pantalla respon «no trobat»: amagar un enllaç no és el control.

## Entrar i sortir

<a id="a-01"></a>
### A-01 · Entrar al compte personal amb contrasenya

- **Qui:** Qualsevol persona amb compte personal (soci o no soci).
- **On:** Entrada personal (`/entrar/`; si el compte té doble factor, `/entrar/codi/`).
- **Entra i surt:** correu i contrasenya (i el codi si té doble factor) → sessió a l'àrea personal. Missatge genèric si falla: no diu si el correu existeix.
- **Estats:** compte pendent (sense verificar) no entra; 5 errors bloquegen el compte 15 minuts; 20 errors des d'una mateixa IP en 15 minuts la bloquegen (regla de seguretat al codi). La sessió personal caduca als 14 dies sense ús.
- **Ajustos i interruptors:** — (els límits són regles de seguretat, no ajustos).
- **Avisos i correus:** —
- **Registre d'activitat:** `auth.login_succeeded`, `auth.login_failed`, `auth.account_locked`, `auth.ip_blocked`.
- **Estat:** funciona.
- **Depèn de:** A-08 o A-13 (tenir compte).
- **Alimenta:** A-11; A-40; totes les pantalles de l'àrea personal; A-24.

<a id="a-02"></a>
### A-02 · Entrar a l'administració (usuari, contrasenya i doble factor)

- **Qui:** Qualsevol compte d'administrador (tots els rols, també l'instructor i el Departament d'Història).
- **On:** Entrada d'administració (`/gestio/entrar/` → `/gestio/entrar/codi/`).
- **Entra i surt:** nom d'usuari, contrasenya i codi del doble factor (o un codi de recuperació fora de línia) → sessió a l'administració (Inici, F).
- **Estats:** mateix bloqueig que A-01. La sessió d'administració caduca als 30 minuts sense ús i com a màxim a les 8 hores. Mai es recupera la contrasenya pel correu: la restableix un altre administrador (A-17).
- **Ajustos i interruptors:** —
- **Avisos i correus:** si entra un compte d'emergència, `avis-compte-emergencia` a la resta d'administradors (A-20).
- **Registre d'activitat:** `auth.login_succeeded`, `auth.login_failed`, `auth.recovery_code_used`, `accounts.emergency_used`.
- **Estat:** funciona.
- **Depèn de:** A-16 o A-20 (tenir compte); A-03 el primer cop.
- **Alimenta:** F (Inici de l'administració i menús); totes les pantalles `/gestio/`.

<a id="a-03"></a>
### A-03 · Primer accés d'un compte d'administrador nou

- **Qui:** El titular d'un compte d'administrador acabat de crear o restablert.
- **On:** `/gestio/entrar/contrasenya-nova/` i `/gestio/entrar/doble-factor/`.
- **Entra i surt:** la credencial temporal (24 hores) → contrasenya pròpia; escaneja el QR del doble factor → codis de recuperació fora de línia.
- **Estats:** compte d'administrador pendent → actiu.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-compte-activat` als altres administradors (hora i IP).
- **Registre d'activitat:** `auth.password_changed`, `auth.totp_enrolled`, `accounts.admin_activated`.
- **Estat:** funciona.
- **Depèn de:** A-16 o A-17.
- **Alimenta:** A-02.

<a id="a-04"></a>
### A-04 · Sortir

- **Qui:** Qualsevol compte amb sessió (personal o d'administració).
- **On:** «Surt» (`/sortir/` i `/gestio/sortir/`).
- **Entra i surt:** tanca la sessió.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `auth.logout`.
- **Estat:** funciona.
- **Depèn de:** A-01 o A-02.
- **Alimenta:** —

<a id="a-05"></a>
### A-05 · Entrar al compte personal amb un enllaç pel correu

- **Qui:** Qualsevol persona amb compte personal actiu.
- **On:** Entrada personal → «Entra amb un enllaç al correu» (`/entrar/correu/` → enllaç `/entrar/correu/<codi>/` → «Entra»).
- **Entra i surt:** el correu → enllaç d'un sol ús de 15 minuts; si el compte té doble factor, continua demanant el codi. Mai per a l'administració.
- **Estats:** —
- **Ajustos i interruptors:** variable `PERSONAL_EMAIL_LOGIN_ENABLED` (apagada; apagada, la pantalla respon «no trobat»).
- **Avisos i correus:** `entrada-correu` al titular.
- **Registre d'activitat:** `auth.email_link_sent`, `auth.email_link_limited`, `auth.email_login_used`.
- **Estat:** apagada (interruptor `PERSONAL_EMAIL_LOGIN_ENABLED`, espera P-707).
- **Depèn de:** A-08.
- **Alimenta:** A-40.

<a id="a-06"></a>
### A-06 · Entrar o crear el compte amb Google (i desenllaçar-lo)

- **Qui:** Qualsevol persona (comptes personals). Mai l'administració.
- **On:** Entrada personal o «Crea el compte» → «Continua amb Google» (`/entrar/google/`, `/entrar/google/enllaca/`, `/entrar/google/compte-nou/`); desenllaçar a Més → Seguretat i aparença (`/compte/seguretat/google/`).
- **Entra i surt:** identitat verificada de Google (nom i correu verificat) → entrada, enllaç amb el compte existent (cal escriure'n la contrasenya) o compte personal nou. Si es marquen alhora el butlletí i «No vull rebre informació d'activitats», val el «no» (des de la #1032, P-1076 = A). Si l'adreça rebia el butlletí, marcar «No vull…» li fa arribar un correu que ho diu (des de la #1064, E-41).
- **Estats:** compte personal nou actiu; enllaçat ↔ desenllaçat.
- **Ajustos i interruptors:** `accounts.google_login_enabled` (apagat) i les variables `GOOGLE_OIDC_CLIENT_ID` i `GOOGLE_OIDC_CLIENT_SECRET`.
- **Avisos i correus:** `google-enllacat` al titular; `butlleti-aturat`, si toca (E-41).
- **Registre d'activitat:** `accounts.google_linked`, `accounts.google_unlinked`, `accounts.google_signup`, `auth.google_login_used`.
- **Estat:** apagada (interruptor `accounts.google_login_enabled`, espera el client de Google del propietari).
- **Depèn de:** —
- **Alimenta:** A-40; E-41 (el «no»).

<a id="a-07"></a>
### A-07 · Claus d'accés (empremta, cara o PIN)

- **Qui:** Qualsevol persona amb compte personal.
- **On:** Entrada personal → «Entra amb una clau d'accés» (`/entrar/clau/`); gestionar-les a Més → Seguretat i aparença → Claus (`/compte/seguretat/claus/`: afegir, posar nom, treure).
- **Entra i surt:** la clau del dispositiu → entrada (ja compta com a doble factor). Només es desa la clau pública.
- **Estats:** —
- **Ajustos i interruptors:** `accounts.passkeys_enabled` (apagat); `accounts.passkeys_max` (10 claus per compte).
- **Avisos i correus:** `clau-acces-afegida` al titular.
- **Registre d'activitat:** `auth.passkey_login_used`, `auth.passkey_refused`.
- **Estat:** apagada (interruptor `accounts.passkeys_enabled`, espera el sí del propietari, decisió 108).
- **Depèn de:** A-01 (cal haver entrat per afegir-ne una).
- **Alimenta:** A-40.

## Compte personal

<a id="a-08"></a>
### A-08 · Crear un compte personal

- **Qui:** Qualsevol persona (pública).
- **On:** «Crea el compte» (`/compte/nou/`), també des de «Fer-se soci» i les inscripcions.
- **Entra i surt:** nom, cognoms, correu, contrasenya, acceptació de la política de privacitat i casella del butlletí (desmarcada) → persona i compte personal pendent; consentiments amb la versió del text. Si es marquen alhora el butlletí i «No vull rebre informació d'activitats», val el «no» (des de la #1032, P-1076 = A). La casella «No vull…» també atura el butlletí que ja rebia aquella adreça i, des de la #1064, li ho diu per correu (E-41).
- **Estats:** compte personal pendent fins a verificar el correu (A-09). Resposta igual si el correu ja té compte.
- **Ajustos i interruptors:** — (límits per origen i per destinatari, de seguretat).
- **Avisos i correus:** `verificacio-correu`; si l'adreça ja té compte actiu, `compte-existent` (sense enllaç); si és d'una persona sense compte, `invitacio-compte` (A-13); `butlleti-aturat`, si toca (E-41).
- **Registre d'activitat:** `accounts.signup.created`, `accounts.signup.limited`, `accounts.signup.reclaimed`, `consents.granted`.
- **Estat:** funciona.
- **Depèn de:** F (Textos legals: política de privacitat publicada); A-34 (des de la pàgina del convidat, un cop pagat).
- **Alimenta:** A-09; A-42; E (Alta al butlletí, en verificar el correu; E-41, el «no»); A-01; A-05; A-10; A-13; A-14; A-86.

<a id="a-09"></a>
### A-09 · Verificar el correu del compte personal

- **Qui:** El titular d'un compte personal pendent.
- **On:** Enllaç del correu (`/compte/verificar/<codi>/` → `/compte/verificar/`); «Torna a enviar l'enllaç» a `/compte/verificar/reenviar/`.
- **Entra i surt:** l'enllaç (48 hores) → compte actiu; des d'un altre navegador cal triar una contrasenya nova.
- **Estats:** compte personal pendent → actiu.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `verificacio-correu` (reenviament).
- **Registre d'activitat:** `auth.email_verified`.
- **Estat:** funciona.
- **Depèn de:** A-08.
- **Alimenta:** A-01; E (subscripció al butlletí marcada en crear el compte).

<a id="a-10"></a>
### A-10 · Recuperar la contrasenya (compte personal)

- **Qui:** Qualsevol persona amb compte personal (pública). Mai l'administració.
- **On:** Entrada personal → «He oblidat la contrasenya» (`/compte/contrasenya/oblidada/` → enllaç `/compte/contrasenya/<codi>/` → `/compte/contrasenya/`).
- **Entra i surt:** el correu → enllaç d'1 hora → contrasenya nova. Treu l'enllaç amb Google i les claus d'accés. No treu el doble factor (això és A-53).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `recuperacio-contrasenya` (l'envia la cua; si triga més de 5 minuts, caduca).
- **Registre d'activitat:** `auth.email_link_sent`, `auth.email_link_limited`, `auth.password_reset`.
- **Estat:** funciona.
- **Depèn de:** A-08.
- **Alimenta:** A-01.

<a id="a-11"></a>
### A-11 · Canviar el correu d'entrada

- **Qui:** El soci o el no soci, a la seva àrea.
- **On:** Més → El meu perfil → «Canvia el correu» (`/socis/perfil/correu/`); confirmació a l'enllaç del correu nou (`/compte/correu/<codi>/` → `/compte/correu/`).
- **Entra i surt:** correu nou, contrasenya i (si en té) el codi → enllaç de 48 hores a l'adreça nova → correu d'entrada canviat (i el de contacte, si era el mateix). Treu l'enllaç amb Google. Des de la #992 (ENC-040 b), la subscripció al butlletí passa a l'adreça nova si és confirmada i el consentiment l'ha donat la mateixa persona; si l'adreça nova havia dit que no després d'aquell consentiment, la subscripció s'acaba (E-36).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `canvi-correu` a l'adreça nova; `avis-canvi-correu` a l'antiga.
- **Registre d'activitat:** `auth.login_email_changed` (amb el valor anterior), `persons.updated`, `website.newsletter_moved` (si la subscripció passa a l'adreça nova).
- **Estat:** funciona.
- **Depèn de:** A-01.
- **Alimenta:** A-37 (adreça dels correus); E-36 (la subscripció segueix el correu).

<a id="a-12"></a>
### A-12 · Seguretat i aparença del compte personal

- **Qui:** El soci o el no soci, a la seva àrea.
- **On:** Més → El meu compte → Seguretat i aparença (`/compte/seguretat/`; doble factor a `/compte/seguretat/doble-factor/` i `/compte/seguretat/doble-factor/desactivar/`).
- **Entra i surt:** activar el doble factor (QR i codi) o desactivar-lo (amb contrasenya i codi); tema clar o fosc; accés a les claus (A-07) i a Google (A-06).
- **Estats:** doble factor opcional: sense ↔ amb.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `auth.totp_enrolled`, `auth.totp_disabled`.
- **Estat:** funciona.
- **Depèn de:** A-01.
- **Alimenta:** A-01 (demana el codi); A-53 (el restabliment presencial).

<a id="a-13"></a>
### A-13 · Crear el compte personal amb la invitació

- **Qui:** La persona convidada (soci aprovat de 14 anys o més sense compte, o persona existent sense compte que fa «Crea el compte»; des de la #1074, també qui rep un correu de la campanya de mandats sense tenir compte; i, des de la #1213, qui no és soci i s'inscriu al taulell o demana una llicència, A-95).
- **On:** Enllaç del correu (`/compte/invitacio/<codi>/` → `/compte/invitacio/`).
- **Entra i surt:** l'enllaç (48 hores, un sol ús) i una contrasenya → compte personal actiu amb el correu de contacte (l'enllaç ja verifica l'adreça). No obre sessió. Des de la #938, si la data de naixement de la fitxa diu ara que la persona té menys de 14 anys, un enllaç antic ja no crea el compte. Si l'enllaç és d'un correu de la campanya, en entrar la persona arriba a «Com pago la quota» (B-17). Cada enllaç nou deixa sense efecte l'anterior. Des de la #1213, si es canvia el correu de la persona, l'enllaç que tenia deixa de valer: calia per comprovar l'adreça d'abans.
- **Estats:** invitació viva → feta servir; compte personal actiu.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `accounts.invitation.accepted`.
- **Estat:** funciona.
- **Depèn de:** A-45 (l'envia en aprovar); A-52 (reenviar); A-08; B-23 i B-24 (els correus de la campanya); A-50 (un correu nou anul·la l'enllaç); A-94 (un correu nou anul·la l'enllaç); A-95.
- **Alimenta:** A-01; A-40; B-17; B-23; B-24.

<a id="a-14"></a>
### A-14 · Neteja de peticions per correu i de comptes sense confirmar

- **Qui:** El sistema (tasques: cada 5 minuts, cada hora i cada dia a les 03:20).
- **On:** —
- **Entra i surt:** esborra les peticions d'enllaços de més de 24 hores (i treu la IP de les de recuperació als 30 minuts); anonimitza els comptes de «Crea el compte» que no s'han verificat a temps i deixa lliure l'adreça. Des de la #1242, una altra tasca, cada hora, esborra les sessions que ja han caducat (`accounts.forget_expired_sessions`): una inscripció presencial a mig fer (C-23) hi guarda el que s'ha escrit d'una persona que potser no s'arriba a inscriure.
- **Estats:** compte personal pendent → anonimitzat (amb la persona, si no té res més).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** — (registre de l'aplicació).
- **Estat:** funciona.
- **Depèn de:** A-08; C-23 (una inscripció presencial a mig fer).
- **Alimenta:** —

## Comptes d'administrador

<a id="a-15"></a>
### A-15 · Llistat de comptes d'administrador

- **Qui:** Administrador (M4, veure i editar).
- **On:** Accés i RGPD → Comptes d'administrador (`/gestio/comptes/`).
- **Entra i surt:** llista de comptes amb els rols i l'estat; avís si hi ha pocs comptes d'emergència; enllaços a A-17, A-18 i A-19.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-16.
- **Alimenta:** A-17; A-18; A-19.

<a id="a-16"></a>
### A-16 · Crear un compte d'administrador

- **Qui:** Administrador (M3, protegit).
- **On:** Accés i RGPD → Crea un compte d'administrador (`/gestio/comptes/nou/`; cerca de persona a `/gestio/comptes/nou/persona/`).
- **Entra i surt:** persona (selector, A-39), nom d'usuari, correu de notificació (opcional) i rols → resum, nota, codi TOTP nou de qui ho fa i casella → compte pendent i credencial temporal mostrada una sola vegada.
- **Estats:** compte d'administrador nou, pendent (actiu en el primer accés, A-03).
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-canvi-rol` (rols assignats); `avis-compte-activat` en el primer accés.
- **Registre d'activitat:** `accounts.admin_created`, `roles.assigned`.
- **Estat:** funciona.
- **Depèn de:** A-39; F (Rols i permisos).
- **Alimenta:** A-03; A-15.

<a id="a-17"></a>
### A-17 · Restablir la contrasenya o el doble factor d'un altre administrador

- **Qui:** Administrador (M4, protegit).
- **On:** Accés i RGPD → Comptes d'administrador → «Restableix» (`/gestio/comptes/<id>/restablir/`).
- **Entra i surt:** quin factor, nota i codi TOTP nou de qui ho fa → contrasenya temporal (mostrada una vegada) o doble factor esborrat. Ningú no restableix el seu propi compte.
- **Estats:** compte → ha de fer el primer accés de nou (A-03).
- **Ajustos i interruptors:** —
- **Avisos i correus:** `restabliment-acces` al correu de notificació del compte (sense enllaç ni credencial).
- **Registre d'activitat:** `auth.password_reset_by_admin`, `auth.totp_reset`, `auth.reset_notice`.
- **Estat:** funciona.
- **Depèn de:** A-15.
- **Alimenta:** A-03.

<a id="a-18"></a>
### A-18 · Assignar i retirar rols d'un compte

- **Qui:** Administrador (M3, protegit). El President no.
- **On:** Accés i RGPD → Comptes d'administrador → «Rols» (`/gestio/comptes/<id>/rols/`).
- **Entra i surt:** rol a afegir o treure → resum dels avisos (p. ex. l'últim tresorer), nota, codi TOTP i casella → rol assignat o retirat. Des de la #1156, treure un rol es confirma en una finestra. Mai pot quedar cap administrador operatiu.
- **Estats:** assignació de rol activa ↔ retirada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-canvi-rol` als administradors, al President i al compte afectat.
- **Registre d'activitat:** `roles.assigned`, `roles.removed`.
- **Estat:** funciona.
- **Depèn de:** A-15; F (Rols i permisos).
- **Alimenta:** A-21; F (menús i permisos de cada compte).

<a id="a-19"></a>
### A-19 · Desactivar un compte d'administrador

- **Qui:** Administrador (M3, protegit).
- **On:** Accés i RGPD → Comptes d'administrador → «Desactiva» (`/gestio/comptes/<id>/desactiva/`).
- **Entra i surt:** nota, codi TOTP i casella → compte desactivat i sessions tancades. No es pot si deixaria la plataforma sense administrador operatiu.
- **Estats:** compte d'administrador actiu → desactivat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-desactivacio-admin` als administradors.
- **Registre d'activitat:** `accounts.admin_disabled`.
- **Estat:** funciona.
- **Depèn de:** A-15.
- **Alimenta:** A-21.

<a id="a-20"></a>
### A-20 · Comptes d'emergència

- **Qui:** El responsable tècnic, al servidor (ordre `crea_compte_emergencia`); l'ús, qui en tingui les credencials.
- **On:** sense pantalla per crear-lo; entra per A-02.
- **Entra i surt:** crea un compte d'administrador lligat a una persona tècnica sense dades personals; el doble factor es dona d'alta a la primera entrada.
- **Estats:** compte d'emergència actiu (no compta com a administrador operatiu).
- **Ajustos i interruptors:** — (rol i custòdia de les credencials, [A validar: junta]).
- **Avisos i correus:** cada entrada, `avis-compte-emergencia` a la resta d'administradors; avís a l'Inici i a A-15 si n'hi ha menys del mínim amb doble factor.
- **Registre d'activitat:** `accounts.emergency_created`, `accounts.emergency_used`.
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** —
- **Alimenta:** A-02; F (avís a l'Inici de l'administració).

<a id="a-21"></a>
### A-21 · Elements sense responsable

- **Qui:** Administrador (M3, protegit).
- **On:** Accés i RGPD → Elements sense responsable (`/gestio/sense-responsable/`).
- **Entra i surt:** llista (de només lectura) d'activitats i sol·licituds d'ajut el responsable de les quals ja no té el rol, amb l'enllaç per canviar-lo a la seva fitxa. No reassigna res sol.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-18; A-19; C (Cursos i sortides: responsable); D (Sol·licituds d'ajut: responsable).
- **Alimenta:** C (canviar el responsable d'una activitat); D (canviar el responsable d'un ajut).

## Registre d'activitat

<a id="a-22"></a>
### A-22 · Consultar el registre d'activitat

- **Qui:** Administrador (M6, totes les entrades, amb la IP; P20, només les de socis); Tresorer (AJ11, veure: només les dels ajuts, sense la IP; des de la #977). Qui té P20 i AJ11 veu totes dues parts.
- **On:** Accés i RGPD → Registre d'activitat (`/gestio/registre/`); el Tresorer hi té la mateixa entrada (des de la #980) i també el botó «Registre d'activitat» de la pantalla «Ajuts» (D-24).
- **Entra i surt:** cerca (pel nom de l'acció i pel compte que l'ha fet) i filtres (dates, acció, tipus d'objecte i identificador) → llista paginada, la més nova primer, de qui, quan, què, valor anterior i motiu; els camps sensibles surten emmascarats si el lector no té el permís de camp (C1, C2). Els filtres només ofereixen el que el lector pot veure. Tot surt amb el nom en català: els estats, els rols, els consentiments i els abasts (des de la #988, ENC-038), els camps, les llistes i els imports, en euros (#1000, ENC-044; els últims camps en anglès, a la #1020, ENC-050), i totes les accions (#1002, ENC-046; una prova falla si n'hi ha cap de nova sense nom). El que es desa no canvia. Una persona o un tipus que el registre guarda amb un número surt amb el número, i el repartiment d'una despesa, en cèntims (el nom del camp ho diu). Els filtres «Acció» i «Tipus d'objecte» van per ordre alfabètic. Els motius escrits a mà sobre una persona esborrada hi surten amb la seva referència (des de la #1055, A-25), i una tasca interna que ha fallat diu a «Motiu» quin mòdul i quin tipus d'error (des de la #1066, A-38). Des de les #1080 i #1090 hi ha dues accions noves: «Remesa anul·lada» (B-59) i «Accés als ajuts denegat» (D-24), que és un intent d'obrir una pantalla dels ajuts sense permís o, des de la #1101, de fer una acció a la fitxa d'una sol·licitud. Des del 24/12/2026 n'hi ha de noves per a un projecte de medi ambient acabat o tornat a obrir (C-03), una devolució proposada un altre cop (B-33) i les destruccions apagades (D-53, A-29). Només lectura. Des de la #1184 (ENC-121), la cerca, les dates i l'ordre (per data o per acció) són els del servei comú de llistats: el text buscat no queda a l'adreça, i mai no es busca pels valors, el motiu, la IP ni el nom de la persona; cada lector només troba el que ja podia veure. La #1190 la va fer més ràpida. Accions noves des de la #1189: afegir i treure un dia del calendari del club, i l'intent de fer-ho sense permís (A-91). Des del 28/12/2026 n'hi ha de noves per als documents d'una llicència (pujat, esborrat, i els canvis de tipus de document i de la casella del DNI; C-100, C-101 i C-71), i els «enllaços de convidat» s'hi diuen «enllaços de pagament». Des de la #1263 (ENC-164), un canvi en una dada pròpia (C-106) hi surt amb el nom del camp i els valors tal com es llegien aquell dia, encara que després canviï el nom; les entrades d'abans no canvien.
- **Estats:** — (les entrades no es modifiquen mai, tret de tres excepcions que vigila la base de dades: la referència en esborrar una persona i, apagades, la d'un proveïdor o client (D-53) i la dels motius dels registres econòmics (A-29), amb el termini vençut).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** totes les funcions que registren; D-24 (el botó del Tresorer); A-38 (l'enllaç del correu d'una tasca que falla); D-53 i A-29 (hi posen la referència; apagades); A-91 (els seus canvis).
- **Alimenta:** A-25 (referència en anonimitzar); D-53 i A-29 (apagades); A-71.

## RGPD i consentiments

<a id="a-23"></a>
### A-23 · Descarregar les meves dades

- **Qui:** El soci o el no soci, a la seva àrea.
- **On:** Més → El meu perfil → «Les meves dades» → «Descarrega» (`/socis/perfil/dades/`).
- **Entra i surt:** un clic → fitxer JSON privat amb les dades de la persona (perfil, consentiments, correus, soci, quotes, carnets, llicències, sol·licituds, i les parts de pagaments, tresoreria, activitats, llicències del 06, web, material, ajuts, documents de despeses, factures, avisos de la safata i, des de les #1305 i #1308, les dreceres i les pestanyes fixades); es baixa amb un enllaç signat de 5 minuts i caduca als 7 dies. Un mandat amb les dades destruïdes (B-58) hi surt sense el compte ni el titular. Des de les #1063 i #1069, també les titulacions declarades que s'han rebutjat i les baixes d'activitat demanades, amb el motiu i la resposta. Des de la #1207, també la llista dels documents de cada llicència, amb els que ja s'han esborrat i per què (C-92). Des de les #1325 i #1326, també les activitats guardades i la disponibilitat com a instructor (C-60).
- **Estats:** —
- **Ajustos i interruptors:** variable `GDPR_EXPORT_RETENTION_DAYS` (7).
- **Avisos i correus:** —
- **Registre d'activitat:** `persons.export_requested`, `files.url_issued`.
- **Estat:** funciona.
- **Depèn de:** A-35; A-89 (els avisos); B, C (02, C-60; 06, C-92; 03, C-93, des de la #936), D (D-51, des de la #936) i E (cada mòdul hi aporta la seva part); B-58 (les dades de mandat destruïdes ja no hi surten); A-41; F-39 (les dreceres); F-41 (les pestanyes fixades).
- **Alimenta:** A-36; A-35.

<a id="a-24"></a>
### A-24 · Demanar l'esborrat del meu compte

- **Qui:** El soci o el no soci, a la seva àrea.
- **On:** Més → El meu perfil → «Esborra el compte» (`/socis/perfil/esborrar/`).
- **Entra i surt:** contrasenya i codi a la mateixa petició → sol·licitud d'esborrat pendent (una sola alhora). Avisa dels càrrecs pendents (des de la #1115, sense els que ja no s'han de pagar).
- **Estats:** sol·licitud d'esborrat → pendent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `persons.erasure_requested`.
- **Estat:** funciona.
- **Depèn de:** A-01; A-41.
- **Alimenta:** A-25.

<a id="a-25"></a>
### A-25 · Atendre les sol·licituds d'esborrat (RGPD)

- **Qui:** Administrador (M11, veure i editar).
- **On:** Accés i RGPD → Sol·licituds RGPD (`/gestio/rgpd/`, fitxa `/gestio/rgpd/<id>/`).
- **Entra i surt:** aprovar (casella, contrasenya i codi) → la persona s'anonimitza: comptes desactivats, sessions i enllaços de convidat tancats, soci a baixa i carnet revocat, correus i fitxers esborrats, registre amb la referència «A-NNNN»; la identitat dels registres econòmics es bloqueja xifrada (A-28). Des de la #1055 (ENC-063, P-1138 = B, P-1222 = A), els motius que algú havia escrit a mà sobre la persona (inscripcions, devolucions, reforços, resultats, titulacions, baixes, mandats) també passen a un text neutre o a la referència, i al registre d'activitat, a la referència. Els de les quotes, els pagaments, la tresoreria i les factures es queden fins que venç el termini legal; llavors també passen a la referència (P-1234 = C, #1113; A-29, apagada). Rebutjar → amb motiu. No s'executa si la persona té càrrecs pendents o retornats (un que ja no s'ha de pagar també l'atura, fins que el tresorer l'anul·la, B-60), ni si deixaria sense administrador; ningú no resol la seva. Des de la #1055, tampoc si té una llicència pagada o tramitada que la federació encara no ha emès (P-1041 = A). Des de la #936 tampoc s'executa si la persona és la responsable d'una sol·licitud d'ajut oberta o té una factura demanada o fallida (D-51; una de fallida ja no l'atura si el tresorer la tanca com a «no s'emetrà», D-52, des de la #1025), i qui l'aprova veu abans què en queda (amb textos més clars sobre els ajuts des de la #988). Des de la #1207, també s'esborren els documents de les seves llicències i la còpia del DNI (C-92). Des de les #1305 i #1308, també les seves dreceres (F-39) i pestanyes fixades (F-41).
- **Estats:** sol·licitud pendent → executada o rebutjada; persona activa → anonimitzada; soci → baixa.
- **Ajustos i interruptors:** variable `GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED` (apagada, com ha respost el propietari: P-1044 = A, 22/12/2026): encesa, una sol·licitud d'ajut oberta ja no bloqueja l'esborrat.
- **Avisos i correus:** `esborrat-fet` (abans d'anonimitzar) o `esborrat-rebutjat` (amb el motiu), a la persona; si té menys de 14 anys, al representant (des de la #938; sense adreça del representant, no s'envia).
- **Registre d'activitat:** `persons.erasure_approved`, `persons.erasure_executed`, `persons.erasure_rejected`, `persons.erasure_own_request_rejected`, `accounts.disabled_by_erasure`, `locked_data.locked`.
- **Estat:** funciona.
- **Depèn de:** A-24 o A-27; B (càrrecs pendents bloquegen l'esborrat); D-51 (ajuts i factures que el bloquegen); C-92 (una llicència sense emetre, també); A-22 (hi posa la referència).
- **Alimenta:** A-28; F-29 (les sol·licituds pendents, a la cua de l'Administrador des de la #944); A-89 (esborra els avisos de la persona); B, C (02, C-60; 06, C-92; 03, C-93, des de la #936), D (D-51, des de la #936), B-22 (el motiu d'un mandat revocat) i E (cada mòdul anonimitza la seva part); F-39 i F-41 (n'esborra les dreceres i les pestanyes fixades).

<a id="a-26"></a>
### A-26 · Exportació RGPD amb les notes de l'administració

- **Qui:** Administrador (M11, veure i editar; mai la seva).
- **On:** Fitxa del soci → «Exportació amb notes» (`/gestio/rgpd/persones/<id>/exportacio-amb-notes/`).
- **Entra i surt:** revisa les notes de l'administració (motius de resolucions, canvis d'estat, anul·lacions) i en deixa fora alguna amb motiu → fitxer d'exportació amb les notes revisades. Des de la #1293 (P-1335 = C, decisió 140), també hi surt el text dels comentaris de medi ambient que la persona ha escrit (C-60), si algú l'ha revisat; des de la #1313 (P-1372 = B, decisió 141), també el d'un comentari retirat, que passa per la mateixa revisió.
- **Estats:** —
- **Ajustos i interruptors:** variable `GDPR_ADMIN_NOTES_EXPORT_ENABLED` (apagada; apagada, «no trobat»).
- **Avisos i correus:** —
- **Registre d'activitat:** `gdpr.export_notes_reviewed`, `persons.export_requested`.
- **Estat:** apagada (interruptor `GDPR_ADMIN_NOTES_EXPORT_ENABLED`, espera el sí del propietari, P-416).
- **Depèn de:** A-49; C-92 (motius de les llicències del 06); C-93 (notes de les assignacions de material); D-51 (motius dels documents il·legibles); C-60 (el text dels comentaris).
- **Alimenta:** A-35.

<a id="a-27"></a>
### A-27 · Registrar l'esborrat demanat en persona per un menor de 14 anys

- **Qui:** Secretaria i, des de la #1139, Administrador (M11b, veure i editar).
- **On:** Fitxa del soci → «Esborrat presencial» (`/gestio/rgpd/persones/<id>/esborrat-presencial/`).
- **Entra i surt:** casella de comprovació del representant → sol·licitud d'esborrat pendent (l'atén l'administrador, A-25).
- **Estats:** sol·licitud d'esborrat → pendent (canal presencial).
- **Ajustos i interruptors:** —
- **Avisos i correus:** cap en registrar-la; la resposta (A-25) va al representant, no al menor (des de la #938).
- **Registre d'activitat:** `persons.erasure_requested`.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-25.

<a id="a-28"></a>
### A-28 · Consultar les dades bloquejades

- **Qui:** Tresorer i Administrador (M13, protegit).
- **On:** Accés i RGPD → Dades bloquejades (`/gestio/dades-bloquejades/`, fitxa `/gestio/dades-bloquejades/<id>/`).
- **Entra i surt:** llista de referències; per obrir-ne una, un motiu → nom, cognoms i document de qui va pagar i els seus càrrecs i pagaments. Des de la #957 (P-1045 = B), amb el mateix motiu surten també les seves factures, amb «Obre el PDF» (`…/<id>/fitxers/<codi del fitxer>/`): el PDF porta el nom i el document, i cada obertura queda registrada. Amb MG9 (veure les factures) no n'hi ha prou per obrir el d'una persona esborrada. Cap llistat amb noms, cerca ni exportació. El motiu de cada consulta es queda al registre, també passat el termini (P-1265 = A, decisió 133).
- **Estats:** —
- **Ajustos i interruptors:** `core.locked_data_retention_years` (6 anys, de 6 a 10).
- **Avisos i correus:** —
- **Registre d'activitat:** `locked_data.viewed` i, en obrir un PDF, `files.opened` (tots dos amb el motiu i la referència «A-NNNN»).
- **Estat:** funciona (els PDF, quan la facturació s'encengui).
- **Depèn de:** A-25; A-30; D-51 (les factures bloquejades).
- **Alimenta:** A-29.

<a id="a-29"></a>
### A-29 · Destruir les dades bloquejades amb el termini vençut

- **Qui:** El sistema (tasca diària, 03:45).
- **On:** —
- **Entra i surt:** passats els anys de l'ajust des del 31/12 de l'any de l'últim registre econòmic de la persona, esborra la identitat bloquejada. Des de la #1113 (ENC-101) compten els de tots els mòduls: càrrecs, pagaments i factures, com abans, i també anul·lacions, devolucions, contramoviments i conciliacions; fins llavors, una quota antiga anul·lada anys després feia vèncer el termini massa aviat, i aquesta destrucció no té interruptor. Els registres econòmics queden amb la referència. La mateixa tasca pot destruir també el PDF de les factures de la persona, que porta el nom i el document (la factura conserva el número, els imports i les dates), però aquesta part és **apagada**: mentre ho és, el PDF es queda desat i no l'obre ningú ([MAN-55](../mancances.md#millora)). Des de la #1050, si una destrucció falla, les altres continuen; des de la #1057, si l'emmagatzematge no esborra el fitxer, no queda marcat com a destruït i es torna a provar. Avui no n'hi ha cap, perquè la facturació és apagada. Des de la #1113 (P-1234 = C), la mateixa tasca també pot canviar per la referència els motius escrits a mà dels registres econòmics (quotes, pagaments, devolucions, moviments, conciliacions i factures), també al registre d'activitat, quan la identitat ja és destruïda; una conciliació on surt algú amb el termini viu s'espera. També és **apagada**.
- **Estats:** dada bloquejada → destruïda; PDF desat → destruït (apagat); motiu escrit a mà → referència (apagat).
- **Ajustos i interruptors:** `core.locked_data_retention_years` (6); variable `EXPIRED_INVOICE_PDFS_DESTROY_ENABLED` (apagada: la P-1074 = A, decisió 130, i encendre-la a producció demana el sí escrit del propietari, H8 de la checklist: destruir no es pot desfer); variable `EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED` (apagada, des de la #1113; també espera el sí escrit, H8).
- **Avisos i correus:** —
- **Registre d'activitat:** `locked_data.destroyed`, `locked_data.reasons_destroyed`.
- **Estat:** funciona (la destrucció dels PDF i la dels motius, apagades: esperen el sí escrit del propietari, H8).
- **Depèn de:** A-28; D-51 (la data de l'última factura i els PDF); B (l'últim registre econòmic: càrrecs, pagaments, devolucions, moviments i conciliacions); A-22 (el registre on hi ha els motius).
- **Alimenta:** A-22 (la referència als motius; apagada).

<a id="a-30"></a>
### A-30 · Anonimitzar els exsocis passat el termini

- **Qui:** El sistema (tasca diària, 05:50).
- **On:** —
- **Entra i surt:** exsocis amb la baixa de fa més anys que l'ajust → anonimització amb el mateix servei de l'esborrat (A-25) i les mateixes condicions (des de la #1055, tampoc amb una llicència pagada o tramitada sense emetre, C-92).
- **Estats:** persona activa → anonimitzada.
- **Ajustos i interruptors:** `members.left_profile_anonymise_enabled` (apagat: no fa res i ho anota); `members.left_profile_lock_years` (3, de 3 a 6).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.left_profile_anonymised`.
- **Estat:** apagada (interruptor `members.left_profile_anonymise_enabled`, espera el sí del propietari, P-941 i P-1002).
- **Depèn de:** A-60, A-61 o A-62 (la baixa); A-64; C-92 (el que l'atura).
- **Alimenta:** A-28.

<a id="a-31"></a>
### A-31 · Donar i retirar consentiments opcionals

- **Qui:** El soci o el no soci, a la seva àrea.
- **On:** Més → El meu perfil → Consentiments (`/socis/perfil/consentiment/`).
- **Entra i surt:** donar o retirar els consentiments opcionals (butlletí, imatges) amb el text vigent → fila nova de consentiment (mai es modifica la vella). En retirar el d'imatges, les fotos amb menors on surt la persona es retiren soles (#958, C-52). El consentiment d'imatges que ve de Cluber no compta per a aquestes fotos i, des de la #995 (ENC-043), també es pot retirar aquí: en retirar-ne un, es retiren tots dos. Retirar el del butlletí en dona de baixa al moment, també d'un enviament que ja és a la cua (des de la #991, ENC-040). Des de la #1032 (ENC-058), marcar «No vull rebre informació d'activitats» amb la sessió oberta també el retira (E-41). Qui no té compte demana a la secretaria que li retiri el d'imatges (A-90).
- **Estats:** consentiment donat ↔ retirat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `consents.granted`, `consents.withdrawn`.
- **Estat:** funciona.
- **Depèn de:** F (Textos legals publicats); A-90 (retirat per la secretaria); E-41 (el «no» d'un formulari).
- **Alimenta:** E-34 i E-36 (butlletí: retirar-lo en dona de baixa); C-52 (fotos amb menors: donar-lo i retirar-lo); F-21 (qui el té donat rep l'avís d'un text nou).

<a id="a-32"></a>
### A-32 · Acceptar les polítiques a la primera entrada (socis de Cluber)

- **Qui:** El soci importat de Cluber, a la seva àrea.
- **On:** Es mostra sola en entrar (`/socis/politiques/`).
- **Entra i surt:** una casella per text pendent → consentiments amb la versió vigent.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `consents.granted`.
- **Estat:** funciona.
- **Depèn de:** A-88; F (Textos legals).
- **Alimenta:** A-40.

## Convidats i fitxers privats

<a id="a-33"></a>
### A-33 · Pagaments de persones sense compte (abans «Enllaços de convidat»)

- **Qui:** Secretaria i Administrador (M5, veure i editar; la Secretaria des de la #886, P-1124 A).
- **On:** Cobraments → Pagaments de persones sense compte (`/gestio/enllacos-convidat/`; el nom i el lloc al menú són de la #1216, ENC-140; abans, a Persones i amb el nom «Enllaços de convidat»; l'adreça no ha canviat; enviar `/<id>/envia/`, revocar `/<id>/revoca/`).
- **Entra i surt:** llista dels càrrecs pendents de persones sense compte → generar o reenviar l'enllaç (7 dies; el nou anul·la l'anterior) o revocar-lo. Des de la #1115, no se'n pot enviar cap d'un càrrec que ja no s'ha de pagar. Des de la #1227 (ENC-179, MAN-80), tampoc d'un càrrec amb un pagament «a revisar»: la pantalla diu que potser ja s'ha cobrat i que cal esperar que el tresorer el resolgui; si qui el demana és el convidat, la resposta és la mateixa de sempre i no se li envia res. Des de la #1216, la norma és el compte: el nom porta a la fitxa (A-93, amb P24; o a la del soci, amb P4), on hi ha la invitació per crear-lo, i l'enllaç de pagament és per a qui encara no en té. «Sense compte» vol dir el mateix aquí que al filtre d'A-86.
- **Estats:** enllaç viu → substituït, revocat o caducat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `enllac-convidat` al correu de contacte; si la persona té menys de 14 anys, al representant (des de la #938; el d'un convidat, C-94, des de la #959; sense adreça, no s'envia).
- **Registre d'activitat:** `guest_links.created`, `guest_links.revoked`.
- **Estat:** funciona.
- **Depèn de:** B (càrrec pendent d'un no soci); B-13 (un pagament revisat com a «Fallit» n'envia un de nou); C-94 (el representant d'un convidat menor).
- **Alimenta:** A-34; B-57 (un enllaç ja enviat, el tresorer el pot reenviar); A-93 (el nom); C-108 (l'enllaç).

<a id="a-34"></a>
### A-34 · Pàgina del convidat i enllaç nou

- **Qui:** El convidat (persona sense compte), amb l'enllaç; qualsevol persona per demanar-ne un de nou.
- **On:** Enllaç del correu (`/convidat/<codi>/` → `/convidat/`); «Demana un enllaç nou» (`/convidat/enllac-nou/`).
- **Entra i surt:** l'enllaç → concepte, import i estat del càrrec, i el botó per pagar (B); el correu → enllaç nou si hi havia un càrrec pendent (resposta sempre igual). Des de la #1115, si allò que pagava s'ha cancel·lat, la pàgina ho diu, sense botó, i no n'envia cap de nou. Des de la #1127 (ENC-115), amb un pagament «a revisar» tampoc no hi surt cap botó: la pàgina diu que no es torni a pagar (B-13). Per a un convidat de menys de 14 anys, el correu que val és el del representant (#959). Des de la #1216 (ENC-140), un cop pagat segons el servidor, la pàgina convida a crear el compte (A-08), amb el mateix text per a tothom: no diu si aquell correu ja en té. No surt a un menor de 14 anys, a qui no té correu ni a qui ja ha entrat. Amb els càrrecs del material encesos (apagats), hi surt també la pregunta d'un preu que puja, i mentre no es respon «Paga ara» no és el botó principal (C-108, #1287).
- **Estats:** —
- **Ajustos i interruptors:** — (10 enllaços dolents en 15 minuts bloquegen l'origen 15 minuts, regla de seguretat).
- **Avisos i correus:** `enllac-convidat` (enllaç nou); per a un menor de 14 anys, al representant (des de la #938).
- **Registre d'activitat:** `guest_links.created`, `guest_links.origin_blocked`, `guest_links.request_limited`.
- **Estat:** funciona.
- **Depèn de:** A-33; B-57 (l'enllaç reenviat; l'anterior deixa de funcionar); C-94 (el correu del representant); B, C (enllaç creat en inscriure's, demanar una llicència o un lloguer); B-13 (un pagament «a revisar» treu el botó).
- **Alimenta:** B (Pagar com a convidat); A-86; A-08 («Crea el compte», un cop pagat); C-108 (la pregunta d'un preu que puja).

<a id="a-35"></a>
### A-35 · Obrir un fitxer privat

- **Qui:** Qui hi té accés segons el tipus de fitxer: el titular (exportació RGPD) o el permís del mòdul que el va pujar. La factura o el comprovant d'una despesa demana C5 i, a més, poder veure la despesa: MG1 o MG2 amb tot l'abast, o AJ7 si la despesa és lligada a un ajut (P-1083 = A, des de la #977); sense això, «no trobat».
- **On:** Enllaç dins de la pantalla on surt (`/fitxers/<id>/`, `/gestio/fitxers/<id>/`).
- **Entra i surt:** comprova el compte i el fitxer → enllaç signat de 5 minuts o, si és xifrat (factures, justificants, fotos de titulacions i de medi ambient, resolucions), el fitxer desxifrat. Els documents d'una llicència i la còpia del DNI no s'obren mai per aquí, sinó per la seva pantalla (C-100, C-101).
- **Estats:** —
- **Ajustos i interruptors:** variable `S3_SIGNED_URL_TTL_SECONDS` (300).
- **Avisos i correus:** —
- **Registre d'activitat:** `files.url_issued`, `files.opened`.
- **Estat:** funciona.
- **Depèn de:** C-53 (un adjunt retirat no s'obre); A-23; B, C i D (fitxers pujats); D-35 (quins documents pot obrir la junta); A-26; C-105 (els fitxers d'un comentari, amb AC14 o AC7).
- **Alimenta:** A-23; C-55.

<a id="a-36"></a>
### A-36 · Neteja de fitxers caducats i orfes

- **Qui:** El sistema (tasca diària, 03:15).
- **On:** —
- **Entra i surt:** esborra les exportacions RGPD caducades i els fitxers que han quedat sense fila. Des de la #1147 (ENC-127), també esborra els avisos llegits fa més dies dels que diu l'ajust; els no llegits, mai.
- **Estats:** fitxer → esborrat; avís llegit → esborrat.
- **Ajustos i interruptors:** `core.notices_keep_read_days` (0, de 0 a 365; amb 0 no n'esborra cap).
- **Avisos i correus:** —
- **Registre d'activitat:** `files.deleted`.
- **Estat:** funciona.
- **Depèn de:** A-23; A-89.
- **Alimenta:** —

## Base: correus, esdeveniments i selector de persones

<a id="a-37"></a>
### A-37 · Enviar els correus amb el límit diari

- **Qui:** El sistema (cua de correu; cada hora, els ajornats).
- **On:** —
- **Entra i surt:** cada correu de la plataforma passa per aquí, amb prioritat per tipus; si s'arriba al límit diari, els de menys prioritat s'ajornen a l'endemà. Una persona anonimitzada no rep res.
- **Estats:** correu a la cua → enviat, ajornat o fallit (5 intents).
- **Ajustos i interruptors:** variables `EMAIL_DAILY_LIMIT` (300), `EMAIL_MAX_ATTEMPTS` (5), `EMAIL_ALERT_TO`.
- **Avisos i correus:** `avis-limit-correu` a les adreces d'alerta, una vegada al dia.
- **Registre d'activitat:** `mail.daily_limit_alert`.
- **Estat:** funciona.
- **Depèn de:** F (Textos editables dels correus); A-11 (l'adreça).
- **Alimenta:** tots els avisos de totes les àrees.

<a id="a-38"></a>
### A-38 · Lliurar els esdeveniments entre mòduls

- **Qui:** El sistema (cua d'esdeveniments, amb reintents).
- **On:** —
- **Entra i surt:** quan un mòdul emet «càrrec pagat», «llicència emesa/renovada/cancel·lada» o «cancel·lació d'activitat», el lliura una sola vegada a cada mòdul subscrit. Si un mòdul falla, es torna a provar vuit vegades en unes 24 hores. Des de la #1066 (ENC-073, P-245 = B), quan ja no es tornarà a provar surt un correu a l'adreça d'alertes amb el nom del mòdul i l'enllaç al registre, sense cap dada de la persona ni de l'error; com a màxim un cada tants dies per mòdul.
- **Estats:** esdeveniment emès → lliurat, repetit o fallit.
- **Ajustos i interruptors:** `core.event_alert_days` (1, d'1 a 30; Administrador, AJ00-2); variable `EMAIL_ALERT_TO` (buida, no surt cap correu).
- **Avisos i correus:** `avis-tasca-interna-fallida` a l'adreça d'alertes.
- **Registre d'activitat:** `events.emitted`, `events.delivered`, `events.delivery_repeated`, `events.delivery_failed` (amb el mòdul i el tipus d'error al motiu), `events.failure_alerted`.
- **Estat:** funciona.
- **Depèn de:** B (emet «càrrec pagat»); C (emet els de llicències i activitats).
- **Alimenta:** A-22 (l'enllaç del correu); B-02; A-58; A-83; B, C, D i E (els seus subscriptors).

<a id="a-39"></a>
### A-39 · Cercar una persona (selector)

- **Qui:** Qui fa servir una pantalla amb el selector (Administrador a A-16; C a medi ambient; Responsables d'activitats amb AC5 a la inscripció presencial, C-23, des de la #914; els rols amb LC3 a «Registra la llicència que algú ja té», C-62, des de la #1001).
- **On:** Dins de la pantalla (p. ex. `/gestio/comptes/nou/persona/`).
- **Entra i surt:** com a mínim 3 lletres → fins a 10 persones amb nom i número de soci; mai persones anonimitzades ni tècniques.
- **Estats:** —
- **Ajustos i interruptors:** `members.people_search_per_hour` (30 cerques per compte i hora).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.people_search`, `members.people_search_refused`.
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** A-16; C-23 (inscripció presencial d'una persona que ja existeix); C-62 (la llicència que algú ja té); C-55 (documents de recerca); C (Impacte ambiental).

<a id="a-89"></a>
### A-89 · Safata d'avisos

- **Qui:** Tothom amb compte: el soci i el no soci al compte personal, i qualsevol perfil al compte d'administrador. No té permís propi: cada compte només veu els seus avisos, i el personal i el d'administrador d'una mateixa persona no els comparteixen.
- **On:** Àrea del soci: El meu compte → Avisos (`/avisos/`). Administració: Avisos, entre «Inici» i «Dashboard» (`/gestio/avisos/`). «Marca com a llegit»: `…/avisos/<id>/llegit/`; «Marca-ho tot com a llegit»: `…/avisos/llegits/`. Des de la #1147 (ENC-127), «Treu» a cada avís llegit (`…/avisos/<id>/treu/`) i «Treu tots els llegits» (`…/avisos/treu-llegits/`). Targeta «Avisos» als dos inicis (A-40, F-28), amb els tres més nous sense llegir. Des de la #921 (ENC-004 a); el nombre i el punt del menú, des de la #922.
- **Entra i surt:** un avís (títol, text curt i «Ves-hi», que porta a la pantalla on es resol) → «Marca com a llegit» el treu dels pendents, però no l'esborra. Des de la #1028 (ENC-059), «Marca-ho tot com a llegit» ho fa d'un sol cop amb els avisos sense llegir que la pàgina ensenyava: un que arriba després continua com a nou. Sense cap avís per llegir, el botó no surt. Obrir la safata no marca res. «Treu» esborra l'avís de debò, després de confirmar-ho en una finestra (#1156): només un de llegit i del mateix compte. La pantalla de destí torna a comprovar el permís. Un compte desactivat o anonimitzat no en rep, i un convidat sense compte tampoc.
- **Estats:** avís sense llegir → llegit → esborrat (a mà, o sol si l'ajust ho diu).
- **Ajustos i interruptors:** `core.notices_keep_read_days` (VC-78, 0, de 0 a 365): els dies que es guarda un avís llegit abans que la tasca de cada nit l'esborri (A-36); amb 0, cap.
- **Avisos i correus:** no envia cap correu: l'avís surt a més del correu, que no canvia. En creen divuit funcions. Quatre des de la #923 (ENC-004 b): la renovació de la quota (A-67), l'últim recordatori de la campanya de mandats (B-23), cada correu d'una activitat a l'alumne (inscripció, termini per pagar, plaça oferta, canvi de programa, de dates o de lloc, missatge, reforç, resultat, certificat, recordatori i cancel·lació; l'avís només diu el títol de l'activitat i porta a «Les meves activitats») i el material per revisar (C-87). Tres més des de la #951 (ENC-026): l'homologació tramitada, feta o rebutjada, al titular (C-46); un text legal nou, a qui en té donat el consentiment (F-21, porta al perfil i no cal acceptar res); i un canvi d'un valor de diners, al Tresorer i a la Junta (F-15; des de la #1087, també el preu d'una activitat diferent de l'estàndard, C-09, C-10 i C-14). I des de la #971 (ENC-030 d), una publicació o una retirada programada que no s'ha pogut fer, a qui la va programar (E-16). Quatre més des de les #984 i #985 (ENC-035): el marge baix d'una activitat (D-12; des de la #1362, també que s'ha tancat sense cap inscrit) i, dels ajuts, els terminis (D-43), les despeses que queden fora d'un paquet de justificació (D-36) i els canvis en un paquet ja enviat (D-44); arriben al compte d'administrador del responsable i als qui porten els diners o els ajuts, també si no tenen correu de notificació. Des de la #1063 (ENC-075), una titulació declarada que l'administració rebutja (C-49); des de la #1067 (ENC-070), els avisos de les quotes al Tresorer i a l'Administrador (A-77, A-78), que abans només eren correu; i des de la #1070 (ENC-076), la resposta a una baixa d'activitat, al soci (C-98). Dues més del 24/12/2026: «Ja pots tornar a pagar», a qui paga, quan el tresorer tanca una revisió com a «Fallit» (B-13, #1119); i la conciliació desfeta d'una inscripció o una llicència, a qui les gestiona (B-50, #1115). I des de la #1327 (ENC-171), una sessió ja assignada que no quadra amb la disponibilitat que un instructor acaba de canviar, a qui gestiona les activitats, sense dir de qui és (C-111). Cinc més n'hi deixaran quan s'encenguin: un preu del material que puja, al participant (C-108, #1286); una factura que falla el primer cop, a qui paga les despeses (D-45, des de la #1084); un pagament a mà anul·lat d'una inscripció o una llicència, a qui les gestiona (B-56); i les dades antigues que no s'han pogut destruir, d'un mandat (B-58, a qui pot revocar mandats) o d'un proveïdor o client (D-53, a qui paga les despeses).
- **Registre d'activitat:** — (cap esdeveniment propi).
- **Estat:** funciona.
- **Depèn de:** A-67; A-77; A-78; B-13; B-23; B-50; C-10; C-11; C-13; C-16; C-21; C-26; C-27; C-28; C-29; C-30; C-31; C-39; C-40; C-41; C-42; C-46; C-49; C-87; C-98; D-12; D-36; D-43; D-44; E-16; F-15; F-21; B-56, B-58, C-108, D-45 i D-53 (apagades); A-25 (en esborrar la persona, n'esborra els avisos); C-99 (sessions d'una sèrie); C-103 (un canvi d'instructor); C-104 (una activitat canviada de data); C-111 (la disponibilitat que canvia); C-112 (l'instructor nou del quadrant).
- **Alimenta:** A-23 (els avisos surten a les dades de la persona); A-36; A-40; F-28; F-30; F-31 (nombre i punt del menú).

## Inici i perfil del soci

<a id="a-40"></a>
### A-40 · Inici del soci («Què has de fer ara»)

- **Qui:** El soci i el no soci amb compte, a la seva àrea.
- **On:** Inici (`/`).
- **Entra i surt:** soci: «Què has de fer ara» (càrrecs pendents o retornats amb «Paga ara», sol·licituds obertes, baixa programada, pas a simpatitzant), quota i quan es renova, carnet, pagaments recents, anys de soci i llicència; avís si falta la data de naixement. No soci (des de la #882, P-1123 A): «Què has de fer ara» amb els seus càrrecs pendents o retornats i «Paga ara» (llavors «Fes-te soci» deixa de ser el botó principal), «Encara no ets soci» amb «Fes-te soci» i «Els meus pagaments» (només els càrrecs de la seva persona: inscripcions, llicències, el que va pagar com a convidat). Des de la #1114 (ENC-102), un càrrec amb un pagament «a revisar» hi diu «No tornis a pagar: ho revisem», sense botó, i des de la #1115 un que ja no s'ha de pagar no hi surt. El compte d'administrador no en veu res. Tots dos hi veuen la targeta «Avisos» amb els tres més nous sense llegir (A-89, des de la #921). Des de les #1231, #1233 i #1247 (ENC-172), a dalt hi surt «Com va» (A-96) mentre hi ha una alta, una llicència o una inscripció en marxa; el càrrec que ja s'hi paga no es repeteix a «Què has de fer ara», i amb una alta per revisar «Fes-te soci» no hi surt.
- **Estats:** —
- **Ajustos i interruptors:** `members.classic_member_years` (0: sense insígnia).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-76; A-79; A-59; A-60; A-89 (targeta «Avisos»); B (mètode de pagament, estat del pagament); A-06; A-13; A-01, A-05 i A-07 (entrar); A-32; A-58 (la llicència); A-77; A-96 («Com va»).
- **Alimenta:** B (Pagar la quota); A-42.

<a id="a-96"></a>
### A-96 · «Com va»: el recorregut d'una alta, d'una llicència o d'una inscripció

- **Qui:** El soci i el no soci amb compte, del que és seu. A l'administració, qui obre la fitxa sencera d'una persona, amb el permís de cada dada: l'alta, P3a; la quota, P10; les llicències, LC4; les activitats, AC7 i AC8; el pagament d'una inscripció, B6; els resultats i la titulació, AC12 o AC13, AC26 i AC29.
- **On:** des de les #1231, #1233, #1247 i #1255 (ENC-172): Inici del soci (`/`), a dalt; després d'enviar «Fer-se soci» «per a mi» (`/fer-se-soci/`); la fitxa pública d'una activitat on la persona ja té plaça (`/activitats/<id>/`), en lloc d'«Inscriu-te»; i la fitxa del soci i la d'un no soci (A-49, A-93).
- **Entra i surt:** cap entrada: es calcula cada vegada amb el que ja hi ha desat. Surt un bloc per tràmit obert, amb les etapes fetes (i la data), la d'ara amb una frase que diu què passa, i les que falten. **Fer-se soci:** enviada, revisada, quota pagada, carnet; un rebuig s'hi diu, sense el motiu, fins que la persona n'envia una altra (P-1289 i P-1298 = A, decisió 140). **Llicència del club:** demanada, pagada (si no va inclosa en un curs), tramitada, activa; una de cancel·lada no hi surt (P-1299 = A). **Curs:** inscripció, pagament, classes, avaluació, homologació (si dona titulació oficial) i titulació (P-1307, P-1308 i P-1334 = A). **Activitat:** inscripció, pagament, material (feta quan és lliurat, P-1309 = A), el dia i feta; deixa de sortir l'endemà, si no queda res per pagar. «Paga la quota», «Paga la llicència» o «Paga la inscripció» porten al pagament; si n'hi ha més d'un, només el primer té el botó. A l'administració no hi ha cap botó.
- **Estats:** —
- **Ajustos i interruptors:** els 20 textos de les etapes, a Ajustos (F-19): cinc a `texts-members.recorregut-alta-…`, quatre a `texts-licences.recorregut-…` i onze a `texts-activities.recorregut-…`.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-44 i A-45 (l'alta); B-01 i B-02 (el càrrec i el pagament); C-61, C-66 i C-68 (la llicència); C-21 i C-26 (la inscripció); C-40, C-41 i C-46 (el resultat i la titulació); C-83 (el material lliurat); F-19 (els textos).
- **Alimenta:** A-40, A-42, A-49, A-93 i C-20 (on surt); B-17 (el botó de pagar).

<a id="a-41"></a>
### A-41 · El meu perfil

- **Qui:** El soci o el no soci, a la seva àrea.
- **On:** Més → El meu compte → El meu perfil (`/socis/perfil/`; data de naixement a `/socis/perfil/naixement/`).
- **Entra i surt:** telèfon, adreça, telèfon fix, codi postal (el nom, el document i el correu no es canvien aquí); la data de naixement només si encara no en té. Mostra el document emmascarat, les sol·licituds, la llicència, les dades exportades i els consentiments (la data que falta d'una llicència es diu a «La meva llicència», A-56, des de la #968), amb «Llegeix el text (versió N)» també als obligatoris (des de la #951).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `persons.profile_updated`, `persons.birth_date_set`.
- **Estat:** funciona.
- **Depèn de:** A-01.
- **Alimenta:** A-11; A-23; A-24; A-31; A-56; A-66 (data de naixement per a la primera quota).

## Fer-se soci i altes

<a id="a-42"></a>
### A-42 · Fer-se soci (web)

- **Qui:** Visitant o no soci amb compte personal (P1). Sense sessió, només l'anunci amb «Entra» i «Crea el compte».
- **On:** Web → «Fes-te soci» (`/fer-se-soci/`).
- **Entra i surt:** «per a mi» o per a una altra persona; dades, document, data de naixement (que calcula tipus i quota), representant si és menor, acceptacions dels textos legals, butlletí i imatges (opcionals; si també es marca «No vull rebre informació d'activitats», val el «no», des de la #1032; si l'adreça rebia el butlletí, li ho diu un correu, des de la #1064) → sol·licitud d'alta pendent amb les acceptacions. Cap soci, número, quota ni carnet encara. Resposta igual si el document ja existia. Des de la #1231 (ENC-172), després d'enviar-la «per a mi», la pantalla ensenya «Com va» (A-96).
- **Estats:** sol·licitud d'alta → pendent.
- **Ajustos i interruptors:** — (límits per origen i destinatari del rebut, de seguretat; preu de la quota de A-65).
- **Avisos i correus:** `rebut-sollicitud-alta` (text editable) a l'adreça escrita, amb l'avís de dades d'una altra persona si no és «per a mi»; `butlleti-aturat`, si toca (E-41).
- **Registre d'activitat:** `members.join_request.created`, `members.join_request.limited`; amb el butlletí, `consents.granted`.
- **Estat:** funciona.
- **Depèn de:** A-08; A-65; F (Textos legals vigents); A-40; A-96 («Com va», en enviar-la).
- **Alimenta:** A-44; E (Alta al butlletí; correus de benvinguda i seguiment; E-41, el «no»).

<a id="a-43"></a>
### A-43 · Alta presencial

- **Qui:** Secretaria i Administrador (P2, veure i editar).
- **On:** Persones → Altes i sol·licituds → pestanya «Alta presencial» (`/gestio/socis/altes/nova/`).
- **Entra i surt:** el mateix formulari que A-42, també amb passaport → sol·licitud d'alta pendent (canal presencial), que s'aprova a A-45. Avisa de duplicats a qui pot veure les sol·licituds. «No vull rebre informació d'activitats» atura el butlletí, però des del taulell no surt cap correu que ho digui (#1064). **«Fes-lo soci»** (des de la #1214, ENC-138): des de la fitxa d'un no soci (A-93), amb P2 i P24, s'obre aquest formulari (`?persona=<fitxa>`) amb el que la fitxa ja sap i el compte pot veure. L'alta és de la mateixa persona: no se'n crea cap altra ni perd cap inscripció ni cap pagament. Només omple el que faltava (cognoms, telèfon, adreça i document); si el nom, el document o l'adreça no són els de la fitxa, no desa res i demana corregir-ho abans amb «Edita les dades» (A-94). Si ja té una alta pendent, no en fa cap altra ni omple res. Avisa de les persones que s'hi assemblen.
- **Estats:** sol·licitud d'alta → pendent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `rebut-sollicitud-alta`.
- **Registre d'activitat:** `members.join_request.created`.
- **Estat:** funciona.
- **Depèn de:** F (Textos legals vigents); A-93 («Fes-lo soci»); A-94 (les dades que no coincideixen es corregeixen allà).
- **Alimenta:** A-44; A-74 (terminis triats a la seu); E-41 (el «no»).

<a id="a-44"></a>
### A-44 · Altes pendents (llistat i fitxa)

- **Qui:** Secretaria, Tresorer, Administrador i President (P3a, veure i editar).
- **On:** Persones → Altes i sol·licituds → pestanya «Altes» (`/gestio/socis/altes/`, fitxa `/gestio/socis/altes/<id>/`), que des de la #1174 (ENC-145) té dues parts: «Per respondre», amb el nombre, i «Historial» (`/gestio/socis/altes/historial/`); també la xifra «altes pendents» de la cua de feina de l'Inici (F-29).
- **Entra i surt:** llista i fitxa. Des de la #1146 (ENC-124), en una pantalla ampla la llista és una taula que s'ordena per persona, tipus o data (primer la més antiga) i cada fila té «Aprova» i «Rebutja»; en una d'estreta, targetes. La fitxa té les dades, els textos acceptats (versió i qui), avisos de duplicats, de menors semblants i de data de naixement diferent. El document, només amb C2. Una alta ja resolta s'obre des de la #1135 (ENC-136) i diu com va acabar, qui i quan, el motiu, el tipus demanat i, des de la #1174, el nom (P-1290, decisió 135); mai la data de naixement, el document, l'adreça, el contacte ni els textos acceptats. El número i l'enllaç a la fitxa del soci, només amb P4. L'«Historial» (#1174) té les aprovades i les rebutjades, l'última resolta primer: es busca pel nom i, amb P4, pel número de soci; es filtra per estat i per data de resolució, i s'ordena per persona, tipus, estat o data. Cada fila porta a la fitxa del soci (amb P4) i a «Veure l'alta». Una persona esborrada hi surt amb la seva referència i no es troba pel nom. Una sol·licitud cancel·lada no hi surt.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-42; A-43; A-45 i A-46 (l'historial); A-93 (l'enllaç des de la fitxa d'un no soci).
- **Alimenta:** A-45; A-46; F-29 (xifra «altes pendents»); A-49 (l'enllaç des de l'historial); A-96 («Com va»); F-42 (quant triga cada tràmit).

<a id="a-45"></a>
### A-45 · Aprovar una alta

- **Qui:** Secretaria, Tresorer, Administrador i President (P3, veure i editar). Ningú no aprova la seva.
- **On:** Persones → Altes i sol·licituds → pestanya «Altes» → «Aprova», a la fila (des de la #1146) o a la fitxa (des de la #1135; en acabar, hi torna) (`/gestio/socis/altes/<id>/aprova/`).
- **Entra i surt:** confirmacions (identitat si el document ja existia, document del representant d'un menor, menors semblants revisats, actualitzar el contacte) → soci amb número (últim + 1; readmissió amb el mateix número), quota anual íntegra amb venciment avui, consentiments del sol·licitant i invitació per crear el compte. Des de la llista, si l'alta demana comprovacions s'obren en una finestra. Un exempt per edat queda actiu amb carnet i sense quota. Un cop aprovada, l'alta surt a l'«Historial» d'A-44 (#1174).
- **Estats:** sol·licitud pendent → aprovada; soci nou → pendent (o actiu si és exempt); soci de baixa → pendent (readmissió); càrrec de quota → pendent.
- **Ajustos i interruptors:** preu del tipus (`members.annual_fee_cents.<tipus>`).
- **Avisos i correus:** `invitacio-compte` (o `alta-aprovada` si ja té compte); cap per a un menor de 14 anys.
- **Registre d'activitat:** `members.join_request.approved`, `members.member_created`, `charges.created`, `members.status_changed`, `consents.granted`, `accounts.invitation.created`.
- **Estat:** funciona.
- **Depèn de:** A-44; A-65.
- **Alimenta:** A-13; A-76; A-77 (en pagar); B (càrrec de la quota per pagar); A-79 (exempt); A-47; B-01 (el càrrec); A-44 (l'historial, des de la #1174); A-96 («Com va»).

<a id="a-46"></a>
### A-46 · Rebutjar una alta

- **Qui:** Secretaria, Tresorer, Administrador i President (P3, veure i editar).
- **On:** Persones → Altes i sol·licituds → pestanya «Altes» → «Rebutja», a la fila (des de la #1146) o a la fitxa (des de la #1135; en acabar, hi torna) (`/gestio/socis/altes/<id>/rebutja/`).
- **Entra i surt:** motiu obligatori → sol·licitud rebutjada, sense soci ni número. Un cop rebutjada, l'alta surt a l'«Historial» d'A-44, amb el motiu a la seva fitxa (#1174).
- **Estats:** sol·licitud pendent → rebutjada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `alta-rebutjada` (text editable, sense el motiu) a l'adreça escrita a la sol·licitud.
- **Registre d'activitat:** `members.join_request.rejected`.
- **Estat:** funciona.
- **Depèn de:** A-44.
- **Alimenta:** A-44 (l'historial, des de la #1174).

## Fitxa del soci

<a id="a-47"></a>
### A-47 · Llistat de socis

- **Qui:** Secretaria i Administrador (P4, veure i editar); Tresorer (P4, veure dades mínimes).
- **On:** Persones → Llistat de socis (`/gestio/socis/`).
- **Entra i surt:** filtres (estat, tipus, quota, document amb C2, «sense data de naixement» amb C1) → llista paginada amb número, nom, tipus, estat i, amb P10, l'estat de la quota. Mai la data de naixement. Des de les #1170 i #1173 (ENC-120, ENC-121), el llistat té una sola barra per buscar i filtrar: es busca paraula per paraula, sense distingir accents ni majúscules (pel document, només amb C2); hi ha filtre de dates d'alta (amb P4 sencer; el Tresorer, no) i de naixement (amb C1), i les capçaleres ordenen la taula. D'entrada, per número de soci, que té columna pròpia. Surten 50 files per pàgina i el text buscat no queda a l'adreça.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-45; A-88.
- **Alimenta:** A-48; A-49; F-29 (xifra «socis impagats» del tresorer, que porta al llistat filtrat per «Impagat»; des de la #887 i la #892); F-38 (la cerca global).

<a id="a-48"></a>
### A-48 · Exportar el llistat de socis

- **Qui:** Secretaria i Administrador (P11 i P4).
- **On:** Persones → Llistat de socis → «Exporta» (`/gestio/socis/exporta/`).
- **Entra i surt:** els filtres del llistat i el format → fitxer .xlsx o CSV en memòria, amb les mateixes restriccions de camp que la fitxa. Mai la data de naixement. Des de la #1170, el fitxer porta el que s'ha buscat i filtrat. Si un filtre no és vàlid, torna l'error en lloc de baixar tot el llistat.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.list.exported` (amb els filtres).
- **Estat:** funciona.
- **Depèn de:** A-47.
- **Alimenta:** —

<a id="a-49"></a>
### A-49 · Fitxa del soci

- **Qui:** Secretaria i Administrador (P4, veure i editar); Tresorer (P4, veure dades mínimes: número, nom, tipus, estat, quota i historial).
- **On:** Persones → Llistat de socis → fitxa (`/gestio/socis/<id>/`).
- **Entra i surt:** dades, carnet, sol·licituds i titulacions; des de les #1175 i #1178 (ENC-123), vuit apartats plegats (el de documents, des de la #1212), cadascun amb una línia de resum i només amb el seu permís: «Quotes» (P10), «Activitats» (AC7 i AC8; des de la #1228, també les inscripcions cancel·lades i caducades, amb l'estat i sense el motiu, P-1276 = B), «Llicència» (P19), «Documents de les llicències» (LC12, i només si té alguna llicència de C-61, C-62 o C-64; la Secretaria i l'Administrador; C-100), «Pagaments» (B6; tots els intents, amb l'enllaç a B-61), «Historial d'estats i tipus» (P4), «Correccions de la data d'alta» (P4 sencer, i només si n'hi ha) i «Consentiments» (C2). Cada apartat ensenya les primeres files i «Carrega'n més». Amb la matriu inicial, «Activitats» i «Pagaments» els veuen el Tresorer i l'Administrador; la Secretaria, no. Botons de les accions A-50 a A-55, A-62, A-72 a A-75, A-82, A-90, A-26 i A-27, i «Registra un pagament a mà» (B). Des de la #1068, a «Quotes», «Reenvia l'alternativa» (B-57) a la fila d'una quota pendent que ja la va rebre, per a qui veu les quotes i té B7. Des de la #1145 (ENC-122), el nom d'un soci hi porta des dels mandats (B-21), els pagaments (B-12), les quotes (A-69), les llicències (C-67, C-70), les homologacions (C-46) i les baixes d'activitat (C-98), si qui ho mira té P4; des de la #1190, també des de les remeses (B-27), els retornats (B-30, B-32), les devolucions (B-33), «Reenvia un enllaç» (B-57), la conciliació (B-47) i el pagament a mà (B-16) (P-1293 = B, decisió 135). Des de la #1193 (ENC-132), un soci actiu hi té la línia «Mètode de pagament», amb l'enllaç als mandats (B-21); qui només té A4 «veure» (la Secretaria) hi llegeix «Sí» o «No», i si el mandat ja no val s'hi diu «mandat caducat». Des de la #1204 (ENC-157), el contingut d'un apartat baixa en obrir-se (acceptat a la decisió 137). Des de la #1231, a dalt hi surt «Com va» (A-96), sense cap botó i amb el permís de cada dada.
- **Estats:** —
- **Ajustos i interruptors:** `members.detail_rows` (5, d'1 a 50; VC-80, AJ01-21): les files de cada apartat.
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-47; C-21 i C-23 (les inscripcions); B-57; A-44 (l'enllaç des de l'historial d'altes); C-100 (els documents); C-101 (l'avís que falta la còpia del DNI); E-47 (l'enllaç del correu d'un subscriptor); A-96 («Com va»).
- **Alimenta:** A-50 a A-55; A-62; A-72 a A-75; A-82; A-90; A-26; A-27; B (Pagament a mà; B-57); C (Titulacions d'una persona); C-62 («Afegeix una llicència», des de la #1137); B-61 (l'apartat «Pagaments»); B-21 (la línia «Mètode de pagament»).

<a id="a-50"></a>
### A-50 · Editar les dades del soci

- **Qui:** Secretaria i Administrador (P5 i P4; el document, l'adreça i els consentiments, amb C2; la data de naixement, amb C1). Ningú no edita el seu propi soci.
- **On:** Fitxa del soci → «Edita» (`/gestio/socis/<id>/edita/`).
- **Entra i surt:** nom, document, contacte, adreça, data de naixement i número, segons els permisos de camp → dades desades amb el valor anterior.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `persons.updated` (amb el valor anterior de cada camp), `persons.birth_date_set`, `members.own_member_change_rejected`.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-66 (data de naixement); A-37 (adreça); A-13 (un correu nou anul·la l'enllaç).

<a id="a-51"></a>
### A-51 · Corregir la data d'alta

- **Qui:** Secretaria i Administrador (P6 i P4 sencer).
- **On:** Fitxa del soci → «Data d'alta» (`/gestio/socis/<id>/data-alta/`).
- **Entra i surt:** data, si és aproximada, i motiu → data corregida amb historial. Les correccions fetes surten a l'apartat «Correccions de la data d'alta» de la fitxa (A-49, #1178).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.join_date_corrected`.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-79 (anys de soci i insígnia).

<a id="a-52"></a>
### A-52 · Reenviar la invitació del compte personal

- **Qui:** Secretaria i Administrador (M2 i P4).
- **On:** Fitxa del soci → «Torna a enviar la invitació» (`/gestio/socis/<id>/invitacio/`).
- **Entra i surt:** un clic → invitació nova de 48 hores (anul·la l'anterior) o avís si ja té compte.
- **Estats:** invitació anterior → invalidada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `invitacio-compte` o `alta-aprovada`.
- **Registre d'activitat:** `accounts.invitation.created`.
- **Estat:** funciona.
- **Depèn de:** A-45; A-49.
- **Alimenta:** A-13.

<a id="a-53"></a>
### A-53 · Restablir en persona el doble factor del compte personal

- **Qui:** Secretaria i Administrador (M2 i P4). Ningú no restableix el seu.
- **On:** Fitxa del soci → «Restableix el doble factor» (`/gestio/socis/<id>/doble-factor/`).
- **Entra i surt:** casella de comprovació presencial, número del document mostrat (ha de coincidir), motiu i codi TOTP nou de qui ho fa → doble factor esborrat i sessions tancades.
- **Estats:** compte personal amb doble factor → sense.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `restabliment-doble-factor` al titular (sense enllaç ni codi).
- **Registre d'activitat:** `auth.personal_totp_reset`.
- **Estat:** funciona.
- **Depèn de:** A-49; A-12.
- **Alimenta:** A-12.

<a id="a-54"></a>
### A-54 · Marcar la data de naixement com a comprovada

- **Qui:** Secretaria i Administrador (P5, P4 i C1).
- **On:** Fitxa del soci → «Data de naixement comprovada» (`/gestio/socis/<id>/naixement/comprovada/`).
- **Entra i surt:** confirmació → data marcada com a comprovada (compta per als exempts per edat).
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `persons.birth_date_checked`.
- **Estat:** funciona.
- **Depèn de:** A-41 o A-50; A-49.
- **Alimenta:** A-66.

<a id="a-90"></a>
### A-90 · Retirar el consentiment d'imatges d'un soci des de la fitxa

- **Qui:** Secretaria i Administrador (P5, veure i editar, amb P4 i C2). Ningú no el retira del seu propi soci: ho fa al seu perfil (A-31).
- **On:** des de la #995 (ENC-043): fitxa del soci → apartat «Consentiments» (plegat des de la #1178) → «Retira el consentiment d'imatges» (`/gestio/socis/<id>/imatges/retira/`). El botó només surt si n'hi ha algun de donat.
- **Entra i surt:** motiu obligatori (500 caràcters com a màxim), perquè la persona ho ha demanat al club → fila nova de consentiment retirat, a la plataforma i també el que venia de Cluber. Serveix per a qui no té compte; d'un menor de 14 anys, consta que el retira el representant. Des d'aquí només es pot retirar, mai donar. Les fotos amb menors on consta la persona es retiren soles (C-52); la resta s'han de retirar a mà.
- **Estats:** consentiment donat → retirat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `consents.withdrawn`, amb el motiu.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-31 (el consentiment queda retirat); C-52 (fotos amb menors).

<a id="a-91"></a>
### A-91 · Calendari del club: festius i dies tancats

- **Qui:** Secretaria i Administrador (AJ00-C, veure i editar). Ningú més no el veu com a apartat; els dies marcats, en canvi, els veu qualsevol compte d'administrador al calendari d'un camp de data (C-09).
- **On:** des de la #1189 (ENC-170): Configuració → Ajustos → «Calendari del club» (`/gestio/ajustos/calendar/`).
- **Entra i surt:** un dia (data, nom i si és festiu o tancat) o una llista enganxada, un dia per línia («26/03/2027 Divendres Sant»); cada dia es pot repetir cada any. Si una línia de la llista falla, no s'hi desa res i la pantalla diu quina és. Un dia es pot treure. El calendari neix buit: la plataforma no hi posa cap festiu (VC-81). Un dia marcat només avisa: no impedeix cap data ni mou cap activitat. Des de la #1197, l'any ha de ser entre 2000 i 2100, i una línia massa llarga o amb dues dates no s'accepta.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `core.club_day.added`, `core.club_day.removed`; l'intent sense permís, `core.club_day.edit_denied`.
- **Estat:** funciona.
- **Depèn de:** F-11 (l'entrada a l'índex d'ajustos).
- **Alimenta:** C-09, C-10 i C-11 (l'avís en triar o desar la data); A-22; C-99 (els dies que se salta); C-102 (els dies marcats); C-104 (l'avís d'un dia festiu o tancat); des de la #1339, B-27, C-12, C-14, C-39, C-78, C-86, E-15 i E-20 (el calendari i l'avís en triar la data).

<a id="a-92"></a>
### A-92 · «Afegeix-ne un de nou» als desplegables de catàleg

- **Qui:** qui pot editar aquell catàleg: lloc (AC22), tipus de sortida, subtipus, projecte i nivell (AC6), centre i tipus de material (MT8), tipus de llicència (LC8) i departament (M7, l'Administrador). Sense el permís, l'opció no surt i la petició es rebutja.
- **On:** des de les #1172 i #1180 (ENC-126), l'última opció del desplegable, als formularis: catàleg de cursos (C-01, C-03), activitat, sessions i programa (C-09 a C-11), titulacions (C-49), «Ja en té una» (C-62), inventari (C-78), lloguer puntual (C-82), tarifes i preus dels centres (C-06, C-07), cost i preu d'ús (C-89), una llista de material (C-80, #1276), despeses (D-01, D-06), altres ingressos (D-21), voluntariat (D-22) i ajuts (D-28, D-34).
- **Entra i surt:** s'obre una finestra amb els camps mínims → l'element nou queda desat al catàleg i triat al desplegable, sense perdre el que s'havia escrit. Si ja n'hi ha un amb el mateix nom (sense mirar accents ni majúscules), la finestra ofereix de triar el que hi ha. Mai no demana cap preu: els preus es posen a la pantalla del catàleg. Sense JavaScript, l'enllaç porta al catàleg. Si la sessió ha caducat o la finestra no s'obre, avisa abans de perdre el formulari. Des de la #1347, `Esc` també ho pregunta, aquí i a les altres finestres, si s'ha marcat una casella o triat d'un desplegable.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** el de cada catàleg (el mateix servei que la seva pantalla).
- **Estat:** funciona.
- **Depèn de:** B-53 (departaments); C-03 (tipus, subtipus, projectes i nivells); C-04 (llocs); C-07 (centres); C-71 (tipus de llicència); C-96 (tipus de material).
- **Alimenta:** C-01; C-03 i C-07 (els seus formularis); C-06; C-09; C-10; C-11; C-49; C-62; C-78; C-82; C-89; D-01; D-06; D-21; D-22; D-28; D-34; C-99; C-80.

<a id="a-55"></a>
### A-55 · Registre mínim de llicència a la fitxa

- **Qui:** afegir-ne una: Secretaria, Tresorer i Administrador (LC3, veure i editar, i P4). Corregir o confirmar un registre de la fitxa: Secretaria i Administrador (P19, veure i editar, i P4). Tresorer (P19, veure) i Responsable de cursos i sortides (P19, veure, però sense P4 no obre la fitxa).
- **On:** Fitxa del soci → Llicència → «Afegeix una llicència», que des de la #1137 (ENC-133) obre «Ja en té una» amb el soci posat (`/gestio/llicencies/ja-en-te/?soci=<fitxa>`, C-62); «Corregeix» o «Confirma o corregeix» (`/gestio/socis/<id>/llicencies/<id>/`). L'adreça antiga (`/gestio/socis/<id>/llicencies/nova/`) hi redirigeix.
- **Entra i surt:** afegir: un tipus del catàleg actiu, el número i una caducitat que no hagi passat (P-1292) → una llicència del 06, que surt de seguida a la fitxa (A-58). Ningú no afegeix la seva. Corregir (només els registres que encara no són al 06, P-1291): tipus, data d'alta i de caducitat (pot ser desconeguda). Res s'esborra. Des de les #1178 i #1182, a la fitxa la secció «Llicència» és plegada: la línia de resum diu quantes n'hi ha per confirmar, i una llicència cancel·lada s'hi veu com a cancel·lada. Des de la #1228 (P-1285 = B), una caducitat que s'escriu no pot ser d'aquí a més de 10 anys; la que ja era confirmada i no canvia s'accepta.
- **Estats:** —
- **Ajustos i interruptors:** `licences.expiry_max_years` (10; VC-86, AJ06-8).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.licence_record.corrected`; en afegir, els de C-62. `members.licence_record.added` només queda per a les dades de demostració.
- **Estat:** funciona.
- **Depèn de:** A-49; A-88; C-62 (afegir-ne una).
- **Alimenta:** A-56 i A-57 (els registres sense data); A-79 (llicència al carnet); C-70 (la llista única ensenya els que no tenen la data confirmada); C-76 (pas de les llicències de la fitxa al 06, amb pantalla des de la #927).

<a id="a-56"></a>
### A-56 · Declarar la caducitat de la llicència (soci)

- **Qui:** El soci, a la seva àrea.
- **On:** El meu perfil → «La meva llicència» → «Falta la data de caducitat» (`/socis/llicencia/`). Des de la #968 és l'únic lloc: el perfil només hi enllaça (l'adreça `/socis/perfil/llicencia/<id>/` rep el formulari).
- **Entra i surt:** l'any, triat d'una llista (aquest o el vinent; abans s'escrivia), o la data de caducitat d'una llicència que no en té → caducitat declarada, pendent de confirmar.
- **Estats:** registre amb caducitat desconeguda → declarada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.licence_record.expiry_declared`.
- **Estat:** funciona.
- **Depèn de:** A-55 o A-88.
- **Alimenta:** C-70 (surt a la llista única, per confirmar-la una a una, des de la #969); C-76 (la data declarada passa al 06, sense confirmar).

<a id="a-57"></a>
### A-57 · Confirmar en bloc les llicències de la fitxa sense data

- **Qui:** Secretaria i Administrador (P19, veure i editar, i P4). Tots dos tenen també LC5, i per això ho fan a la llista única.
- **On:** Persones → Llicències → pestanya «Per confirmar» → «Registres de la fitxa que encara no són llicències» (`/gestio/llicencies/per-confirmar/`, C-70), des de la #968. L'adreça d'abans (`/gestio/llicencies/pendents/`) hi porta; només un compte amb P19 i P4 i sense LC5 (cap, amb els permisos d'inici) conserva la pantalla antiga.
- **Entra i surt:** els registres d'any natural **sense cap data**, marcats, i l'any (aquest o el vinent, d'una llista) → confirmats tots alhora amb el 31/12. Els que porten la data que ha declarat el soci queden fora del bloc: surten a la mateixa llista i es confirmen un a un a la fitxa (A-55, des de la #969).
- **Estats:** caducitat desconeguda → confirmada.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.licence_record.expiry_confirmed_in_bulk`.
- **Estat:** funciona.
- **Depèn de:** A-55 (els registres sense data); C-70 (la pantalla).
- **Alimenta:** A-79; F-29 (compta dins la xifra única «llicències per confirmar», des de la #968).

<a id="a-58"></a>
### A-58 · Còpia de la llicència del 06 a la fitxa

- **Qui:** El sistema (reacció als esdeveniments de llicència i tasca diària, 03:45).
- **On:** —
- **Entra i surt:** quan el 06 emet, renova o cancel·la una llicència d'un soci, en copia el tipus i les dates al registre de la fitxa (només si la versió és més nova); cada dia, ho compara amb el 06 i ho corregeix. Des de la #1137, la que s'afegeix des de la fitxa del soci s'hi copia al moment. Res s'esborra. Des de la #947, mentre el 06 no té cap data confirmada, el registre conserva la caducitat que ha declarat el soci, com a declarada. Des de la #1369, aquestes còpies no entren al pas de la fitxa a llicències (C-76).
- **Estats:** registre de llicència → còpia del 06 (o cancel·lada).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.licence_copy_applied`, `members.licence_copy_detached`, `members.licence_check_corrected`, `members.licence_check_done`, `members.licence_check_skipped`.
- **Estat:** funciona.
- **Depèn de:** A-38; C (Tramitar i marcar vigent una llicència); C-62.
- **Alimenta:** A-79; A-40.

## Sol·licituds de canvi de tipus i baixa

<a id="a-59"></a>
### A-59 · Demanar el canvi de tipus (i retirar el pas a simpatitzant)

- **Qui:** El soci, a la seva àrea.
- **On:** Més → Tràmits → Canvi de tipus (`/socis/canvi-tipus/`; retirar a `/socis/canvi-tipus/retira/`).
- **Entra i surt:** simpatitzant actiu → demana el ple dret (no si té quotes sense pagar); ple dret actiu → demana passar a simpatitzant (es pot retirar mentre és pendent). Si el suplement té un pagament «a revisar», des de la #1127 no hi surt «Paga ara»: hi diu que no es torni a pagar.
- **Estats:** sol·licitud de canvi de tipus → pendent (pas a simpatitzant: pendent → cancel·lada si el retira).
- **Ajustos i interruptors:** `members.exempt_full_rights_blocked` (apagat: un menor exempt sí que pot demanar el ple dret).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.request.created`, `members.request.resolved` (retirada).
- **Estat:** funciona.
- **Depèn de:** A-65; B-13 (un pagament «a revisar» treu el botó).
- **Alimenta:** A-61; A-40.

<a id="a-60"></a>
### A-60 · Demanar la baixa

- **Qui:** El soci, a la seva àrea.
- **On:** Més → Tràmits → Baixa (`/socis/baixa/`).
- **Entra i surt:** motiu i, en un segon pas (en una finestra des de la #1156), «Sol·licita la baixa» → sol·licitud de baixa pendent. Des de la #1044 (ENC-061), la pantalla diu que el dia de la baixa també es revoca el mandat de domiciliació, si en té, i, des de la #1090 (ENC-090), que s'esborra la targeta guardada.
- **Estats:** sol·licitud de baixa → pendent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.request.created`.
- **Estat:** funciona.
- **Depèn de:** —
- **Alimenta:** A-61; A-30; A-40.

<a id="a-61"></a>
### A-61 · Resoldre canvis de tipus i baixes

- **Qui:** Secretaria, Tresorer, Administrador i President (P3a per veure; P7, veure i editar, per resoldre).
- **On:** Persones → Altes i sol·licituds → pestanya «Canvis i baixes» (`/gestio/socis/sollicituds/`, fitxa `/gestio/socis/sollicituds/<id>/`).
- **Entra i surt:** aprovar el ple dret → suplement (diferència entre quotes) que venç en uns dies; el canvi es fa quan es paga. Acceptar el pas a simpatitzant → s'aplica en renovar (si la quota de renovació ja hi era i no s'ha pagat, es torna a generar a preu de simpatitzant). Validar la baixa amb data → efectiva avui o programada; anul·la les quotes que vencen després i el pas a simpatitzant pendent. Des de la #1044 (ENC-061), el mandat de domiciliació actiu queda revocat el dia que la baixa té efecte, a la mateixa operació (B-20) i, des de la #1073 (ENC-071), la targeta guardada, esborrada (B-18). Una quota pendent d'abans es continua devent, i es paga d'una altra manera. Des de la #1081 (ENC-082), una quota posterior que ja és en una remesa, o retornada i per decidir, no atura la baixa i espera: si el banc la cobra, surt a «Pagaments per revisar» (A-71); si la remesa s'anul·la (B-59) o es decideix el retorn (B-30, B-32), queda anul·lada. La pantalla ho diu abans de validar. Rebutjar → amb motiu.
- **Estats:** sol·licitud pendent → aprovada o rebutjada; soci → baixa (avui) o baixa programada; mandat → revocat; targeta guardada → esborrada; càrrec del suplement → pendent; quotes posteriors → anul·lades.
- **Ajustos i interruptors:** `members.type_change_supplement_due_days` (7 dies).
- **Avisos i correus:** baixa: `baixa-efectiva` (text editable) al soci (cap correu pel mandat); si un rebut del mandat ja pot ser al banc, `avis-mandat-revocat-remesa` a la tresoreria.
- **Registre d'activitat:** `members.request.resolved`, `members.status_changed`, `members.fee.cancelled`, `members.card.revoked`, `payments.mandate.revoked`, `payments.saved_card.removed`.
- **Estat:** funciona.
- **Depèn de:** A-59; A-60; A-62; B-59 (la remesa anul·lada allibera la quota).
- **Alimenta:** A-63; A-64; A-66; A-71 (la quota posterior que el banc acaba cobrant); B-30 i B-32; A-77 (suplement pagat); B (càrrec del suplement); F-29 (xifra «sol·licituds de canvi o baixa»); B-20 (revoca el mandat); B-18 (esborra la targeta); A-30; A-67; B-01.

<a id="a-62"></a>
### A-62 · Crear una baixa des de la fitxa

- **Qui:** Secretaria, Tresorer i Administrador (P7, veure i editar, i P4).
- **On:** Fitxa del soci → «Crea una baixa» (`/gestio/socis/<id>/baixa/nova/`).
- **Entra i surt:** motiu (p. ex. decisió de la junta) → sol·licitud de baixa pendent, que es resol a A-61.
- **Estats:** sol·licitud de baixa → pendent.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.request.created`.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-61; A-30.

<a id="a-63"></a>
### A-63 · Anul·lar el suplement vençut d'un canvi de tipus

- **Qui:** Secretaria i, des de la #1139, Administrador (P7a); Tresorer i Administrador (P8, veure i editar).
- **On:** Persones → Altes i sol·licituds → pestanya «Canvis i baixes» → fitxa → «Anul·la el suplement».
- **Entra i surt:** motiu → suplement vençut anul·lat; el canvi a ple dret no es fa. Mai sol.
- **Estats:** càrrec del suplement pendent → anul·lat.
- **Ajustos i interruptors:** `members.type_change_supplement_due_days` (7).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.fee.cancelled`, `members.request.resolved`.
- **Estat:** funciona.
- **Depèn de:** A-61.
- **Alimenta:** B (càrrec anul·lat).

<a id="a-64"></a>
### A-64 · Aplicar les baixes programades i els passos a simpatitzant

- **Qui:** El sistema (tasques diàries: baixes a les 05:45; pas a simpatitzant a les 06:00, abans de les quotes).
- **On:** —
- **Entra i surt:** baixes amb la data d'avui → soci a baixa, quotes posteriors anul·lades, carnet revocat, mandat de domiciliació revocat (des de la #1044, B-20), targeta guardada esborrada (des de la #1073, B-18) i correu; una quota posterior que és en una remesa espera, com a A-61 (des de la #1081); passos a simpatitzant que renoven avui → canvi de tipus i carnet nou.
- **Estats:** baixa programada → aplicada; soci → baixa; tipus ple dret → simpatitzant.
- **Ajustos i interruptors:** —
- **Avisos i correus:** `baixa-efectiva` al soci; `avis-quota-tresorer` als que poden editar quotes si s'ha hagut d'anul·lar o cobrar a preu ple una quota de renovació.
- **Registre d'activitat:** `members.status_changed`, `members.type_changed`, `members.card.revoked`, `members.card.issued`, `members.downgrade.renewal_fee_linked`, `members.downgrade.renewal_fee_in_process`, `members.downgrade.card_failed`.
- **Estat:** funciona.
- **Depèn de:** A-61.
- **Alimenta:** A-30; A-66; B-20 (revoca el mandat); B-18 (esborra la targeta).

## Tipus de soci

<a id="a-65"></a>
### A-65 · Tipus de soci (crear i editar)

- **Qui:** Tresorer i Administrador (AJ01, veure, i AJ01-2, veure i editar); Secretaria (AJ01, veure).
- **On:** Configuració → Tipus de soci (`/gestio/socis/tipus/`, fitxa `/gestio/socis/tipus/<id>/`).
- **Entra i surt:** crear un tipus (nom, codi, quota anual, ple dret, edat mínima) o canviar-ne el nom, el ple dret, l'edat mínima i si és actiu; amb socis, un pas de confirmació amb el recompte d'afectats i una nota. El preu es canvia després als ajustos, amb data d'entrada en vigor (F).
- **Estats:** tipus actiu ↔ inactiu (no es pot desactivar si té socis).
- **Ajustos i interruptors:** `members.annual_fee_cents.<tipus>` (un per tipus; ple dret i simpatitzant creats d'inici).
- **Avisos i correus:** — (el canvi de preu avisa el tresorer des dels ajustos, F).
- **Registre d'activitat:** `members.type.created`, `members.type.changed`, `members.type.change_denied`.
- **Estat:** funciona.
- **Depèn de:** F (Ajustos: preu amb data d'entrada en vigor).
- **Alimenta:** A-42; A-45; A-59; A-66; C (preu general de la llicència mostrat amb les quotes).

## Quotes

<a id="a-66"></a>
### A-66 · Generar les quotes que vencen

- **Qui:** El sistema (tasca diària, 06:00). No hi ha pantalla per generar-les a mà.
- **On:** —
- **Entra i surt:** per a cada soci actiu o impagat, si la renovació (12 mesos després del pagament, final d'exempció, terminis o Cluber) arriba abans del primer recordatori → quota anual del període amb el preu vigent (o de simpatitzant si té el pas acceptat). Una quota viva sense pagar n'impedeix una altra.
- **Estats:** càrrec de quota → pendent.
- **Ajustos i interruptors:** `members.fee_reminder_offsets` (−15, −1, 0, 15 i 30 dies); preu del tipus.
- **Avisos i correus:** —
- **Registre d'activitat:** `members.fee.generated`, `charges.created`.
- **Estat:** funciona.
- **Depèn de:** A-65; A-77 (data del pagament anterior); A-64; A-72; A-88; A-61; A-73.
- **Alimenta:** A-68; A-69; A-76; B (càrrecs per cobrar: remeses, targeta guardada, pagament del soci); B-01 (el càrrec).

<a id="a-67"></a>
### A-67 · Avís previ de la renovació

- **Qui:** El sistema (tasca diària, 06:00, abans de generar les quotes).
- **On:** —
- **Entra i surt:** socis de ple dret actius als quals falten els mesos de l'ajust per renovar, sense baixa oberta → correu una sola vegada per renovació, amb l'opció de passar a simpatitzant. Els que no tenen adreça surten a «Quotes i impagats».
- **Estats:** —
- **Ajustos i interruptors:** `members.renewal_notice_months` (1 mes, d'1 a 6).
- **Avisos i correus:** `avis-renovacio` (text editable) al soci (o al representant d'un menor). Des de la #923, també un avís a la safata del soci amb compte: «La teva quota es renova aviat» (A-89).
- **Registre d'activitat:** `members.renewal_notice.sent`.
- **Estat:** funciona.
- **Depèn de:** A-77; A-61.
- **Alimenta:** A-59; A-69 (llista dels que no tenen adreça); A-89.

<a id="a-68"></a>
### A-68 · Recordatoris de quota

- **Qui:** El sistema (tasca diària, 06:00).
- **On:** —
- **Entra i surt:** per a cada quota o termini pendent, el recordatori més recent que toca i que no s'ha enviat (els perduts no s'envien tard). Des de la #1227 (ENC-179, MAN-75), si la quota té un pagament «a revisar» no s'envia; quan es resol, surt si encara toca.
- **Estats:** —
- **Ajustos i interruptors:** `members.fee_reminder_offsets` (−15, −1, 0, 15 i 30 dies respecte del venciment).
- **Avisos i correus:** `recordatori-quota` (text editable; variant de vençuda) al soci o al representant.
- **Registre d'activitat:** — (en queda la marca a la quota).
- **Estat:** funciona.
- **Depèn de:** A-66.
- **Alimenta:** B (pagament del soci).

<a id="a-69"></a>
### A-69 · Quotes i impagats

- **Qui:** Secretaria, Tresorer i Administrador (P10, veure).
- **On:** Cobraments → Quotes i impagats (`/gestio/quotes/`).
- **Entra i surt:** filtres → socis amb l'estat de la quota; marca de «candidat a impagat» (vençuda fa 30 dies o més, o retornada, sense cap cobrament en curs); llista «Pagaments per revisar» (A-71); llista de socis que no reben l'avís de renovació per falta d'adreça; «Registra un pagament a mà» a cada càrrec pendent (B). El nom porta a la fitxa del soci, amb P4 (des de la #1145).
- **Estats:** —
- **Ajustos i interruptors:** `members.instalments.unpaid_candidate_days` (30, també per a la quota anual).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-66; A-67; B (intents de cobrament i retornats); A-78.
- **Alimenta:** A-70; A-71; B (Pagament a mà); F-29 (els candidats a impagat, a la cua del Tresorer des de la #943).

<a id="a-70"></a>
### A-70 · Marcar i desmarcar impagat

- **Qui:** Tresorer i, des de la #1139, Administrador (P9, veure i editar).
- **On:** Cobraments → Quotes i impagats → «Marca impagat» / «Desmarca» (`/gestio/quotes/<id>/impagat/`, `/gestio/quotes/<id>/desmarca/`).
- **Entra i surt:** data efectiva i motiu → canvi d'estat amb historial. Mai sol: el sistema només proposa candidats.
- **Estats:** soci actiu ↔ impagat (el carnet deixa de verificar-se com a vàlid mentre és impagat).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.status_changed`.
- **Estat:** funciona.
- **Depèn de:** A-69; A-78.
- **Alimenta:** A-80; A-77 (un impagat que paga continua impagat); C (des de la #904, decisió 125: un impagat paga el preu general a les activitats i a les llicències i no pot fer d'instructor, C-11, C-21, C-61); E (els correus de fer-se soci no li arriben, perquè ja té fitxa de soci, E-42, E-43).

<a id="a-71"></a>
### A-71 · Revisar el pagament d'un exsoci

- **Qui:** Tresorer i Administrador (P8, veure i editar, i P10).
- **On:** Cobraments → Quotes i impagats → «Pagaments per revisar» → «Revisat» (`/gestio/quotes/pagaments/<id>/revisat/`).
- **Entra i surt:** nota → el pagament surt de la llista. Què es fa amb els diners (tornar-los) és de B.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.fee_payment_reviewed`.
- **Estat:** funciona.
- **Depèn de:** A-77; A-61 (la quota d'una baixa que el banc cobra); A-69; A-22 (hi consta el que ja s'ha revisat).
- **Alimenta:** B (Devolucions, a mà); B-33.

<a id="a-72"></a>
### A-72 · Eximir una quota

- **Qui:** Tresorer i, des de la #1139, Administrador (P22, veure i editar, amb P4 i P10).
- **On:** Fitxa del soci → quota → «Eximeix de la quota» (`/gestio/socis/<id>/quotes/<id>/eximeix/`).
- **Entra i surt:** motiu → quota eximida (el càrrec s'anul·la amb la categoria «exempció»); la renovació arriba en acabar l'exempció. No es pot si el càrrec és en una remesa (des de la #1081) ni si és retornat: el missatge diu que primer es decideix a «Remeses i retornats» → «Retornats» (des de la #1090).
- **Estats:** càrrec de quota pendent → anul·lat (exempció).
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.fee.exempted`.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-66; A-79 (vàlid fins al); B (càrrec anul·lat).

<a id="a-73"></a>
### A-73 · Anul·lar una quota

- **Qui:** Tresorer i, des de la #1139, Administrador (P22, veure i editar, amb P4 i P10).
- **On:** Fitxa del soci → quota → «Anul·la la quota» (`/gestio/socis/<id>/quotes/<id>/anulla/`).
- **Entra i surt:** motiu → quota anul·lada. No es pot si el càrrec és en una remesa (des de la #1081) ni si és retornat: el missatge diu que primer es decideix a «Remeses i retornats» → «Retornats» (des de la #1090).
- **Estats:** càrrec de quota pendent → anul·lat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.fee.cancelled`.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-66; B (càrrec anul·lat).

<a id="a-74"></a>
### A-74 · Pagar la quota en tres terminis

- **Qui:** El soci de ple dret, a la seva àrea; Secretaria i, des de la #1139, Administrador a la seu, en una alta presencial (P23, amb P4 i P10).
- **On:** Les meves quotes → quota → «Paga en terminis» (`/socis/quotes/<id>/terminis/`); fitxa del soci → quota → «Paga en tres terminis» (`/gestio/socis/<id>/quotes/<id>/terminis/tria/`).
- **Entra i surt:** quota anual pendent sense cap pagament ni cobrament en curs → tres terminis (quota més el recàrrec); el soci pendent s'activa amb el primer.
- **Estats:** quota anual → substituïda per tres terminis pendents.
- **Ajustos i interruptors:** `members.instalments.enabled` (apagat); `members.instalments.surcharge_cents` (6 €); `members.instalments.unpaid_candidate_days` (30).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.fee.instalments_chosen`.
- **Estat:** apagada (interruptor `members.instalments.enabled`, espera P-998).
- **Depèn de:** A-45; A-49; A-66; A-43.
- **Alimenta:** A-75; A-77; B (pagar cada termini).

<a id="a-75"></a>
### A-75 · Editar els terminis d'una quota

- **Qui:** Secretaria i, des de la #1139, Administrador (P23, veure i editar, amb P4 i P10).
- **On:** Fitxa del soci → quota → «Edita els terminis» (`/gestio/socis/<id>/quotes/<id>/terminis/`).
- **Entra i surt:** import i venciment de cada termini sense pagar, i motiu → terminis canviats.
- **Estats:** —
- **Ajustos i interruptors:** depèn de `members.instalments.enabled` (sense terminis, no hi ha res a editar).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.fee.instalment_edited`.
- **Estat:** apagada (interruptor `members.instalments.enabled`, espera P-998).
- **Depèn de:** A-49; A-74.
- **Alimenta:** A-68; B (imports per cobrar).

<a id="a-76"></a>
### A-76 · Les meves quotes

- **Qui:** El soci, a la seva àrea.
- **On:** Les meves quotes (`/socis/quotes/`, fitxa `/socis/quotes/<id>/`).
- **Entra i surt:** quotes, suplements i terminis amb l'estat, el venciment i els pagaments; botó per pagar (B) i per als terminis (A-74). Una quota d'un altre respon «no trobat» i queda al registre. Des de la #1127 (ENC-115), un càrrec amb un pagament «a revisar» no té «Paga ara», ni a la llista ni a la fitxa: hi diu que no es torni a pagar.
- **Estats:** —
- **Ajustos i interruptors:** `members.invoices_receipt_notice` (text d'on és el rebut i quins pagaments tenen factura).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.personal_area.not_found` (intents sobre quotes d'altri).
- **Estat:** funciona.
- **Depèn de:** A-45; A-66; B-13 (un pagament «a revisar» treu el botó).
- **Alimenta:** B (Pagar la quota; rebut); A-74; A-40.

<a id="a-77"></a>
### A-77 · Quota pagada: activar el soci i fer el carnet

- **Qui:** El sistema (reacció immediata quan el pagament d'una quota es confirma; no fa servir l'esdeveniment, la crida B directament).
- **On:** —
- **Entra i surt:** comprova que el càrrec consta pagat → soci pendent: actiu i carnet nou; actiu: es recalcula el «vàlid fins al» i, si no tenia carnet, se n'emet un; suplement pagat: canvi a ple dret i carnet nou; impagat: continua impagat i s'avisa; baixa: res i surt a «Pagaments per revisar».
- **Estats:** soci pendent → actiu; tipus simpatitzant → ple dret; carnet nou.
- **Ajustos i interruptors:** —
- **Avisos i correus:** impagat que paga: `avis-quota-tresorer` als que poden editar quotes (P8).
- **Registre d'activitat:** `members.status_changed`, `members.card.issued`, `members.type_changed`, `members.fee_paid_while_unpaid`, `members.fee_paid_after_leaving`, `members.supplement_paid_not_active`, `members.fee.treasurer_notified`.
- **Estat:** funciona.
- **Depèn de:** B (pagament confirmat pel proveïdor, remesa liquidada, conciliació o pagament a mà); A-70; A-61.
- **Alimenta:** A-79; A-66; A-71; A-40; F (Dashboard: socis actius); A-89.

<a id="a-78"></a>
### A-78 · Quota retornada, tornada o transferència desfeta: avís al tresorer

- **Qui:** El sistema (reacció quan B registra un retornat, desfà una conciliació o anul·la un pagament a mà; aquest últim, apagat, B-56; i, des de la #1067, quan es tornen tots els diners d'una quota, B-33).
- **On:** —
- **Entra i surt:** no canvia l'estat del soci (l'impagat és a mà, A-70) → avís a la safata (des de la #1067, A-89) i correu als que poden editar quotes, només amb el número de soci, el període i el tipus de quota.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** `avis-quota-tresorer` (Tresorer i Administrador, P8 amb correu de notificació).
- **Registre d'activitat:** `members.fee_returned`, `members.fee.treasurer_notified`.
- **Estat:** funciona.
- **Depèn de:** B (Retornats; desfer una conciliació; B-56, apagada; B-33).
- **Alimenta:** A-69 (candidat a impagat); A-70; A-89.

## Carnet

<a id="a-79"></a>
### A-79 · El meu carnet

- **Qui:** El soci, a la seva àrea.
- **On:** El meu carnet (`/socis/carnet/`).
- **Entra i surt:** carnet digital amb el QR calculat a cada visita, estat i «vàlid fins al», tipus, alta, anys de soci (insígnia de soci clàssic), llicència i text del revers; còpia sense connexió; PDF amb la impressió del navegador. Número de carnet només amb l'interruptor encès.
- **Estats:** —
- **Ajustos i interruptors:** `members.card_back_text` (text del revers); `members.classic_member_years` (0, sense insígnia); `members.cards.physical_and_number_enabled` (número; apagat).
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-77; A-45 (exempt); A-55; A-58; A-72.
- **Alimenta:** A-80; A-81; A-83; A-40.

<a id="a-80"></a>
### A-80 · Verificar un carnet (QR)

- **Qui:** Qualsevol persona (pública), amb sessió o sense.
- **On:** Escanejar el QR (`/carnet/verificar/<codi>/`).
- **Entra i surt:** el codi del QR → «vàlid» amb el número de soci i el nom de pila, o «no vàlid» sense cap dada (igual per a inventat, revocat, impagat, de baixa o caducat).
- **Estats:** —
- **Ajustos i interruptors:** — (límit per origen, de seguretat).
- **Avisos i correus:** —
- **Registre d'activitat:** — (el codi no es desa enlloc).
- **Estat:** funciona.
- **Depèn de:** A-79; A-70; A-82.
- **Alimenta:** C (comprovar un soci a la porta d'una activitat, a mà).

<a id="a-81"></a>
### A-81 · Demanar un carnet nou

- **Qui:** El soci, a la seva àrea.
- **On:** El meu carnet → «Demana un carnet nou» (`/socis/carnet/nou/`).
- **Entra i surt:** casella «Entenc que el carnet actual deixarà de valer» → l'anterior es revoca i se n'emet un de nou (versió nova); si es pot, porta a triar el físic (A-83).
- **Estats:** carnet vigent → revocat; carnet nou.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.card.revoked`, `members.card.issued`.
- **Estat:** funciona.
- **Depèn de:** A-79.
- **Alimenta:** A-83; A-80.

<a id="a-82"></a>
### A-82 · Revocar el carnet d'un soci

- **Qui:** Secretaria i, des de la #1139, Administrador (P21, veure i editar, i P4).
- **On:** Fitxa del soci → «Revoca el carnet» (`/gestio/socis/<id>/carnet/revoca/`).
- **Entra i surt:** motiu → carnet revocat (el soci en pot demanar un de nou a A-81).
- **Estats:** carnet vigent → revocat.
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.card.revoked`.
- **Estat:** funciona.
- **Depèn de:** A-49.
- **Alimenta:** A-80; A-81.

<a id="a-83"></a>
### A-83 · Demanar el carnet físic

- **Qui:** El soci, a la seva àrea; el pagament el marca el sistema.
- **On:** El meu carnet → carnet físic (`/socis/carnet/fisic/`).
- **Entra i surt:** «Només digital» o «També físic» → comanda i càrrec «carnet físic» pendent (pagament puntual, mai domiciliació), que es paga a B; quan es paga, la comanda queda pagada.
- **Estats:** comanda → demanada → pagada; càrrec de carnet → pendent → pagat.
- **Ajustos i interruptors:** `members.cards.physical_and_number_enabled` (apagat); `members.cards.physical_price_cents` (0 €: amb 0, l'opció no surt); `members.cards.physical_delivery_days` (30); `members.cards.physical_department` (buit: «General»).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.card.physical_ordered`, `charges.created`, `members.card.physical_paid`.
- **Estat:** apagada (interruptor `members.cards.physical_and_number_enabled` i preu 0, espera P-999 i la decisió 119).
- **Depèn de:** A-81; A-38; B (pagar el càrrec i emetre «càrrec pagat»).
- **Alimenta:** A-84; B (càrrec «carnet» al departament de l'ajust); B-01 (el càrrec).

<a id="a-84"></a>
### A-84 · Lliurar els carnets físics

- **Qui:** Secretaria i, des de la #1139, Administrador (P21, veure i editar, i P4).
- **On:** Persones → Carnets físics (`/gestio/socis/carnets-fisics/`; «Lliurat» a `/<id>/lliurat/`).
- **Entra i surt:** llista de comandes pagades → marcar-ne una com a lliurada.
- **Estats:** comanda pagada → lliurada.
- **Ajustos i interruptors:** `members.cards.physical_and_number_enabled` (apagat; amaga l'entrada del menú).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.card.physical_delivered`.
- **Estat:** apagada (interruptor `members.cards.physical_and_number_enabled`, espera P-999).
- **Depèn de:** A-83.
- **Alimenta:** —

<a id="a-85"></a>
### A-85 · Tornar a emetre els carnets en canviar la clau del QR

- **Qui:** El responsable tècnic, al servidor (ordre `reemet_carnets`).
- **On:** sense pantalla.
- **Entra i surt:** l'identificador de la clau retirada i un motiu → cada carnet emès amb aquella clau es revoca i se n'emet un de nou amb la clau activa.
- **Estats:** carnet → revocat; carnet nou.
- **Ajustos i interruptors:** variables `CARD_QR_KEYS` i `CARD_QR_ACTIVE_KEY` (secrets del servidor).
- **Avisos i correus:** —
- **Registre d'activitat:** `members.card.revoked`, `members.card.issued` (autor: el sistema).
- **Estat:** sense pantalla (servei fet).
- **Depèn de:** A-79.
- **Alimenta:** A-80.

## No socis (persones sense fitxa de soci)

<a id="a-86"></a>
### A-86 · No socis (abans «Persones sense fitxa de soci»)

- **Qui:** Secretaria (des de la #1205), Tresorer i Administrador (P24, veure).
- **On:** Persones → No socis (`/gestio/no-socis/`, des de la #1205; l'adreça antiga, `/gestio/socis/sense-fitxa/`, hi porta; el nom és de la #1185, decisió 136; la #1159, del mateix dia, li havia dit «Usuaris»).
- **Entra i surt:** el llistat dels no socis (alumnes, convidats, llicències d'un dia, comptes sense fitxa de soci) amb nom, correu, data d'alta i el que tenen per pagar; mai el document, la data de naixement, el telèfon ni l'adreça. Des de la #1205 (ENC-138) es busca pel nom o el correu, es filtra per pagaments (pendents o al dia), «Sense compte» i data d'alta, i s'ordena; les activitats ja no hi surten, són a la fitxa. Des de la #1211, el nom porta a la fitxa (A-93). Una persona esborrada hi surt amb la referència «A-NNNN», sense correu, i la cerca no la troba. Des de la #1071 (ENC-077, P-1118 = B), no hi surt qui té un compte d'administrador.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** —
- **Estat:** funciona.
- **Depèn de:** A-08; A-34; B (pagaments); C (inscripcions i llicències de no socis).
- **Alimenta:** A-93 (el nom); F-38 (la cerca global).

<a id="a-93"></a>
### A-93 · Fitxa d'un no soci

- **Qui:** Secretaria, Tresorer i Administrador (P24, veure). Responsable de cursos i sortides (P25, només les seves activitats): només la de qui hi té una inscripció viva. Cada dada i cada apartat demana, a més, el seu permís.
- **On:** Persones → No socis → el nom (`/gestio/no-socis/<fitxa>/`), des de les #1211 i #1214 (ENC-138). També des del nom de la persona als altres llistats (pagaments, llicències, homologacions, baixes…), amb P24, i des de Participants (C-57).
- **Entra i surt:** nom, correu, data d'alta i si té compte (A-95); telèfon i adreça (P25: la Secretaria i l'Administrador; el Tresorer, no); document (C2); data de naixement (C1; sense aquest permís, només la franja d'edat). Apartats plegats, com els de la fitxa del soci: «Activitats i cursos» (AC7 i AC8; des de la #1228, també les inscripcions acabades sense motiu, P-1276 = B), «Pagaments» (B6: el que té per pagar i tots els intents), «Llicències» (LC4; la caducitat i el número, C6), «Titulacions» (AC29) i «Consentiments» (C2). Amb la matriu inicial, la Secretaria hi veu llicències, titulacions i consentiments; el Tresorer, activitats, pagaments i llicències. La línia «Butlletí» només surt amb el butlletí encès i WP7 (P-1279, opció per defecte). El Responsable de cursos hi veu el nom, el correu, el telèfon, l'adreça i les inscripcions a les seves activitats, i res més; qualsevol altra persona és «no trobat» i l'intent queda al registre. Qui ja és soci porta a la fitxa del soci. Una alta pendent s'hi diu, a qui la pot veure (P3a). Una persona esborrada hi surt amb la referència i sense cap acció. Des de la #1218, si encara no té compte, un avís ho diu a dalt amb el botó per enviar-li la invitació, i amb B6 s'hi veu el total que té per pagar i de què és. Des de les #1231, #1233 i #1247, qui la veu sencera hi té també «Com va» (A-96), sense cap botó.
- **Estats:** —
- **Ajustos i interruptors:** `members.detail_rows` (5: les files de cada apartat, com a A-49); `website.newsletter_enabled` (apagat: sense la línia «Butlletí»).
- **Avisos i correus:** —
- **Registre d'activitat:** `activities.out_of_scope` (un responsable de cursos que n'obre una que no li toca).
- **Estat:** funciona.
- **Depèn de:** A-86 (el nom); A-33 (el nom); C-57 (l'enllaç des de Participants); C-21 (les inscripcions); C-23 (les inscripcions); C-67 (les llicències); E-47 (la línia «Butlletí»); A-96 («Com va»).
- **Alimenta:** A-94; A-43 («Fes-lo soci»); A-44 (l'alta pendent); A-95 (el botó); B-16 (el que té per pagar); B-61 (l'apartat «Pagaments»); C-49 (l'enllaç).

<a id="a-94"></a>
### A-94 · Editar les dades d'un no soci

- **Qui:** Secretaria i Administrador (M2, veure i editar, i P24); el telèfon i l'adreça, amb P25; el document, amb C2; la data de naixement, amb C1. Ningú no edita les seves.
- **On:** Fitxa d'un no soci → «Edita les dades» (`/gestio/no-socis/<fitxa>/edita/`), des de la #1214 (ENC-138).
- **Entra i surt:** nom, correu, contacte, document i data de naixement, segons els permisos → dades desades amb el valor anterior. El que ja té no es pot deixar buit. Si mentrestant s'ha fet soci, porta a la seva fitxa i no desa res.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `persons.updated` (amb el valor anterior de cada camp), `persons.birth_date_set`.
- **Estat:** funciona.
- **Depèn de:** A-93.
- **Alimenta:** A-13 (un correu nou anul·la l'enllaç); A-43 (les dades que cal corregir abans de «Fes-lo soci»).

<a id="a-95"></a>
### A-95 · Convidar qui no és soci a crear el compte

- **Qui:** El sistema, sol; i Secretaria i Administrador, a mà (M2, veure i editar, i P24).
- **On:** sol, en inscriure algú al taulell (C-23) o quan demana una llicència sense ser soci (C-64, apagada), des de la #1213 (ENC-140); a mà, a la fitxa d'un no soci (A-93) → «Envia la invitació del compte» o «Torna a enviar la invitació del compte», des de la #1216.
- **Entra i surt:** un correu amb l'enllaç per crear el compte (48 hores, un sol ús; A-13), a part del de pagar. Sola no se n'envia cap altra mentre l'última no hagi arribat a la seva caducitat; des de la #1228 (P-1288 = B), si ja ha caducat i la persona encara no té compte, una inscripció nova n'envia una altra. No la rep un menor de 14 anys, qui no té correu, un soci (tret d'un de baixa), qui té un compte d'administrador, ni si el correu ja obre un compte, és d'una altra persona o és el d'un representant. La fitxa diu si té compte, quin dia es va enviar l'última i si ja no serveix; i, a qui la pot enviar, per què no es pot. A mà també es pot amb l'ajust apagat: tres cada hora i sis cada dia per persona, com a màxim; dos clics seguits (en menys d'un minut) envien un sol correu. Sense C1, el motiu no diu que és per l'edat. La resposta del formulari no diu mai si el correu ja era d'algú.
- **Estats:** invitació nova → l'anterior deixa de valer.
- **Ajustos i interruptors:** `accounts.invite_new_users` (encès; Administrador, AJ01-22; VC-85): la que s'envia sola.
- **Avisos i correus:** `invitacio-no-soci` (text editable, a l'àrea de socis; provisional).
- **Registre d'activitat:** `accounts.invitation.created` (el sistema o el compte que l'envia).
- **Estat:** funciona.
- **Depèn de:** A-93 (el botó de la fitxa); C-23 (una inscripció al taulell); C-64 (una llicència); F-18 (text del correu).
- **Alimenta:** A-13.

## Importació de Cluber

<a id="a-87"></a>
### A-87 · Prova de la importació de Cluber

- **Qui:** Administrador (P18, veure i editar).
- **On:** Configuració → Importació de Cluber (prova) (`/gestio/importacions/cluber/`).
- **Entra i surt:** l'exportació de Cluber (CSV o Excel, 1 MiB i 2.000 files com a màxim) → resum sense cap valor del fitxer: files noves, coincidents, amb error, sense document, de baixa i tipus de soci deduïts. La columna d'IBAN es descarta en llegir. No escriu res.
- **Estats:** —
- **Ajustos i interruptors:** —
- **Avisos i correus:** —
- **Registre d'activitat:** `members.cluber_import.preview` (amb l'empremta del fitxer).
- **Estat:** funciona.
- **Depèn de:** A-65 (tipus de soci).
- **Alimenta:** A-88.

<a id="a-88"></a>
### A-88 · Importació final de Cluber (i desfer-la)

- **Qui:** Administrador (P18, veure i editar).
- **On:** Configuració → Importació de Cluber (prova) → després de la prova, «Confirma la importació» (`/gestio/importacions/cluber/`); «Desfés la importació» (`/gestio/importacions/cluber/<lot>/desfes/`). Des de la #894 (ENC-001, T-M05a-20).
- **Entra i surt:** es torna a triar el mateix fitxer de la prova (ha de tenir la mateixa empremta; no se'n desa cap còpia), el tipus de document i la data de renovació de les files que en falten, i les exclusions → resum (socis creats, carnets emesos, files excloses, pendents, amb error i duplicades, i els registres no importats amb el motiu, només amb el número de registre) i socis actius amb el número de Cluber, data d'alta, última renovació, consentiment d'imatges i carnet si són al dia; el comptador continua després del més alt. Cap quota ni càrrec. Desfer: amb motiu obligatori, els importats passen a baixa (cap número no queda lliure) i, des de la #1044, si algun havia signat un mandat, queda revocat (i la targeta guardada, esborrada, des de la #1073).
- **Estats:** lot → confirmat → desfet; soci importat → actiu (→ baixa si es desfà).
- **Ajustos i interruptors:** variable `CLUBER_FINAL_IMPORT_ALLOWED` (ni tan sols és a la configuració: fins que valgui exactament «cert», no llegeix ni escriu res). Apagada, la pantalla no ensenya el botó i un POST de confirmar o desfer respon «La importació final és tancada» sense escriure res.
- **Avisos i correus:** —
- **Registre d'activitat:** `members.cluber_import.confirmed`, `members.cluber_import.undone`.
- **Estat:** apagada (interruptor `CLUBER_FINAL_IMPORT_ALLOWED`, espera el sí del propietari, decisió 115).
- **Depèn de:** A-87; B (recollir mandats: el punt d'entrada és del 05a).
- **Alimenta:** A-32; A-47; A-55 (llicències d'origen Cluber); A-66 (renovació des de Cluber); C (Importació de titulacions de Cluber, per número de soci); B-20 i B-18 (en desfer-la, revoca el mandat i esborra la targeta); A-56.

## Notes

- **Funcions sense pantalla:** els comptes d'emergència (A-20) i la rotació de carnets (A-85) només són ordres del servidor. La importació final de Cluber (A-88) té pantalla des de la #894, però continua apagada per la variable.
- **Generar quotes a mà:** el permís P8 es diu «Generar quotes anuals», però no hi ha cap pantalla per fer-ho; la generació és només automàtica (A-66). P8 serveix per revisar pagaments d'exsocis (A-71), anul·lar suplements (A-63) i rebre els avisos de quota (A-77, A-78).
- **Safata d'avisos:** des de la #921 (ENC-004) hi ha una safata a cada compte (A-89). Des de la #951 (ENC-026) també hi arriben les homologacions (C-46), els textos legals nous (F-21) i els canvis de valors de diners (F-15), aquests últims encara que el compte no tingui correu de notificació, des de la #971 una publicació programada de la web que falla (E-16) i, des de les #984 i #985 (ENC-035), el marge baix (D-12) i els avisos dels ajuts (D-36, D-43, D-44). Des de la #1067 (ENC-070) també els avisos del tresorer sobre les quotes (A-77, A-78), i des de les #1063 i #1070 el rebuig d'una titulació declarada (C-49) i la resposta a una baixa d'activitat (C-98). Des de les #1115 i #1119, també la conciliació desfeta (B-50) i «Ja pots tornar a pagar» (B-13). Un convidat i un menor de 14 anys no tenen compte: només reben correus ([MAN-53](../mancances.md#millora)).
- **Doble registre de llicències:** el de la fitxa (01) i les llicències (06) continuen sent dues dades (decisió 052), però des de les #968 i #969 (ENC-028, MAN-41) hi ha una sola llista per confirmar (C-70), una sola xifra a l'Inici (F-29) i un sol lloc on el soci diu la data (A-56). El que uneix les dades és el pas de l'administrador (C-76).
- **Buscar, filtrar i ordenar els llistats:** des de la #1170 (ENC-120) hi ha un servei comú, i les #1171 a #1188 i #1190 l'han portat a gairebé tots els llistats d'administració (ENC-121). Es busca paraula per paraula, sense accents ni majúscules; el text buscat no queda a l'adreça ni al registre; un nom només es troba amb P4, i un document, amb C2. Des de la #1200, un avís diu «Hi ha filtres sense aplicar» si s'ha canviat un filtre i no s'ha premut «Filtra». Cal l'extensió `unaccent` de PostgreSQL: a producció l'ha de crear qui administra la base de dades abans de desplegar (P-474, A8 de la checklist).
- **Compte i enllaç de pagament (ENC-140):** des de les #1213 i #1216, qui no és soci rep sol la invitació per crear el compte (A-95), a part de l'enllaç per pagar (A-33), que continua arribant com sempre. Si caduca i es torna a inscriure, en rep una altra (P-1288 = B, #1228).
- **Impagat a mà:** un retornat no fa res sol (A-78): el tresorer o l'administrador han de marcar l'impagat a A-70. És la regla (decisió 040), però és una connexió que es fa a mà.
- **«És soci» per als preus:** des de la #904 (decisió 125, MAN-31), el servei que fa servir C (preu de soci d'activitats i llicències, instructors) només compta el soci actiu: un impagat paga el preu de no soci. Els correus de fer-se soci d'E fan servir un servei nou que compta l'actiu i l'impagat (té fitxa de soci), perquè a un impagat no se li proposa fer-se soci. L'àrea del soci (inici, quotes, carnet, pagar) no canvia per a l'impagat.
- **Pagaments d'exsocis:** A-71 només treu el pagament de la llista; tornar els diners és una devolució que el tresorer fa a mà, des de la #895 amb «Torna els diners» del llistat de pagaments (B-33).
- **RGPD per mòduls:** cada app amb dades d'una persona es registra a l'exportació i a l'anonimització de la 00: el 02 (C-60), el 06 des de la #898 ([C-92](c-activitats-llicencies-material.md#c-92)) i, des de la #936 (ENC-021, MAN-43), el material ([C-93](c-activitats-llicencies-material.md#c-93)) i les despeses, els ajuts i les factures ([D-51](d-despeses-marge-ajuts.md#d-51)). Dos bloquejos nous de l'esborrat: una sol·licitud d'ajut oberta (P-1044 = A) i una factura demanada o fallida (P-1046 = A), que el tresorer pot tancar des de la #1025 ([D-52](d-despeses-marge-ajuts.md#d-52)). Passat el termini legal, quatre destruccions més ja són fetes i continuen **apagades**: el PDF de les factures (A-29; [MAN-55](../mancances.md#millora)), els motius escrits a mà dels registres econòmics (A-29, des de la #1113), l'IBAN i el titular d'un mandat que ja no val ([B-58](b-diners.md#b-58)) i el nom i el NIF d'un proveïdor o client, amb el pagador d'un altre ingrés, el concepte de l'extracte i, des de la #1130, el motiu d'excloure'n una línia, el comprovant d'un pagament a mà i el document d'un altre ingrés ([D-53](d-despeses-marge-ajuts.md#d-53); [MAN-58](../mancances.md#millora)). No es poden desfer: a producció, cap no s'encén sense el sí escrit del propietari (H8 de la checklist).
- **Menors de 14 anys:** des de la #938 (ENC-019), l'enllaç de convidat (A-33, A-34) i la resposta de l'esborrat (A-25) van al representant, també per a qui ve de Cluber; sense adreça del representant, no s'envia res. Des de les #959 i #960 (P-1052 = B, ENC-025), un convidat de menys de 14 anys només l'inscriu el taulell, amb el representant i la seva autorització ([C-94](c-activitats-llicencies-material.md#c-94)): del menor no es desa ni correu ni telèfon, i tots els correus van al representant més recent. Des de la #1030 (P-1053 = B, ENC-054), un menor de 14 a 17 anys, o un soci de menys de 14, s'inscriu com sempre, però no se'l pot marcar com a assistent fins que el club registra l'autorització del representant ([C-97](c-activitats-llicencies-material.md#c-97)).
- **Revocar el carnet:** des de la #1139 (ENC-130), P21 el tenen d'inici la Secretaria i l'Administrador.
- **Carnet físic:** encara que s'encengui l'interruptor, el preu inicial és 0 € i amb 0 l'opció no surt: cal canviar també el preu.
- **Registre d'activitat dels socis:** P20 (només entrades de socis) i M6 són tots dos només de l'Administrador d'inici; el Tresorer hi veu només les dels ajuts (AJ11, des de la #977); la Secretaria no veu l'historial de canvis fora de la fitxa.
- **Correus amb text editable:** `alta-rebutjada`, `avis-renovacio`, `baixa-efectiva`, `rebut-sollicitud-alta`, `recordatori-quota`, `invitacio-no-soci` (i `benvinguda-compte`, `seguiment-fer-se-soci`, d'E) no són a `templates/emails/`: es redacten a Ajustos › Textos (F).
- **Referències de pendents:** el carnet físic cita la P-999 al codi (valors del carnet físic); la P-984 (carnet nou o físic, amb cost i número nou) n'és la pregunta germana. Totes dues remeten a la decisió 119.
