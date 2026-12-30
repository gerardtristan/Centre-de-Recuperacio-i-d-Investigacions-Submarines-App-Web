# ENC-150 i ENC-151 (retocs) · La finestra del material i el preu bloquejat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 14:53 | dc98ebf60 | les de navegador del material i del diàleg, i les de colors i moviment, en local | [A comprovar] |

**En tres línies:** a la finestra d'una casella de material, al mòbil, els títols quedaven enganxats als botons de dalt. A «Costos i preus», un preu inclòs que no es pot canviar semblava un camp per escriure-hi. Totes dues coses es veuen ara com toca.

## Què s'ha fet
- Dins la finestra comuna, els blocs d'un contingut van separats (§6.39). Val per a totes les finestres fetes així, no només la del material.
- Un camp desactivat es dibuixa com el botó desactivat: vora discontínua, sense pou i text apagat (taula de components del sistema de disseny).

## Decisions i perquè
- Es fa amb l'atribut `disabled` del camp i no amb l'estat: les pantalles «En construcció» desactiven tot un bloc i han de continuar semblant les que seran.

## Errors trobats
- Cap camp desactivat no tenia estil propi, a tota la plataforma.

## Seguretat i privacitat
És només aspecte: qui pot canviar un preu ho comprova el servidor.

## Captures
Abans: [la finestra](captures/2026-12-30_1453_ENC-151r_finestra-abans-390.png).

Després: [la finestra](captures/2026-12-30_1453_ENC-151r_finestra-390.png) i [el preu bloquejat](captures/2026-12-30_1453_ENC-151r_preu-bloquejat-390.png).
