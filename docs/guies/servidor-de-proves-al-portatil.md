# Servidor de proves al portàtil

Guia per al propietari ([decisió 099](../decisions/099-servidor-de-proves-al-portatil.md)). Fa córrer la plataforma en un portàtil amb Windows perquè tu i la junta la pugueu provar des de qualsevol lloc: socis, quotes, canvis de dades, tresoreria i pagaments ficticis.

> **Només dades inventades.** Mai no s'hi entren dades reals de socis. Els pagaments, el banc i el correu són ficticis: no es cobra res i cap correu no surt a fora (tots van a la bústia de proves).

## Com funciona

- **Docker Desktop** fa córrer, dins el portàtil, la base de dades, l'aplicació, la cua de tasques, la bústia de proves i una porta amb contrasenya (Caddy).
- **Cloudflare Tunnel** dona una adreça pública amb HTTPS (`https://….trycloudflare.com`) que apunta al portàtil, sense obrir cap port del router. **No cal cap compte**: l'adreça canvia cada vegada que s'arrenca. Si vols una adreça fixa, mira l'apartat [Adreça fixa](#adreça-fixa-opcional).
- Tot va darrere d'una **contrasenya del davant** (usuari `proves`), i els cercadors no l'indexen.
- Només funciona mentre el portàtil està **encès, connectat a internet i sense entrar en repòs**.

Cloudflare és una empresa dels EUA. S'accepta com a excepció només per a proves i amb dades inventades (17/11/2026). Producció, mai.

## Primera vegada (al portàtil que farà de servidor)

1. **Activa la virtualització a la BIOS.** Engega el portàtil prement **F1**; a *Security → Virtualization*, posa *Intel Virtualization Technology* (i VT-d, si hi és) a *Enabled* i desa amb **F10**. Sense això Docker no arrenca. Comprova que el Windows 10 és la versió 22H2 (*Configuració → Sistema → Quant a*) i que està al dia.
2. **Limita la memòria de Docker** (portàtils de 4 GB, com el ThinkPad 11e). Crea amb el Bloc de notes el fitxer `C:\Users\EL_TEU_USUARI\.wslconfig` (tria «Tots els fitxers» perquè no hi afegeixi `.txt`) amb aquest contingut:
   ```
   [wsl2]
   memory=2GB
   processors=2
   swap=2GB
   ```
   El servidor ja està ajustat per gastar poc: un sol procés de l'aplicació i poca memòria per a la base de dades.
3. **Instal·la Docker Desktop** des de <https://www.docker.com/products/docker-desktop/>. Accepta l'opció WSL 2 i reinicia si t'ho demana. Obre'l i espera que digui «Engine running». A *Settings → General*, marca «Start Docker Desktop when you sign in».
4. **Instal·la Git** des de <https://git-scm.com/download/win> (les opcions per defecte ja van bé).
5. **Baixa el repositori.** Obre PowerShell i escriu:
   ```powershell
   git clone https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-INvestigacions-Submarines-App-Web.git C:\cris
   ```
6. **Arrenca'l.** Obre la carpeta `C:\cris\deploy\proves` i fes doble clic a **`arrenca.cmd`**. La primera vegada triga fins a una hora en un portàtil de 4 GB: uns minuts per construir l'aplicació i fins a 45 per carregar les dades ([què s'hi veu mentre carrega](#mentre-carrega-les-dades)). Genera els secrets del portàtil (es desen a `deploy\proves\local\` i mai no van al repositori), et demana una **contrasenya curta** per als comptes de prova (la mateixa per a tothom; es desa a `deploy\proves\local\demo.env` i mai no va al repositori), carrega [més de dos anys de dades inventades](dades-demo-any.md) i, al final, mostra:
   - l'**adreça per compartir** i la **contrasenya del davant**;
   - els **comptes de l'administració** (un per a cada rol, dotze en total), amb la contrasenya curta que has triat. Si vas prémer Retorn, és `contrasenya-de-proves-1954`;
   - el **secret del doble factor**, que és el mateix per a tots els comptes. Afegeix-lo a Google Authenticator, Aegis o una app semblant com a «clau de configuració».
7. **Deixa'l encès.** A *Configuració → Sistema → Energia*, posa «Quan estigui connectat, posa en repòs després de» a **Mai**. Si el tens amb la tapa tancada: *Tauler de control → Opcions d'energia → Tria què fa el tancament de la tapa → No fer res* (amb el portàtil endollat).

La finestra mostra també com entrar a la **bústia de proves** (`/bustia/`). Hi arriben tots els correus de la plataforma, i també un correu titulat «Entorn de proves: com s'hi entra» amb els mateixos accessos.

## Mentre carrega les dades

La càrrega refà, fet a fet, la vida del club des de l'1/09/2024. Només passa quan la base de dades és buida: la primera vegada i amb `-Reinicia`. Les altres arrencades són de pocs minuts.

- **Quant triga:** fins a 45 minuts en un portàtil de 4 GB, una sola vegada.
- **Què es veu:** una línia en començar cada mes simulat i, si un mes és llarg, una altra cada minut. El total és aproximat, perquè alguns fets en generen d'altres; els minuts són els que fa que carrega:
  ```
  Febrer 2025 · 1.870 de 6.300 fets (29 %) · 4 min
  ```
- **Què has de fer:** deixar el portàtil **endollat i sense que entri en repòs** (pas 7 de la primera vegada), no tancar la finestra i no obrir altres programes pesants.
- **Mentre carrega, l'adreça encara no funciona.** L'aplicació només arrenca quan la càrrega ha acabat bé: mai no la veuràs buida ni a mitges.
- **Si surt «Fa 10 minuts que no avança»,** no és cap error: la finestra continua esperant.

**Si es talla** (s'apaga el portàtil, es queda sense memòria o dona un error), la base queda **buida, mai a mitges**, perquè tot es desa de cop al final. La càrrega no continua pel mig ni torna a començar sola:

- torna a fer doble clic a `arrenca.cmd`, que comença la càrrega de nou; o
- escriu `.\arrenca.cmd -Reinicia`, que abans ho esborra tot. També ho pots fer mentre encara carrega: l'atura i torna a començar.

Si només has tancat la finestra, la càrrega continua dins de Docker: torna a fer doble clic a `arrenca.cmd` i la segueix des d'on és.

## Què passes a la junta

- L'adreça (`https://….trycloudflare.com`), l'usuari `proves` i la contrasenya del davant.
- Per entrar com un rol de l'administració: el compte, la contrasenya de proves i el secret del doble factor.
- Per entrar com a soci: l'àrea personal (`/entrar/`) amb la mateixa contrasenya de proves i un d'aquests socis inventats: `oriol.planas@example.org` (molt actiu), `mar.vendrell@example.org` (nova del 2026), `toni.garriga@example.org` (impagat) o `lourdes.mestre@example.org` (simpatitzant). Els altres són a [dades-demo-any.md](dades-demo-any.md), apartat 2.2.

Amb el túnel ràpid, l'adreça canvia cada vegada que s'arrenca el servidor: torna-la a passar.

## Passar al conjunt de dades nou

`actualitza.cmd` baixa l'última versió però **conserva les dades que ja hi ha**. Per veure les dades de demostració noves cal esborrar les velles, i es perd tot el que hi hagis provat. Amb Docker Desktop en marxa:

1. Obre PowerShell i entra a la carpeta: `cd C:\cris\deploy\proves`
2. Baixa l'última versió: `.\actualitza.cmd` (acaba mostrant els accessos, encara amb les dades velles)
3. Torna a carregar: `.\arrenca.cmd -Reinicia`, escriu `SI` i espera [fins a 45 minuts](#mentre-carrega-les-dades).

La contrasenya dels comptes, la contrasenya del davant i el doble factor continuen sent els mateixos. L'adreça del túnel ràpid canvia.

## Actualitzar a l'última versió

Quan s'hagin fusionat millores a `master`, fes doble clic a **`actualitza.cmd`**. L'script:

1. baixa l'última versió de `master` (`git pull`);
2. reconstrueix l'aplicació;
3. aplica els canvis de la base de dades (les migracions) en arrencar;
4. torna a arrencar el servidor. Si el túnel ja estava obert, l'adreça no canvia.

Les dades inventades i el que hi hagi canviat la junta **es conserven**. Les dades inventades de les funcions noves només apareixen si comences de zero: obre PowerShell a `C:\cris\deploy\proves` i escriu `.\arrenca.cmd -Reinicia` (et demana que escriguis `SI`). Per canviar la contrasenya curta, esborra `deploy\proves\local\demo.env` i torna a arrencar: te la demana de nou i, en arrencar, la posa també als comptes inventats que ja hi havia (els d'administració «…-demo» i els personals de example.org), sense esborrar res.

## Aturar-lo

Doble clic a **`atura.cmd`**. L'adreça pública deixa de funcionar. Les dades es conserven fins a la propera arrencada.

## Opcions

| Ordre (a PowerShell, dins `C:\cris\deploy\proves`) | Què fa |
|---|---|
| `.\arrenca.cmd` | Arrenca amb el túnel ràpid de Cloudflare (adreça nova a cada arrencada) |
| `.\arrenca.cmd -Tunel cap` | Sense túnel: només aquest portàtil (`http://localhost:8080`) o Tailscale |
| `.\arrenca.cmd -Tunel fix` | Amb l'adreça fixa del teu compte de Cloudflare |
| `.\arrenca.cmd -Reinicia` | Esborra la base de dades de proves i torna a carregar les dades inventades ([fins a 45 minuts](#mentre-carrega-les-dades)) |
| `.\actualitza.cmd` | Baixa l'última versió i torna a arrencar (accepta `-Tunel` igual) |
| `.\atura.cmd` | Atura el servidor |

### Alternativa privada: Tailscale

Només hi entren els dispositius que convidis, però cadascú ha d'instal·lar l'app de Tailscale.

1. Arrenca amb `.\arrenca.cmd -Tunel cap`.
2. Instal·la Tailscale al portàtil (<https://tailscale.com/download>) i entra-hi amb el teu compte.
3. A PowerShell: `tailscale serve --bg 8080`. L'adreça serà `https://<nom-del-portàtil>.<la-teva-xarxa>.ts.net`.
4. Convida la junta a la teva xarxa de Tailscale des de la seva web.

### Adreça fixa (opcional)

Cal un compte gratuït de Cloudflare **i un domini gestionat per Cloudflare**. Fer servir un subdomini de `cris1954.cat` voldria dir moure'n els DNS a Cloudflare, i no està decidit [A validar].

1. A Cloudflare: *Zero Trust → Networks → Tunnels → Create a tunnel* (tipus «Cloudflared»). Copia'n el testimoni (*token*).
2. Al túnel, afegeix un *Public hostname* (per exemple, `proves.el-teu-domini.cat`) amb el servei `http://caddy:80`.
3. Crea el fitxer `C:\cris\deploy\proves\local\tunel-fix.env` amb dues línies:
   ```
   TUNNEL_TOKEN=el-testimoni-copiat
   ADRECA=https://proves.el-teu-domini.cat
   ```
4. Arrenca amb `.\arrenca.cmd -Tunel fix`.

## Entrada amb Google al servidor de proves

«Continua amb Google» (T-M01-54) i les claus d'accés (T-M01-55) venen apagats. Per provar-los en aquest servidor cal el client de Google, que **crees tu** (no el demana ni el desa ningú més), i encendre'ls als ajustos d'aquest servidor. Mai no s'hi posa cap valor real al repositori: el fitxer és a `local\`, que Git no puja mai.

### 1. Crea el client a Google (una sola vegada)

1. Entra a <https://console.cloud.google.com/> amb el teu compte de Google i crea un projecte nou (per exemple, «CRIS proves»).
2. A *Google Auth Platform* (o *API i serveis → Pantalla de consentiment d'OAuth*), configura-la com a **Externa** i deixa-la en mode **Prova** (*Testing*). A *Usuaris de prova* (*Audience → Test users*), afegeix els correus de Google de qui ho provarà: en mode de prova, només entren aquests.
3. A *Clients* (o *Credencials → Crea credencials → ID de client d'OAuth*), crea un client de tipus **Aplicació web**. A **URI de redirecció autoritzats**, afegeix les adreces de retorn que mostra `arrenca.cmd` en acabar (apartat «Entrada amb Google»), copiades tal qual, amb la barra final:
   - `http://localhost:8080/entrar/google/retorn/` (des d'aquest portàtil; no canvia mai);
   - `https://<l'adreça per compartir>/entrar/google/retorn/` (la del túnel, la fixa o la de Tailscale).

   No cal omplir «Orígens de JavaScript autoritzats».
4. Copia l'**ID de client** i el **secret del client**. No els enviïs a ningú ni els enganxis en cap missatge, document o PR.

### 2. Posa'l al portàtil

Crea amb el Bloc de notes el fitxer `C:\cris\deploy\proves\local\google.env` (tria «Tots els fitxers» perquè no hi afegeixi `.txt`) amb aquestes dues línies, canviant els valors d'exemple pels teus, sense cometes ni espais:

```
GOOGLE_OIDC_CLIENT_ID=el-teu-client-id
GOOGLE_OIDC_CLIENT_SECRET=el-teu-secret-de-client
```

Torna a arrencar amb `arrenca.cmd` (o `actualitza.cmd`). Al final, la finestra diu «Entrada amb Google, client configurat (local\google.env): sí» i torna a mostrar les adreces de retorn. Els valors no s'escriuen mai a la pantalla ni als registres. Si el fitxer no hi és, el servidor arrenca igual i Google queda apagat.

### 3. L'adreça del túnel ràpid canvia a cada arrencada

Amb el túnel ràpid (`.\arrenca.cmd`, sense opcions), l'adreça `https://….trycloudflare.com` és nova cada vegada. Google només accepta les adreces de retorn donades d'alta, així que, a cada arrencada:

- afegeix al client de Google l'adreça de retorn nova que mostra `arrenca.cmd` (pot trigar uns minuts a funcionar) i, si vols, treu-ne la vella; **o bé**
- fes servir l'[adreça fixa](#adreça-fixa-opcional) (o Tailscale), que es dona d'alta una sola vegada; **o bé**
- prova-ho des del mateix portàtil, a `http://localhost:8080`, que no canvia mai.

Amb Tailscale (`-Tunel cap`), la finestra només mostra l'adreça de `localhost`: afegeix tu mateix `https://<nom-del-portàtil>.<la-teva-xarxa>.ts.net/entrar/google/retorn/`.

### 4. Encén-los només en aquest servidor

No cal cap ordre: els dos interruptors són ajustos de l'aplicació i es desen a la base de dades **d'aquest servidor de proves**, de manera que encendre'ls aquí no encén res enlloc més (producció té la seva base de dades i hi continuen apagats).

1. Entra a l'administració (`/gestio/`) amb `admin-demo`, la contrasenya de proves i el doble factor.
2. Ves a **Ajustos → 01 Socis i carnet**.
3. Obre «Entrar i crear el compte personal amb Google» (`accounts.google_login_enabled`), tria **Sí** a «Valor nou», escriu una nota (per exemple, «Proves de l'entrada amb Google al portàtil») i desa.
4. Fes el mateix amb «Entrar al compte personal amb una clau d'accés» (`accounts.passkeys_enabled`).

Per apagar-los, el mateix amb **No**. `.\arrenca.cmd -Reinicia` també els torna a deixar apagats, perquè esborra la base de dades de proves.

Amb Google encès i el client configurat, el botó «Continua amb Google» surt a l'àrea personal (`/entrar/`) i a «Crea el compte»; mai a l'administració. Els socis inventats tenen correus `@example.org`, de manera que un compte de Google entra com a compte personal nou o s'enllaça a un compte que ja tingui aquell correu.

> **Dades personals.** Entrar amb un compte de Google de debò deixa el nom i el correu d'aquell compte a la base de dades de proves. Si pots, fes servir un compte de Google creat només per provar. Per esborrar-ho tot: `.\arrenca.cmd -Reinicia`.

**Claus d'accés.** No cal configurar res: el domini de la clau és l'adreça amb què s'entra (la del túnel, la fixa, la de Tailscale o `localhost`), i totes funcionen perquè són HTTPS o `localhost`. Però cada clau queda lligada a l'adreça on es crea: una clau creada amb l'adreça del túnel ràpid deixa de servir quan l'adreça canvia (la del mòbil es pot esborrar). Per provar-les més d'un dia, fes servir l'adreça fixa, Tailscale o `localhost`.

## Si alguna cosa no va

| Què passa | Què fer |
|---|---|
| «Docker Desktop no està en marxa» | Obre Docker Desktop, espera «Engine running» i torna-ho a provar |
| «No he rebut l'adreça del túnel» | Comprova la connexió i torna a arrencar. Mentrestant, funciona a `http://localhost:8080` |
| «L'aplicació no respon» | A PowerShell, dins la carpeta: `docker compose logs web`. Envia'n les últimes línies |
| «La preparació de la base de dades ha fallat» | El motiu surt a les línies de sobre: copia-les. No han quedat dades a mitges. Torna a fer doble clic a `arrenca.cmd`; si torna a fallar, escriu `.\arrenca.cmd -Reinicia` (esborra el que hi hagis provat). Si diu «codi 137», s'ha acabat la memòria: tanca altres programes i comprova el fitxer `.wslconfig` (pas 2 de la primera vegada) |
| «No he pogut seguir la càrrega fins al final» | Comprova que Docker Desktop digui «Engine running» i torna a fer doble clic a `arrenca.cmd`: si encara carrega, la segueix; si s'ha tallat, torna a començar |
| El navegador demana usuari i contrasenya | És la contrasenya del davant: usuari `proves` i la contrasenya que mostra `arrenca.cmd` (també és a `local\secrets.env`, línia `ACCES_CONTRASENYA`) |
| `arrenca.cmd` diu que falta la clau «FILE_ENCRYPTION_KEYS», o surt en desar una factura, un comprovant o una foto de titulació | El portàtil va generar els secrets abans que existís aquesta clau. Genera'n una a PowerShell, dins la carpeta: `docker run --rm --entrypoint python cris-proves:actual -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`, afegeix a `local\secrets.env` la línia `FILE_ENCRYPTION_KEYS=` amb el valor i torna a arrencar. No la canviïs després: els fitxers ja desats només es llegeixen amb aquesta clau |
| «Hi ha fitxers del repositori modificats» en actualitzar | A PowerShell, a `C:\cris`: `git checkout -- .` i torna a actualitzar |
| Google diu «Error 400: redirect_uri_mismatch» | L'adreça de retorn no està donada d'alta al client de Google: copia-la tal qual de la finestra d'`arrenca.cmd`, amb la barra final. Amb el túnel ràpid, canvia a cada arrencada |
| Google diu «Accés bloquejat» o que l'app no està verificada | Afegeix aquell correu als usuaris de prova del client de Google (pas 1.2 de l'[entrada amb Google](#entrada-amb-google-al-servidor-de-proves)) |
| No surt el botó «Continua amb Google» | La finestra d'`arrenca.cmd` ha de dir «client configurat: sí» i l'ajust `accounts.google_login_enabled` ha d'estar a **Sí**. Sense les dues coses, Google queda apagat |

## Què hi ha al repositori

- [`deploy/proves/`](../../deploy/proves/): `docker-compose.yml`, `Caddyfile`, els scripts (`arrenca`, `actualitza` i `atura`, en `.cmd` i `.ps1`), `entrypoint.sh`, `genera_secrets.py` i `credencials.py`.
- [`Dockerfile`](../../Dockerfile) i [`config/settings/staging.py`](../../config/settings/staging.py): la imatge i la configuració de proves (DEBUG apagat, pagaments ficticis i correu a la bústia).
