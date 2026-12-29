# ENC-144 · Inscripció presencial per passos: el servidor

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 29/12/2026 05:20 | de0c5c1b (a), 445bb6cb (b) | 1.021 unitàries i 25 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** qui atén al club inscriu una persona en quatre passos: qui és, quin material porta o necessita, les opcions i un resum. No es desa res fins que ho confirma. Si l'activitat és plena, li ofereix la llista d'espera.

## Què s'ha fet
- **Una pantalla en lloc de dos formularis.** A la fitxa de l'activitat hi ha el botó «Inscripció presencial». Serveix per a qui ja té fitxa i per a un no soci nou.
- **El material es pregunta al taulell**, i queda desat amb la inscripció. Abans només el deia qui s'apuntava des del web.
- **El representant** es demana quan la persona té menys de 14 anys i no és sòcia.
- **La política de privacitat no l'accepta el club per ningú:** es registra el dia que la persona la va signar en paper. Fins ara, qui atén marcava una casella en nom seu; el paper és una exigència nova, de l'encàrrec.
- **Les sessions caducades s'esborren cada hora.** Fins ara no s'esborraven mai.

Regla: [RN-M02-11 i RN-M02-35](../planning.md#M02-7-regles). Encàrrec: [ENC-144](../plans/millores-2026-12/lot-e.md#enc-144), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md). La peça dels passos i del material ja [hi era](ENC-144.md).

## Decisions i perquè
- **Cada pas fa la inscripció de debò i la desfà.** Així el preu, els errors i la llista d'espera són els que sortiran en confirmar, sense escriure les regles dues vegades.
- **En confirmar es torna a calcular tot.** Si el preu o les places ja no són els del resum, avisa i no desa res.
- **El que s'escriu va a la sessió del servidor**, mai a l'adreça, que queda a l'historial del navegador.
- **El material surt sense preu.** Inscriure's només crea el càrrec de la inscripció: ensenyar-hi el lloguer seria dir un import que no es cobra.
- **La declaració de salut no surt** ([P-1305](../decisions/pendents.md)) i **sense paper signat no s'inscriu ningú de nou** ([P-1306](../decisions/pendents.md)), fins que ho digui la junta.

## Problemes trobats
- **Els consentiments no es poden enviar amb la invitació**, com deia l'encàrrec: en crear el compte només es tria la contrasenya. És la P-1306.
- **AC5 encara no es pot donar només per a «les seves activitats».** La pantalla ja ho compleix, però el catàleg de permisos no ho deixa triar. Queda per al nucli.
- **La data de la signatura sortia com a «2026-12-01» al resum.** Es va veure mirant les captures; ara és 01/12/2026.

## Com se sap que funciona
- `test_inscripcio_per_passos_enc144.py`: el mateix resultat que des del web, tornar enrere sense perdre res, res desat abans de confirmar, plena, un canvi de preu o de places a mig fer, i dues pulsacions alhora amb una sola persona i una sola inscripció.
- `test_convidats_menors_enc025.py`: el representant.

## Evidències
![Material, 1280 px](captures/2026-12-29_0515_ENC-144b_material-1280.png)
![Material, 390 px](captures/2026-12-29_0515_ENC-144b_material-390.png)
![Resum d'una activitat plena, 1280 px](captures/2026-12-29_0516_ENC-144b_resum-plena-1280.png)

*29/12/2026 05:16 (Europa/Madrid) · local, dades inventades · commit 445bb6cb*

Sortida de proves · commit 445bb6cb · executada el 29/12/2026 en local (PostgreSQL 16):
```
1021 passed   (activitats i les que hi tenen a veure)
25 passed     (navegador)
```
