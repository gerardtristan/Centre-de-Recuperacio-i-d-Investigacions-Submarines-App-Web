# Guia del responsable de material

**Per a qui és:** el responsable de material (i qui l'ajuda: responsable de cursos i sortides, instructors). **Estat:** esborrany [A validar: responsable de material], posat al dia el 29/12/2026 amb els noms dels menús i dels botons tal com surten a la plataforma. Les regles són al [pla, secció M03](../planning.md#M03-5-processos) i a les [regles de negoci](../planning.md#M03-7-regles).

**Com es llegeix:** «Material → Inventari» vol dir el grup «Material» del menú de l'administració i, a dins, l'entrada «Inventari». El menú només t'ensenya el que el teu rol pot obrir. Els exemples són inventats.

## 1. Què fa la plataforma amb el material
- Porta l'**inventari** de les peces del club (codi, tipus, talla o litres, propera revisió) i el seu historial.
- Guarda els **centres de busseig** i les seves **tarifes**. Canviar un preu en crea una versió nova: el que ja s'ha assignat conserva el preu antic.
- Pregunta als participants, en inscriure's, **què porten i què necessiten**.
- Ajuda a **assignar** a cada participant una peça del club, un lloguer o el seu propi material, a **lliurar-lo** i a **recollir-lo**.
- Calcula el **cost del material** de cada activitat, per al marge que fa el tresorer.

Cap pantalla del material mostra dades de contacte dels participants.

### Qui ho fa (configuració inicial)
| Què | Qui |
|---|---|
| Inventari, assignar, lliurar, recollir, revisions i llistes de material | Responsable de material, Responsable de cursos i sortides, Tresorer, Administrador i President |
| Assignar, lliurar i recollir a les seves sessions | Instructor |
| Centres, tarifes i tipus de material | Responsable de material, Tresorer, Administrador i President (el Responsable de cursos i sortides només ho veu) |
| Carregar l'inventari des d'un fitxer | Responsable de material i Administrador |
| Cost d'ús | El canvia el Tresorer; el veuen també el Responsable de material i l'Administrador |

L'administrador pot canviar aquests permisos.

## 2. Tipus, inventari i estats
**Tipus de material:** «Material → Catàleg de material». N'hi ha 14 d'inicials (aletes, màscara, neoprè, jaquet, regulador, ampolla…).
1. Per afegir-ne un, ves a «Un tipus nou»: nom, mida (talla, litres o cap) i si «Cal revisió periòdica». Prem «Afegeix el tipus».
2. Per canviar-lo, prem «Canvia» i després «Desa els canvis». La mida no es pot canviar si el tipus ja es fa servir.
3. Un tipus no s'esborra: treu la marca «Actiu». Deixa de demanar-se a les inscripcions noves i les peces que ja hi ha es conserven.

**Donar d'alta una peça:** «Material → Inventari» i «Peça nova».
1. Tria el tipus i omple la talla, els litres o la propera revisió, si el tipus ho demana.
2. Deixa el codi en blanc si vols que la plataforma hi posi el següent.
3. Prem «Afegeix la peça».

**La fitxa d'una peça** s'obre amb «Fitxa». Hi pots fer «Desa les dades», «Posa-la en revisió», «Torna-la a disponible» i «Dona de baixa», amb el motiu. A sota hi ha l'«Historial».

**Estats:** «Disponible», «En ús» (algú la té i encara no l'ha tornat), «En revisió» i «Donada de baixa». Una peça donada de baixa no torna.

## 3. Centres i tarifes
**On és:** «Material → Centres de busseig».
1. Per afegir un centre, ves a «Un centre nou» i prem «Afegeix el centre».
2. Obre la seva fitxa. A l'última fila de «Tarifes vigents», tria el tipus de material i posa-hi el preu de cost (el que cobra el centre), el preu per al soci i, si cal, el preu per al no soci. Si aquest últim és buit, el no soci paga el de soci [A validar: junta].
3. Posa-hi «Vigent des del» (avui o més endavant) i el motiu, i prem «Desa la fila». S'avisa el tresorer i la junta.
4. Si el centre ja no lloga aquell material, ves a «Retirar una línia» i prem «Retira la línia».
5. Si ja no hi treballeu, prem «Desactiva el centre». No surt a les assignacions noves. Es pot desfer amb «Torna'l a activar».

El **centre habitual** de cada lloc de sortida es tria a la fitxa del lloc («Activitats → Llocs»). És el que la plataforma proposa.

## 4. Llistes de material
Són el que el formulari d'inscripció pregunta i el que serveix per calcular el cost de material previst. Cada material d'una llista és **obligatori** (la inscripció no acaba sense dir si es porta o es necessita) o **opcional** (només es demana si es vol).

**On és:** «Material → Llistes de material».
1. **Fer-ne una:** prem «Llista nova». Una llista pot partir d'una altra: en rep tots els materials i els canvis.
2. **Omplir-la:** prem «Afegeix material», tria el tipus, la quantitat i si és obligatori, i prem «Desa la llista».
3. **Dir a quines activitats es posa sola:** a «Quina llista té cada activitat nova», tria-la per a cada fitxa del catàleg o tipus d'activitat i prem «Desa les llistes per defecte». D'inici, «Busseig» es posa sola als tipus d'activitat de busseig [A validar: responsable de material].
4. **Deixar-la de fer servir:** prem «Arxiva la llista». Qui ja la té la conserva, però no es pot tornar a triar.
5. **Per a una activitat concreta:** des de la fitxa de l'activitat, amb «Llista de material», o a «Properes activitats». Si canvies el tipus d'una activitat, un avís diu si el material ha canviat o s'ha conservat.

Una activitat copia la llista quan es crea: un canvi a la llista no toca les que ja hi són.

El canvi només compta per a les inscripcions noves: qui ja s'havia inscrit conserva el que va respondre. Una activitat feta o cancel·lada no es pot canviar.

## 5. Abans de l'activitat: necessitats i assignació
**Necessitats.** En inscriure's, cada participant diu per a cada peça si porta la seva o la necessita, i la talla o els litres. També ho diu qui va a la llista d'espera. Ho pot canviar des de «Les meves activitats» fins a uns dies abans (d'inici, 2; es canvia als ajustos). Després ho canvies tu, a la mateixa casella on assignes, amb «Canvia el que va demanar».

**Assignar.** Només a inscripcions confirmades.
1. Ves a «Material → Material dels participants» i obre l'activitat, o obre la pestanya «Material» de l'activitat. Hi ha una graella: una fila per participant i una columna per material.
2. Obre la casella d'un participant i, a «Assigna el material», tria d'on surt:
   - **Del club:** tria la peça. Només hi surten les disponibles aquells dies i amb la revisió vigent. Una peça no pot estar a dues activitats alhora, i una que ja has lliurat no és lliure fins que s'acaben els seus dies, encara que la lliuris abans d'hora.
   - **Llogat:** tria el tipus de material i el centre. Si el deixes buit, és el centre habitual. El centre ha de tenir una tarifa vigent d'aquell material.
   - **Propi:** queda apuntat que el porta.
3. Prem «Assigna».

**Tots alhora:** «Els que falten, del centre de l'activitat» i «Assigna peces del club per talla» diuen abans què faran. Si una línia falla, no se'n desa cap.

**Si canvien les dates** de l'activitat o el dia d'una sessió, les peces del club assignades passen soles als dies nous, també les ja lliurades, amb el cost recalculat. Si una peça ja és en una altra activitat aquells dies (o abans, si ja l'havies lliurat), el canvi de dates es fa igual i, en desar, surt un avís. Si encara no s'havia lliurat, queda marcada en vermell: cal assignar-ne una altra. Si ja s'havia lliurat, conserva els dies vells i continua sortint a «Material no retornat a temps»: recull-la i assigna'n una altra. El material llogat també passa als dies nous, però el cost i el preu no canvien: l'avís diu quants lloguers has de revisar amb el centre.

**Un lloguer d'última hora:** escriu a «Cost del centre» el que ha cobrat el centre. Si ho deixes en blanc, val el cost de la tarifa.

**Llista de lloguer** (per enviar al centre):
1. Al material de l'activitat, obre «Llista de lloguer» i prem «Genera la llista» del centre.
2. «Imprimeix» o «Descarrega el CSV», i envia-la pel canal del club. Porta una referència per participant (número d'inscripció i inicials), mai el nom ni el contacte [A validar: junta].
3. Prem «Marca-la enviada».

Si l'activitat es cancel·la quan la llista ja s'havia enviat, hi surt la marca «Avisa el centre». Avisa'l tu: la plataforma no li escriu.

**Costos i preus** (per canviar-los només en aquesta activitat; cal poder veure els costos i els preus): a la pestanya «Material», prem «Costos i preus». Hi ha una fila per tipus i origen, i «Un a un» per a cada participant.
1. Escriu el cost, el preu o tots dos. Un camp en blanc vol dir que no tots tenen el mateix import; si el deixes així, no canvia.
2. Si l'import no és el de la tarifa o el del cost d'ús, escriu el motiu. Si el preu és més baix que el cost, la plataforma t'ho diu i has de prémer «Desa igualment».
3. El que ja és pagat no es canvia aquí: ho porta el tresorer.
4. En un curs, el material del club va inclòs al preu: només se'n canvia el cost.

El cost nou és el que compta al marge, en lloc de l'estimat. El llogat el canvia qui edita les tarifes dels centres; el del club, qui edita el cost d'ús.

**Encara no actiu:** cobrar al participant el lloguer o el material del club. La funció és feta però apagada, fins que la junta decideixi si el participant el paga a part i n'aprovi els preus. Quan s'encengui, un preu que pugi després d'assignar el material l'haurà d'acceptar el participant, des del seu espai o amb l'enllaç del correu. Fins que no ho faci, valdrà el d'abans; si no el vol, el material es treu sol de la seva llista. A qui ja té el material, no se li pot pujar.

## 6. El dia de l'activitat i després
**On és:** «Material → Material dels participants» i l'activitat. L'instructor hi veu les seves.
1. **Lliurar:** prem «Lliura» a cada peça. Si és abans d'hora i mentrestant la peça és d'algú altre, la plataforma no ho deixa fer. Qui la necessita per a dues activitats o dues classes la pot recollir un sol cop: prem «Lliura» a totes dues.
2. **Recollir:** prem «Retorna» si torna a estar bé, o «Retorna i posa-la en revisió» si cal mirar-la (no es podrà assignar fins que en torni).
3. **El que no s'ha fet servir** (per exemple, d'algú que no ha vingut): prem «No s'ha fet servir». No compta al cost i no es pot desfer. Si era del club i tenia un càrrec, s'anul·la; si ja era pagat, el tresorer en rep la proposta de devolució. El llogat es cobra igualment.

**Una peça marcada en vermell no es pot lliurar:** és de baixa, en revisió, amb la revisió vençuda abans de l'últim dia o, si han canviat les dates, en una altra activitat aquells dies. A la llista, l'activitat diu «Material que no es pot lliurar». Assigna una altra peça al participant i, a la marcada, prem «No s'ha fet servir». Si era en revisió i torna bé, ja la podràs lliurar.

A dalt de «Material dels participants», «Material no retornat a temps» ensenya el que fa dies que hauria d'haver tornat (d'inici, 7 dies).

**El cost** es calcula sol: cost d'ús del material del club més el dels lloguers. Quan el tresorer registra la factura del centre, la factura substitueix l'estimació (mai totes dues).

**Material pendent.** Si hi ha peces per recollir, algú que necessita material i no té totes les unitats, o una llista de lloguer sense enviar, el tresorer no pot tancar l'activitat. Si a algú no li cal el que li falta, obre la seva casella i prem «No li cal res més». Si després demana una altra cosa, la marca desapareix.

**Cancel·lacions.** Si es cancel·la una inscripció, l'activitat o una sessió, el seu material que només estava previst queda lliure sol. El que ja s'havia lliurat s'ha de recollir; si tenia un càrrec sense pagar, el tresorer el pot anul·lar a «Devolucions», amb un motiu.

## 7. Revisions
**On és:** «Material → Revisions». A «Peces que vencen» hi ha les que tenen la revisió dins dels dies de l'ajust (d'inici, 30 [A validar: junta]) i les vençudes.
1. A «Programa una revisió», tria la peça, el tipus de revisió, la data prevista i qui la fa. Prem «Programa la revisió».
2. Quan l'enviïs, obre la revisió i prem «Marca-la enviada». La peça passa a «En revisió».
3. Quan torni, omple la data, el resultat, el cost i la propera revisió, i prem «Tanca la revisió». Si és «Correcta», la peça torna a estar disponible. Si és «Fallida», queda donada de baixa i surt marcada a les activitats on ja era assignada.

**Avís diari:** cada matí, si hi ha peces a prop de la revisió o vençudes, t'arriba un correu (cal que el teu compte tingui un correu de notificació) i un avís a «Avisos», a dalt del menú.

## 8. Informes
**On és:** «Material → Informes». Cada bloc surt només si el teu rol el pot veure.
- **Material més usat:** tria les dates a «Des del» i «Fins al» i prem «Mostra». «Descarrega el CSV» baixa la mateixa taula.
- **Revisions properes:** les peces amb la revisió a prop o vençuda.
- **Cost de material per activitat:** tria l'activitat. Hi ha el cost d'ús, el cost i el preu dels lloguers i el cost per participant, pel número d'inscripció i sense noms.

«Imprimeix» obre la impressió del navegador, que també ho pot desar com a PDF.

## 9. Càrrega inicial de l'inventari
**On és:** «Material → Inventari» i «Carrega l'inventari des d'un fitxer». Mentre fem proves, només amb dades inventades.
1. Prem «Baixa la plantilla buida» i omple-la amb el full de càlcul: una fila per peça, fins a 2.000. Desa-la com a CSV.
2. Tria-la a «Fitxer de l'inventari (CSV)» i prem «Previsualitza». Encara no s'ha desat res.
3. Mira el resultat de cada fila: nova, ja hi és (no es toca) o amb error. Si n'hi ha amb error, corregeix el fitxer i torna-hi. O marca que vols excloure-les i, un cop corregides, puja-les en un fitxer a part.
4. Prem «Confirma la càrrega», o «Cancel·la» per deixar-ho córrer.

El cost de compra i les notes no van al fitxer: s'omplen a la fitxa de cada peça.

**Desfer una càrrega:** a la llista de càrregues de la mateixa pàgina, escriu el «Motiu per desfer-la» i prem «Desfés». Només es pot mentre cap de les seves peces no s'hagi assignat, revisat ni canviat.

## 10. Cost i preu d'ús del material del club
**On és:** «Material → Catàleg de material», a «Un cost o un preu nou». El cost és el que costa al club cada dia que es fa servir una peça seva (d'inici, 0). El preu és el que en pagaria el participant cada dia, de soci i de no soci.

Els canvia el tresorer:
1. Tria el tipus i escriu el «Cost per dia», els dos preus, o tot alhora. El que deixis en blanc no canvia.
2. Posa-hi «Vigent des del» (avui o més endavant) i el «Motiu del canvi».
3. Prem «Desa el canvi». No toca les assignacions ja fetes.

- **«Sense preu»** vol dir que encara no se n'ha decidit cap. **«Gratuït»** (0,00 €) vol dir que s'ha decidit que no costa res. En cap dels dos casos es cobra.
- **«Treu-li el preu»** torna a deixar el tipus sense preu, a partir de la data que hi posis.
- Mentre els càrrecs al participant són apagats, aquests preus no es cobren ni els veu cap participant.
