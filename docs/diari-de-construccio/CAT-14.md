# CAT-14 · Catàleg al dia fins a la PR #1121

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 24/12/2026 12:31 | d2738939 i 03e66a81 | document | [A comprovar] |

**En tres línies:** passada d'«actualitza» del subagent «catàleg» del PILOT, amb les instruccions de [COM-ACTUALITZAR.md](../funcionalitats/COM-ACTUALITZAR.md). S'han revisat les PR #1103 a #1121: els lots W i X (respostes de la decisió 132) i la tercera part de l'ENC-112. El catàleg passa de 383 a 384 funcions.

## Què s'ha fet
- **Àrees:** una funció nova, anul·lar un càrrec que ja no s'ha de pagar o un reforç sense pagar (B-60, funciona). Canvien, entre altres, pagar i revisar un pagament (B-03, B-05, B-09, B-10 i B-13), les devolucions i la conciliació desfeta (B-33 i B-50), el material que segueix les dates (C-10, C-11, C-82, C-83 i C-91), el lloguer pagat que es cancel·la (C-85, apagat), els projectes acabats (C-03), els ajuts de dos departaments (D-34 a D-36), el tancament de períodes (D-18) i les destruccions passat el termini legal (A-29 i D-53, apagades).
- **Interruptors:** entra a la taula `EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED`, nou i apagat. També hi faltava `CLUBER_CERTIFICATIONS_IMPORT_ALLOWED`, que ja existia (C-50).
- **Catàleg:** recompte (384: 313 funcionen, 46 apagades, 16 fictícies, 9 sense pantalla), connexions (fluxos 2, 3, 5, 6 i 8), historial i índex per perfil. Els 205 valors i els 68 textos no canvien.
- **Mancances:** resoltes la MAN-62 i la MAN-63. De la MAN-60, el NIF ja és resolt i queden dues dades de l'avís legal (P-1240). La MAN-61 depèn ara de la P-1259. D'onze de noves, sis són importants (MAN-64 a MAN-69) i cinc, millores (MAN-70 a MAN-74); surten de les revisions dels lots, comprovades al codi. Només s'apunten: cap encàrrec nou.
- **Encàrrecs:** només s'ha posat al dia què falta per encendre l'ENC-052. Cap pregunta nova: les P-1259 a P-1267 ja hi eren.

## Problemes trobats
- «Paga ara» (o «Paga-la») encara surt a vuit llocs amb un pagament «a revisar», també a la portada del convidat; el servidor ho impedeix (MAN-65).
- Una sortida amb un tipus o un subtipus desactivat no es pot desar des de l'edició: el formulari el conserva, però el servei el rebutja (MAN-66).
- `SECRET_KEY_FALLBACKS`, que la checklist demana per a les línies de l'extracte buidades, no es pot posar des de l'entorn. També afecta el «no vull rebre informació» dels clients de la web (MAN-73).
- La tercera part de l'ENC-112 (#1121) es va llegir abans de fusionar-se i va entrar a master sense cap canvi: B-10 i B-13 porten el comportament final.

## Com se sap que funciona
- Cap número repetit; el recompte surt de les línies «Estat» de cada fitxer d'àrea; els títols i les marques de l'índex coincideixen amb les fitxes; els canvis no afegeixen cap connexió d'un sol costat, i n'hi ha 20 menys que abans; els enllaços existeixen; gitleaks no troba res. Llegit del codi: no s'ha obert cap pantalla.

## Evidències
- Document: `docs/funcionalitats/ · 24/12/2026`

## Termes nous
- Cap.
