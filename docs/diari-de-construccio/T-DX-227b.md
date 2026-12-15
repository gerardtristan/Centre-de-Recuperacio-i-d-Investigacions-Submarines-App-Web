# T-DX-227b · Número de carnet i carnet físic, darrere d'un interruptor apagat

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 15/12/2026 17:10 | bca1f29c | 16 noves i 2 fitxers adaptats | [A comprovar] |

**En tres línies:** són els punts 3 a 7 de la [decisió 119](../decisions/119-carnet-nou-amb-numero-nou-i-carnet-fisic.md), tots darrere de `members.cards.physical_and_number_enabled`, que és apagat. Amb l'interruptor encès, el carnet mostra el número de carnet («504-2»). Si hi ha un preu, després del carnet digital el soci pot triar «També físic», que crea un càrrec puntual; la secretaria lliura el carnet quan està pagat.

## Què s'ha fet
- `apps/members/physical_cards.py`: el número de carnet, l'oferta (preu i termini), la comanda amb el seu càrrec, el subscriptor de `charge.paid` i el «lliurat», amb registre d'activitat.
- `core.Charge.Kind.CARD` («Carnet físic»). Les remeses només agafen quotes i `Payment.save` rebutja la domiciliació si el càrrec no és una quota, de manera que el carnet no es pot domiciliar.
- `PhysicalCardOrder` i quatre ajustos a `members/0029`: l'interruptor, el preu (0 cèntims, amb data d'entrada en vigor), el termini (30 dies) i el departament (buit vol dir «General»).
- Els permisos dels ajustos són al catàleg (AJ01-13 a 16) i les cel·les, a `core/0104`, amb el tipus de càrrec nou:
  - preu i departament: Tresorer i Administrador;
  - termini: Secretaria i Administrador;
  - interruptor: Administrador.
- Pantalles:
  - `/socis/carnet/fisic/`: «Només digital» o «També físic», amb el preu i el termini abans de confirmar;
  - el número de carnet a «El meu carnet»;
  - `/gestio/socis/carnets-fisics/`: les comandes pagades per lliurar, amb P21 i P4.

## Decisions i perquè
- **La comanda pagada la marca el 01.** Ho fa amb el seu subscriptor de `charge.paid`, sense tocar la tresoreria ni els pagaments.
- **Una comanda per carnet.** Si el soci perd el físic, demana un carnet nou (versió nova) i el torna a pagar (punt 5).
- **Sense entrada al menú.** No s'ha tocat `navigation.py`: la llista de la secretaria hi ha d'anar en una tasca del DISSENY.

## Com se sap que funciona
- `test_carnet_fisic_dx227b.py`:
  - interruptor apagat: no canvia res;
  - encès: el número, sense físic amb preu 0;
  - amb preu: la tria, el càrrec «carnet» (mai quota ni domiciliació), el departament de l'ajust, la comanda pagada en lliurar l'esdeveniment dues vegades, el «lliurat» de la secretaria i que només ho fa P21;
  - qui edita cada ajust.
- `test_route_permissions.py` (la matriu de rutes, amb la comanda i el carnet propi) i `test_settings_01.py` (els quatre ajustos nous, amb els seus valors inicials i qui els edita).
- Local, `night_a2`: `apps/core/tests` i `apps/members/tests` en verd (7718 abans de la ruta, 833 de la ruta i 270 després); e2e `test_carnet_079.py` i `test_carnet_3d.py`, 5 passades; ruff i `makemigrations --check` nets.

## Evidències
- Captura: `captures/2026-12-15_1710_T-DX-227b_fisic-1280.png`
  ![La tria del carnet físic, 1280 px](captures/2026-12-15_1710_T-DX-227b_fisic-1280.png)
  *15/12/2026 17:10 (Europa/Madrid) · local, dades inventades (seed_demo_data, soci 504; interruptor encès i preu inventat de 15 €) · commit 0393b648*
- Captura: `captures/2026-12-15_1710_T-DX-227b_carnet-390.png` (amb el número de carnet)
  ![El meu carnet amb el número de carnet, 390 px](captures/2026-12-15_1710_T-DX-227b_carnet-390.png)
  *15/12/2026 17:10 (Europa/Madrid) · local, dades inventades (seed_demo_data, soci 504) · commit 0393b648*
- Captura: `captures/2026-12-15_1710_T-DX-227b_comandes-1280.png` i `..._comandes-390.png` (secretaria)
  ![Carnets físics per lliurar, 1280 px](captures/2026-12-15_1710_T-DX-227b_comandes-1280.png)
  *15/12/2026 17:10 (Europa/Madrid) · local, dades inventades (seed_demo_data, soci 509) · commit 0393b648*
