# DEMO-ANY-8 · Un any de dades de demostració: la web

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 23/12/2026 00:20 | 07d67881 | 5 unitàries noves | [A comprovar] |

**En tres línies:** el conjunt «any» ja porta la web del club: les pàgines publicades, nou notícies, 34 subscripcions al butlletí, quatre butlletins enviats i un d'esborrany, sis missatges de contacte i els avisos de la campana que l'app no crea sola. Cada cosa hi és amb la data del dia que va passar.

## Què s'ha fet
- **Pàgines, menú i fotos:** les mateixes funcions del conjunt de proves.
- **Notícies:** set de publicades, una de retirada amb motiu i una en esborrany.
- **Butlletí:** cada persona es subscriu l'endemà de ser sòcia i confirma el correu; dues es donen de baixa el 3 d'octubre.
- **Contacte:** tres missatges respostos, un de tancat i dos de nous.
- **Avisos:** els de l'apartat 14.4, sense repetir els que l'app ja envia.

## Decisions i perquè
- **S'encenen el butlletí i el formulari de contacte**, que d'inici són apagats (P-42 i P-486): sense això, qui prova no podria acabar el butlletí ni respondre els missatges. Només passa en local i a l'entorn de proves.
- **Els missatges de contacte són del Responsable de comunicació**, com diu el document: el permís es dona amb el mateix servei que la pantalla de la matriu, amb nota i registre.
- **Les fotos continuen sense veure's a la web pública:** ho ha de decidir el propietari (P-1130).

## Problemes trobats
- L'app no té l'estat «Llegit» per a un missatge. El de Clara Noguera queda tancat, «Contestat per telèfon».

## Com se sap que funciona
- Una sola càrrega per a tot el fitxer de proves comprova els recomptes, els estats i que les dates del registre són les del fet.
- Cap butlletí no surt cap a qui encara no s'havia subscrit o ja s'havia donat de baixa.

## Evidències
- Sortida de proves · commit 07d67881 · executada el 23/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q apps/website/tests/test_demo_year_07.py
  5 passed in 19.33s
  ```
- La part de la web triga uns 12 segons, 10 dels quals són preparar les fotos.
