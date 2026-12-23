# ENC-070a · Tancar una notificació amb una nota, i avisos que no canvien res sols

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 17:05 | 11b48fef | 18 unitàries noves i 2 de navegador | [A comprovar] |

**En tres línies:** el tresorer ja pot tancar amb una nota un avís del proveïdor que no quadra amb cap pagament (decisió 131). I quan es torna una quota sencera o s'anul·la un pagament registrat a mà, la plataforma no decideix res: avisa qui ho ha de decidir.

## Què s'ha fet
- **P-378:** «Revisa» s'obre sempre, també amb l'interruptor de lligar apagat. Amb una nota, la notificació passa a «Tancats» i no es mou cap diner.
- **P-251:** en tornar del tot una quota, qui edita les quotes rep un avís a la safata i per correu, amb el número de soci.
- **P-1087:** en anul·lar un pagament a mà, rep l'avís qui inscriu a mà (una inscripció) o qui tramita (una llicència).

## Decisions i perquè
- **Separar tancar de lligar.** La pantalla ja hi era, sencera darrere d'un interruptor apagat (T-DX-266). Només lligar una notificació a un càrrec registra diners: només això continua apagat.
- **La taula de tancaments ja existia** (`ProviderEventDecision`): cap migració.
- **Un sol servei per avisar** (`core.notices.send_to_editors`): la safata de cada compte amb el permís i un correu per adreça. El permís surt de la matriu, no d'un rol escrit al codi.
- **Sense noms.** Els avisos porten el número de soci, l'activitat o el número de llicència, i un enllaç a una pantalla que torna a demanar permís.

## Problemes trobats
- La decisió 120 posava «Descarta-la» també darrere de l'interruptor. La resposta nova demana tancar-les com els intents, i tancar no mou diners. Queda dit a l'informe.
- La primera passada de proves de navegador compartia base de dades amb les unitàries i hi sortien files d'una altra prova. S'ha repetit amb una base a part.

## Com se sap que funciona
- Amb l'interruptor apagat, la notificació es tanca però lligar-la respon «no trobat», a la pantalla i al servei.
- Una devolució parcial no avisa; la que completa l'import, sí. El soci continua actiu i amb el mateix carnet.
- La inscripció continua confirmada i la llicència, pagada: només canvia el càrrec.

## Evidències
- Tancar-la demana una nota: ![1280](captures/2026-12-23_1705_ENC-070a_tanca-1280.png) ![390](captures/2026-12-23_1705_ENC-070a_tanca-390.png)
- «Tancats», amb la nota i qui l'ha tancat: ![1280](captures/2026-12-23_1705_ENC-070a_tancats-1280.png) ![390](captures/2026-12-23_1705_ENC-070a_tancats-390.png)
- L'avís a la safata: ![1280](captures/2026-12-23_1705_ENC-070a_avis-1280.png) ![390](captures/2026-12-23_1705_ENC-070a_avis-390.png)
  *23/12/2026 17:05 (Europa/Madrid) · local, dades inventades · commit 11b48fef*
- Sortida de proves · commit 11b48fef · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (devolucions, llistat, revisions, avisos i quotes)
  250 passed
  $ pytest -q (socis, activitats, llicències, correus, textos i registre)
  1045 passades, cap error; aturada a l'última prova lenta, que ha passat a l'altra ordre
  $ pytest -m e2e (pagaments, devolucions, safata, quotes i accessibilitat)
  45 passed
  ```

## Termes nous
- Cap.
