# Guia del tresorer: despeses, marges, tancaments i factures

**Per a qui és:** el tresorer (i l'administrador, per a la reobertura dels períodes). **Estat:** esborrany [A validar: tresorer], posat al dia el 22/12/2026 amb els noms dels menús i dels botons tal com surten a la plataforma. Les regles són al [pla, secció M09](../planning.md#M09-5-processos) i a les [regles de negoci](../planning.md#M09-7-regles). Per a quotes, cobraments i conciliació, vegeu la [guia de la tresoreria](guia-tresoreria.md); per als ajuts, la [guia d'ajuts](guia-ajuts.md).

**Com es llegeix:** «Despeses i ajuts → Despeses» vol dir el grup «Despeses i ajuts» del menú de l'administració i, a dins, l'entrada «Despeses». El menú només t'ensenya el que el teu rol pot obrir. Els exemples són inventats.

## 1. La idea
El **marge d'una activitat** és el que queda dels ingressos després de les despeses i del cost del material: *inscripcions + altres ingressos directes − costos directes − cost de material*. Cap moviment no s'esborra: una correcció és una anul·lació amb motiu i un registre nou.

### Qui ho fa (configuració inicial)
| Què | Qui |
|---|---|
| Registrar i corregir una despesa | Tresorer, Administrador i President |
| Pagar-la, anul·lar-la, repartir-la; altres ingressos, voluntariat, proveïdors i categories | Tresorer i Administrador |
| Costos previstos | Responsable de cursos i sortides (les seves activitats), Tresorer i Administrador |
| Tancar una activitat o un període | Tresorer i Administrador |
| Reobrir un període | Només l'Administrador |
| Obrir les factures i els comprovants | Només el Tresorer i la Junta |
| Informe per departament | Tresorer, Administrador i Junta |

L'administrador pot canviar aquests permisos.

## 2. Despeses
**On és:** «Despeses i ajuts → Despeses», amb les pestanyes «Llistat», «Nova» i «Sense factura».

**Abans de la primera despesa:** cal un proveïdor. Ves a «Despeses i ajuts → Proveïdors i categories» i prem «Crea el proveïdor» o «Crea la categoria». El que ja no es fa servir es desactiva, no s'esborra. La categoria del lloguer de material porta una marca pròpia: la factura del centre substitueix el cost estimat del lloguer (mai totes dues).

**Registrar una despesa** (també des del mòbil)
1. Obre la pestanya «Nova».
2. Omple el proveïdor, la data de la factura, la categoria, la descripció, l'import i el departament. El número de factura, l'IVA i el centre de cost, si en té.
3. Prem «Registra la despesa».

**Adjuntar la factura i el comprovant**
1. Obre la pestanya «Sense factura» i prem la descripció de la despesa. O, des de la fitxa de la despesa, «Documents».
2. Tria el fitxer (PDF, JPG o PNG; al mòbil, també una foto) i prem «Desa el document». Fins que no ho prems, no s'envia res.
3. Si has fet una foto, esborra-la després de la galeria del telèfon.

El fitxer queda xifrat. Només l'obren el tresorer i la junta, amb «Obre el document»; ni l'administrador ni qui l'ha pujat. Mentre falta la factura, no es pot tancar el període.

**Revisar els documents (tresorer)**
- **No es llegeix:** escriu el «Motiu, si no es llegeix» i prem «Marca'l com a il·legible». Qui l'havia pujat rep un avís i l'ha de pujar de nou.
- **Hi surt el compte d'un soci o d'una altra persona:** puja una còpia on no es vegi, a «Còpia amb l'IBAN tapat», i prem «Desa la còpia».
- **Només hi surt el compte del club o d'una empresa:** prem «No cal: no porta dades bancàries de cap persona».

**Pagar, corregir o anul·lar:** a la pestanya «Llistat», prem la descripció de la despesa.
- **Pagar:** tria el compte i la data, que no pot ser futura, i prem «Paga la despesa». Es crea la sortida a la tresoreria. No envia cap transferència: fes-la al banc.
- **Corregir:** «Corregeix» i «Desa els canvis». Només mentre és «Per pagar».
- **Anul·lar:** escriu el motiu i prem «Anul·la la despesa». Una de pagada s'anul·la amb un contramoviment. Després, «Registra'n una de nova amb aquestes dades» t'estalvia tornar-la a escriure.

## 3. Repartir una despesa entre activitats
Per exemple, l'embarcació de dues sortides.
1. A la fitxa de la despesa, prem «Reparteix entre activitats».
2. Tria les activitats i el criteri: «Per participants» (els que van venir; si no s'ha passat llista, els confirmats [A validar: tresorer]), «A parts iguals» o «A mà». Prem «Proposa els imports».
3. Revisa els imports i prem «Desa el repartiment».

La suma no pot passar de l'import. El que no es reparteix queda al departament. Tornar-ho a fer substitueix el repartiment anterior, excepte si una de les activitats ja és tancada.

## 4. Altres ingressos i hores de voluntariat
**Patrocinis, donatius i altres:** «Despeses i ajuts → Altres ingressos». Omple el tipus, qui el paga, l'import, el compte, la data i el departament, i prem «Registra l'ingrés». Es crea el moviment a la tresoreria. Per corregir-lo, «Anul·la…» i torna'l a registrar.

**Un ajut** no es registra aquí, sinó des de la seva sol·licitud ([guia d'ajuts](guia-ajuts.md)). No va mai a cap activitat: compta al departament.

**Hores de voluntariat:** «Despeses i ajuts → Hores de voluntariat». Posa-hi la data, les hores, la funció i el departament, i prem «Registra les hores». Mai el nom de qui hi ha anat. No es valoren en euros.

## 5. Costos previstos i marge previst
**On és:** a la fitxa de l'activitat («Activitats → Cursos i sortides»), el botó «Marge de l'activitat».
1. A «Costos previstos», tria la categoria (embarcació, aire…) i l'import, i prem «Desa el cost previst».
2. A dalt, «Marge previst» es calcula de nou: inscripcions vives, altres ingressos, costos i material.

Un cost previst només compta mentre la categoria no té costos reals.

**Avís de marge baix:** si el marge previst queda per sota del llindar (d'inici, 0 € [A validar: junta]), el responsable de l'activitat i el tresorer reben un correu i un avís a «Avisos», a dalt del menú.

## 6. Tancar una activitat
**On és:** la mateixa pantalla, a «Tancament econòmic», quan l'activitat ja s'ha fet.
1. Si hi diu «Encara no es pot tancar», mira'n els motius: inscripcions sense pagar, devolucions per fer, material pendent o despeses sense factura.
2. Quan no en queda cap, prem «Tanca l'activitat». No es pot tornar a obrir des d'aquí.

El marge real queda **congelat**. Un moviment que arriba després (per exemple, una devolució tardana) no el canvia: surt a «Ajustos posteriors» i compta al període on entra.

## 7. Informes
**On és:** «Despeses i ajuts → Informe per departament».
1. Tria el departament, les dates i com s'agrupen els marges (per activitat, subtipus o projecte).
2. Prem «Mostra l'informe». Hi ha els marges de les activitats tancades, les despeses sense activitat, els ajuts i els altres ingressos.
3. Per activitat, el nom de cada una obre el seu marge. La junta hi entra d'aquí, només per consultar.
4. «Descarrega el CSV» en baixa la taula. Els imports hi són en cèntims.

## 8. Períodes
**On és:** «Despeses i ajuts → Tancament de períodes». Cada període dura un mes, d'inici [A validar: tresorer].

**Crear-lo:** el primer cop, tria la data a «Comença el» i prem «Crea el període següent». Els següents comencen l'endemà de l'anterior, amb el mateix botó.

**Tancar-lo**
1. Mira la llista de control: línies del banc sense conciliar, activitats fetes sense tancar, despeses sense factura o sense conciliar i factures fallides.
2. Resol cada element o escriu el motiu per portar-lo al període següent [A validar: tresorer]. Allà tornarà a sortir fins que es resolgui.
3. Prem «Tanca el període».

Amb el període tancat, no s'hi pot registrar cap despesa, ingrés ni anul·lació amb data d'aquells dies.

**Reobrir-lo (Administrador):** només el darrer període tancat i només per corregir un error de la feina del període. Escriu el «Motiu de la reobertura» i prem «Reobre el període». El tresorer i la junta en reben un correu.

## 9. Factures
**Encara no actiu.** La facturació va amb un servei homologat (Verifactu) que el club encara no ha triat. Fins llavors no s'emet cap factura i les pantalles per fer-ne a mà no surten al menú.

Quan s'activi, cada cobrament dels tipus triats tindrà la seva factura, i cada devolució, la rectificativa. El soci les trobarà a «Les meves factures», a la seva àrea, i les baixarà amb «Descarrega».

## 10. Què encara no fa la plataforma
- Trobar sola un IBAN dins d'un document: cal mirar-ho i pujar la còpia tapada a mà.
- Pagar al banc: la plataforma apunta el pagament, no el fa.
- Emetre factures (punt 9).
- Recalcular el marge d'una activitat ja tancada quan es reobre el període: encara no hi ha cap pantalla [A validar: tresorer, si la vol].
