# Lot I. Recursos de Moxen

**Què s'hi guanya:** que es notin. Els 38 recursos són al repositori, però 9 només surten en pantalles en construcció, 5 enlloc, i la resta han perdut el gest que els feia reconeixibles.
**Petició:** I1 · **Respostes:** 14 = A (estructura i gest) · **Depèn de:** cada recurs va amb la pantalla del seu lot; no hi ha cap PR que «posi recursos» sola.

<a id="enc-157"></a>
## ENC-157 · Estructura i gest · DISSENY · M la base, i S per recurs · `risc:mitja`

- **Què cal fer, un cop:**
  1. Canviar la regla D20 a [`design-system.md`](../../design-system.md): «Oleaje és l'única animació contínua. Un recurs pot tenir el seu **gest**: un moviment curt (fins a 600 ms), una sola vegada, que respon a una acció o ensenya un canvi. Amb `prefers-reduced-motion` no n'hi ha. Cap gest retarda una acció (decisió 134).»
  2. Una pantalla de comparació a «En construcció» (DX1): a l'esquerra, una captura de l'original; a la dreta, el nostre, funcionant.
- **Per a cada recurs:** la tasca no es tanca fins que el propietari l'ha vist a la comparació i ha dit que sí. Fins ara es comprovava que la peça hi fos, no que s'hi assemblés.

| Recurs | Gest | On | Lot |
|---|---|---|---|
| **Solapas** | La pestanya creix en obrir-se i les altres li fan lloc en arrossegar | Barra de pestanyes | H (ENC-155) |
| **Tramite** | La línia s'omple fins al pas nou | Homologació i intent de pagament | D (ENC-135) i G (ENC-131) |
| **Teletipo** | La fila activa llisca amb el teclat | Cerca global i llistats | H (ENC-153) |
| Recoveco | La secció s'obre amb el contingut que baixa | Seccions de les fitxes | A (ENC-119) |
| Parrilla | Els veïns s'aparten | Dreceres i blocs del dashboard | H (ENC-154) i B |
| Averia | La pregunta següent surt segons la resposta | Crear una activitat | E (ENC-142) |
| Camilla i Comanda | El resum s'omple a mesura que es tria | Inscripció presencial i material | E (ENC-144) i F (ENC-148) |
| Marcador | La xinxeta es clava | Fixar una pestanya | H (ENC-156) |
| Cartola | Les barres per antiguitat creixen un cop | Pagaments pendents | G |
| Probador, Expositor, Fototeca i Pregon | La vista prèvia canvia en triar | Editor de pàgines | J |

- **Els tres primers:** Solapas, Tramite i Teletipo, perquè són a les pantalles de cada dia. Es pot canviar ([P-1271](../../decisions/pendents.md)).
- **Fora d'abast:** Reasigna, Asueto i Solape (calendari) i Emisor i Antefirma (factures i signatures), que esperen les seves pantalles.
- **Límits:** cap codi carregat des de fora, cap dada personal al navegador, els colors i la lletra del C.R.I.S., i el contrast comprovat. Autentico i Emisor calculen al servidor.
- **Criteris d'acceptació:** (1) amb el moviment reduït, la pantalla fa el mateix sense moure's; (2) cap gest passa de 600 ms ni bloqueja un clic; (3) la comparació hi és per a cada recurs de la taula que es doni per fet; (4) el propietari els veu amb el compte d'administrador (DX1, ENC-130).
