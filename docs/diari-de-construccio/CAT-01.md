# CAT-01 · Catàleg de funcionalitats, historial, mancances i encàrrecs

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 19/12/2026 20:41 | cf271a9b | document | [A comprovar] |

**En tres línies:** hi ha una carpeta nova, [`docs/funcionalitats/`](../funcionalitats/cataleg.md), que explica a la junta què es pot fer avui a l'app per a cada perfil (amb la pantalla, l'adreça i si funciona, és apagat o és de proves), què ha canviat des de l'1/12, què falta i qui ho ha de fer.

## Què s'ha fet
- [Catàleg](../funcionalitats/cataleg.md): llegit del codi de `master` 34e94f4b (menús calculats per a cada rol amb la configuració inicial de la matriu, rutes, interruptors i adaptador de pagaments).
- [Historial](../funcionalitats/historial.md): les 235 PR fusionades de l'1/12 al 19/12, agrupades per dia, sense les que només són de documentació o proves.
- [Mancances](../funcionalitats/mancances.md) (28) i [encàrrecs](../funcionalitats/encarrecs.md) (ENC-001 a ENC-010).
- Preguntes noves P-1200 (avisos dins l'app) i P-1201 (llicència d'un dia), a `pendents.md` i al tauler.

## Decisions i perquè
- Cap regla nova: on en faltava una, s'ha obert una pregunta.
- Les entrades noves del tauler van a `opcions:`, com diu la capçalera del fitxer (les darreres d'altres sessions són a `noves:`).

## Problemes trobats
- Diverses tasques consten com a «feta» però només tenen el servei, sense pantalla (devolucions, llista d'espera, material, cancel·lar una llicència, pantalles del 09). La T-M06-21 no és feta i no consta a l'estat.

## Com se sap que funciona
- Els menús de cada perfil surten d'un script que fa servir les funcions de `apps/accounts/navigation.py`, no de memòria.
- Tots els enllaços dels quatre fitxers apunten a fitxers i àncores que existeixen (comprovat amb un script).

## Evidències
- Document: `docs/funcionalitats/*.md · commit cf271a9b · 19/12/2026`
