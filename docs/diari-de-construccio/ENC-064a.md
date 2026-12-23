# ENC-064 (a) · El nom d'un proveïdor surt també del registre, i el termini d'un ajut compta des que es tanca

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 15:58 | b23cd451 | 6 unitàries noves i 1 adaptada | [A comprovar] |

**En tres línies:** sis anys després de l'última despesa, el nom i el NIF d'un proveïdor que és una persona ja passaven a ser una referència a la seva fitxa, però el registre d'activitat els conservava. Ara hi surt la mateixa referència. I si la despesa era d'un ajut, els sis anys compten des que l'ajut es tanca o es denega. Tot continua apagat.

## Què s'ha fet
- `core/0119` i `audit.substitute_third_party`: el nom i el NIF passen a «PROV-0007» també a les entrades de quan es va crear o corregir el proveïdor (P-1210 A).
- `justification.supplier_term`: mentre l'ajut és obert, s'espera; després, el termini compta des de l'últim canvi d'estat, si és posterior a l'última despesa (P-1232 B).
- Un ajut denegat ja no compta com a obert, encara que ningú no l'hagi tancat.

## Decisions i perquè
- **Qui posa el límit és la base de dades, no el codi.** Només deixa escriure la referència que la fitxa ja porta, només al nom i al NIF, i només a les entrades d'aquell proveïdor. Esborrar una entrada continua sent impossible.
- **L'excepció de l'esborrat RGPD no canvia:** la migració hi torna a posar la mateixa funció i hi afegeix un segon cas.
- **Un ajut denegat i tancat més tard compta des del tancament:** és l'opció que conserva les dades més temps.
- **La regla RN-51 de la base comuna deia «única excepció».** Ara en diu dues.

## Problemes trobats
- El registre no ha desat mai el nom del client d'una factura feta a mà. Allà no hi havia res a substituir, i una prova ho vigilarà a la part (b).

## Com se sap que funciona
- Amb el codi d'abans, 5 de les 8 proves dels dos fitxers fallen.
- Una prova fa 19 intents de canviar el registre: un altre nom, la referència d'un altre proveïdor, el motiu, la data, l'acció, una clau nova, esborrar-lo… La base de dades els refusa tots.
- Desfer la migració deixa la funció exactament com era.

## Evidències
- Cap pantalla no canvia.
- Sortida de proves · commit b23cd451 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (despeses, ajuts, factures, registre i RGPD)
  862 passed
  $ pytest -m e2e (conjunt mínim)
  5 passed
  ```

## Termes nous
- Cap.
