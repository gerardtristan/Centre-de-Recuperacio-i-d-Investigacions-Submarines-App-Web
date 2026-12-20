# PILOT-comptadors · Quatre comptadors per a la cua de feina de l'Inici d'administració (ENC-014)

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 19/12/2026 23:43 | c6d018a7 | 42 unitàries noves; `tools/verifica.py`: 16525 i 427 e2e en verd, 2 corregides després (vegeu «Problemes trobats») | [A comprovar] |

**En tres línies:** la cua de feina de l'Inici d'administració (T-DX-334, #881) vol dir a la secretaria i al tresorer quantes coses els esperen. Quatre d'aquestes xifres no existien: homologacions pendents, socis impagats, remeses per enviar i línies del banc sense conciliar. Ara cada app que té les dades en sap dir el nombre, i només a qui pot obrir la llista.

## Què s'ha fet
- `apps/activities/filings.py` · `pending_homologations_count(account)`: les homologacions obertes (demanades o tramitades) de «Homologacions pendents» (AC26).
- `apps/members/roster.py` · `unpaid_count(account)`: els socis del llistat filtrat per «Impagat» (P4); una persona anonimitzada no hi compta, com al llistat.
- `apps/payments/remittances.py` · `to_send_count(account)`: les remeses encara no enviades al banc, en esborrany (falten avisos) o avisades (B3).
- `apps/treasury/reconciliation.py` · `unreconciled_count(account)`: les línies pendents o proposades que la pantalla de conciliació compta (T1).
- Encàrrec ENC-014 apuntat a `docs/funcionalitats/encarrecs.md`. Cap plantilla, CSS, permís, migració ni regla no canvia: DISSENY els col·loca a la cua de feina quan es fusioni.

## Decisions i perquè
- **Cada comptador crida el mateix codi que la seva llista** (`filings.pending`, `roster.filtered_members`), perquè la xifra i la llista no es puguin separar. Cap de les quatre llistes no filtra per objecte (totes ensenyen tot el que hi ha a qui té el permís), així que el comptador tampoc.
- **Sense el permís de la llista, 0**: el comptador no diu res que la llista no digui (encàrrec del propietari).
- **«Per enviar» = esborrany o avisada**: totes dues encara han d'arribar al banc i demanen feina del tresorer (reenviar avisos o marcar-la enviada). Es pot canviar en una línia (`remittances.TO_SEND`).
- **La conciliació no fa el `refresh`**: la pantalla recalcula les propostes en obrir-se (escriu), i un comptador només llegeix. Una línia d'un extracte nou que encara no té estat també compta com a per conciliar, que és el que la pantalla dirà en obrir-la.

## Problemes trobats
- La primera versió de la prova de socis anonimitzava la persona sense la referència «A-NNNN» i la base de dades ho rebutjava (restricció `person_anonymous_ref_only_when_anonymised`): la prova ara la posa.
- La verificació completa va fallar en dues proves: `test_every_money_service_is_declared` exigeix que cada funció pública dels serveis de diners (remeses i conciliació) digui quin permís demana o per què no en demana. Els dos comptadors hi consten ara com a consultes que tornen 0 sense B3 o T1.

## Com se sap que funciona
- Per a cada comptador: el nombre correcte per a un rol que veu la llista, 0 per als rols que no la veuen, el cas zero (amb permís i res per atendre) i una prova que compara el comptador amb les files de la llista de destinació per al mateix compte (perquè no se separin).
- Homologacions: un compte personal també rep 0; les rebutjades no compten. Conciliació: les línies conciliades i excloses no compten, i el comptador és el mateix abans i després d'obrir la pantalla.

## Evidències
- Sense captures: la tasca no toca cap pantalla.
- Sortida de proves · commit c6d018a7 · executada el 19/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/activities/tests/test_comptador_homologacions.py apps/members/tests/test_comptador_impagats.py apps/payments/tests/test_comptador_remeses.py apps/treasury/tests/test_comptador_conciliacio.py
  42 passed
  ```

## Termes nous
- **Comptador** (en anglès, *counter*): una xifra que diu quantes coses esperen a una llista, sense ensenyar-ne cap.
