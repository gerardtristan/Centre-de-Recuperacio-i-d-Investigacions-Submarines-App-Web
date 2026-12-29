# ENC-179 (c) · Un paquet d'ajut que ja no val no es descarrega, i dues destruccions que faltaven

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 00:33 | 13973e93, 851166c9 | 22 unitàries noves i 1 e2e nova | [A comprovar] |

**En tres línies:** si una despesa canvia després de generar el paquet de justificació d'un ajut, la pantalla diu què ha canviat i ja no deixa baixar el ZIP vell. L'import d'una despesa tampoc no pot baixar del que un ajut ja en justifica. I, passat el termini legal, també es destruiran dos textos i documents que es quedaven per sempre: continua apagat.

## Què s'ha fet
- **Paquet que ja no val (MAN-77):** hi surt «Aquest paquet ja no és vàlid», amb cada despesa que ha canviat i per què. No s'hi ofereix ni la descàrrega ni l'enviament, i el servidor tampoc no dona el fitxer. Un paquet ja enviat s'obre com sempre.
- **Import d'una despesa (MAN-82):** no es pot abaixar per sota de la suma imputada, i el missatge diu quins ajuts ho impedeixen i quant en té cadascun. A qui no pot veure els ajuts, com el president, només li diu l'import que hi ha imputat i que ho demani al tresorer.
- **Motiu de desfer una exclusió de l'extracte (MAN-83):** passat el termini, també es buida al registre d'activitat, amb el d'excloure.
- **Resolució d'un ajut denegat o tancat que no té cap ingrés (MAN-84):** passat el termini, també es destrueix. La fitxa hi diu «Document destruït».

Regles: [RN-M09-31](../planning.md#M09-7-regles) i RN-M09A-11.

## Decisions i perquè
- **El mateix interruptor**, `EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED`, apagat: una destrucció no es pot desfer.
- **Els sis anys de la resolució** compten des de l'últim canvi d'estat de la sol·licitud, com els paquets. És la data més tardana de les possibles (P-1296). Mentre l'ajut no és tancat ni denegat, no es toca mai.
- **El registre d'activitat continua protegit.** La base de dades hi accepta una sola acció més, i només per escriure-hi «Motiu destruït» quan la línia ja és buida.
- **Una despesa que ja estava per sota** es pot corregir i apujar: només no pot baixar més.

## Problemes trobats
- El motiu de desfer l'exclusió només és al registre d'activitat, que la base de dades no deixa modificar. Ha calgut una migració del nucli (la 0141), que només canvia una funció.
- Si l'administrador desfà una resolució i se'n puja una altra, la primera ja no surt enlloc, però el fitxer hi era. També es destrueix, si l'ajut no té cap ingrés. Si en té, es queda fins que es respongui la P-1297.

## Com se sap que funciona
- Apagat, no es toca res. Encès, l'últim dia del termini tampoc; l'endemà, sí. Una segona passada no fa res més.
- La base de dades rebutja buidar el motiu d'una altra acció, canviar-hi qualsevol altre camp o escriure-hi un altre text.
- La migració va endavant i enrere, i enrere deixa la funció exacta d'abans.

## Evidències
- [Paquet que ja no val, 1280 px](captures/2026-12-29_0028_ENC-179c_paquet-1280.png) i [390 px](captures/2026-12-29_0028_ENC-179c_paquet-390.png); [import per sota de l'imputat, 1280 px](captures/2026-12-29_0028_ENC-179c_import-1280.png) i [390 px](captures/2026-12-29_0028_ENC-179c_import-390.png), mirades. Dades inventades.
- Sortida de proves · executada el 29/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/grants apps/expenses
  620 passed
  $ pytest -q apps/treasury apps/previews i, del nucli, registre d'activitat i fitxers
  1123 passed
  $ pytest -m e2e (les vuit pantalles d'ajuts)
  13 passed
  ```
