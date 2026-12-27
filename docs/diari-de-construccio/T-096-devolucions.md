# T-096 · El codi TOTP a cada devolució, i ningú no es torna els diners d'un càrrec propi

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 27/12/2026 09:04 | 52b74972 | 45 unitàries noves i 2 e2e ampliades | [A comprovar] |

**En tres línies:** tornar diners a algú demana ara un codi nou del mòbil de qui ho fa, just abans de fer-ho. Amb un codi incorrecte, caducat o ja fet servir, no es torna res. I ningú no pot resoldre una devolució d'un càrrec seu: ho ha de fer un altre compte.

## Què s'ha fet
- **El codi.** El demanen «Sí, torna els diners» (d'un pagament) i «Fes la devolució» (d'una proposta d'activitat o de llicència, o d'una devolució pendent). És el mateix camp i la mateixa comprovació que en canviar permisos. Detall: [P-M05b-G, pas 1](../planning.md#M05b-5-processos).
- **El càrrec propi.** Tornar, descartar i anul·lar un càrrec propi es rebutja a tots els camins, també des d'activitats i llicències, i l'intent queda al registre d'activitat.
- **Textos que ja no eren certs** des que l'administrador té aquests permisos: qui pot veure la foto d'una titulació, qui registra un pagament a mà i cinc guies.

## Decisions i perquè
- **El codi, un sol cop i a la pantalla que torna els diners** ([096](../decisions/096-totp-a-les-devolucions.md)). Cancel·lar una inscripció o una llicència només crea una proposta, i no el demana. Descartar i anul·lar un càrrec no tornen diners, i tampoc.
- **Al resum, no al primer pas.** «Torna els diners» té dos passos. El codi s'escriu al segon, amb l'import i el motiu que ja venien del primer: així no caduca pel camí ni viatja amagat a la pàgina.
- **El motiu i el càrrec propi es miren abans que el codi.** Un formulari que no es pot acceptar no el gasta.
- **El càrrec propi és un dubte de diners** ([P-1274](../decisions/pendents.md)): s'ha construït l'opció més conservadora. Si només hi ha una persona amb el permís, la seva devolució l'ha de fer un altre compte.

## Problemes trobats
- La regla és del 17/11/2026, i les pantalles, del 20/12/2026: es van fer sense el codi. Primer es va escriure la prova que ho reprodueix.
- L'any de dades inventades va parar: el tresorer de mentida es tornava una inscripció seva. Ara la hi torna l'administrador de mentida.
- Anul·lar un càrrec propi ja es rebutjava, però dins d'una transacció i sense deixar rastre. Ara la comprovació va abans.

- **Doble clic** (trobat a la revisió de la PR): la devolució es feia un sol cop, però el segon enviament deia «Codi incorrecte» i comptava com a intent fallit. Ara, si aquella devolució ja és feta, el segon rep el mateix missatge d'èxit; si encara s'està fent, s'espera que acabi.

## Com se sap que funciona
- `test_refund_totp_096.py`: els quatre camins que tornen diners, amb el codi correcte, incorrecte, buit, absent, caducat i ja fet servir. Compara tots els registres abans i després, i compta les crides al proveïdor.
- El mateix fitxer: el límit d'intents, i nou crides de servei sobre un càrrec propi i sobre el d'una altra persona.
- El doble clic: als quatre camins, amb el mateix codi i la mateixa clau, hi ha una devolució, una crida al proveïdor i cap intent fallit. També amb el segon clic mentre el proveïdor encara respon.
- Només amb el proveïdor fals. No s'encén res a producció.

## Evidències
- ![«Revisa una devolució» amb el codi incorrecte, 1280 px](captures/2026-12-27_0856_T-096_codi-incorrecte-1280.png)
  *27/12/2026 08:56 (Europa/Madrid) · local, dades inventades de la prova al navegador · commit 52b74972*
- ![«Revisa una devolució» amb el codi incorrecte, 390 px](captures/2026-12-27_0856_T-096_codi-incorrecte-390.png)
  *27/12/2026 08:56 (Europa/Madrid) · local, dades inventades de la prova al navegador · commit 52b74972*
- ![«Torna els diners»: el resum i el codi, 1280 px](captures/2026-12-27_0856_T-096_confirma-1280.png)
  *27/12/2026 08:56 (Europa/Madrid) · local, dades inventades de la prova al navegador · commit 52b74972*
- ![«Torna els diners»: el resum i el codi, 390 px](captures/2026-12-27_0856_T-096_confirma-390.png)
  *27/12/2026 08:56 (Europa/Madrid) · local, dades inventades de la prova al navegador · commit 52b74972*
- Sortida de proves · commit 52b74972 · executada el 27/12/2026 en local (PostgreSQL 16):
  ```
  # unitàries: la prova nova, les de devolucions, els permisos i els noms del registre
  977 passed
  # al navegador: els fitxers que toquen les pantalles canviades
  23 passed
  15 passed
  ```

## Termes nous
Cap.
