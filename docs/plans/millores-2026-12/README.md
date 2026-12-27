# Millores de la plataforma: especificacions per lots

El propietari va revisar la plataforma pantalla per pantalla i en va demanar 40 millores. La recerca les va agrupar en deu lots, i el 26/12/2026 les va acceptar totes amb les recomanacions ([decisió 134](../../decisions/134-millores-de-la-plataforma-lots-a-a-j.md)). Aquí hi ha el que cal per programar-les: **60 encàrrecs**, de l'ENC-119 a l'ENC-178. De l'ENC-163 al 168 surten de les seves respostes del mateix dia al vespre, i de l'ENC-169 al 178, dels recursos de disseny nous que va triar.

| Lot | Què s'hi guanya | Encàrrecs |
|---|---|---|
| [A. Llistats, fitxes i enllaços](lot-a.md) | Buscar, filtrar i ordenar igual a tot arreu | 119 a 126, 163 i 169 |
| [B. Avisos i dashboard](lot-b.md) | Xifres exactes que porten al seu llistat | 127 a 129 i 173 |
| [G. Cobraments i tresoreria](lot-g.md) | Un intent de pagament que s'entén; l'administrador, tots els permisos | 130 a 132 |
| [D. Llicències i homologacions](lot-d.md) | Tipus d'una llista, documents i passos clars | 133 a 135 |
| [C. Persones: socis i usuaris](lot-c.md) | Qui no és soci té fitxa i compte | 136 a 141 |
| [E. Activitats, cursos i medi ambient](lot-e.md) | Cada cosa al seu lloc; fitxers, comentaris i dades pròpies | 142 a 147, 164 i 170 |
| [F. Material i tarifes](lot-f.md) | El cost surt del material, no d'una previsió | 148 a 152 |
| [H. Navegació i cerca global](lot-h.md) | Ctrl+K, inici i pestanyes | 153 a 156, 174 i 175 |
| [I. Recursos de Moxen](lot-i.md) | Que es notin, i les pantalles que els falten | 157, 165 a 168, 171 i 172 |
| [J. Editor de pàgines](lot-j.md) | Escriure sobre la pàgina | 158 a 162 i 176 a 178 |

## Regles per a tots els encàrrecs

1. Valen les [regles comunes dels encàrrecs](../../funcionalitats/encarrecs.md) i la definició de fet de `CLAUDE.md`.
2. **Les regles del pla es canvien a la PR del codi**, una sola vegada i al seu lloc, amb el text que dona l'encàrrec («text nou»). Si el codi demana una altra cosa, s'obre una pregunta i no s'inventa.
3. **Cap interruptor no s'encén a producció** ni es toquen diners o dades reals. Un ajust nou neix al seu apartat d'«Ajustos» amb el valor que diu l'encàrrec.
4. Els noms de permisos (P25, LC12), models, ajustos i fitxers són la proposta. Abans de crear-ne un, es comprova que el número encara és lliure. L'administrador neix amb tots els permisos editables nous (RN-RP-23).
5. Les imatges són propostes amb dades inventades: manen el text i el [sistema de disseny](../../design-system.md).
6. Una pantalla que canvia de lloc deixa l'adreça antiga funcionant.
7. Un encàrrec L es fa en les PR que diu, per no passar de 800 línies.

## Ordre

Fins a tres carrils alhora. Dins d'una onada, l'ordre és lliure si no es comparteixen fitxers. **Una sola migració oberta per app.**

| Onada | Encàrrecs | Per què aquí |
|---|---|---|
| 1 | 119, 163, 169, 130, 127, 128, 136, 133, 135, 125 | Es noten de seguida i no depenen de cap altre |
| 2 | 120, 121, 122, 123, 124, 126, 129, 131, 132, 145, 170, 174 | El patró de llistats, els enllaços, les dates i la barra del mòbil |
| 3 | 137, 138, 139, 141, 140, 134 | Persones i documents. El 141 toca CLAUDE.md i espera el sí del propietari |
| 4 | 142, 143, 144, 146, 147, 164, 165, 172 | Tipus d'activitat, medi ambient, calendari i «Com va» |
| 5 | 148, 149, 150, 151, 152 | Material, damunt dels tipus d'activitat |
| 6 | 153, 154, 155, 156 | Quan el menú i les pantalles ja són els definitius |
| 7 | 166, 167, 168, 171, 173, 175 | Pantalles noves que no bloquegen res; es poden avançar si un carril queda lliure |
| En paral·lel | 158 a 162 i 176 a 178 | Només toquen la web |
| Amb cada lot | 157 | La base, abans del primer recurs |

## Què espera una resposta

Cap no atura la feina: cada una té un valor per defecte ([pendents](../../decisions/pendents.md)).

| Pregunta | Qui | Mentrestant |
|---|---|---|
| P-1269. Els preus del material del club | Junta | Construït i apagat (ENC-151) |
| P-1272. En quins tràmits demana la federació la còpia del DNI | FECDAS, a través de la secretaria | Construït, i cap tipus de llicència marcat (ENC-134) |
| P-1291. Fins quan es corregeix un registre antic de llicència des de la fitxa | Secretaria i propietari | «Corregeix» es queda per als registres que encara no són a llicències (ENC-133) |
| P-1292. Apuntar a la fitxa una llicència caducada o sense número | Secretaria | No es pot: valen les regles de «Llicències» (ENC-133) |
