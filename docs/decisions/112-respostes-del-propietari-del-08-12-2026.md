# 112. Respostes del propietari del 08/12/2026: total petit del dashboard, retenció i selector de l'autor de les fotos

- **Data:** 08/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 08/12/2026). Les respostes a la P-870 i la P-880 són **definitives**. La de la P-876 és **provisional** fins que es prepari el nivell 1 de producció: continua a «Oberts» de [`pendents.md`](pendents.md), marcada.
- **Completa:** la [111](111-respostes-del-propietari-del-07-12-2026.md) (punt 2, la P-870), [`pendents.md`](pendents.md) (la P-870 i la P-880 passen a «Resolts»; la P-876 es queda a «Oberts», marcada) i el [tauler](tauler-preguntes.yml) (se'n treuen les resoltes).

## Context

La [111](111-respostes-del-propietari-del-07-12-2026.md) va deixar tres preguntes al tauler: com surt un total d'1 o 2 amb grups amagats al dashboard (P-870, construït al peu de la lletra: «≈ 0»), si la retenció deixa estimar les baixes amagades (P-876) i com es tria la persona autora d'una foto quan no és qui la puja (P-880, construït amb només «Soc jo l'autor»). El 08/12/2026 el propietari les va respondre per escrit, en el mateix missatge que la T-M01-57 i la #674.

## Decisió

### 1. Total d'1 a 4 amb un grup amagat al dashboard (P-870, B, definitiva)

Quan una vista del dashboard té algun grup amagat, **un total d'1 a 4 es mostra «menys de 5»**, igual que un grup petit. **A partir de 5, «≈» i el múltiple de 5** (la regla de la P-847, [111](111-respostes-del-propietari-del-07-12-2026.md), punt 2). Així no surt mai «≈ 0», que es llegia com «cap». La taula alternativa del gràfic i les targetes que són el total d'un desglossament («Socis actius», «Altes del període») fan el mateix. Va amb la seva prova. Ho fa la **T-M08-16**.

Com es construeix amb els ajustos: el 5 és el pas `dashboard.total_rounding_step`. Si el mínim `dashboard.min_group_size` és més gran que el pas, el «menys de» fa servir el mínim. Un total per sota del més gran dels dos surt «menys de» aquest nombre, i mai «≈ 0», sigui quina sigui la configuració.

### 2. Retenció del dashboard (P-876, A, provisional)

**Cap canvi**: la retenció només la veu qui té DB1 i no identifica ningú. Si algun dia el dashboard s'obre a més rols, **abans s'aplica la B**: amagar la retenció quan el desglossament de les baixes té algun grup amagat. Resposta provisional fins que es prepari el nivell 1. No es refereix a la conservació de dades (RGPD).

### 3. Selector de la persona autora d'una foto (P-880, B, definitiva)

Un **selector de persones amb cerca**, només a les pantalles de qui ja pot pujar fotos (AC14, «Fotos de la sortida», i WP3, les fotos de la web). **Condicions, comprovades al servidor i cobertes per proves:**

- Cal escriure primer **3 lletres o el número de soci**.
- Com a màxim **10 coincidències**, amb **només el nom i el número**.
- **Mai una llista sencera.**
- **Cap persona anonimitzada.**
- Permís per rol i per objecte, com sempre.

«Soc jo l'autor» es queda com a drecera. **DISSENY** fa el component (T-DX-205). **PILOT** fa la vista de cerca i el lligam: la **T-M02-61** a «Fotos de la sortida» i la **T-M07-47** a les fotos de la web.

Les fotos continuen apagades a producció (`activities.environment_photos_enabled` i `website.public_images_enabled`) mentre la P-845 i la P-849 siguin provisionals ([111](111-respostes-del-propietari-del-07-12-2026.md), punt 3).

### 4. Google al servidor de proves del portàtil (T-M01-57)

L'entrada amb Google (T-M01-54) es prepara perquè el propietari hi posi el seu client al [servidor de proves del portàtil](../guies/servidor-de-proves-al-portatil.md). El servidor llegeix un fitxer opcional, `deploy/proves/local/google.env`, i `arrenca.ps1` imprimeix les adreces de retorn que s'han de donar a Google. La guia té un apartat que explica com fer-ho. **No s'encén a producció.** Ho fa la **T-M01-57**.

### 5. PR #674

La #674 (regles del pla de la 111) es fusiona amb el sí del propietari.

## Regles del pla

- **Cap regla congelada (D1) no canvia.** Les dues respostes que toquen el pla són del 02, el 07 i el 08, fora de les seccions del 01, el 04, el 05a i el 05b (etiqueta `spec-fase1-v1`).
- **Una edició al lloc de cada regla, en una PR `risc:alt` a part que espera el sí del propietari:** la P-870 a la frase dels totals de la [RN-M08-02](../planning.md#M08-7-regles) (la que hi va afegir la #674), i les condicions del selector de la P-880 al text de l'autor d'`EnvironmentalPhoto` ([M02-6](../planning.md#M02-6-entitats)) i de `MediaAsset` ([M07-6](../planning.md#M07-6-entitats)), o a la [RN-M02-23](../planning.md#M02-7-regles).
- La P-876 no canvia cap regla.

## Conseqüències

- Tasques noves (estat, D1): T-M08-16 (carril A del pilot, P-870), T-M02-61 i T-M07-47 (PILOT, P-880), T-DX-205 (DISSENY, ja apuntada a `DX.md`) i T-M01-57 (Google al servidor de proves).
- Dubte nou en fer la vista de cerca: qui hi pot sortir ([P-895](pendents.md), irreversible; per defecte, totes les persones actives menys les tècniques). Bloqueja encendre el selector a producció.
- La P-876 es torna a mirar en preparar el nivell 1 o abans de donar el dashboard a cap rol nou.

## Font

Missatge escrit del propietari del 08/12/2026.
