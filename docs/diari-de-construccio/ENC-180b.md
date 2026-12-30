# ENC-180 (b) · El marge previst diu què passa si s'omple

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 10:01 | b7f1ca01 | 451 unitàries i 6 de navegador (marges, material i les activitats, despeses i tauler que hi tenen a veure) | [A comprovar] |

**En tres línies:** una activitat nova, encara sense ningú inscrit, ja no surt amb pèrdues només perquè no hi ha ingressos. El marge previst ensenya què passaria si s'omplís, i ho diu ben clar. En un curs, el material compta els dies que es fa servir i no els mesos que dura el curs.

## Què s'ha fet
- **Si s'omple** (P-1364): sense cap inscripció, els ingressos són el preu de soci per totes les places. Ho diuen el títol, un avís i la fila d'ingressos.
- **Dies de pràctica** (P-1366): en un curs, el que s'ha demanat compta els dies diferents amb alguna pràctica del grup. Sense cap pràctica programada, els del calendari.
- **El més alt dels dos** (P-1368): assignar la primera sessió d'un curs ja no fa baixar el previst de cop.
- **Un cop feta** (P-1369), el que es va demanar i no es va assignar mai ja no compta.

Encàrrec: [ENC-180](../funcionalitats/encarrecs.md#enc-180), decisió [140](../decisions/140-respostes-del-propietari-del-30-12-2026.md), regles [RN-M09-06](../planning.md#M09-7-regles) i [RN-M03-25](../planning.md#M03-addenda-llocs).

## Els números
- **Sortida buida:** 10 places a 45,00 € són 450,00 €. El material obligatori costa 320,00 €. Marge si s'omple: **130,00 €**. Abans deia −320,00 €.
- **Curs de deu dies amb tres pràctiques:** un jaquet a 5,00 € el dia són **15,00 €**. Abans, 50,00 €.
- **El mateix curs, amb un jaquet assignat per a una sessió (5,00 €):** continua en **15,00 €**. Abans baixava a 5,00 €. Amb quatre assignacions, 20,00 €, i llavors mana l'assignat.
- **Demanat, 25,00 € de lloguer; assignat, un jaquet del club (5,00 €):** compten 25,00 €, 5,00 € del club i 20,00 € de lloguer. Quan arriba la factura del centre, de 30,00 €, queden els 5,00 € del club i la factura.
- **Sortida feta:** de 38,00 € de material previst a **5,00 €**, l'únic jaquet que es va assignar.

## Decisions i perquè
- **Cap total no suma ingressos que encara no són de ningú.** Els informes, els períodes i el tauler només sumen marges congelats. Hi ha una prova que ho vigila.
- **L'avís de marge baix sí que mira el marge si s'omple,** i ho diu: si ni omplint-la surt a compte, val la pena saber-ho. Què passa si després no s'omple és la pregunta [P-1397](../decisions/pendents.md).
- **Una activitat gratuïta té 0 € d'ingressos,** i un tipus sense inscripció no s'omple mai.
- **Una classe de reforç no compta com a dia de pràctica:** és d'un sol alumne.
- **Qui porta el seu en una sessió ja no necessita el que va demanar.** Una peça que una sessió no es va fer servir, en canvi, no treu la resta del curs.
- **Una peça assignada per a tot el curs** substitueix el que es va demanar, com en una sortida, amb els seus dies de sempre.

## Problemes trobats
**El disc C: es va omplir** a mitja feina i la base de dades es va encallar uns minuts. No es va perdre res.

## Seguretat i privacitat
Cap dada personal ni permís nou. El marge el veu qui el veia (MG6).

## Com se sap que funciona
- `test_cost_previst_enc180.py` té tots aquests exemples, amb les mateixes xifres. El càlcul té el 100 % de cobertura, de línies i de branques (`costs.py`, `calc.py`, `services.py` i `alerts.py`).
- **Cap cèntim real no es mou.** Amb el club de demostració d'un any, abans i després: marge real 10.029,50 €, 45 marges congelats que sumen 5.394,50 €, 16 períodes i 420 informes, iguals. Amb material assignat per sessions (inventat), també.
- **El previst canvia en 5 de les activitats que encara no són tancades:** tres cursos, que ja no compten mesos de calendari, i dos esborranys buits.

## Captures
![Marge previst si s'omple, 1280 px](captures/2026-12-30_0959_ENC-180b_marge-si-s-omple-1280.png)
![Marge previst si s'omple, 390 px](captures/2026-12-30_0959_ENC-180b_marge-si-s-omple-390.png)

*30/12/2026 10:01 (Europa/Madrid) · local, dades inventades · commit b7f1ca01*
