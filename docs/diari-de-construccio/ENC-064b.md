# ENC-064 (b) · «Document destruït»: els documents amb el nom d'un tercer se'n van amb el nom

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 16:05 | e4f46181 | 14 unitàries noves, 1 adaptada i 1 e2e nova | [A comprovar] |

**En tres línies:** sis anys després de l'última despesa, la fitxa d'un proveïdor que és una persona ja no en deia el nom, però la factura i el comprovant del banc sí. Ara aquests documents es destrueixen amb el mateix termini. L'import, la data i el número es queden, i la pantalla diu «Document destruït». Tot continua apagat.

## Què s'ha fet
- Es destrueixen els documents de les despeses, els paquets de justificació dels ajuts i el PDF de les factures fetes a mà (P-1211 A).
- La pantalla dels documents, la de la justificació i la fitxa de l'ajut diuen què ha passat, en lloc d'oferir un enllaç que donaria error.
- Una despesa amb els documents destruïts no en rep de nous: tornarien a portar el nom.

## Decisions i perquè
- **Un document on surt algú altre s'espera.** Un paquet pot portar factures de cinc proveïdors. Es destrueix quan ha vençut el termini de tots, comptat també des que l'ajut es va tancar.
- **D'una empresa només compten les despeses del paquet.** Si comptessin totes, un proveïdor habitual el faria esperar per sempre.
- **Un NIF que no s'entén fa esperar.** Destruir no es pot desfer; conservar una mica més, sí.
- **Les còpies substituïdes també:** quan el tresorer puja una còpia tapada per segona vegada, la primera queda desada sense que cap despesa l'apunti. Es troba pel número de la despesa, que és al nom del fitxer.

## Problemes trobats
- Si l'emmagatzematge fallava en esborrar un PDF, la plataforma el donava per destruït i el contingut hi quedava. Ara es desfà i es torna a provar l'endemà.
- La resposta també demana treure el nom del concepte de l'extracte i del pagador d'«Altres ingressos». No s'ha fet: el concepte serveix per saber si una línia ja s'havia importat, i en un text lliure no se sap quin tros és un nom. És una pregunta nova, i cal resoldre-la abans d'encendre res.

## Com se sap que funciona
- Una prova puja cinc fitxers a una despesa, també l'il·legible i la còpia repetida, i comprova que tots cinc desapareixen de l'emmagatzematge i que la fila de la despesa no canvia.
- Un comprovant compartit amb un altre proveïdor i un paquet amb algú que encara té termini s'esperen.
- La prova de navegador fa tot el camí: despesa, paquet, ajut tancat, destrucció i les tres pantalles.

## Evidències
- Els documents de la despesa: ![1280](captures/2026-12-23_1605_ENC-064b_despesa-1280.png) ![390](captures/2026-12-23_1605_ENC-064b_despesa-390.png)
- La justificació de l'ajut: ![1280](captures/2026-12-23_1605_ENC-064b_justificacio-1280.png) ![390](captures/2026-12-23_1605_ENC-064b_justificacio-390.png)
- La fitxa de l'ajut: ![1280](captures/2026-12-23_1605_ENC-064b_ajut-1280.png) ![390](captures/2026-12-23_1605_ENC-064b_ajut-390.png)
  *23/12/2026 16:05 (Europa/Madrid) · local, dades inventades · commit e4f46181*
- Sortida de proves · commit e4f46181 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (despeses, ajuts, factures, fitxers, dades bloquejades, registre i RGPD)
  1016 passed, 1 failed (la prova nova de les pantalles, corregida)
  $ pytest -q (el fitxer corregit)
  12 passed
  $ pytest -m e2e (les que tria el mapa)
  37 passed
  ```

## Termes nous
- Cap.
