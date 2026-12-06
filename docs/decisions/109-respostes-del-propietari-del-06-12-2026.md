# 109. Respostes del propietari del 06/12/2026: Google i claus d'accés, sessions en assignar un rol, menú de la web i opcions per defecte

- **Data:** 06/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 06/12/2026, punts 1 a 6). Les respostes que també ha de veure la junta (P-720, P-751, P-772 i P-773) són **respostes provisionals del propietari** fins que la junta les vegi. Res no s'encén a producció amb aquesta decisió: Google (`accounts.google_login_enabled`), les claus d'accés (`accounts.passkeys_enabled`), l'entrada pel correu (`PERSONAL_EMAIL_LOGIN_ENABLED`), la portada pública (`website.public_home_enabled`) i l'excepció de client (`website.client_exception_enabled`, P-710) continuen apagats.
- **Completa:** [`pendents.md`](pendents.md) (les preguntes d'aquesta decisió passen a «Resolts»), el [tauler](tauler-preguntes.yml) (se'n treuen) i el resum de [`fase2-pendents-externs.md`](../estat/fase2-pendents-externs.md).

## Context

Els dies 5 i 6/12/2026 van quedar obertes al tauler les preguntes de les branques del nucli de Google i les claus d'accés (T-M01-54 i T-M01-55, PR #644: P-790 a P-794), la de tancar les sessions en assignar un rol (P-330), les del menú de la web (P-720 i P-751) i les que ja es van construir amb l'opció per defecte (07, 09, 00 i 01). El 06/12/2026 el propietari les va respondre per escrit i va donar el «fusiona» de la #644.

## Decisió

### 1. PR #644 (Google, claus d'accés i hores locals)

Es posa al dia amb `master`, es torna a passar el CI i es fusiona. Les variables d'entorn noves (`GOOGLE_OIDC_CLIENT_ID`, `GOOGLE_OIDC_CLIENT_SECRET`, `WEBAUTHN_RP_ID` i `WEBAUTHN_ORIGINS`) van **sense cap valor** al repositori, i Google i les claus d'accés continuen **apagats**.

### 2. Respostes

| Pregunta | Resposta | Què vol dir | Tasca | Canvi |
|---|---|---|---|---|
| P-790 | A, com està construïda | Per enllaçar «Continua amb Google» amb un compte que ja existeix cal la contrasenya del compte (i el codi, amb doble factor); el titular rep un avís i ho pot desfer | T-M01-54 | Cap |
| P-791 | A, com està construïda | El compte creat amb Google queda actiu amb el correu que Google dona per verificat, sense contrasenya | T-M01-54 | Cap |
| P-792 | **B** | Una clau d'accés amb verificació de la persona (Face ID, empremta o PIN) ja compta com a doble factor: després de la clau **no** es demana el codi TOTP. Entrant amb contrasenya, el compte amb doble factor continua demanant el codi | **T-M01-55c** (nova, torn del nucli) | **Sí**: avui, amb el doble factor actiu, després de la clau es demana el codi. Es canvia amb la seva prova. Només val per als comptes personals: l'entrada d'administració continua amb nom d'usuari, contrasenya i TOTP |
| P-793 | A, com està construïda | Afegir una clau d'accés demana haver entrat fa 5 minuts o menys o, si no, la contrasenya (i el codi, amb doble factor) | T-M01-55 | Cap |
| P-794 | A, com està construïda | Un compte sense contrasenya (creat amb Google) no pot fer una acció que la demana fins que en tria una | T-M01-54 | Cap |
| P-330 | **C** | Assignar **qualsevol** rol tanca les sessions d'administració del compte afectat, perquè torni a entrar amb TOTP (la lectura més segura de [RN-RP-11](../planning.md#rols-i-permisos-059), sense classificar cada permís). **Lletra i text:** el propietari va escriure «P-330 C» amb una frase que descriu el cas de la B («un rol que amplia l'accés a dades personals o a diners»), sense dir «només». S'aplica la **C**, la lletra triada, que era la recomanada i la més conservadora i també compleix la frase. Si volia la B, ho ha de dir i es canvia (reversible) | **T-RP-02c** (torn del nucli) | Sí: avui les sessions continuen obertes (opció A) |
| P-751 | **B** (provisional fins que la junta ho vegi) | El menú «Activitats» porta a la llista pública del 02 (`/activitats/`), que es manté al dia sola i porta a inscriure's. La galeria de cartells de la web actual es queda a `/galeria-d-activitats/`, enllaçada des de la pàgina d'activitats o des de «Més» | **T-M07-39** (nova) | Sí: avui el menú «Activitats» porta a la galeria |
| P-720 | **A** (provisional fins que la junta ho vegi) | «Qui som», «Serveis» i «On som» porten a la seva secció de la portada. El bloc de títol (`heading`) té un camp d'**àncora** opcional perquè hi arribin | **T-M07-39** (nova) | Sí: avui les àncores porten a dalt de la portada, perquè el bloc de títol no en té |
| P-775 | Confirmada l'opció construïda | La baixa del butlletí (pàgina i POST d'un clic) funciona sempre, també amb `website.newsletter_enabled` apagat; la resta de rutes del butlletí continuen «no trobat» | T-M07-33 | Cap al codi |
| P-772 | Confirmada l'opció construïda (provisional fins que la junta ho vegi) | Amb `website.public_home_enabled` encès, qui té sessió continua veient l'àrea del soci a `/` i qui no en té veu la pàgina publicada amb la plantilla «Portada» (la primera per ordre del menú). Continua apagat | T-M07-05 | Cap |
| P-773 | Confirmada l'opció construïda (provisional fins que la junta ho vegi) | L'abast «per pàgina» de WP1a i WP1b només edita, publica, programa, retira i recupera les pàgines assignades; crear pàgines, les destacades i els blocs compartits demanen l'abast «Sí» | T-M07-26b | Cap |
| P-707 | Confirmada l'opció construïda | Entrar pel correu sense contrasenya és un **enllaç** d'un sol ús (15 minuts) que es confirma amb «Entra»; amb doble factor, continua demanant el codi. Continua apagat (`PERSONAL_EMAIL_LOGIN_ENABLED`); el codi de sis xifres no es fa | T-M01-56 | Cap |
| P-800 | A, com està construïda | Pantalla «Responsable de la sol·licitud» per triar el responsable nou d'una sol·licitud d'ajut, amb nota i registre | T-RP-02b, T-M09A-17 | Cap |
| P-801 | A, com està construïda | Els objectes «vius» de «Sense responsable» són els de l'opció per defecte (activitats encara editables, sessions futures no cancel·lades, sol·licituds d'ajut no tancades) | T-RP-02b | Cap |
| P-810 | A | Cap canvi a `CLAUDE.md`: els carrils treballen als seus arbres de `D:` amb `night_run` i una base `night_*` | T-M00-07d | Cap |
| P-693 | Confirmada l'opció construïda | El 07 dona el servei `website.clients.object_to(correu)` i la casella per dir que no va a cada formulari en una tasca del seu mòdul; els socis sense cap pagament per la plataforma no reben res fins que paguin. **Falta** la casella al formulari de crear el compte (`apps/accounts`), després de la #644. Encendre l'excepció continua esperant la gestoria ([P-710](pendents.md)) | **T-M07-36e** (nova, torn del nucli) | Sí: la casella del compte |

## Regles del pla

- **Cap regla congelada (D1) no canvia.** Les seccions del 01, el 04, el 05a i el 05b (etiqueta `spec-fase1-v1`) no diuen res de les claus d'accés ni de l'entrada amb doble factor del compte personal (només de la reautenticació, RN-M01-57 i RN-M01-81, que la P-792 no toca).
- **P-792 B** contradiu el [CA-05.1 de la spec 00](../../specs/00-base-comuna/spec.md) («els inicis de sessió següents demanen el codi»). Una sola edició al lloc de la regla, en una PR `risc:alt` a part.
- **P-775, P-751 i P-720** contradiuen el text del 07: el [CA-M07-10](../planning.md#M07-9-criteris) (totes les rutes del butlletí «no trobat» amb l'interruptor apagat), l'entitat `MenuItem` de l'[addenda de la 106](../planning.md#M07-addenda-106) («enllaç a pàgina o extern `https:`», sense rutes de la plataforma ni àncores) i el bloc `heading` del catàleg (sense àncora). Una edició al lloc de cada regla, en una PR `risc:alt` a part.
- **P-330 C** no canvia cap regla: és la lectura més estricta de la RN-RP-11 (tota assignació de rol tanca les sessions, que inclou les que amplien l'accés a dades personals o a diners). Les altres respostes confirmen el que ja és construït i no contradiuen cap regla.

## Conseqüències

- Tasques (estat, D1): T-M01-55c (P-792 B, torn del nucli, després de la #644), T-RP-02c (P-330 C, torn del nucli), T-M07-39 (P-751 B i P-720 A) i T-M07-36e (casella del compte de la P-693, torn del nucli, després de la #644). Les fan altres carrils.
- Resposta provisional del propietari (P-720, P-751, P-772 i P-773): si la junta diu una altra cosa, es canvia amb una decisió nova; totes són reversibles o continuen apagades.

## Font

Missatge escrit del propietari del 06/12/2026, punts 1 a 6.
