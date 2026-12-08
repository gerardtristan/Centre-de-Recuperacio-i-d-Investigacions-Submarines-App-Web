# 113. Resposta del propietari del 08/12/2026 a la P-895: qui es pot trobar a la cerca de la persona autora

- **Data:** 08/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 08/12/2026). La resposta a la P-895 és **definitiva**.
- **Completa:** la [112](112-respostes-del-propietari-del-08-12-2026.md) (punt 3, la P-880), [`pendents.md`](pendents.md) (la P-895 passa a «Resolts») i el [tauler](tauler-preguntes.yml) (se'n treu la P-895).

## Context

La [112](112-respostes-del-propietari-del-08-12-2026.md) (P-880 B) va posar un selector de persones amb cerca a les pantalles de qui ja pot pujar fotos (AC14 i WP3), amb condicions al servidor, però no deia quines persones hi poden sortir. En fer la vista de cerca (T-M02-61) es va obrir la P-895, irreversible, construïda amb l'opció A (totes les persones actives menys les tècniques, sòcies o no). La revisió de la PR #686 hi va deixar un risc: amb moltes cerques curtes, qui té AC14 pot anar recollint noms (10 per cerca), i la consulta, que va a l'adreça (GET), queda als registres d'accés del servidor intermediari. El 08/12/2026 el propietari la va respondre per escrit.

## Decisió

### Qui es pot trobar a la cerca (P-895, A, definitiva)

**Totes les persones actives menys les tècniques, sòcies o no.** Les condicions de la [112](112-respostes-del-propietari-del-08-12-2026.md), punt 3, no canvien (3 lletres o el número de soci, com a màxim 10 coincidències amb només el nom i el número, mai una llista sencera, cap persona anonimitzada, permís per rol i per objecte). S'hi afegeixen **tres condicions, comprovades al servidor i cobertes per proves:**

1. **Límit per compte.** Un nombre màxim de cerques per compte i per hora, amb el valor als ajustos (`members.people_search_per_hour`, **30** per defecte). En passar-lo, el missatge neutre **«Has fet massa cerques; torna-ho a provar més tard»** i cap resultat.
2. **Registre de cerques.** Cada cerca va al registre d'activitat: **qui, quan i quants resultats**. **El text buscat no es guarda.**
3. **La cerca va per POST, amb CSRF**, i mai per l'adreça, perquè el text no quedi als registres d'accés del servidor intermediari.

El selector continua darrere d'`activities.environment_photos_enabled`, **apagat, fins a producció**.

## Regles del pla

- **Cap regla congelada (D1) no canvia.** Les regles tocades són del 02 i del 07, fora de les seccions del 01, el 04, el 05a i el 05b (etiqueta `spec-fase1-v1`).
- **Les tres condicions s'afegeixen, amb una edició al lloc de cada regla, als dos paràgrafs «Selector de la persona autora»** d'`EnvironmentalPhoto` ([M02-6](../planning.md#M02-6-entitats)) i de `MediaAsset` ([M07-6](../planning.md#M07-6-entitats)), i l'ajust nou a la llista de [valors configurables](../planning.md#valors-configurables), en una PR `risc:alt` a part que **espera el «fusiona» del propietari**.

## Conseqüències

- Tasca nova (estat, D1): **T-M02-62**, del PILOT: el límit, el registre i el POST a la vista de cerca de «Fotos de la sortida».
- La pantalla de pujada de fotos de la web (**T-M07-47**, que espera la P-843) hereta les mateixes condicions.
- El selector no s'encén a producció fins que la P-845 i la P-849, provisionals, es confirmin ([111](111-respostes-del-propietari-del-07-12-2026.md), punt 3, i [112](112-respostes-del-propietari-del-08-12-2026.md), punt 3).

## Font

Missatge escrit del propietari del 08/12/2026.
