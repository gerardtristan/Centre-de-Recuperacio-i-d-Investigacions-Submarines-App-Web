# ENC-018 (e) · Els textos dels correus de despeses, marges, ajuts i facturació, editables

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 09:55 | dd403c04 | 25 unitàries noves i 1 e2e nova | [A comprovar] |

**En tres línies:** l'administrador ja pot canviar el text dels avisos del mòdul 09, amb la mateixa pantalla que els altres correus. Amb aquesta part s'acaba l'ENC-018: el propietari ha demanat les parts (c) i (e) (P-383 B, decisió 130). Els correus de compte i seguretat es queden al codi.

## Què s'ha fet
- 10 correus en 13 textos: una despesa sense factura, un document il·legible, un marge baix, un període reobert, un salt a la numeració de les factures, els recordatoris dels ajuts i els avisos del paquet de justificació.
- Cada app hi posa els seus, amb el seu `email_texts.py`. L'àrea és una de sola, «Textos dels correus: despeses, marges, ajuts i facturació» (`expenses/0013`), d'inici només de l'administrador.
- Les plantilles antigues s'han tret.

## Decisions i perquè
- **Una àrea i no quatre:** els avisos del mòdul els rep la mateixa gent i alguna app només en té un. Quatre àrees serien quatre permisos per a 13 textos.
- **Obligatori tot menys el nom de l'organisme:** la sol·licitud i la convocatòria ja diuen quin ajut és.
- **Un text per cas:** el paquet de justificació avisa de tres coses diferents i el requeriment, de dues.
- **Els avisos interns de socis, activitats, llicències, material i web no canvien:** la resposta no els inclou.

## Problemes trobats
- «El motiu és a la plataforma» o «Els motius són a la plataforma» depenia de quantes despeses quedaven fora. Ara el text diu «La plataforma en diu el motiu.», que val per a totes dues. És l'única frase que canvia.

## Com se sap que funciona
- Comparació de 15 casos d'abans (plantilles) i d'ara (textos): cap més diferència.
- `test_email_texts_enc018.py`: cada cas té un sol text, cada text té el seu ajust, sense una variable obligatòria no es desa i el text desat és el que surt.

## Evidències
- «Despeses fora del paquet», amb la vista prèvia: ![1280](captures/2026-12-23_0955_ENC-018e_despeses-fora-1280.png) ![390](captures/2026-12-23_0955_ENC-018e_despeses-fora-390.png)
  *23/12/2026 09:55 (Europa/Madrid) · local, dades inventades · commit dd403c04*

## Termes nous
- Cap.
