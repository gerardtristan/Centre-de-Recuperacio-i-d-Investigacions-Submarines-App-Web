# MAN-91 · «Per fer ara» per a cursos, instructors, material, comunicació i Història

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 02/01/2027 18:08 | 91fccb88b, 8a210dcae, c45da3425 | 8.543 unitàries i 12 de navegador, en local | [A comprovar] |
| 02/01/2027 21:28 (retocs) | 6c3a52364, d9ed9d01a | 1.312 unitàries, 21 de navegador i la demostració sencera a 04/01/2027, en local | [A comprovar] |

**En tres línies:** el responsable de cursos, el de material, el de comunicació, els instructors i el Departament d'Història ja tenen a l'Inici la llista del que els toca fer. Cada línia diu quants casos hi ha i obre la pantalla ja filtrada. Si no hi ha res, ho diu.

## Què s'ha fet
- **Cursos i sortides:** inscripcions per revisar, places lliures amb gent en espera, sessions sense prou instructors, reforços per programar, activitats acabades sense tancar o sense resultats ambientals i baixes demanades.
- **Instructor,** només de les seves sessions: les dels propers dies, les llistes per passar, les avaluacions per posar i les sessions de què no ha dit si pot.
- **Material:** revisions vençudes o a punt de vèncer, material sense tornar, activitats amb material per preparar i peces en revisió.
- **Comunicació:** pàgines i notícies per publicar, butlletins per enviar i publicacions programades. Els missatges de contacte només hi surten si el rol té aquell permís.
- **Història:** les pàgines que té assignades i que són per publicar.
- **Filtres nous** a les pantalles que ja hi havia, també a mà: «Per atendre» a Cursos i a Activitats, l'estat a l'inventari, «Només les que vencen aviat» a les revisions i els esborranys a la web.
- **Un ajust nou** (VC-99): fins a quants dies una sessió o una activitat és «propera». Comença en 14.

Encàrrec [ENC-184](../funcionalitats/encarrecs.md), fitxa [MAN-91](../funcionalitats/mancances.md#man-91) i regles del [pla](../planning.md#valors-configurables).

## Decisions i perquè
- **La xifra és el nombre de files de la llista que s'obre.** Per això diu «2 cursos amb inscripcions per revisar» i no quantes inscripcions. Cursos i activitats són dues línies, perquè són dos llistats.
- **«En espera» també compta amb les inscripcions tancades:** aleshores la plaça no s'ofereix sola a ningú, i és quan cal que algú ho miri.
- **Història no hi té les seves activitats.** El rol no pot obrir cap pantalla de gestió d'activitats (RN-44), i una línia que no s'obre enganya. És la pregunta P-1426.

## Problemes trobats
Una pàgina amb un bloc compartit sortia sempre «Amb canvis sense publicar», encara que s'acabés de publicar. La versió publicada apunta quina versió del compartit porta, i l'esborrany no. Ara es comparen amb la mateixa regla. A la demostració en sortien 5 de més.

Una revisió independent ha trobat sis coses més, i cada arreglo té la seva prova:
- **La llista d'una sortida donava «no trobat».** Una sortida té una sola llista, la de l'activitat, i no una per sessió. Ara l'enllaç hi porta, també des del calendari de l'instructor i de «Passar llista», i la línia desapareix quan la llista és passada.
- **Qui és instructor i responsable de cursos** veia a «llistes per passar» les de tothom. Ara hi ha només les seves; les de tothom continuen al botó «Sessions passades sense llista».
- **Una sessió en curs** no sortia enlloc. Ara és «propera» fins que acaba.
- **Una pàgina programada** sortia a dues línies. Ara només compta a «programades».
- **Les revisions del material,** amb el filtre «Només les vençudes», ensenyaven a sota totes les revisions obertes. Ara només hi ha les peces.
- **Els permisos del material** es llegien un cop per activitat. Ara, un sol cop.

La línia dels missatges de contacte, que ja tenia la secretaria, obria la safata sencera: deia 3 i en sortien 9. Ara obre només els nous.

## Com se sap que funciona
Una prova per línia compara la xifra amb les files de la pantalla que obre, amb casos que no hi han de comptar: `test_cua_per_perfil_man91.py` i `test_cua_material_i_web_man91.py`. Al navegador, `test_inici_per_perfil_man91.py`. I, a la demostració, una comprovació nova obre la llista de cada línia i en compta les files. Dues línies del responsable de cursos no hi tenen cas, i la prova diu per què: les homologacions, que són de la secretaria, i les sortides sense prou instructors, perquè cap sortida de la demostració no té sessions.

## Captures
![L'Inici del responsable de cursos, 1280 px](captures/2027-01-02_2128_MAN-91_inici-cursos-1280.png)
![L'Inici del responsable de cursos, 390 px](captures/2027-01-02_2128_MAN-91_inici-cursos-390.png)
![L'Inici d'un instructor, 1280 px](captures/2027-01-02_2128_MAN-91_inici-instructor-1280.png)
![L'Inici del responsable de material, 390 px](captures/2027-01-02_2128_MAN-91_inici-material-390.png)
![Els missatges de contacte nous, ja filtrats, 1280 px](captures/2027-01-02_2128_MAN-91_contacte-nous-1280.png)

*02/01/2027 21:28 (Europa/Madrid) · local, dades inventades, amb el rellotge a 04/01/2027 · commit d9ed9d01a*
