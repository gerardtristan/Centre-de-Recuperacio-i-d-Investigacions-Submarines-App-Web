# Guia de la secretaria: llicències federatives

**Per a qui és:** la persona que fa la secretaria del club (i qui tingui el permís de tramitar llicències). **Estat:** esborrany, pendent de revisió [A validar: secretaria], posat al dia el 22/12/2026 amb els noms dels menús i dels botons tal com surten a la plataforma. El mòdul encara no és a producció. Les regles són a [`planning.md#M06-5-processos`](../planning.md#M06-5-processos) i [`#M06-7-regles`](../planning.md#M06-7-regles).

**Com es llegeix:** «Persones → Llicències» vol dir el grup «Persones» del menú de l'administració i, a dins, l'entrada «Llicències».

## 1. On és i qui ho fa
**On és:** «Persones → Llicències», amb les pestanyes «Llistat» i «Per confirmar». Només hi surten a qui les pot obrir.

| Què (configuració inicial) | Qui |
|---|---|
| Veure el llistat | Secretaria, Responsable de cursos i sortides, Tresorer, Administrador i President |
| Registrar la llicència que algú ja té | Secretaria, Responsable de cursos i sortides, Tresorer, Administrador i President |
| Tramitar, confirmar i cancel·lar | Secretaria, Administrador i President |
| Registrar un pagament a mà i fer una devolució | Tresorer i Administrador |
| Canviar els preus | Tresorer, Administrador i President |
| Passar els registres de la fitxa a llicències | Administrador |

L'administrador pot canviar aquests permisos.

**Encara no actiu:** els **cobraments reals**. El proveïdor de pagaments és de prova i no es mou cap diner.

## 2. El llistat
Una fila per llicència, per cognoms, amb l'estat que té **avui**:

| Estat | Què vol dir |
|---|---|
| Sol·licitada | La persona l'ha demanat; encara no està pagada. |
| Pagada | Pagada i pendent de tramitar a la federació. |
| Tramitada | L'has enviada a la federació; encara no l'ha confirmada. No és vigent. |
| Vigent | Confirmada per la federació i dins de les dates. |
| Per renovar | Vigent, però caduca aviat (d'inici, d'aquí a 60 dies o menys). |
| Vigent més endavant | Confirmada, però encara no ha començat (per exemple, la de l'any vinent). |
| Pendent de confirmar | No en sabem la data de caducitat. A la columna «Caduca» hi diu «Per confirmar» (punt 6). |
| Caducada | Ha passat la data de caducitat. |
| Cancel·lada | Cancel·lada amb motiu. |
| No tramitada a temps | Una llicència d'un dia que no es va tramitar abans del dia. |

**Filtres:** «Tipus», «Estat», «Categoria» i «Caduca d'aquí a». Tria'ls i prem «Filtra»; «Treu els filtres» torna a la llista sencera. La data de naixement i el document no surten mai al llistat.

## 3. Tramitar a la federació
1. A «Persones → Llicències», prem «Descarrega el fitxer per a la federació». El botó diu quantes n'hi ha de pagades.
2. El fitxer porta els cognoms, el nom, la data de naixement, el tipus, la categoria i la data d'inici. **El format és provisional** fins que la FECDAS digui quines columnes vol [A validar: secretaria]. Conté dades personals: envia'l només a la federació i esborra'l després.
3. Tramita-les a la web de la federació, fora de la plataforma.
4. Prem «Marca tramitada» a cada una. Una llicència anual comença el dia que la tramites; la de l'any vinent, l'1 de gener; la d'un dia, el dia triat.
5. Quan la federació la confirmi, prem «Vigent…», escriu el **número federatiu** (obligatori [A validar: secretaria]) i prem «Sí, deixa-la vigent». Si no cal esperar, ho pots fer directament des de «Pagada».

Quan una llicència és vigent, també surt a la fitxa del soci.

**Si algú paga al club:** el tresorer prem «Registra un pagament a mà» a la fila de la llicència.

## 4. Venciments i avisos
- La plataforma avisa el titular per correu **60, 30 i 7 dies** abans del venciment, una vegada cada cop. Si ja ha demanat la renovació, no rep més avisos. Les d'un dia no s'avisen.
- **Tu no reps un correu per llicència:** reps un resum, agrupat per data de venciment. Com que gairebé totes caduquen el 31 de desembre, al novembre i al desembre és normal que sigui llarg.
- Per veure-les, filtra per «Caduca d'aquí a».
- L'endemà del venciment, la llicència passa a «Caducada» sola.
- La de l'any vinent es pot demanar a partir de l'1 de desembre (d'inici). Es tramita quan la federació obre el període.

Els dies i les dates són a «Configuració → Ajustos», a «Ajustos de llicències».

## 5. Cancel·lar
Només una llicència sol·licitada, pagada o tramitada. Una de vigent no es cancel·la: es deixa caducar.
1. A la fila de la llicència, prem «Cancel·la…».
2. Escriu el motiu i prem «Sí, cancel·la la llicència».

Si encara no era pagada, el càrrec s'anul·la. Si ja ho era, el tresorer rep una **proposta de devolució** i decideix si la fa.

## 6. Llicències «pendents de confirmar»
Són les que no tenen data de caducitat confirmada, com les que venien de Cluber. Mentre hi són:
- no reben cap avís ni caduquen;
- **no compten com a vigents** per inscriure's a una activitat que demana llicència [A validar: secretaria].

**On és:** «Persones → Llicències», pestanya «Per confirmar». Tot és en una sola pàgina.

**Unes quantes de cop** (les d'any natural sense data):
1. Marca-les.
2. A «Caduquen el 31/12 de», tria l'any.
3. Prem «Confirma les llicències seleccionades». Si alguna no es pot confirmar, no se'n confirma cap.

**D'una en una:**
1. Prem «Confirma…» al costat de la llicència.
2. Comprova la data amb la federació. Si el titular ja l'ha escrit des de «La meva llicència», el camp ja la porta.
3. Prem «Confirma la caducitat».

**Els registres de la fitxa (Secretaria i Administrador):** a sota, «Registres de la fitxa que encara no són llicències» ensenya els que només són a la fitxa del soci. Es confirmen igual: «Confirma…» els que tenen la data que ha dit el soci, i «Confirma els registres seleccionats» la resta.

**Passar-los a llicències (Administrador, una sola vegada):**
1. A «Llistat», prem «Passa els registres de la fitxa a llicències» i mira quants n'hi ha de cada mena.
2. Escriu el motiu i prem «Sí, passa-les a llicències».
3. Si no era el que calia, a «Desfés l'últim pas» escriu el motiu i prem «Desfés el pas». Només es pot si cap d'aquestes llicències no ha canviat.

**Abans d'obrir les inscripcions de les activitats, confirma-les totes.**

## 7. «Ja en tinc una»
Si una persona ja té la llicència d'una altra banda, la registra ella mateixa a «La meva llicència», a l'apartat «Ja en tinc una», amb «Registra-la». Hi posa el número, el tipus i la data de caducitat. No es cobra ni es tramita.

**En nom d'una altra persona:**
1. A «Llistat», prem «Registra la llicència que algú ja té».
2. Escriu almenys 3 lletres del nom, o el número de soci, i tria la persona de la llista.
3. Omple el tipus, el número i la data de caducitat, i prem «Registra la llicència».

**Des de la fitxa d'un soci:** «Afegeix una llicència» obre el mateix formulari amb el soci ja posat, sense haver-lo de buscar. En desar tornes a la fitxa, i la llicència ja hi surt.

La llicència surt vigent al llistat i, si no dius res més, comença avui. Si la persona ja en té una del mateix tipus sense data, no se'n registra cap altra: posa la data a la que ja hi ha, a «Per confirmar».

## 8. La pàgina pública per a no socis
**Encara no actiu.** La pàgina és feta però apagada fins que la junta ho decideixi; mentrestant no existeix per a ningú de fora. També està apagada la llicència d'un dia.

Quan s'activi, hi haurà els preus de soci i de no soci i el botó «Demana-la». La persona omplirà el nom, els cognoms, el correu i la data de naixement, i premerà «Envia la sol·licitud». Rebrà al correu l'enllaç per pagar-la, i a tu et sortirà al llistat com a «Pagada». Només majors d'edat: un menor ha d'escriure a la secretaria.

## 9. Preus i tipus
**On és:** «Configuració → Tipus i preus de llicència» (Tresorer, Administrador i President). Un preu nou porta la data en què comença i una nota, i es desa amb «Desa el preu». Un tipus nou es fa amb «Crea el tipus». El preu d'una llicència ja demanada no canvia.

## 10. Què no fa la plataforma
- No envia res a la federació: el fitxer el puges tu.
- No desa el fitxer de la federació ni cap dada de salut.
