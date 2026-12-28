# ENC-140 (a) · Qui no és soci rep sola la invitació per crear el compte

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 28/12/2026 17:25 | 13fadf5a | Més de 9.000 unitàries i 32 de navegador (les dels fitxers tocats) | [A comprovar] |

**En tres línies:** quan algú que no és soci s'inscriu al taulell o demana una llicència, ara rep un correu per crear el seu compte. En entrar-hi troba les seves inscripcions i el que li queda per pagar. L'enllaç per pagar sense entrar continua arribant com fins ara.

## Què s'ha fet
- **Una sola invitació** per persona i per adreça, encara que s'apunti a dues activitats el mateix dia o arribin dues peticions alhora. Si la inscripció falla, no surt cap correu.
- **No la reben** els menors de 14 anys, qui no té correu, qui ja té compte ni qui té fitxa de soci (un soci rep la de l'alta).
- **Un text propi,** que l'administrador i la secretaria poden canviar a «Textos dels correus: socis» i que no diu «soci».
- **Un interruptor** a «Ajustos de socis», encès. Apagat, tot queda com abans.
- **Per a la fitxa de no soci** (que arriba amb l'ENC-138 b): l'estat del compte, quan es va enviar l'última invitació o per què no en pot rebre, i l'acció de tornar-la a enviar.

Detall: [lot C](../plans/millores-2026-12/lot-c.md#enc-140), decisió [134](../decisions/134-millores-de-la-plataforma-lots-a-a-j.md).

## Decisions i perquè
- **Una que ha caducat no es torna a enviar sola** ([P-1288](../decisions/pendents.md)): és el més senzill, i per això hi ha el botó de la fitxa.
- **També per adreça, no només per persona.** Escriure les dades al taulell sense buscar abans la persona en crea una altra (RN-07), i el mateix correu en rebria dues.
- **Si el correu ja és d'un compte,** no s'envia res i la pantalla del taulell diu exactament el mateix. La fitxa només diu que aquell correu no serveix, no de qui és.
- **Tornar-la a enviar té límit:** 3 per hora i 6 al dia per adreça, com els altres enllaços del correu.

## Problemes trobats
- **Un correu mal escrit deixava una porta oberta.** Si el club corregia l'adreça d'una persona, l'enllaç que havia anat a l'adreça equivocada encara servia, i qui el tenia podia crear el compte de la persona amb la seva contrasenya. Ara, canviar el correu anul·la la invitació. Primer es va escriure la prova, que fallava.
- **Un text que no tocava.** Qui, sense ser soci, feia servir «Crea el compte» amb un correu que el club ja tenia rebia un correu que deia que la seva alta de soci estava aprovada. Ara rep el text nou.

## Com se sap que funciona
- `apps/activities/tests/test_invitacio_compte_enc140.py`: el número de cada prova és el del criteri. La de dues peticions alhora fa quatre inscripcions en paral·lel.
- `apps/accounts/tests/test_compte_a_la_fitxa_enc140.py`: l'estat per a la fitxa, el reenviament, el límit i els permisos.
- Al navegador, `test_activitats_inscripcio.py`: del taulell al compte nou, amb la inscripció i el pagament pendent.

## Evidències
- Crear el compte des del correu: ![1280](captures/2026-12-28_1658_ENC-140a_invitacio-1280.png) ![390](captures/2026-12-28_1658_ENC-140a_invitacio-390.png)
- La inscripció, al compte nou: ![1280](captures/2026-12-28_1658_ENC-140a_activitats-1280.png) ![390](captures/2026-12-28_1658_ENC-140a_activitats-390.png)
  *28/12/2026 16:58 (Europa/Madrid) · local, dades inventades de les proves al navegador · commit 13fadf5a*
- Sortida de proves · commit 13fadf5a · executada el 28/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest apps/accounts
  1245 passed, 1 failed   (una llista de rutes a la qual faltava la nova; arreglada)
  $ pytest (28 fitxers del nucli)
  4663 passed
  $ pytest (activitats, llicències i els fitxers afectats dels altres mòduls)
  3235 passed, 3 failed   (dues comptaven els correus d'abans i s'han posat al dia; una va
                           esgotar l'espera amb la màquina carregada)
  $ pytest (els fitxers d'aquestes quatre i els de la tasca, un altre cop, amb el codi final)
  266 passed
  $ pytest -m e2e (inscripció, altes, mandats, pagament de convidat, ajustos i conjunt mínim)
  32 passed
  ```

## Termes nous
- Cap.
