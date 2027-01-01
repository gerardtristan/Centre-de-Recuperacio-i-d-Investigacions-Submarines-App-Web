"""La taula de cobertura del conjunt «any», sense carregar res: cada funció del catàleg hi té una
fila, i cada condició és una consulta que es pot fer. Que les dades hi siguin ho mira
`check_cada_funcio_te_dades`, amb el conjunt carregat."""

from apps.core import demo_coverage, demo_year


def test_cada_funcio_del_cataleg_te_una_sola_fila():
    codes = [row["Funció"] for row in demo_coverage.rows()]
    assert len(codes) == len(set(codes))
    assert set(codes) == set(demo_coverage.functions()), (
        "Una funció nova (o retirada) del catàleg demana la seva fila a "
        "docs/guies/dades-demo-any-cobertura.md: amb quines dades es veu, o per què no es veu."
    )


def test_cada_fila_diu_on_es_veu_o_per_que_no():
    for row in demo_coverage.rows():
        code, data = row["Funció"], row["Dades"]
        if data.startswith(demo_coverage.NOT_SEEN):
            assert len(data) > len(demo_coverage.NOT_SEEN) + 10, f"{code}: falta el motiu"
            continue
        assert all(row[name] for name in ("Entra com a", "On", "Què s'hi veu", "Perfil")), code
        if not data.startswith(demo_coverage.NO_DATA):
            for _part, found in demo_coverage.querysets(data):
                str(found.query)  # un camp o un model que no existeix peta aquí


def test_els_models_sense_dades_existeixen():
    listed = {row["Model"].strip("`") for row in demo_year.table("20.7")}
    assert listed <= demo_coverage.project_models()
