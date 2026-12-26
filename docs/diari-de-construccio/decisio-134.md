# Decisió 134 · Les millores de la plataforma, especificades per lots

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 26/12/2026 21:32 | 90bb3f6b | Només documentació | [A comprovar] |

**En tres línies:** el propietari va mirar la plataforma pantalla per pantalla i va demanar 40 millores. Primer se'n va fer una recerca, sense programar res; quan la va acceptar, cada millora s'ha convertit en un encàrrec que es pot construir i comprovar. Aquesta PR no canvia cap línia de l'aplicació.

## Què s'ha fet
- La [decisió 134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md), amb les 18 respostes i el que substitueixen.
- Deu fitxers d'especificació, un per lot, amb 60 encàrrecs (ENC-119 a ENC-178) i l'ordre: [`docs/plans/millores-2026-12/`](../plans/millores-2026-12/README.md).
- Tres preguntes noves al tauler (P-1269, P-1272 i P-1273). Cap no atura la feina. La P-1270 i la P-1271 les va contestar el propietari el mateix vespre, i d'aquí surten els ENC-163 a 168.

## Decisions i perquè
- **El compte passa a ser la norma.** La 021 el deixava com a opcional. L'enllaç per pagar sense entrar es queda, per a qui només ha de pagar.
- **Els textos nous de les regles van a l'encàrrec, i no al pla.** El pla es canvia a la PR del codi: així mai no diu una cosa que l'aplicació encara no fa.
- **Els tres permisos amb dades bancàries no els té l'administrador.** La resta d'editables, sí.
- **Els recursos nous també es miren abans d'encarregar-los.** Retén semblava un gràfic i és un quadrant de torns: va als instructors, no al dashboard. Genio són finestres soltes: se'n queda la idea (dues pantalles alhora) i el gest.

## Problemes trobats
- El repositori és públic i porta els 38 zips de Moxen sencers. La llicència no deixa redistribuir-ne el codi font: els nous no s'hi pugen, i els altres són la P-1273.
- La recerca deia que l'historial de baixes no ensenyava les tancades. Sí que ho fa: l'encàrrec s'ha reduït al que falta (ENC-145).
- La recerca comptava 13 accions sense l'administrador, llegides de la taula del pla. El catàleg del codi en té 18, i 10 apartats d'ajustos (ENC-130).
- Els imports: la majoria de camps rebutgen «45 €», cap no accepta «1.234,50», i a partir de mil no surt el punt. S'ha comprovat executant els camps (ENC-163).
- La pestanya d'una alta pendent desa el nom de la persona al navegador, contra la P-96. S'arregla a l'ENC-136.

## Com se sap que funciona
Cada encàrrec porta criteris d'acceptació que seran proves. D'aquesta PR s'han comprovat els enllaços, les àncores i el format del tauler.

## Seguretat i privacitat
- Cap interruptor encès. Cap tipus de llicència demana la còpia del DNI d'inici, i els càrrecs de material són apagats.
- Les imatges són propostes amb dades inventades.

## Termes nous
- **Configuració inicial de permisos:** els permisos que un rol té quan la plataforma s'instal·la. Després es canvien des de l'app.
