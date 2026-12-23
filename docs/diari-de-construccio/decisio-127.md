# Decisió 127 · Les proves en paral·lel

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 22/12/2026 19:37 | da41d8b9 | 17.478 (8 noves) | verd (51138245248) |

**En tres línies:** cada canvi s'esperava uns 40 minuts perquè les proves anaven una darrere l'altra. Ara es reparteixen entre diverses màquines i cada una en passa quatre alhora: tot plegat, 13 o 14 minuts. Són les mateixes proves i les mateixes exigències.

## Què s'ha fet
- `.github/workflows/ci.yml`: les proves en quatre parts i les del navegador en tres. `proves` i `e2e` continuen sent les comprovacions obligatòries i només passen si totes les parts han acabat bé.
- `conftest.py` (`in_part`): cada prova va a una part segons el seu nom.
- `tools/verifica.py`: el mateix en local, amb `CRIS_PROVES_PROCESSOS`, i esborra en acabar les bases de cada procés.
- Un push nou a una PR cancel·la el CI anterior de la mateixa PR. A master no se'n cancel·la mai cap.
- Detall i regla: [decisió 127](../decisions/127-proves-en-paral-lel.md).

## Decisions i perquè
- **Parts i processos alhora.** Cada part gasta uns tres minuts a preparar-se (recollir les proves i crear quatre bases), i les proves que desfan i refan migracions en duren fins a tres més. Per això, amb més de quatre parts s'hi guanya poc.
- **El repartiment va pel nom de la prova i no per la posició a la llista.** Si l'ordre canviés d'una màquina a l'altra, una prova podria quedar sense part i ningú no ho veuria.
- **El llindar s'aplica al total.** Una part sola cobreix menys codi; el 97,6 % només té sentit quan s'ajunten totes.
- **La base del CI, en memòria.** Quatre processos que creen i migren bases alhora escriuen molt al disc: sis de les set proves de migracions més lentes passen de 190 a 270 segons a 110 a 145.

## Problemes trobats
- **Una prova fallava pel temps, no pel codi.** `test_mail_limit.py::test_084_…` obre un procés a part amb la configuració de producció i li donava 60 segons. Amb el portàtil carregat ha trigat 45 segons i, una altra vegada, més de 110. Només 2 són de processador; la resta és llegir els mòduls del disc. No es penja: amb els fitxers ja a la memòria triga entre 4 i 8 segons. El límit passa a 180 segons (`conftest.py`) i les comprovacions són les mateixes.
- **Les captures de les e2e que fallen no es pujaven mai.** La carpeta comença per punt i l'acció de GitHub se la saltava. Arreglat i comprovat.
- **Una e2e inestable.** La llesca 2 de `test_flux_primer_euro.py` ha fallat en dues de les vuit primeres execucions completes en paral·lel, una d'elles a master: després d'entrar, el navegador no tenia la sessió d'administració. No s'ha tret ni s'ha suavitzat. La causa és un error de l'aplicació, que s'arregla a part: [error-entrada-service-worker](error-entrada-service-worker.md). No s'ha mesurat mai cada quant fallava en un sol procés. (Corregit el 22/12/2026: hi deia «una de les sis» i que ja fallava abans.)
- Cap grup de proves no s'ha hagut de deixar en sèrie.
- **L'any de dades va allargar el CI (23/12/2026).** Set fitxers de proves carreguen un any de dades un sol cop per fitxer. Repartits prova a prova, el carregaven fins a quatre vegades, i el CI va passar d'uns 10 minuts a uns 19. Ara cada un d'aquests fitxers va sencer a una part i passa al principi: al final de la cua, els processos sense feina se'n repartien les proves i cada un tornava a carregar l'any. Les quatre parts juntes tenen les mateixes 17.704 proves que sense repartir, sense cap de repetida. La part més lenta va baixar de 18 min 52 s a 15 min 58 s ([51236161580](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51236161580)).
- **Una prova que fallava a vegades (23/12/2026).** Tot seguit, el CI de master va sortir vermell una vegada ([51239098442](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51239098442)). La pàgina del soci té dos botons «Surt» i `ramillete.css` n'amaga un. Si la prova mirava la pàgina abans que arribés aquest fitxer, els trobava tots dos i fallava. S'ha reproduït retenint només aquest fitxer. Les tres proves que ho miraven just després d'entrar ara agafen el primer botó visible, com ja feien les altres. L'aplicació no canvia.

## Com se sap que funciona
- **Les mateixes proves:** 17.000 unitàries i 470 e2e abans; 17.008 i 470 ara. Les 8 de més són les d'aquesta tasca.
- **La mateixa cobertura:** 97,64 % abans i 97,63 % ara, amb el llindar al 97,6 %.
- **Falla quan ha de fallar.** En una branca de prova que no es fusiona ([#948](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/pull/948)):
  - amb una prova unitària i una e2e que fallen a posta, `proves` i `e2e` surten vermelles, encara que les altres parts passin ([51134999087](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51134999087));
  - amb unes 300 línies sense proves, `proves` surt vermella amb totes les parts verdes: «total of 97.01 is less than fail-under=97.60» ([51138276935](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51138276935)).
- `test_proves_en_paral_lel_127.py`: cada prova és en una sola part, i les bases s'esborren acabi com acabi la verificació, sense tocar-ne cap altra.
- **En local:** la verificació completa amb dos processos ha durat 67 minuts el 23/12/2026 (17.694 unitàries i 515 e2e) i uns 95 el dia abans, amb més feina oberta al mateix portàtil. Amb un sol procés durava uns 78 minuts. En local s'hi guanya poc: el límit és el disc.

## Seguretat i privacitat
- Cap permís nou al CI. Gitleaks, l'auditoria de dependències i el llindar no canvien.
- `pytest-xdist` és només de proves: no arriba a producció.

## Evidències
- Sense captures: no hi ha cap pantalla.
- CI verd a da41d8b9: [51138245248](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51138245248), 14,1 minuts. L'anterior amb la mateixa configuració: [51134579188](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51134579188), 13,1. Abans, a la #940: [51118264034](https://github.com/gerardtristan/Centre-de-Recuperacio-i-d-Investigacions-Submarines-App-Web/actions/runs/51118264034), uns 41.

## Termes nous
- **`pytest-xdist`**: l'eina que reparteix les proves entre diversos processos.
- **Part** (en anglès, *shard*): el tros de les proves que passa cada màquina.
